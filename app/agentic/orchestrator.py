from __future__ import annotations
import json
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.agentic.agents import AGENTS, AgentContext
from app.agentic.graph import STAGES, downstream, ready_stages
from app.agentic.models import StageResult, WorkflowState
from app.agentic.policy import evaluate_generated_artifact, evaluate_requirement


class WorkflowStore:
    def __init__(self, root: str = "artifacts/runtime"):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self._states: dict[str, WorkflowState] = {}
        self._lock = threading.RLock()

    def create(self, requirement: str, scenario: str) -> WorkflowState:
        workflow_id = str(uuid.uuid4())
        state = WorkflowState(workflow_id=workflow_id, requirement=requirement, scenario=scenario)
        with self._lock:
            self._states[workflow_id] = state
        self.persist(state)
        return state

    def get(self, workflow_id: str) -> WorkflowState | None:
        with self._lock:
            return self._states.get(workflow_id)

    def persist(self, state: WorkflowState) -> None:
        payload = {
            "workflow_id": state.workflow_id,
            "requirement": state.requirement,
            "requirement_version": state.requirement_version,
            "scenario": state.scenario,
            "status": state.status,
            "current_stage": state.current_stage,
            "pending_approval": state.pending_approval,
            "approval_decisions": state.approval_decisions,
            "outputs": state.outputs,
            "stage_results": {k: vars(v) for k, v in state.stage_results.items()},
            "invalidated_stages": sorted(state.invalidated_stages),
            "audit": [vars(event) for event in state.audit],
            "created_at": state.created_at,
            "started_at": state.started_at,
            "finished_at": state.finished_at,
            "retries": state.retries,
            "rollbacks": state.rollbacks,
            "safe_stops": state.safe_stops,
            "last_error": state.last_error,
        }
        path = self.root / f"{state.workflow_id}.json"
        path.write_text(json.dumps(payload, indent=2, default=str))


