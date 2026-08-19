from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Stage:
    name: str
    agent: str
    depends_on: tuple[str, ...] = ()
    gate: str | None = None


STAGES = (
    Stage("intake", "requirements"),
    Stage("classification", "classification", ("intake",)),
    Stage("risk", "risk", ("intake",)),
    Stage("architecture", "architecture", ("classification", "risk"), "architecture"),
    Stage("implementation", "implementation", ("architecture",)),
    Stage("tests", "tests", ("implementation",)),
    Stage("documentation", "documentation", ("tests",)),
    Stage("release", "release", ("tests", "documentation"), "release"),
)


def stage_map() -> dict[str, Stage]:
    return {stage.name: stage for stage in STAGES}


def ready_stages(completed: set[str], pending: set[str]) -> list[Stage]:
    result = []
    by_name = stage_map()
    for name in sorted(pending):
        stage = by_name[name]
        if all(dep in completed for dep in stage.depends_on):
            result.append(stage)
    return result


def downstream(stage_name: str) -> set[str]:
    result: set[str] = set()
    changed = True
    while changed:
        changed = False
        for stage in STAGES:
            if stage_name in stage.depends_on or any(dep in result for dep in stage.depends_on):
                if stage.name not in result:
                    result.add(stage.name)
                    changed = True
    return result
