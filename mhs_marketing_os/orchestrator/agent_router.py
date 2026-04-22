"""
Agent Router — maps TaskType to an ordered agent execution chain.

Phase 1 only has Brand Guardian and Anti-Generic Critic.
The routing table is already structured for all future phases —
new agents slot in without changing orchestrator logic.

Each chain entry is an agent CLASS (not instance).
The orchestrator instantiates agents at runtime per-task.
"""

from __future__ import annotations

from typing import Type

from agents.brand_guardian import BrandGuardian
from agents.anti_generic_critic import AntiGenericCritic
from agents.creative_director import CreativeDirector
from agents.copy_chief import CopyChief
from agents.unified_marketing_agent import UnifiedMarketingAgent
from agents.base_agent import BaseAgent
from schemas.task_envelope import TaskType

AgentClass = Type[BaseAgent]


class AgentRouter:
    """
    Returns the ordered list of agent classes to run for a given task type.

    Phase flags control which agents are active.
    Set PHASE = 2 when creative agents are added to unlock their routes.
    """

    PHASE: int = 2

    # ── Phase 1 baseline chain (all tasks) ───────────────────────────────────
    _PHASE_1_CHAIN: list[AgentClass] = [
        BrandGuardian,
        AntiGenericCritic,
    ]

    # ── Full route table (Phase 2+) ───────────────────────────────────────────
    # Commented entries are placeholders for future agents.
    # Import and uncomment as each phase is built.
    _FULL_ROUTES: dict[TaskType, list[AgentClass]] = {
        TaskType.EVALUATE_CONTENT:   [CopyChief, BrandGuardian, AntiGenericCritic],
        TaskType.COPY_REVIEW:        [CopyChief, BrandGuardian, AntiGenericCritic],
        TaskType.CAMPAIGN_ANALYSIS:  [CopyChief, BrandGuardian, AntiGenericCritic],

        # Phase 3 — UnifiedMarketingAgent (Optimized)
        TaskType.INSTAGRAM_CAMPAIGN: [UnifiedMarketingAgent],
        TaskType.LINKEDIN_POST:      [UnifiedMarketingAgent],
        TaskType.PROPOSAL:           [UnifiedMarketingAgent],
        TaskType.VISUAL_PROMPT:      [UnifiedMarketingAgent],
        TaskType.FULL_CAMPAIGN:      [UnifiedMarketingAgent],
    }

    def get_chain(self, task_type: TaskType) -> list[AgentClass]:
        if self.PHASE == 1:
            return self._PHASE_1_CHAIN

        chain = self._FULL_ROUTES.get(task_type)
        if chain is None:
            # Fallback for unmapped types in Phase 2+
            return self._PHASE_1_CHAIN
        return chain

    def chain_names(self, task_type: TaskType) -> list[str]:
        return [cls.__name__ for cls in self.get_chain(task_type)]
