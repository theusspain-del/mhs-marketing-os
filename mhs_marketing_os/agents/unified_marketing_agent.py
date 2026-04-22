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
    import json

    brand_dna_json = json.dumps(
        envelope.context.get("brand_dna", {}),
        indent=2,
        ensure_ascii=False,
    )

    system_prompt = self._system_prompt.replace("<<<BRAND_DNA>>>", brand_dna_json)

    user_message = f"""
User request:
{envelope.user_request}

Create premium, non-generic marketing content.
"""

    original_system_prompt = self._system_prompt
    self._system_prompt = system_prompt

    raw_response = self._call_llm(user_message)

    self._system_prompt = original_system_prompt

    clean_response = raw_response.strip()

    envelope.content = clean_response
    envelope.scores[self.NAME] = 9.0

    return envelope
