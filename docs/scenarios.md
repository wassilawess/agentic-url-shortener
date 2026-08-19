# Three Scenario Walkthroughs

## Scenario 1 — Greenfield

**Requirement:** Build a URL shortener with short-code creation, redirects, click analytics, tests, and production documentation.

**Decomposition**

1. Normalize requirements and acceptance criteria.
2. Classify the change and identify impacted domains.
3. Independently identify risks.
4. Design architecture after classification/risk synchronization.
5. Implement product components.
6. Validate with tests.
7. Generate documentation and release evidence.
8. Stop for human release approval.

**Orchestration behavior**

Classification and risk run in parallel. Architecture waits for both. Tests depend on implementation. Release waits for tests and documentation.

**Validation**

API tests cover create, duplicate alias, missing code, redirect, and analytics. The workflow itself is also tested for release gating.

**Human control**

No deployment occurs automatically; release evidence is prepared, then a human approves the final action.

## Scenario 2 — Brownfield

**Requirement:** Enhance an existing URL shortener with analytics, reliability checks, and safer release controls.

**Decomposition**

1. Treat the current product as the baseline rather than inventing a new architecture.
2. Identify impacted API, persistence, analytics, tests, and release modules.
3. Preserve existing behavior and add regression tests.
4. Add operational risk controls around release.
5. Validate compatibility.

**Orchestration behavior**

The classification node marks the scenario as brownfield and medium risk. The architecture output explicitly calls out preserving existing behavior and the SQLite/PostgreSQL migration path.

**Validation**

The brownfield path emphasizes regression tests and change-scope evidence. A production version would also compare API contracts and database migration plans before approval.

**Human control**

Release still requires explicit approval because “existing system + behavior change” is a high-impact action.

## Scenario 3 — Ambiguous

**Requirement:** Make the URL shortener fast, scalable, secure, and production-ready for a large user base.

**Ambiguities identified**

- “fast” needs a measurable p95/p99 latency target.
- “scalable” needs throughput, data size, and concurrency expectations.
- “secure” needs authentication/authorization, abuse controls, logging, and data protection requirements.
- “production-ready” needs availability, recovery, monitoring, and change-management expectations.

**Controlled response**

The orchestrator does not invent silently. It pauses at the requirements checkpoint. After the product owner clarifies the targets, architecture/risk review is required before implementation. Release still requires final human approval.

**Why this matters**

This demonstrates engineering judgment: ambiguity is not treated as permission for the agent to make irreversible product decisions. The system uses the agent to surface uncertainty and the human to resolve high-impact intent.
