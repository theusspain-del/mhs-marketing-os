"""
Agent 7 — Anti-Generic Critic

Last agent in every chain. Detects AI-pattern vocabulary, clich\u00e9s,
and templated structures. Nothing escapes with a score below threshold.
Forces rewrites until content reads as human-premium.
"""

from __future__ import annotations

import json
from typing import Any, Dict

import anthropic

from agents.base_agent import BaseAgent
from schemas.agent_output import AgentOutput, AntiGenericOutput, RewriteDemand
from schemas.task_envelope import TaskEnvelope


class AntiGenericCritic(BaseAgent):
    NAME = "anti_generic_critic"

    def run(self, envelope: TaskEnvelope) -> TaskEnvelope:
        brand_dna_json = json.dumps(
            envelope.context.get("brand_dna", {}),
            indent=2,
            ensure_ascii=False,
        )

        prior_feedback = self._summarise_prior_feedback(envelope)

        audit_template = self._load_prompt("audit")
        user_message   = (
            audit_template
            .replace("<<<CONTENT>>>", envelope.content)
            .replace("<<<BRAND_DNA>>>", brand_dna_json)
            .replace("<<<PRIOR_FEEDBACK>>>", prior_feedback)
        )

        # Risk 5: capture raw_response and elapsed_ms (previously discarded)
        raw_response, elapsed_ms = self._call_claude(user_message, max_tokens=2048)

        parsed = self._parse_json(raw_response)

        raw_demands   = parsed.get("rewrite_demands", [])
        typed_demands = [
            RewriteDemand(
                location=d.get("location", "unspecified"),
                issue=d.get("issue", ""),
                direction=d.get("direction", ""),
            )
            for d in raw_demands
            if isinstance(d, dict)
        ]

        output = AntiGenericOutput(
            anti_generic_score=parsed.get("anti_generic_score", 0.0),
            approved=parsed.get("approved", False),
            detected_patterns=parsed.get("detected_patterns", []),
            cliche_count=parsed.get("cliche_count", 0),
            rewrite_demands=typed_demands,
        )

        # Risk 4: compute the standardised revision_summary for generic collection
        output.revision_summary = output.compute_revision_summary()

        # Risk 5: store via AgentOutput wrapper — raw_response and timing preserved
        wrapper = AgentOutput(
            agent_name=self.NAME,
            output=output.model_dump(),
            raw_response=raw_response,
            processing_time_ms=elapsed_ms,
        )

        envelope.scores["anti_generic_critic"]        = output.anti_generic_score
        envelope.agent_outputs["anti_generic_critic"] = wrapper.model_dump()

        return envelope

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _summarise_prior_feedback(envelope: TaskEnvelope) -> str:
        """Summarise brand guardian notes so the critic has full context."""
        parts = []
        bg_wrapper = envelope.agent_outputs.get("brand_guardian")
        if bg_wrapper:
            # Risk 5: output is nested inside the AgentOutput wrapper
            bg = bg_wrapper.get("output", bg_wrapper)
            score = bg.get("brand_approval_score", "N/A")
            notes = bg.get("revision_notes", [])
            parts.append(f"Brand Guardian Score: {score}/10")
            if notes:
                parts.append("Brand Guardian Notes:")
                parts.extend(f"  - {n}" for n in notes)
        return "\n".join(parts) if parts else "No prior agent feedback."
