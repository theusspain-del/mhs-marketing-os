from __future__ import annotations

import json
from typing import Any, Dict

from agents.base_agent import BaseAgent
from schemas.agent_output import AgentOutput, CreativeDirectorOutput
from schemas.task_envelope import TaskEnvelope


class CreativeDirector(BaseAgent):
    """
    Phase 2 Agent: Creative Director.
    Generates high-level creative concepts and briefs based on the user's request.
    It replaces the initial envelope content with the generated creative brief,
    allowing downstream agents (like Brand Guardian and Anti-Generic Critic) to evaluate it.
    """
    NAME = "creative_director"

    def run(self, envelope: TaskEnvelope) -> TaskEnvelope:
        # Load brand memory into the system prompt context
        brand_dna_json = json.dumps(
            envelope.context.get("brand_dna", {}),
            indent=2,
            ensure_ascii=False,
        )
        system_prompt = self._system_prompt.replace("<<<BRAND_DNA>>>", brand_dna_json)

        # Build the user message using the template
        brief_template = self._load_prompt("brief")
        user_message = (
            brief_template
            .replace("<<<USER_REQUEST>>>", envelope.user_request)
            .replace("<<<CONTENT>>>", envelope.content)
            .replace("<<<BRAND_DNA>>>", brand_dna_json)
        )

        # Call the LLM (using the mutated system prompt)
        # Note: BaseAgent._call_claude uses self._system_prompt, but we need the mutated one.
        # Wait, BaseAgent._call_claude uses self._system_prompt directly!
        # I need to override _call_claude or just pass the system_prompt directly.
        # Actually, let's just temporarily swap self._system_prompt.
        original_system_prompt = self._system_prompt
        self._system_prompt = system_prompt
        try:
            raw_response, elapsed_ms = self._call_claude(
                user_message=user_message,
                max_tokens=3000 # Briefs can be long
            )
        finally:
            self._system_prompt = original_system_prompt

        # Parse and validate output
        parsed = self._parse_json(raw_response)
        output = CreativeDirectorOutput(**parsed)
        output.revision_summary = output.compute_revision_summary()

        # Wrap in AgentOutput
        wrapper = AgentOutput(
            agent_name=self.NAME,
            output=output.model_dump(),
            raw_response=raw_response,
            processing_time_ms=elapsed_ms,
        )

        # Record output (Creative Director does not produce a score, so we don't update envelope.scores)
        envelope.agent_outputs[self.NAME] = wrapper.model_dump()

        # Overwrite the pipeline content with the generated draft copy so downstream agents can evaluate it
        envelope.content = output.draft_copy

        return envelope
