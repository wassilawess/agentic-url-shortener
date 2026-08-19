from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import time


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class AuditEvent:
    timestamp: str
    event_type: str
    stage: str | None
    actor: str
    message: str
    correlation_id: str
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class StageResult:
    status: str
    output: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    retry_count: int = 0
    started_at: str = field(default_factory=now_iso)
    finished_at: str | None = None


@dataclass
class WorkflowState:
    workflow_id: str
    requirement: str
    requirement_version: int = 1
    scenario: str = "greenfield"
    status: str = "pending"
    current_stage: str | None = None
    pending_approval: str | None = None
    approval_decisions: list[dict[str, Any]] = field(default_factory=list)
    outputs: dict[str, dict[str, Any]] = field(default_factory=dict)
    stage_results: dict[str, StageResult] = field(default_factory=dict)
    invalidated_stages: set[str] = field(default_factory=set)
    audit: list[AuditEvent] = field(default_factory=list)
    created_at: str = field(default_factory=now_iso)
    started_at: str | None = None
    finished_at: str | None = None
    retries: int = 0
    rollbacks: int = 0
    safe_stops: int = 0
    last_error: str | None = None
    prior_outputs_checkpoint: dict[str, dict[str, Any]] = field(default_factory=dict)

    def add_audit(self, event_type: str, actor: str, message: str, details: dict[str, Any] | None = None, stage: str | None = None) -> None:
        self.audit.append(AuditEvent(now_iso(), event_type, stage, actor, message, self.workflow_id, details or {}))

    def elapsed_seconds(self) -> float:
        if not self.started_at:
            return 0.0
        start = datetime.fromisoformat(self.started_at)
        end = datetime.fromisoformat(self.finished_at) if self.finished_at else datetime.now(timezone.utc)
        return max((end - start).total_seconds(), 0.0)

    def checkpoint(self) -> None:
        self.prior_outputs_checkpoint = {k: dict(v) for k, v in self.outputs.items()}

    def rollback(self, reason: str) -> None:
        self.outputs = {k: dict(v) for k, v in self.prior_outputs_checkpoint.items()}
        self.rollbacks += 1
        self.add_audit("rollback", "orchestrator", reason, {"rollback_count": self.rollbacks})
