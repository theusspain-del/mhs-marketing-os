"""
Master Orchestrator — central controller of the MHS Marketing OS pipeline.

Responsibilities:
  1. Load brand memory from disk
  2. Classify the incoming task
  3. Build and route the agent chain
  4. Run agents sequentially, passing the envelope between them
  5. Apply the quality gate
  6. Trigger the revision loop (up to MAX_REVISION_ATTEMPTS)
  7. Escalate to user if quality threshold is never met
  8. Write approved outputs to output_log.jsonl

No agent is called anywhere else in the codebase.
All routing and quality control happens here.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Type

import anthropic

import config
from agents.base_agent import BaseAgent
from memory.session_memory import SessionMemory
from orchestrator.agent_router import AgentRouter
from orchestrator.quality_gate import QualityGate
from orchestrator.task_classifier import TaskClassifier
from schemas.final_deliverable import FinalDeliverable
from schemas.task_envelope import RevisionRecord, TaskEnvelope, TaskStatus, TaskType
from utils.mock_provider import get_mock_rewrite
from utils.ollama_client import generate_ollama_response


class MasterOrchestrator:

    def __init__(self) -> None:
        config.validate_config()

        self.client       = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.classifier   = TaskClassifier()
        self.router       = AgentRouter()
        self.quality_gate = QualityGate(threshold=config.QUALITY_THRESHOLD)
        self.brand_memory = self._load_brand_memory()

    # ── Public Entry Point ────────────────────────────────────────────────────

    def run(
        self, 
        user_request: str, 
        content: str, 
        task_type: Optional[TaskType] = None
    ) -> FinalDeliverable:
        """
        Execute the full pipeline for a user request.

        Args:
            user_request: The user's natural language request (used for classification).
            content:      The marketing content to evaluate or transform.
            task_type:    Optional override for task classification.

        Returns:
            FinalDeliverable with status APPROVED or ESCALATED.
        """
        if task_type is None:
            task_type, _ = self.classifier.classify(user_request)
        chain     = self.router.get_chain(task_type)

        # Issue 3: Activate SessionMemory per run
        self.memory = SessionMemory()
        self.memory.set("brand_dna", self.brand_memory)

        envelope = TaskEnvelope(
            task_type=task_type,
            user_request=user_request,
            content=content,
            context={"brand_dna": self.memory.get("brand_dna", {})},
            agent_chain=self.router.chain_names(task_type),
            max_revisions=config.MAX_REVISION_ATTEMPTS,
        )

        return self._execute(envelope, chain)

    # ── Pipeline Execution ────────────────────────────────────────────────────

    def _execute(
        self,
        envelope: TaskEnvelope,
        chain: List[Type[BaseAgent]],
    ) -> FinalDeliverable:
        """Run the agent chain, evaluate quality, and handle revision loops."""

        envelope = self._run_chain(envelope, chain)
        quality_score = self.quality_gate.compute_score(
            envelope.scores,
            agent_chain=envelope.agent_chain,
        )
        envelope.quality_score = quality_score

        # Single-agent flow → always approve
        if len(chain) == 1:
            envelope.status = TaskStatus.APPROVED
            self._log_output(envelope)
            return self._build_deliverable(envelope)

        # Multi-agent flow → use quality gate
        if self.quality_gate.passes(quality_score):
            envelope.status = TaskStatus.APPROVED
            self._log_output(envelope)
            return self._build_deliverable(envelope)

        return self._revision_loop(envelope, chain)

    def _run_chain(
        self,
        envelope: TaskEnvelope,
        chain: List[Type[BaseAgent]],
    ) -> TaskEnvelope:
        """Instantiate and run each agent in sequence. Envelope is mutated in place."""
        envelope.status = TaskStatus.IN_PROGRESS

        for agent_cls in chain:
            envelope.current_agent = agent_cls.__name__
            agent = agent_cls(
                brand_memory=self.memory.get("brand_dna", {}),
                client=self.client,
            )
            envelope = agent.run(envelope)
            envelope.completed_agents.append(agent_cls.__name__)

            # Issue 3: Record intermediate outputs
            agent_name = agent_cls.NAME
            if agent_name in envelope.agent_outputs:
                self.memory.record_agent_output(agent_name, envelope.agent_outputs[agent_name])

        envelope.current_agent = None
        return envelope

    # ── Revision Loop ─────────────────────────────────────────────────────────

    def _revision_loop(
        self,
        envelope: TaskEnvelope,
        chain: List[Type[BaseAgent]],
    ) -> FinalDeliverable:
        """
        Attempt up to MAX_REVISION_ATTEMPTS rewrites.

        Each iteration:
          1. Collect all revision demands from agent outputs
          2. Call Claude to apply them
          3. Reset scores and re-run the full chain
          4. Re-evaluate quality

        If threshold is never met, return ESCALATED deliverable.
        """
        while envelope.revision_count < envelope.max_revisions:
            envelope.revision_count += 1
            envelope.status = TaskStatus.REVISION_LOOP

            revision_demands = self._collect_revision_demands(envelope)
            content_before   = envelope.content
            scores_before    = dict(envelope.scores)
            
            from rich import print
            print("\n[bold magenta]=== TELEMETRY: REVISION DEMANDS ===[/bold magenta]")
            for d in revision_demands:
                print(f"  • {d}")

            # Rewrite content — pass history so Claude knows what was already tried
            revised_content = self._apply_revision(
                content=envelope.content,
                demands=revision_demands,
                brand_dna=self.brand_memory,
                revision_history=list(envelope.revision_history),
            )

            # Record what happened
            rec = RevisionRecord(
                attempt=envelope.revision_count,
                content_before=content_before,
                content_after=revised_content,
                scores_before=scores_before,
                trigger_agent=envelope.completed_agents[-1] if envelope.completed_agents else "",
            )
            envelope.revision_history.append(rec)
            self.memory.push_revision(rec.model_dump())

            # Reset and re-run
            envelope.content          = revised_content
            envelope.scores           = {}
            envelope.agent_outputs    = {}
            envelope.completed_agents = []
            self.memory.reset_for_revision()

            envelope = self._run_chain(envelope, chain)

            quality_score = self.quality_gate.compute_score(
                envelope.scores,
                agent_chain=envelope.agent_chain,
            )
            envelope.quality_score = quality_score

            # Update last revision record with new scores
            envelope.revision_history[-1].scores_after = dict(envelope.scores)

            if self.quality_gate.passes(quality_score):
                envelope.status = TaskStatus.APPROVED
                self._log_output(envelope)
                return self._build_deliverable(envelope)

        # All attempts exhausted
        envelope.status = TaskStatus.ESCALATED
        return self._build_deliverable(envelope)

    # ── Revision Application ──────────────────────────────────────────────────

    def _apply_revision(
        self,
        content: str,
        demands: List[str],
        brand_dna: Dict[str, Any],
        revision_history: Optional[List[RevisionRecord]] = None,
    ) -> str:
        """
        Call Claude to rewrite the content based on collected revision demands.

        Risk 1 fix: receives full revision_history so Claude knows what was
        already attempted and how scores moved. Prevents oscillation between
        cycles undoing each other's corrections.

        Risk 1 fix: explicit system prompt with forbidden-phrase guard prevents
        the rewriter from re-introducing the exact clichés it was asked to remove.
        """
        demands_text = "\n".join(f"  • {d}" for d in demands) if demands else "  • General quality improvement required."

        # Build score-trajectory block from prior attempts
        history_section = ""
        if revision_history:
            lines = ["## Prior Revision Attempts (do NOT repeat these mistakes)\n"]
            for rec in revision_history:
                before_scores = ", ".join(
                    f"{k}: {v}" for k, v in rec.scores_before.items() if v is not None
                )
                after_scores = ", ".join(
                    f"{k}: {v}" for k, v in rec.scores_after.items() if v is not None
                )
                lines.append(f"### Attempt {rec.attempt}")
                lines.append(f"Scores before: {before_scores or 'N/A'}")
                lines.append(f"Scores after:  {after_scores or 'pending'}")
                lines.append(f"Content attempted:\n{rec.content_after[:600]}")
                lines.append("")
            history_section = "\n".join(lines)

        system = (
            "You are a brand-aware marketing copy editor performing mandatory content revisions.\n\n"
            "RULES:\n"
            "- Apply every revision demand exactly as specified.\n"
            "- Preserve the structural intent of the original — rewrite only what is demanded.\n"
            "- Do not add content not required by the demands.\n"
            "- Do not add commentary, preamble, or explanation.\n"
            "- Return only the revised content.\n\n"
            "FORBIDDEN PHRASES (do not introduce these in the rewrite):\n"
            "leverage, seamlessly, revolutionize, game-changer, transformative, holistic, "
            "robust, unprecedented, cutting-edge, synergy, ecosystem, unlock potential, "
            "empower, journey, paradigm shift, comprehensive solution, delve into, "
            "state-of-the-art, drive results, deliver value, make an impact, "
            "in today's fast-paced world, it's worth noting, needless to say."
        )

        brand_forbidden = brand_dna.get("forbidden_phrases", [])
        if brand_forbidden:
            system += "\n\nBRAND FORBIDDEN PHRASES (NEVER USE):\n" + ", ".join(brand_forbidden)

        user_parts = ["## Original Content\n", content, ""]
        if history_section:
            user_parts.append(history_section)
        user_parts.extend(["## Mandatory Revision Demands\n", demands_text, "\n## Revised Content\n"])

        if config.MOCK_MODE:
            return get_mock_rewrite("\n".join(user_parts))

        if config.MODEL_PROVIDER == "ollama":
            response_text = generate_ollama_response(system, "\n".join(user_parts))
            return response_text.strip()

        response = self.client.messages.create(
            model=config.MODEL_ID,
            max_tokens=2048,
            system=system,
            messages=[{"role": "user", "content": "\n".join(user_parts)}],
        )

        return response.content[0].text.strip()

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _collect_revision_demands(envelope: TaskEnvelope) -> List[str]:
        """
        Collect revision demands from every agent that ran.

        Risk 4 fix: no longer hardcoded to 'brand_guardian' / 'anti_generic_critic'.
        Reads the standardised `revision_summary` key from every agent's output dict.
        Phase 2+ agents only need to populate revision_summary via
        compute_revision_summary() to participate in revision loops automatically.
        """
        demands: List[str] = []
        for agent_name, wrapper_dict in envelope.agent_outputs.items():
            # Unwrap AgentOutput envelope; fall back to raw dict for compatibility
            output_data = wrapper_dict.get("output", wrapper_dict)
            summary     = output_data.get("revision_summary", [])
            demands.extend(summary)
        return demands

    @staticmethod
    def _load_brand_memory() -> Dict[str, Any]:
        path = config.BRAND_MEMORY_PATH
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        # Strip comment key — not needed at runtime
        data.pop("_comment", None)
        return data

    def _build_deliverable(self, envelope: TaskEnvelope) -> FinalDeliverable:
        escalation_notes: List[str] = []
        if envelope.status == TaskStatus.ESCALATED:
            escalation_notes = self.quality_gate.rejection_summary(
                envelope.scores,
                envelope.quality_score or 0.0,
            )
            escalation_notes.insert(
                0,
                f"Maximum revision attempts ({envelope.max_revisions}) reached. "
                "Manual review required.",
            )

        return FinalDeliverable(
            task_id=envelope.task_id,
            task_type=envelope.task_type,
            content=envelope.content,
            status=envelope.status,
            quality_score=envelope.quality_score,
            score_breakdown=dict(envelope.scores),
            agent_outputs=dict(envelope.agent_outputs),
            revision_count=envelope.revision_count,
            max_revisions=envelope.max_revisions,
            revision_history=[r.model_dump() for r in envelope.revision_history],
            escalation_notes=escalation_notes,
        )

    def _log_output(self, envelope: TaskEnvelope) -> None:
        """Append-only audit log. One JSON line per approved output."""
        config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        record = {
            "timestamp":    datetime.now(timezone.utc).isoformat(),
            "task_id":      envelope.task_id,
            "task_type":    envelope.task_type.value,
            "quality_score": envelope.quality_score,
            "scores":       envelope.scores,
            "revision_count": envelope.revision_count,
            "content_length": len(envelope.content),
        }
        with open(config.OUTPUT_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
