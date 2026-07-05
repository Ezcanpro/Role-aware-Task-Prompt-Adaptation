from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


BLACKBOARD_FIELDS = [
    "original_task", "task_title", "function_signature", "function_name", "requirements",
    "input_output", "constraints", "algorithm_idea", "edge_cases", "current_code",
    "generated_tests", "test_result", "runtime_error", "review_issues", "fix_suggestions",
    "final_code", "full_history", "manager_plan",
]


@dataclass
class Blackboard:
    data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_task(cls, task: dict, manager_plan: str = "") -> "Blackboard":
        board = cls()
        board.update(
            original_task=task.get("prompt", ""),
            task_title=task.get("title", ""),
            function_signature=task.get("signature", ""),
            function_name=task.get("function_name") or task.get("entry_point", ""),
            requirements=task.get("prompt", ""),
            input_output="; ".join(task.get("tests", [])),
            constraints="Keep the required function name and signature.",
            algorithm_idea=task.get("algorithm_idea", ""),
            edge_cases=task.get("edge_cases", []),
            current_code="",
            generated_tests=[],
            test_result={},
            runtime_error="",
            review_issues=[],
            fix_suggestions=[],
            final_code="",
            full_history=[],
            manager_plan=manager_plan,
        )
        return board

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def update(self, **kwargs: Any) -> None:
        self.data.update(kwargs)

    def record_agent_output(self, role: str, output: dict) -> None:
        history = list(self.data.get("full_history") or [])
        history.append({"role": role, "output": output})
        self.data["full_history"] = history

    def to_dict(self) -> dict[str, Any]:
        return {field: self.data.get(field) for field in BLACKBOARD_FIELDS}
