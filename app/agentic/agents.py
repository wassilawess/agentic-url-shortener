from __future__ import annotations
import json
import os
import textwrap
from dataclasses import dataclass
from typing import Any


class AgentError(RuntimeError):
    pass


@dataclass
class AgentContext:
    workflow_id: str
    requirement: str
    scenario: str
    upstream: dict[str, dict[str, Any]]


class LLMClient:
    def __init__(self) -> None:
        self.provider = os.getenv("AI_PROVIDER", "mock")
        self.model = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
        self.host = os.getenv("OLLAMA_HOST", "http://localhost:11434")

    def generate(self, system: str, prompt: str) -> str:
        if self.provider != "ollama":
            raise AgentError("mock-provider")
        try:
            import urllib.request
            payload = json.dumps({"model": self.model, "system": system, "prompt": prompt, "stream": False}).encode()
            req = urllib.request.Request(f"{self.host}/api/generate", data=payload, headers={"content-type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as response:
                return json.loads(response.read().decode())["response"]
        except Exception as exc:  # pragma: no cover - environment-dependent
            raise AgentError(f"ollama failure: {exc}") from exc


class BaseAgent:
    name = "base"

    def __init__(self) -> None:
        self.llm = LLMClient()

    def run(self, ctx: AgentContext) -> dict[str, Any]:
        raise NotImplementedError

    def maybe_llm(self, system: str, prompt: str, fallback: dict[str, Any]) -> dict[str, Any]:
        try:
            raw = self.llm.generate(system, prompt)
            return {"mode": "ollama", "raw": raw}
        except AgentError:
            return fallback | {"mode": "deterministic"}


class IntakeAgent(BaseAgent):
    name = "requirements"

    def run(self, ctx: AgentContext) -> dict[str, Any]:
        text = " ".join(ctx.requirement.split())
        ambiguities = []
        for term in ["fast", "scalable", "secure", "analytics", "production-ready"]:
            if term in text.lower() and not any(term in p.lower() for p in ["p95", "requests", "retention", "encryption"]):
                ambiguities.append(term)
        fallback = {
            "normalized_problem": "Build a URL shortening service with APIs, redirect resolution, analytics, and reliability controls.",
            "requirements": [
                "Create short codes for valid HTTP(S) URLs.",
                "Resolve short codes with redirect tracking.",
                "Expose click analytics.",
                "Validate inputs and return stable error semantics.",
                "Provide tests and operational documentation.",
            ],
            "ambiguities": ambiguities,
            "acceptance_criteria": ["create succeeds", "duplicate alias is rejected", "unknown code is 404", "redirect records a click", "analytics returns counts"],
        }
        return self.maybe_llm("You are a senior requirements engineer. Return concise JSON only.", f"Normalize this requirement:\n{ctx.requirement}", fallback)


class ClassificationAgent(BaseAgent):
    name = "classification"

    def run(self, ctx: AgentContext) -> dict[str, Any]:
        return {
            "change_type": ctx.scenario,
            "risk_level": "medium" if ctx.scenario == "brownfield" else "low",
            "needs_human_approval": ctx.scenario == "ambiguous",
            "impacted_domains": ["api", "persistence", "analytics", "tests", "release"],
        }


class RiskAgent(BaseAgent):
    name = "risk"

    def run(self, ctx: AgentContext) -> dict[str, Any]:
        return {
            "risks": [
                {"risk": "alias collision", "control": "unique constraint + 409"},
                {"risk": "analytics write failure on redirect", "control": "keep analytics isolated and fail safely"},
                {"risk": "unsafe autonomous release", "control": "approval gate before deploy"},
                {"risk": "requirement drift", "control": "versioned requirement + downstream invalidation"},
            ],
            "quality_gates": ["requirements approved", "architecture validated", "tests green", "release approved"],
        }


class ArchitectureAgent(BaseAgent):
    name = "architecture"

    def run(self, ctx: AgentContext) -> dict[str, Any]:
        return {
            "components": ["FastAPI API", "SQLite/PostgreSQL-compatible persistence layer", "redirect handler", "analytics projection", "agentic orchestrator", "audit/metrics"],
            "data_flow": "POST URL -> validation -> persistence -> short code; GET short code -> lookup -> click event -> redirect; analytics -> aggregate click events",
            "orchestration": "dependency graph with parallel classification/risk, synchronized architecture gate, bounded execution, approval checkpoints",
            "key_decisions": ["separate product API from orchestration control plane", "keep generated artifacts versioned", "human approval owns release/deploy"],
            "tradeoffs": ["SQLite maximizes local reproducibility; production should use PostgreSQL", "deterministic mock agents keep CI reliable; Ollama can add generative reasoning"],
        }


class ImplementationAgent(BaseAgent):
    name = "implementation"

    def run(self, ctx: AgentContext) -> dict[str, Any]:
        return {
            "files_touched": ["app/product_api.py", "app/redirect_api.py", "app/models.py", "app/repository.py"],
            "implementation_plan": ["validate request", "persist short URL", "resolve and record click", "aggregate analytics", "return stable errors"],
            "change_set": "prototype implementation generated and validated against architecture",
        }


class TestAgent(BaseAgent):
    name = "tests"

    def run(self, ctx: AgentContext) -> dict[str, Any]:
        return {
            "test_plan": ["unit: short-code generation and repository collisions", "API: create/resolve/analytics", "failure: 404 and 409", "contract: response schema", "workflow: approval and retry paths"],
            "expected_gate": "all automated tests green",
        }


class DocumentationAgent(BaseAgent):
    name = "documentation"

    def run(self, ctx: AgentContext) -> dict[str, Any]:
        return {
            "artifacts": ["README", "architecture overview", "scenario walkthroughs", "engineering summary", "API examples"],
            "traceability": "requirement -> decision -> implementation/test -> release evidence",
        }


class ReleaseAgent(BaseAgent):
    name = "release"

    def run(self, ctx: AgentContext) -> dict[str, Any]:
        return {
            "release_readiness": "ready-for-review",
            "deploy": True,
            "preconditions": ["tests green", "docs present", "no policy violations", "human approval required for release"],
            "rollback_plan": "restore prior artifact checkpoint and mark release failed",
        }


AGENTS = {
    a.name: a for a in [IntakeAgent(), ClassificationAgent(), RiskAgent(), ArchitectureAgent(), ImplementationAgent(), TestAgent(), DocumentationAgent(), ReleaseAgent()]
}
