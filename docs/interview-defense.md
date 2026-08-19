# Interview Defense Guide

## 60-second architecture explanation

“I separated the system into a product plane and an SDLC control plane. The product plane is a FastAPI URL shortener with persistence, redirects, click analytics, and tests. The control plane is an explicit stateful dependency graph. After intake, classification and risk analysis run in parallel, then synchronize at an architecture gate. Implementation, tests, documentation, and release follow dependency constraints. Every high-impact action is policy-checked, bounded by retries, and subject to human approval. The workflow persists audit events and metrics, and a requirement change invalidates downstream outputs and triggers a controlled re-plan. The key principle is that agents generate and execute bounded work, while the orchestrator and human reviewers own governance.”

## What makes it agentic

The agents have distinct engineering roles and receive upstream context. They do not operate as isolated prompts. Their outputs become state consumed by downstream agents, and the dependency graph controls when those agents may execute.

## Why not let one powerful agent do everything?

Because a single autonomous loop makes change scope, safety, and rollback difficult to reason about. Role-specific agents plus orchestration give explicit boundaries, easier validation, and clearer auditability.

## Why can classification and risk run in parallel?

They depend only on the normalized requirement, so there is no data dependency between them. Architecture consumes both outputs, which creates a natural synchronization barrier.

## What happens when a requirement changes halfway through?

The requirement version increments, the changed node plus all downstream stages are invalidated, stale outputs are removed, and the workflow resumes from the safe frontier. The audit trail records the change and what became obsolete.

## What happens when an agent fails?

The orchestrator retries only within a configured budget. After exhaustion it rolls back to the last checkpoint and safe-stops instead of allowing dependent work to continue on uncertain output.

## How is security handled?

The prototype applies policy checks before execution and after generated artifacts. It blocks obvious secret/destructive patterns and requires approval for release. A production version would integrate repository policies, secret scanning, SAST/SCA, IAM, data classification, and deployment change controls.

## What would you change for real production?

Use PostgreSQL for durable workflow/product state, a distributed queue for workers, OpenTelemetry for traces/metrics, object storage for artifacts, a model gateway with budgets/failover, a proper policy engine, authentication/RBAC, and CI/CD integration with change-management approvals.

## The most important trade-off to state openly

“This is an interview prototype, so I optimized for deterministic reproducibility and explainability. I intentionally did not give agents unrestricted repository write or deployment powers. The production design would add those capabilities only behind scoped credentials, sandboxing, policy checks, and approval gates.”
