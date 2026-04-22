"""
Quality Gate — computes the composite quality score from per-agent scores.

Phase 1 weights: Brand Guardian 50% / Anti-Generic Critic 50%
These weights auto-normalise when only a subset of agents have run.

Extending: add the agent name and weight to AGENT_WEIGHTS.
Weights are re-normalised at runtime — they do not need to sum to 1.0.
"""

from __future__ import annotations

from typing import Dict, List, Optional


class QualityGate:

    # Relative weights per agent.
    # Only agents that have produced a score contribute to the final calculation.
    AGENT_WEIGHTS: Dict[str, float] = {
        "copy_chief":          0.34,
        "brand_guardian":      0.33,
        "anti_generic_critic": 0.33,
        # Future agents — add here:
        # "performance_analyst": 0.20,
    }

    def __init__(self, threshold: float = 9.0) -> None:
        self.threshold = threshold

    def compute_score(
        self,
        scores: Dict[str, Optional[float]],
        agent_chain: Optional[List[str]] = None,
    ) -> float:
        """
        Compute the weighted quality score.

        If agent_chain is provided, any weighted agent that was in the chain
        but produced no score forces the composite to 0.0 — a crashed or
        silently-skipped agent cannot be normalised away into a passing score.
        """
        # ── Required-agent guard ──────────────────────────────────────────────
        if agent_chain is not None:
            # Agents present in both the chain and AGENT_WEIGHTS are required.
            required = set(self.AGENT_WEIGHTS.keys()) & set(agent_chain)
            for agent_name in required:
                if scores.get(agent_name) is None:
                    # Pipeline incomplete — do not normalise partial data.
                    return 0.0

        # ── Weighted sum (only scored agents contribute) ───────────────────────
        weighted_sum  = 0.0
        active_weight = 0.0

        for agent_name, weight in self.AGENT_WEIGHTS.items():
            score = scores.get(agent_name)
            if score is not None:
                weighted_sum  += score * weight
                active_weight += weight

        if active_weight == 0.0:
            return 0.0

        return round(weighted_sum / active_weight, 2)

    def passes(self, score: float) -> bool:
        return score >= self.threshold

    def gap_to_threshold(self, score: float) -> float:
        return round(max(0.0, self.threshold - score), 2)

    def rejection_summary(
        self,
        scores: Dict[str, Optional[float]],
        composite: float,
    ) -> list[str]:
        """
        Human-readable list of which agents caused the failure and by how much.
        Used in escalation notes.
        """
        lines = [f"Composite score: {composite}/10 (threshold: {self.threshold})"]
        for agent_name, score in scores.items():
            if score is not None:
                status = "✓ PASS" if score >= self.threshold else f"✗ FAIL (–{round(self.threshold - score, 2)})"
                lines.append(f"  {agent_name}: {score}/10  {status}")
        return lines
