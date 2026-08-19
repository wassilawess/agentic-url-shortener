from fastapi import APIRouter, HTTPException
from app.agentic.orchestrator import Orchestrator
from app.schemas import ApprovalRequest, CreateWorkflowRequest, WorkflowResponse

router = APIRouter(prefix="/api/v1/workflows", tags=["agentic-sdlc"])
orchestrator = Orchestrator()


def response(state) -> WorkflowResponse:
    return WorkflowResponse(
        workflow_id=state.workflow_id,
        status=state.status,
        current_stage=state.current_stage,
        pending_approval=state.pending_approval,
        metrics={
            "success_rate": sum(r.status == "success" for r in state.stage_results.values()) / len(state.stage_results) if state.stage_results else 0,
            "retry_count": state.retries,
            "rollback_count": state.rollbacks,
            "safe_stop_count": state.safe_stops,
            "end_to_end_latency_seconds": state.elapsed_seconds(),
            "stage_count": len(state.stage_results),
        },
    )


@router.post("", response_model=WorkflowResponse, status_code=201)
def create_workflow(payload: CreateWorkflowRequest):
    return response(orchestrator.start(payload.requirement, payload.scenario, payload.auto_run))


@router.get("/{workflow_id}", response_model=WorkflowResponse)
def get_workflow(workflow_id: str):
    state = orchestrator.store.get(workflow_id)
    if not state:
        raise HTTPException(status_code=404, detail="workflow not found")
    return response(state)


@router.post("/{workflow_id}/approve", response_model=WorkflowResponse)
def approve_workflow(workflow_id: str, payload: ApprovalRequest):
    try:
        return response(orchestrator.approve(workflow_id, payload.approved, payload.reviewer, payload.rationale))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="workflow not found") from exc


@router.post("/{workflow_id}/replan", response_model=WorkflowResponse)
def replan_workflow(workflow_id: str, payload: CreateWorkflowRequest):
    try:
        return response(orchestrator.replan(workflow_id, payload.requirement))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="workflow not found") from exc
