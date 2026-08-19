from app.agentic.orchestrator import Orchestrator, WorkflowStore


def test_replan_invalidates_downstream_outputs():
    orchestrator = Orchestrator(WorkflowStore("artifacts/runtime-test"))
    state = orchestrator.start("Build a URL shortener with analytics.", "greenfield", auto_run=True)
    assert "architecture" in state.outputs
    before_version = state.requirement_version
    replanned = orchestrator.replan(state.workflow_id, "Build a URL shortener with analytics, retention, and abuse-rate limiting.")
    assert replanned.requirement_version == before_version + 1
    assert any(event.event_type == "replan" for event in replanned.audit)
    assert "architecture" in replanned.outputs
