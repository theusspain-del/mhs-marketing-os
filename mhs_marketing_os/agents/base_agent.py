"""
BaseAgent — Abstract base class for all MHS Marketing OS agents.

All agents must:
  1. Inherit from BaseAgent
  2. Set NAME (matches the prompts/<NAME>/ directory)
  3. Implement run(envelope) → TaskEnvelope

Agents must NOT:
  - Store state between runs
  - Call other agents directly (all routing goes through the Orchestrator)
  - Return anything other than the mutated envelope
"""

from __future__ import annotations

import json
import re
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict

import anthropic

import config
from config import MODEL_ID, PROMPTS_DIR, MODEL_PROVIDER
from utils.mock_provider import get_mock_response
from utils.ollama_client import generate_ollama_response

# Module-level prompt cache — populated on first read, persists for process lifetime.
# Eliminates redundant disk I/O when agents are re-instantiated across revision cycles.
_PROMPT_CACHE: Dict[str, str] = {}


class BaseAgent(ABC):
    NAME: str = "base_agent"

    def __init__(self, brand_memory: Dict[str, Any], client: anthropic.Anthropic) -> None:
        self.brand_memory  = brand_memory
        self.client        = client
        self._system_prompt = self._load_prompt("system")

    # ── Prompt Loading ────────────────────────────────────────────────────────

    def _load_prompt(self, filename: str) -> str:
        cache_key = f"{self.NAME}/{filename}"
        if cache_key not in _PROMPT_CACHE:
            path: Path = PROMPTS_DIR / self.NAME / f"{filename}.md"
            if not path.exists():
                raise FileNotFoundError(
                    f"Prompt file not found: {path}\n"
                    f"Create prompts/{self.NAME}/{filename}.md"
                )
            _PROMPT_CACHE[cache_key] = path.read_text(encoding="utf-8")
        return _PROMPT_CACHE[cache_key]

    # ── LLM Call ─────────────────────────────────────────────────────────────

    def _call_claude(
        self,
        user_message: str,
        max_tokens: int = 2048,
    ) -> tuple[str, int]:
        """
        Call Claude and return (response_text, elapsed_ms).
        Raises on API errors — caller handles retry/escalation logic.
        """
        start = time.monotonic()

        if config.MOCK_MODE:
            response_text = get_mock_response(self.NAME, user_message)
            elapsed_ms = int((time.monotonic() - start) * 1000)
            return response_text, elapsed_ms

        if MODEL_PROVIDER == "ollama":
            response_text = generate_ollama_response(self._system_prompt, user_message)
            elapsed_ms = int((time.monotonic() - start) * 1000)
            return response_text, elapsed_ms

        response = self.client.messages.create(
            model=MODEL_ID,
            max_tokens=max_tokens,
            system=self._system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )

        elapsed_ms = int((time.monotonic() - start) * 1000)
        return response.content[0].text, elapsed_ms

    # ── JSON Parsing ─────────────────────────────────────────────────────────

    def _parse_json(self, raw: str) -> Dict[str, Any]:
        """
        Extract and parse a JSON object from raw LLM response text.
        Handles cases where Claude wraps JSON in markdown code fences.
        """
        # 1. Try direct parse
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass

        # 2. Try extracting from ```json ... ``` block
        fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
        if fence_match:
            try:
                return json.loads(fence_match.group(1))
            except json.JSONDecodeError:
                pass

        # 3. Try extracting outermost { } block using brace depth counting
        start_idx = raw.find("{")
        if start_idx != -1:
            depth = 0
            for i in range(start_idx, len(raw)):
                if raw[i] == "{":
                    depth += 1
                elif raw[i] == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(raw[start_idx:i+1])
                        except json.JSONDecodeError:
                            pass

        raise ValueError(
            f"[{self.NAME}] Could not parse JSON from LLM response.\n"
            f"Raw response (first 400 chars):\n{raw[:400]}"
        )

    # ── Abstract Interface ────────────────────────────────────────────────────

    @abstractmethod
    def run(self, envelope: "TaskEnvelope") -> "TaskEnvelope":  # noqa: F821
        """
        Execute agent logic. Receives envelope, returns mutated envelope.
        Must populate:
          - envelope.scores[self.NAME]
          - envelope.agent_outputs[self.NAME]
        """
        ...
