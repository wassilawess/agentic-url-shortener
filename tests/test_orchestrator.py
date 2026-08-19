from app.agentic.orchestrator import Orchestrator, WorkflowStore


def test_greenfield_reaches_release_approval():
    orchestrator = Orchestrator(WorkflowStore("artifacts/runtime-test"))
    state = orchestrator.start("Build a URL shortener with analytics and reliable APIs.", "greenfield", auto_run=True)
    assert state.status == "awaiting_approval"
    assert state.pending_approval == "release"
    assert "intake" in state.outputs
    assert "classification" in state.outputs
    assert "risk" in state.outputs
    assert "architecture" in state.outputs
    assert "implementation" in state.outputs
    assert "tests" in state.outputs
    assert "documentation" in state.outputs

    completed = orchestrator.approve(state.workflow_id, True, "interviewer", "Release artifacts reviewed.")
    assert completed.status == "completed"
    assert completed.outputs["release"]["release_readiness"] == "ready-for-review"


def test_ambiguous_requires_requirements_approval_then_release_approval():
    orchestrator = Orchestrator(WorkflowStore("artifacts/runtime-test"))
    state = orchestrator.start("Make the shortener fast and scalable for production users.", "ambiguous", auto_run=True)
    assert state.status == "awaiting_approval"
    assert state.pending_approval == "requirements"

    state = orchestrator.approve(state.workflow_id, True, "reviewer", "Clarified scale target and retention assumptions.")
    assert state.status == "awaiting_approval"
    assert state.pending_approval == "architecture" or state.pending_approval == "release"

    if state.pending_approval == "architecture":
        state = orchestrator.approve(state.workflow_id, True, "architect", "Architecture validated.")
    assert state.status == "awaiting_approval"
    assert state.pending_approval == "release"
