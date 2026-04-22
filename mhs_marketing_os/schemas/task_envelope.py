"""
Task Envelope — the core inter-agent communication contract.

Every agent receives a TaskEnvelope and returns a mutated TaskEnvelope.
Nothing leaves an agent without going through this structure.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TaskType(str, Enum):
    EVALUATE_CONTENT   = "evaluate_content"
    INSTAGRAM_CAMPAIGN = "instagram_campaign"
    LINKEDIN_POST      = "linkedin_post"
    PROPOSAL           = "proposal"
    COPY_REVIEW        = "copy_review"
    CAMPAIGN_ANALYSIS  = "campaign_analysis"
    VISUAL_PROMPT      = "visual_prompt"
    FULL_CAMPAIGN      = "full_campaign"


class TaskStatus(str, Enum):
    PENDING        = "pending"
    IN_PROGRESS    = "in_progress"
    APPROVED       = "approved"
    REJECTED       = "rejected"
    REVISION_LOOP  = "revision_loop"
    ESCALATED      = "escalated"


class RevisionRecord(BaseModel):
    attempt:        int
    content_before: str
    content_after:  str
    scores_before:  Dict[str, Optional[float]]
    scores_after:   Dict[str, Optional[float]] = Field(default_factory=dict)
    trigger_agent:  str = ""


class TaskEnvelope(BaseModel):
    # Identity
    task_id:    str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    # Task
    task_type: TaskType
    user_request: str = ""

    # Content under evaluation/creation
    content: str

    # Shared context — brand DNA lives here
    context: Dict[str, Any] = Field(default_factory=dict)

    # Agent chain tracking
    agent_chain:       List[str] = Field(default_factory=list)
    current_agent:     Optional[str] = None
    completed_agents:  List[str] = Field(default_factory=list)

    # Scores — keyed by agent name (e.g. "brand_guardian", "anti_generic_critic")
    scores: Dict[str, Optional[float]] = Field(default_factory=dict)

    # Full structured outputs per agent
    agent_outputs: Dict[str, Any] = Field(default_factory=dict)

    # Revision tracking
    revision_count:   int = 0
    max_revisions:    int = 3
    revision_history: List[RevisionRecord] = Field(default_factory=list)

    # Computed by QualityGate after full chain run
    quality_score: Optional[float] = None

    # Pipeline status
    status: TaskStatus = TaskStatus.PENDING
