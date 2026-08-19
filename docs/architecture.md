# Architecture Overview

## 1. System boundary

The prototype has two intentionally separated planes.

**Product plane**

- FastAPI HTTP interface
- URL persistence repository
- redirect + click-event recording
- analytics read model
- stable API errors

**Control plane**

- workflow state
- agent registry
- explicit dependency graph
- parallel scheduler
- synchronization events
- policy evaluation
- approval gates
- bounded retries
- rollback checkpoints
- safe-stop controls
- audit lineage
- reliability metrics
- re-planning/invalidation

This separation makes the agentic layer reusable for other SDLC tasks rather than hard-coding agent behavior into URL-shortener endpoints.

## 2. Dependency graph

```text
                         ┌─────────────────┐
                         │     intake      │
                         └────────┬────────┘
                                  │
                    ┌─────────────┴─────────────┐
                    ▼                           ▼
           ┌────────────────┐          ┌────────────────┐
           │ classification │          │      risk      │
           └───────┬────────┘          └───────┬────────┘
                   └─────────────┬─────────────┘
                                 ▼
                      ┌────────────────────┐
                      │    architecture    │
                      │   approval gate    │
                      └──────────┬─────────┘
                                 ▼
                      ┌────────────────────┐
                      │   implementation   │
                      └──────────┬─────────┘
                                 ▼
                      ┌────────────────────┐
                      │       tests        │
                      └──────────┬─────────┘
                                 ▼
                      ┌────────────────────┐
                      │  documentation     │
                      └──────────┬─────────┘
                                 ▼
                      ┌────────────────────┐
                      │      release       │
                      │   approval gate    │
                      └────────────────────┘
```

Classification and risk are independent after intake and are therefore executable in parallel. The architecture stage is a synchronization point: it cannot start until both upstream branches finish.

## 3. Stateful execution model

The workflow state records:

- requirement and requirement version
- scenario classification
- outputs per stage
- stage status/retry count/timestamps
- invalidated stages
- pending approval checkpoint
- approval decisions and rationales
- audit events with actor/stage/correlation ID
- checkpoint used for rollback
- reliability counters

This is the difference between orchestration and a prompt chain: the state machine can stop, resume, reject, retry, rollback, or re-plan without losing the execution context.

## 4. Entry and exit gates

**Entry gate**

The initial policy check blocks requests containing obvious unsafe patterns such as secrets or destructive production instructions. Ambiguous scenarios additionally require product-owner clarification before autonomous work proceeds.

**Architecture gate**

Ambiguous requests are paused before implementation so an architect can approve the normalized design and risk controls.

**Release gate**

Every workflow requires human approval before the release action. Agents may prepare release evidence, but humans own deployment authority.

**Exit criteria**

A workflow is completed only when intake, classification, risk, architecture, implementation, tests, documentation, and release all have successful stage results and the release checkpoint is approved.

## 5. Recovery controls

### Bounded retry
Each stage has a finite retry budget. Retries are counted in workflow state and emitted as audit events.

### Rollback
A checkpoint of stage outputs is created before execution. If an unrecoverable stage failure occurs, the orchestrator restores the previous output checkpoint and records a rollback event.

### Safe stop
Policy violations, human rejection, or exhausted retries stop autonomous execution rather than forcing forward progress.

## 6. Dynamic re-planning

A requirement update increments `requirement_version`. The orchestrator invalidates the changed node and all downstream dependencies, removes stale outputs, records the decision lineage, and resumes from the smallest safe frontier.

This is important because real engineering work is non-linear: changing a requirement after architecture has been produced should not leave old implementation/test/release artifacts pretending to remain valid.

## 7. Policy boundaries

Agent-generated artifacts pass through a policy evaluator. In this prototype it blocks secret-like output and marks release actions as approval-required. In a production system the policy layer would be backed by repository rules, secret scanners, SAST/SCA, deployment policy, data classification, and change-management controls.

## 8. Observability and reliability metrics

The orchestrator emits auditable events for creation, start, completion, synchronization, retry, approval request, approval decision, re-plan, rollback, safe-stop, and workflow completion/failure.

Tracked workflow metrics include:

- stage success rate
- retry frequency
- rollback frequency
- safe-stop count
- end-to-end latency
- stage count

A production implementation should publish these as metrics/traces to OpenTelemetry/Prometheus and retain immutable audit records in a durable store.

## 9. Scaling path

The local prototype uses in-process state and SQLite. The production evolution would be:

- PostgreSQL for product data and workflow state
- Redis or a durable queue for scheduling
- worker processes for parallel agents
- object storage for generated artifacts
- OpenTelemetry for tracing
- secret manager and policy engine
- CI/CD integration with change-management approval
- model gateway with provider fallback and token/cost budgets
