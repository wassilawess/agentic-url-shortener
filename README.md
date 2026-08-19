# Agentic URL Shortener — Interview Prototype

**Author:** Wassila Benhenia

A production-minded prototype for the **Agentic Software Engineering System – URL Shortener** assignment.

The repository contains two layers:

1. **URL shortener product** — FastAPI APIs, SQLite persistence, redirects, click analytics, validation, and tests.
2. **Agentic SDLC control plane** — explicit dependency graph, parallel execution, synchronization, approval gates, bounded retries, rollback/safe-stop, audit lineage, reliability metrics, and dynamic re-planning.

## Why this design

The critical interview requirement is not merely “use an LLM.” The differentiator is **controlled autonomy**. Agents can execute bounded engineering work, but the orchestrator owns state transitions, dependency ordering, policy checks, approvals, observability, and recovery.

The default `AI_PROVIDER=mock` keeps the prototype deterministic and fully runnable. Set `AI_PROVIDER=ollama` to use a local Ollama model for agent-generated requirement/design/implementation/test/documentation artifacts.

## Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
uvicorn app.main:app --reload
```

Interactive API docs are available at `http://localhost:8000/docs`.

Run the automated tests in a second terminal:

```bash
pytest -q
```

Health check:

```bash
curl http://localhost:8000/health
```

Create a short URL:

```bash
curl -X POST http://localhost:8000/api/v1/shorten \\
  -H 'content-type: application/json' \\
  -d '{"url":"https://example.com/docs","custom_alias":"docs"}'
```

Resolve it:

```bash
curl -i http://localhost:8000/r/docs
```

Analytics:

```bash
curl http://localhost:8000/api/v1/urls/docs/analytics
```

## Run the agentic scenarios

```bash
python -m scripts.run_scenarios
```

This runs:

- **Greenfield** — build the shortener from a clean requirement.
- **Brownfield** — add analytics and reliability to an existing service.
- **Ambiguous** — identify ambiguity, pause at a human checkpoint, then resume after approval/decision.

Artifacts are written under `artifacts/runtime/`.

## Architecture

See [`docs/architecture.md`](docs/architecture.md).

## Engineering summary

See [`docs/engineering-summary.md`](docs/engineering-summary.md).

## Scenario walkthroughs

See [`docs/scenarios.md`](docs/scenarios.md).
