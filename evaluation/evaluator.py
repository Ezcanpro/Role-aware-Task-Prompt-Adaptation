from __future__ import annotations

from evaluation.code_runner import run_code_with_tests


def evaluate_final_code(task: dict, code: str) -> dict:
    result = run_code_with_tests(code, task.get("tests", []))
    total = result.get("total_tests", 0)
    passed = result.get("passed_tests", 0)
    result["pass_rate"] = passed / total if total else 0.0
    return result