class Orchestrator:
    def __init__(self, store: WorkflowStore | None = None, max_retries: int = 2):
        self.store = store or WorkflowStore()
        self.max_retries = max_retries

    def start(self, requirement: str, scenario: str, auto_run: bool = True) -> WorkflowState:
        state = self.store.create(requirement, scenario)
        decision = evaluate_requirement(requirement)
        state.add_audit("workflow_created", "human", "Workflow accepted for orchestration", {"scenario": scenario})
        if not decision.allowed:
            state.status = "safe_stopped"
            state.safe_stops += 1
            state.last_error = decision.reason
            state.add_audit("safe_stop", "policy", "Requirement blocked by policy", {"reason": decision.reason})
            self.store.persist(state)
            return state
        if decision.requires_approval or scenario == "ambiguous":
            state.status = "awaiting_approval"
            state.pending_approval = "requirements"
            state.add_audit("approval_requested", "orchestrator", "Human review required before autonomous execution", {"checkpoint": "requirements"})
            self.store.persist(state)
            if not auto_run:
                return state
            return state
        if auto_run:
            return self.resume(state.workflow_id)
        return state

    def resume(self, workflow_id: str) -> WorkflowState:
        state = self.store.get(workflow_id)
        if not state:
            raise KeyError(workflow_id)
        if state.status == "safe_stopped":
            return state
        if state.pending_approval:
            return state
        if not state.started_at:
            state.started_at = datetime.now(timezone.utc).isoformat()
            state.status = "running"
        completed = {name for name, result in state.stage_results.items() if result.status == "success" and name not in state.invalidated_stages}
        pending = {stage.name for stage in STAGES if stage.name not in completed}
        state.checkpoint()
        self.store.persist(state)

        while pending:
            ready = ready_stages(completed, pending)
            if not ready:
                state.status = "failed"
                state.last_error = "dependency deadlock"
                state.add_audit("workflow_failed", "orchestrator", "No executable stage remained", {})
                self.store.persist(state)
                return state

            gated = [stage for stage in ready if stage.gate]
            blocked_gate = next((s for s in gated if self._gate_blocks(state, s.gate)), None)
            if blocked_gate:
                state.status = "awaiting_approval"
                state.pending_approval = blocked_gate.gate
                state.current_stage = blocked_gate.name
                state.add_audit("approval_requested", "orchestrator", f"Approval required at {blocked_gate.gate} gate", {"stage": blocked_gate.name}, blocked_gate.name)
                self.store.persist(state)
                return state

            executable = [stage for stage in ready if stage not in gated or not self._gate_blocks(state, stage.gate)]
            if not executable:
                continue
            state.current_stage = executable[0].name
            self.store.persist(state)
            with ThreadPoolExecutor(max_workers=min(4, len(executable))) as pool:
                futures = {pool.submit(self._execute_stage, state, stage): stage for stage in executable}
                for future in as_completed(futures):
                    stage = futures[future]
                    result = future.result()
                    state.stage_results[stage.name] = result
                    if result.status == "success":
                        state.outputs[stage.name] = result.output
                        completed.add(stage.name)
                        pending.discard(stage.name)
                        state.invalidated_stages.discard(stage.name)
                    else:
                        pending.discard(stage.name)
                        state.status = "failed"
                        state.last_error = result.error
                        state.add_audit("stage_failed", "orchestrator", f"Stage {stage.name} failed", {"error": result.error}, stage.name)
                        self._attempt_recovery(state, stage.name)
                        self.store.persist(state)
                        return state
                    self.store.persist(state)

            self._synchronize(state, [stage.name for stage in executable])

            if "release" in completed:
                state.status = "completed"
                state.current_stage = "release"
                state.finished_at = datetime.now(timezone.utc).isoformat()
                state.add_audit("workflow_completed", "orchestrator", "All stages completed and release is review-ready", {"latency_seconds": state.elapsed_seconds()})
                self.store.persist(state)
                return state
        state.status = "completed"
        state.finished_at = datetime.now(timezone.utc).isoformat()
        self.store.persist(state)
        return state

    def approve(self, workflow_id: str, approved: bool, reviewer: str, rationale: str) -> WorkflowState:
        state = self.store.get(workflow_id)
        if not state:
            raise KeyError(workflow_id)
        checkpoint = state.pending_approval
        state.approval_decisions.append({"checkpoint": checkpoint, "approved": approved, "reviewer": reviewer, "rationale": rationale, "timestamp": datetime.now(timezone.utc).isoformat()})
        state.add_audit("approval_decision", reviewer, f"Approval {'granted' if approved else 'rejected'}", {"checkpoint": checkpoint, "rationale": rationale})
        state.pending_approval = None
        if not approved:
            state.status = "safe_stopped"
            state.safe_stops += 1
            state.last_error = f"human rejected {checkpoint} checkpoint"
            self.store.persist(state)
            return state
        state.status = "running"
        self.store.persist(state)
        return self.resume(workflow_id)

    def replan(self, workflow_id: str, new_requirement: str) -> WorkflowState:
        state = self.store.get(workflow_id)
        if not state:
            raise KeyError(workflow_id)
        state.requirement = new_requirement
        state.requirement_version += 1
        affected = downstream("intake") | {"intake"}
        state.invalidated_stages.update(affected)
        for name in affected:
            state.stage_results.pop(name, None)
            state.outputs.pop(name, None)
        state.pending_approval = None
        state.status = "running"
        state.add_audit("replan", "orchestrator", "Upstream requirement changed; downstream context invalidated", {"requirement_version": state.requirement_version, "invalidated": sorted(affected)})
        self.store.persist(state)
        return self.resume(workflow_id)

    def _execute_stage(self, state: WorkflowState, stage) -> StageResult:
        attempts = 0
        started = datetime.now(timezone.utc).isoformat()
        while attempts <= self.max_retries:
            try:
                attempts += 1
                state.add_audit("stage_started", "agent", f"Agent {stage.agent} started", {"attempt": attempts}, stage.name)
                ctx = AgentContext(state.workflow_id, state.requirement, state.scenario, dict(state.outputs))
                output = AGENTS[stage.agent].run(ctx)
                decision = evaluate_generated_artifact(stage.name, output)
                if not decision.allowed:
                    return StageResult("failed", {}, decision.reason, attempts - 1, started, datetime.now(timezone.utc).isoformat())
                state.add_audit("stage_completed", "agent", f"Agent {stage.agent} completed", {"mode": output.get("mode", "deterministic")}, stage.name)
                return StageResult("success", output, None, attempts - 1, started, datetime.now(timezone.utc).isoformat())
            except Exception as exc:
                if attempts <= self.max_retries:
                    state.retries += 1
                    state.add_audit("retry", "orchestrator", f"Retrying stage {stage.name}", {"attempt": attempts, "error": str(exc)}, stage.name)
                    time.sleep(0.05 * attempts)
                else:
                    return StageResult("failed", {}, str(exc), attempts - 1, started, datetime.now(timezone.utc).isoformat())
        return StageResult("failed", {}, "unreachable", attempts, started, datetime.now(timezone.utc).isoformat())

    def _synchronize(self, state: WorkflowState, completed_stages: list[str]) -> None:
        state.add_audit("synchronize", "orchestrator", "Parallel stage outputs synchronized", {"stages": completed_stages})

    def _gate_blocks(self, state: WorkflowState, gate: str | None) -> bool:
        if not gate:
            return False
        if gate == "architecture":
            return not any(d.get("checkpoint") == "architecture" and d.get("approved") for d in state.approval_decisions) and state.scenario == "ambiguous"
        if gate == "release":
            return not any(d.get("checkpoint") == "release" and d.get("approved") for d in state.approval_decisions)
        return False

    def _attempt_recovery(self, state: WorkflowState, stage_name: str) -> None:
        state.rollback(f"Stage {stage_name} failed after bounded retries; restored last checkpoint")
        if state.safe_stops < 1:
            state.safe_stops += 1
            state.add_audit("safe_stop", "orchestrator", "Stopped after unrecoverable stage failure", {"stage": stage_name})
