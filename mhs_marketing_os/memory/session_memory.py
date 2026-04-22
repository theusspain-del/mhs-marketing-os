"""
Session Memory — in-memory context store for the duration of a single pipeline run.

Scoped to one TaskEnvelope lifecycle. Does not persist between CLI sessions.
Persistent data lives in brand_memory.json and output_log.jsonl.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


class SessionMemory:
    """
    Lightweight in-memory store passed to the orchestrator for the duration
    of a single task run. Carries live context, intermediate agent outputs,
    and the active revision stack.
    """

    def __init__(self) -> None:
        self._context: Dict[str, Any]         = {}
        self._agent_outputs: Dict[str, Any]   = {}
        self._revision_stack: List[Dict]      = []
        self._metadata: Dict[str, Any]        = {}

    # ── Context ───────────────────────────────────────────────────────────────

    def set(self, key: str, value: Any) -> None:
        self._context[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self._context.get(key, default)

    def all_context(self) -> Dict[str, Any]:
        return dict(self._context)

    # ── Agent Outputs ─────────────────────────────────────────────────────────

    def record_agent_output(self, agent_name: str, output: Any) -> None:
        self._agent_outputs[agent_name] = output

    def get_agent_output(self, agent_name: str) -> Optional[Any]:
        return self._agent_outputs.get(agent_name)

    def all_agent_outputs(self) -> Dict[str, Any]:
        return dict(self._agent_outputs)

    # ── Revision Stack ────────────────────────────────────────────────────────

    def push_revision(self, record: Dict) -> None:
        self._revision_stack.append(record)

    def revision_count(self) -> int:
        return len(self._revision_stack)

    def revision_history(self) -> List[Dict]:
        return list(self._revision_stack)

    # ── Metadata ──────────────────────────────────────────────────────────────

    def set_meta(self, key: str, value: Any) -> None:
        self._metadata[key] = value

    def get_meta(self, key: str, default: Any = None) -> Any:
        return self._metadata.get(key, default)

    # ── Reset ─────────────────────────────────────────────────────────────────

    def reset_for_revision(self) -> None:
        """Clear scores and outputs to allow a clean re-run of the agent chain."""
        self._agent_outputs.clear()
