"""Agent session and in-memory registry.

Sessions keep runtime state in memory and persist artifacts under
output/jobs/{job_id}. This is intentionally simple for the first Agent layer;
the same API can later be backed by SQLite without changing the web routes.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from .state import AgentEvent, AgentPlan, AgentStatus, AgentStep


@dataclass
class AgentSession:
    id: str
    artifact_dir: Path
    status: AgentStatus = AgentStatus.QUEUED
    stage: str = "queued"
    progress: int = 0
    message: str = "任务已创建"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    yaml_path: str = ""
    result: dict[str, Any] | None = None
    error: str = ""
    plan: AgentPlan | None = None
    steps: dict[str, AgentStep] = field(default_factory=dict)
    events: list[dict[str, Any]] = field(default_factory=list)
    logs: list[dict[str, Any]] = field(default_factory=list)
    approvals: list[dict[str, Any]] = field(default_factory=list)
    revisions: list[dict[str, Any]] = field(default_factory=list)

    def set_plan(self, plan: AgentPlan) -> None:
        self.plan = plan
        self.steps = {step.id: step for step in plan.steps}
        self.write_artifact("agent_plan.json", plan.to_dict())
        self.emit("planning", "Plan created", 3, "Agent 执行计划已生成")

    def emit(self, stage: str, event: str, progress: int, message: str) -> None:
        self.stage = stage
        self.progress = max(0, min(100, progress))
        self.message = message
        self.updated_at = datetime.now()

        if stage in self.steps:
            step = self.steps[stage]
            if step.status == "pending":
                step.started_at = self.updated_at.isoformat()
            step.status = "running"
            step.progress = self.progress

        if stage in ("completed", "failed") and stage in self.steps:
            self.complete_step(stage)

        payload = AgentEvent(
            job_id=self.id,
            status=self.status.value,
            stage=stage,
            event=event,
            progress=self.progress,
            message=message,
            created_at=self.created_at.isoformat(),
            updated_at=self.updated_at.isoformat(),
        ).to_dict()
        self.events.append(payload)
        self.logs.append({
            "time": self.updated_at.isoformat(),
            "stage": stage,
            "event": event,
            "message": message,
        })

    def complete_step(self, step_id: str, artifact_names: list[str] | None = None) -> None:
        step = self.steps.get(step_id)
        if not step:
            return
        step.status = "completed"
        step.progress = 100
        step.completed_at = datetime.now().isoformat()
        if artifact_names:
            step.artifact_names.extend(artifact_names)

    def fail(self, error: str) -> None:
        if self.stage in self.steps:
            self.steps[self.stage].status = "failed"
        self.status = AgentStatus.FAILED
        self.error = error
        self.emit("failed", "Job failed", self.progress, f"任务失败: {error}")

    def approve(self, payload: dict[str, Any] | None = None) -> None:
        self.approvals.append({
            "time": datetime.now().isoformat(),
            "payload": payload or {},
        })
        if self.status in (AgentStatus.WAITING_APPROVAL, AgentStatus.REVISING):
            self.status = AgentStatus.RUNNING
        self.write_artifact("approvals.json", self.approvals)
        self.emit("approval", "Approved", self.progress, "用户已确认继续")

    def revise(self, instruction: str, payload: dict[str, Any] | None = None) -> None:
        self.status = AgentStatus.REVISING
        self.revisions.append({
            "time": datetime.now().isoformat(),
            "instruction": instruction,
            "payload": payload or {},
        })
        self.write_artifact("revisions.json", self.revisions)
        self.emit("revision", "Revision requested", self.progress, instruction)

    def write_artifact(self, filename: str, data: Any) -> Path:
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        path = self.artifact_dir / filename
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return path

    def artifacts(self) -> list[dict[str, Any]]:
        if not self.artifact_dir.exists():
            return []
        files = []
        for path in sorted(self.artifact_dir.iterdir()):
            if path.is_file():
                files.append({
                    "name": path.name,
                    "path": str(path),
                    "size": path.stat().st_size,
                })
        return files

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.id,
            "status": self.status.value,
            "stage": self.stage,
            "progress": self.progress,
            "message": self.message,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "artifact_dir": str(self.artifact_dir),
            "yaml_path": self.yaml_path,
            "error": self.error,
            "result": self.result,
            "plan": self.plan.to_dict() if self.plan else None,
            "steps": [step.to_dict() for step in self.steps.values()],
            "logs": self.logs[-200:],
            "artifacts": self.artifacts(),
        }


class AgentSessionRegistry:
    def __init__(self, root: Path):
        self.root = root
        self.sessions: dict[str, AgentSession] = {}

    def create(self) -> AgentSession:
        job_id = uuid4().hex[:12]
        artifact_dir = self.root / job_id
        artifact_dir.mkdir(parents=True, exist_ok=True)
        session = AgentSession(id=job_id, artifact_dir=artifact_dir)
        session.emit("queued", "Job queued", 0, "任务已进入 Agent 队列")
        self.sessions[job_id] = session
        return session

    def get(self, job_id: str) -> AgentSession | None:
        return self.sessions.get(job_id)
