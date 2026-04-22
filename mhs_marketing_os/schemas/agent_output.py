"""
Agent Output Schemas.

Each agent produces a typed output stored in envelope.agent_outputs[agent_name].
Scores are mirrored into envelope.scores[agent_name] for the QualityGate.

Storage contract (Risk 5 fix):
    envelope.agent_outputs[agent_name] = AgentOutput(...).model_dump()

    The stored dict shape is:
    {
        "agent_name": "brand_guardian",
        "output": { ...typed agent fields... },
        "raw_response": "...",
        "processing_time_ms": 1234,
    }

Generic revision interface (Risk 4 fix):
    Every typed output class exposes `revision_summary: List[str]`.
    _collect_revision_demands() reads this key from every agent output
    without knowing the agent's name or output structure.
"""

from typing import Any, List, Optional
from pydantic import BaseModel, Field


# ── Agent 1: Brand Guardian ────────────────────────────────────────────────────

class BrandGuardianOutput(BaseModel):
    brand_approval_score: float
    approved:             bool
    violations:           List[str] = Field(default_factory=list)
    revision_notes:       List[str] = Field(default_factory=list)
    must_rewrite:         List[str] = Field(default_factory=list)

    # Standardised revision interface — populated by the agent via
    # compute_revision_summary() before the output is stored in the envelope.
    # _collect_revision_demands() reads this key generically.
    revision_summary: List[str] = Field(default_factory=list)

    def compute_revision_summary(self) -> List[str]:
        """Flatten revision_notes + must_rewrite into a single demand list."""
        summary = list(self.revision_notes)
        for element in self.must_rewrite:
            summary.append(f"Full rewrite required: {element}")
        return summary


# ── Agent 7: Anti-Generic Critic ──────────────────────────────────────────────

class RewriteDemand(BaseModel):
    location:  str
    issue:     str
    direction: str


class AntiGenericOutput(BaseModel):
    anti_generic_score: float
    approved:           bool
    detected_patterns:  List[str] = Field(default_factory=list)
    cliche_count:       int = 0
    rewrite_demands:    List[RewriteDemand] = Field(default_factory=list)

    # Standardised revision interface — same contract as BrandGuardianOutput.
    revision_summary: List[str] = Field(default_factory=list)

    def compute_revision_summary(self) -> List[str]:
        """Flatten rewrite_demands into location-prefixed demand strings."""
        return [
            f"[{d.location}] {d.issue} \u2192 {d.direction}"
            for d in self.rewrite_demands
        ]


# ── Agent 2: Creative Director ────────────────────────────────────────────────

class CreativeDirectorOutput(BaseModel):
    primary_hook:            str
    core_message:            str
    call_to_action:          str
    visual_direction:        str
    draft_copy:              str

    # Standardised revision interface — Creative Director generates rather than reviews,
    # so it does not produce revision demands against other agents.
    revision_summary: List[str] = Field(default_factory=list)

    def compute_revision_summary(self) -> List[str]:
        return []


# ── Agent 3: Copy Chief ───────────────────────────────────────────────────────

class CopyChiefDemand(BaseModel):
    location:  str
    issue:     str
    direction: str


class CopyChiefOutput(BaseModel):
    copy_quality_score:  float
    hooks_feedback:      str
    persuasion_feedback: str
    clarity_feedback:    str
    rewrite_demands:     List[CopyChiefDemand] = Field(default_factory=list)

    revision_summary: List[str] = Field(default_factory=list)

    def compute_revision_summary(self) -> List[str]:
        return [
            f"[{d.location}] {d.issue} \u2192 {d.direction}"
            for d in self.rewrite_demands
        ]


# ── AgentOutput wrapper — stored in envelope.agent_outputs[agent_name] ────────

class AgentOutput(BaseModel):
    """
    Wrapper that carries the typed agent output alongside pipeline metadata.

    `output` holds the agent's typed output dict (model_dump() of
    BrandGuardianOutput / AntiGenericOutput / future agent outputs).

    raw_response and processing_time_ms were previously discarded.
    They are now preserved for debugging and audit purposes.
    """
    agent_name:         str
    output:             Any       # model_dump() of the typed output
    raw_response:       str = ""  # Full LLM response text
    processing_time_ms: int = 0


# ── Agent: Unified Marketing Agent (Phase 3 Optimization) ─────────────────────

class UnifiedAgentOutput(BaseModel):
    internal_critique: str
    primary_hook:      str
    final_copy:        str

    # Standardised revision interface
    revision_summary: List[str] = Field(default_factory=list)

    def compute_revision_summary(self) -> List[str]:
        return []
