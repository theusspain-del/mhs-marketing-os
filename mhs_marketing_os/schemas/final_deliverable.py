"""
Final Deliverable Schema.

Produced by the Orchestrator after the quality gate passes (or after escalation).
This is the only object that exits the pipeline and is shown to the user.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from schemas.task_envelope import TaskStatus, TaskType


class FinalDeliverable(BaseModel):
    task_id:      str
    task_type:    TaskType
    created_at:   str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    # Approved or escalated content
    content:      str
    status:       TaskStatus

    # Composite quality score (computed by QualityGate)
    quality_score: Optional[float] = None

    # Per-agent breakdown
    score_breakdown: Dict[str, Optional[float]] = Field(default_factory=dict)

    # Per-agent full output (for audit trail)
    agent_outputs: Dict[str, Any] = Field(default_factory=dict)

    # Revision history
    revision_count:   int = 0
    max_revisions:    int = 3   # mirrors envelope.max_revisions for display
    revision_history: List[Any] = Field(default_factory=list)

    # If escalated: human-readable summary of why it failed
    escalation_notes: List[str] = Field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.status == TaskStatus.APPROVED

    @property
    def escalated(self) -> bool:
        return self.status == TaskStatus.ESCALATED
