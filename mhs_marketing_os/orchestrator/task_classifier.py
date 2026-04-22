"""
Task Classifier — maps raw user input to a TaskType enum value.

Uses keyword matching against defined pattern groups.
Falls back to EVALUATE_CONTENT when no pattern matches.
All future task types only require adding to PATTERN_MAP.
"""

from __future__ import annotations

from typing import Tuple
from schemas.task_envelope import TaskType


class TaskClassifier:

    # Order matters: more specific patterns must come before broader ones.
    PATTERN_MAP: list[tuple[TaskType, list[str]]] = [
        (TaskType.FULL_CAMPAIGN,      ["full campaign", "complete campaign", "full strategy", "launch campaign"]),
        (TaskType.INSTAGRAM_CAMPAIGN, ["instagram", "reel", "reels", "story", "stories", "carousel", "9-grid", "feed"]),
        (TaskType.LINKEDIN_POST,      ["linkedin", "b2b post", "authority post", "thought leadership", "executive post"]),
        (TaskType.PROPOSAL,           ["proposal", "pitch deck", "sales deck", "presentation", "email signature", "collateral"]),
        (TaskType.CAMPAIGN_ANALYSIS,  ["analyze campaign", "analyse campaign", "campaign performance", "creative fatigue", "optimize campaign", "optimise campaign"]),
        (TaskType.VISUAL_PROMPT,      ["midjourney", "leonardo", "image prompt", "visual prompt", "generate prompt", "prompt for image"]),
        (TaskType.COPY_REVIEW,        ["rewrite", "improve copy", "fix copy", "fix headline", "rewrite headline", "better hook"]),
        (TaskType.EVALUATE_CONTENT,   ["evaluate", "review", "check", "audit", "score", "assess", "validate"]),
    ]

    def classify(self, user_input: str) -> Tuple[TaskType, float]:
        lower = user_input.lower()
        scores = {}
        for task_type, keywords in self.PATTERN_MAP:
            # Score is the number of matched keywords
            score = sum(1 for kw in keywords if kw in lower)
            if score > 0:
                scores[task_type] = score

        if not scores:
            return TaskType.EVALUATE_CONTENT, 0.0

        # Find best match
        best_match = max(scores.items(), key=lambda x: x[1])
        # A simple confidence based on match count vs total matching keywords across all types
        total_matches = sum(scores.values())
        confidence = best_match[1] / total_matches if total_matches > 0 else 0.0

        return best_match[0], confidence
