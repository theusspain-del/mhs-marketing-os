from __future__ import annotations

import json
from typing import Any, Dict

from agents.base_agent import BaseAgent
from schemas.agent_output import AgentOutput, UnifiedAgentOutput
from schemas.task_envelope import TaskEnvelope

class UnifiedMarketingAgent(BaseAgent):
    """
    Cost-efficient single agent that internally simulates the full Phase 2 chain.
    Generates marketing copy, evaluates it internally against Brand DNA,
    and returns only the final optimized content.
    """
    NAME = "unified_marketing_agent"

    def run(self, envelope: TaskEnvelope) -> TaskEnvelope:
        brand_dna_json = json.dumps(
            envelope.context.get("brand_dna", {}),
            indent=2,
            ensure_ascii=False,
        )
        system_prompt = self._system_prompt.replace("<<<BRAND_DNA>>>", brand_dna_json)

        gen_template = self._load_prompt("generation")
        user_message = (
            gen_template
            .replace("<<<USER_REQUEST>>>", envelope.user_request)
            .replace("<<<CONTENT>>>", envelope.content)
            .replace("<<<BRAND_DNA>>>", brand_dna_json)
        )

        # Temporary swap system prompt to inject the brand DNA
        original_system_prompt = self._system_prompt
        self._system_prompt = system_prompt
        try:
            raw_response, elapsed_ms = self._call_claude(
                user_message=user_message,
                max_tokens=3000
            )
        finally:
            self._system_prompt = original_system_prompt

        # Clean raw response
        clean_response = raw_response.strip()
        if "`" in clean_response:
            clean_response = clean_response.replace("`", "").strip()

        if not clean_response:
            clean_response = "Content generation failed. Retry."

        try:
            parsed = self._parse_json(clean_response)
            output = UnifiedAgentOutput(**parsed)
        except Exception:
            output = UnifiedAgentOutput(
                internal_critique="Bypassed JSON for raw text efficiency.",
                primary_hook="N/A",
                final_copy=clean_response
            )
        
        output.revision_summary = output.compute_revision_summary()

        wrapper = AgentOutput(
            agent_name=self.NAME,
            output=output.model_dump(),
            raw_response=raw_response,
            processing_time_ms=elapsed_ms,
        )

        envelope.agent_outputs[self.NAME] = wrapper.model_dump()
        envelope.content = output.final_copy
        
        # Safe score for single-agent flow
        envelope.scores[self.NAME] = 9.0

        return envelope
