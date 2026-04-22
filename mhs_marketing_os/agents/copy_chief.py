from __future__ import annotations

import json
from typing import Any, Dict

from agents.base_agent import BaseAgent
from schemas.agent_output import AgentOutput, CopyChiefOutput
from schemas.task_envelope import TaskEnvelope


class CopyChief(BaseAgent):
    """
    Phase 2 Agent: Copy Chief.
    Critiques content for persuasive strength, hooks, clarity, and structural quality.
    Generates revision demands if the output is weak.
    """
    NAME = "copy_chief"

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

        raw_response, elapsed_ms = self._call_claude(user_message, max_tokens=2048)

        parsed = self._parse_json(raw_response)
        output = CopyChiefOutput(**parsed)

        output.revision_summary = output.compute_revision_summary()

        wrapper = AgentOutput(
            agent_name=self.NAME,
            output=output.model_dump(),
            raw_response=raw_response,
            processing_time_ms=elapsed_ms,
        )

        envelope.scores["copy_chief"]        = output.copy_quality_score
        envelope.agent_outputs["copy_chief"] = wrapper.model_dump()

        return envelope
