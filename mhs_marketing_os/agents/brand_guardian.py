"""
Agent 1 — Brand Guardian

Evaluates content against MHS brand DNA loaded from brand_memory.json.
Returns a brand approval score (1\u201310) and actionable revision notes.
Nothing passes Brand Guardian with a score below the quality threshold.
"""

from __future__ import annotations

import json
from typing import Any, Dict

import anthropic

from agents.base_agent import BaseAgent
from schemas.agent_output import AgentOutput, BrandGuardianOutput
from schemas.task_envelope import TaskEnvelope


class BrandGuardian(BaseAgent):
    NAME = "brand_guardian"

    def run(self, envelope: TaskEnvelope) -> TaskEnvelope:
        brand_dna_json = json.dumps(
            envelope.context.get("brand_dna", {}),
            indent=2,
            ensure_ascii=False,
        )

        eval_template = self._load_prompt("evaluation")
        user_message  = (
            eval_template
            .replace("<<<CONTENT>>>", envelope.content)
            .replace("<<<BRAND_DNA>>>", brand_dna_json)
        )

        # Risk 5: capture raw_response and elapsed_ms (previously discarded)
        raw_response, elapsed_ms = self._call_claude(user_message, max_tokens=2048)

        parsed = self._parse_json(raw_response)
        output = BrandGuardianOutput(**parsed)

        # Risk 4: compute the standardised revision_summary for generic collection
        output.revision_summary = output.compute_revision_summary()

        # Risk 5: store via AgentOutput wrapper — raw_response and timing preserved
        wrapper = AgentOutput(
            agent_name=self.NAME,
            output=output.model_dump(),
            raw_response=raw_response,
            processing_time_ms=elapsed_ms,
        )

        envelope.scores["brand_guardian"]        = output.brand_approval_score
        envelope.agent_outputs["brand_guardian"] = wrapper.model_dump()

        return envelope
