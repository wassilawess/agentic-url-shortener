**Author:** Wassila Benhenia

# Final Engineering Summary

## Objective

Demonstrate an end-to-end SDLC automation system in which agents can transform a software requirement into reviewable engineering artifacts while humans retain control over ambiguous and high-impact decisions.

## What was implemented

The prototype contains a working URL shortener service plus a reusable orchestration layer.

Product capabilities:

- create a short URL
- optional custom alias
- duplicate alias protection
- redirect resolution
- click-event tracking
- analytics endpoint
- stable 404/409 behavior
- automated tests

Agentic capabilities:

- requirement normalization
- scenario classification
- independent risk assessment
- explicit dependency graph
- parallel execution
- synchronization barriers
- stateful workflow persistence
- approval checkpoints
- bounded retries
- rollback checkpoint
- safe-stop behavior
- policy guardrails
- audit trail with decision lineage
- reliability metrics
- dynamic re-planning after requirement changes

## Key engineering decisions

### 1. Deterministic default + optional local LLM

The default agent provider is deterministic so the submission remains reproducible in a clean environment. An Ollama provider can be enabled when a local model is available. This separates orchestration correctness from model availability.

### 2. Human owns release authority

The release agent can create evidence and a deployment recommendation, but cannot bypass the approval gate. This is a deliberate control boundary aligned with production change management.

### 3. Requirements are versioned

A re-plan does not overwrite history. It increments a requirement version, invalidates downstream outputs, and records why the old context is no longer authoritative.

### 4. Failure is a first-class state

Retries are bounded. Exhausted retries do not trigger blind continuation. The system restores the last checkpoint and safe-stops.

## Risks and trade-offs

| Area | Prototype choice | Production trade-off |
|---|---|---|
| Database | SQLite | PostgreSQL for concurrency and durability |
| State store | In-process + JSON audit artifacts | Durable workflow DB/event store |
| Scheduling | ThreadPoolExecutor | Queue + workers + distributed locks |
| LLM | Optional Ollama | Model gateway, quotas, provider failover |
| Policy | Lightweight Python rules | Enterprise policy engine + scanners |
| Auth | Not implemented | OAuth2/JWT + RBAC + service identity |
| Analytics | Per-click rows | Event stream + OLAP/aggregation |

## Validation approach

The test suite validates both product behavior and orchestration behavior.

Product tests verify creation, redirect tracking, analytics, duplicate aliases, and missing codes. Orchestration tests verify release approval, ambiguous checkpoints, and requirement re-planning.

For a production submission, add contract testing, load testing, failure-injection/chaos testing, security scanning, dependency scanning, migration tests, and end-to-end CI evidence.

## Limitations

The submission is intentionally a runnable prototype rather than a full production deployment platform. It does not implement authentication, distributed execution, a production secrets manager, actual cloud deployment, or a full enterprise policy engine. Those are explicit scope boundaries, not hidden assumptions.

## Interview defense points

The strongest point to emphasize is that the LLM is **not the system of control**. The orchestrator is. Agents produce bounded artifacts; the dependency graph determines what can run; policy determines what is allowed; gates determine when humans must decide; audit state records what happened; and re-planning keeps downstream outputs consistent with the latest approved requirements.
