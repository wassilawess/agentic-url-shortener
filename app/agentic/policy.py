from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    requires_approval: bool
    reason: str


FORBIDDEN_PATTERNS = {
    "credential": ["password", "api key", "secret", "private key"],
    "destructive": ["drop database", "delete all production", "disable audit"],
}


def evaluate_requirement(requirement: str) -> PolicyDecision:
    lowered = requirement.lower()
    for category, patterns in FORBIDDEN_PATTERNS.items():
        if any(pattern in lowered for pattern in patterns):
            return PolicyDecision(False, False, f"policy_block:{category}")
    requires_approval = any(word in lowered for word in ["production", "deploy", "migration", "delete", "rotate"])
    return PolicyDecision(True, requires_approval, "allowed")


def evaluate_generated_artifact(stage: str, output: dict[str, Any]) -> PolicyDecision:
    text = str(output).lower()
    if "hardcoded secret" in text or "sk-live" in text:
        return PolicyDecision(False, False, "generated artifact contains secret-like material")
    if stage == "release" and output.get("deploy") is True:
        return PolicyDecision(True, True, "release action requires human approval")
    return PolicyDecision(True, False, "allowed")
