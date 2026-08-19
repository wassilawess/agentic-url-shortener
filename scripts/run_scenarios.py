import json
from pathlib import Path
from app.agentic.orchestrator import Orchestrator, WorkflowStore


ROOT = Path("artifacts/runtime")
ROOT.mkdir(parents=True, exist_ok=True)


def save(name, state):
    path = ROOT / f"{name}.summary.json"
    path.write_text(json.dumps({
        "workflow_id": state.workflow_id,
        "status": state.status,
        "pending_approval": state.pending_approval,
        "requirement_version": state.requirement_version,
        "metrics": {
            "success_rate": sum(r.status == "success" for r in state.stage_results.values()) / len(state.stage_results) if state.stage_results else 0,
            "retry_count": state.retries,
            "rollback_count": state.rollbacks,
            "safe_stop_count": state.safe_stops,
            "latency_seconds": state.elapsed_seconds(),
        },
        "audit_event_count": len(state.audit),
    }, indent=2))


def main():
    orchestrator = Orchestrator(WorkflowStore(str(ROOT)))

    greenfield = orchestrator.start(
        "Build a URL shortener with short-code creation, redirects, click analytics, tests, and engineering documentation.",
        "greenfield",
        auto_run=True,
    )
    save("greenfield", greenfield)
    greenfield = orchestrator.approve(greenfield.workflow_id, True, "demo-reviewer", "Greenfield release review approved.")
    save("greenfield-completed", greenfield)

    brownfield = orchestrator.start(
        "Enhance the existing URL shortener with analytics, reliability checks, and safer release controls.",
        "brownfield",
        auto_run=True,
    )
    save("brownfield", brownfield)
    brownfield = orchestrator.approve(brownfield.workflow_id, True, "demo-reviewer", "Brownfield release review approved.")
    save("brownfield-completed", brownfield)

    ambiguous = orchestrator.start(
        "Make the URL shortener fast, scalable, secure, and production-ready for a large user base.",
        "ambiguous",
        auto_run=True,
    )
    save("ambiguous-checkpoint-1", ambiguous)
    ambiguous = orchestrator.approve(ambiguous.workflow_id, True, "product-owner", "Clarified target throughput, p95 latency, and retention assumptions.")
    save("ambiguous-checkpoint-2", ambiguous)
    if ambiguous.pending_approval == "architecture":
        ambiguous = orchestrator.approve(ambiguous.workflow_id, True, "architect", "Architecture and risk controls approved.")
        save("ambiguous-checkpoint-3", ambiguous)
    ambiguous = orchestrator.approve(ambiguous.workflow_id, True, "release-manager", "Final validation passed.")
    save("ambiguous-completed", ambiguous)

    print("Scenarios complete. See artifacts/runtime/*.summary.json")


if __name__ == "__main__":
    main()
