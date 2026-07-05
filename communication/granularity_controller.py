from __future__ import annotations


def _test_failed(test_result: object) -> bool:
    if isinstance(test_result, dict):
        return test_result.get("success") is False or bool(test_result.get("error_message"))
    return any(word in str(test_result).lower() for word in ["fail", "error", "traceback"])


def decide_granularity(receiver_role: str, blackboard: dict, profile: dict) -> str:
    if blackboard.get("runtime_error"):
        return "high"
    if blackboard.get("test_result") and _test_failed(blackboard.get("test_result")):
        return "high"
    if isinstance(blackboard.get("test_result"), dict) and blackboard["test_result"].get("success") is True:
        if receiver_role not in {"Reviewer", "Fixer"}:
            return "low"
    if receiver_role in {"Reviewer", "Fixer"}:
        return "high"
    if receiver_role in {"Coder", "Tester"} and not blackboard.get("full_history"):
        return "medium"
    return profile.get("default_granularity", "medium")
