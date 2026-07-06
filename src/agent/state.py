"""State models for the Agent workflow layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class AgentStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    REVISING = "revising"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class AgentStep:
    id: str
    title: str
    description: str = ""
    status: str = "pending"
    progress: int = 0
    started_at: str | None = None
    completed_at: str | None = None
    artifact_names: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "progress": self.progress,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "artifact_names": self.artifact_names,
        }


@dataclass
class AgentEvent:
    job_id: str
    status: str
    stage: str
    event: str
    progress: int
    message: str
    created_at: str
    updated_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "status": self.status,
            "stage": self.stage,
            "event": self.event,
            "progress": self.progress,
            "message": self.message,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass
class AgentPlan:
    goal: str
    strategy: str
    steps: list[AgentStep]
    assumptions: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "goal": self.goal,
            "strategy": self.strategy,
            "assumptions": self.assumptions,
            "created_at": self.created_at.isoformat(),
            "steps": [step.to_dict() for step in self.steps],
        }
