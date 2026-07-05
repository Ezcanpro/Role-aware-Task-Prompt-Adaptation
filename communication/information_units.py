from __future__ import annotations


def _fallback(value, default):
    return default if value in (None, "", [], {}) else value


def extract_information_units(task: dict, blackboard: dict) -> dict:
    return {
        "original_task": _fallback(blackboard.get("original_task"), task.get("prompt", "")),
        "task_title": _fallback(blackboard.get("task_title"), task.get("title", "")),
        "function_signature": _fallback(blackboard.get("function_signature"), task.get("signature", "")),
        "function_name": _fallback(blackboard.get("function_name"), task.get("entry_point", "")),
        "requirements": _fallback(blackboard.get("requirements"), task.get("prompt", "")),
        "input_output": _fallback(blackboard.get("input_output"), "; ".join(task.get("tests", []))),
        "constraints": _fallback(blackboard.get("constraints"), "Keep the requested signature."),
        "algorithm_idea": _fallback(blackboard.get("algorithm_idea"), task.get("algorithm_idea", "")),
        "edge_cases": _fallback(blackboard.get("edge_cases"), task.get("edge_cases", [])),
        "current_code": _fallback(blackboard.get("current_code"), ""),
        "generated_tests": _fallback(blackboard.get("generated_tests"), []),
        "test_result": _fallback(blackboard.get("test_result"), {}),
        "runtime_error": _fallback(blackboard.get("runtime_error"), ""),
        "review_issues": _fallback(blackboard.get("review_issues"), []),
        "fix_suggestions": _fallback(blackboard.get("fix_suggestions"), []),
        "final_code": _fallback(blackboard.get("final_code"), ""),
        "full_history": _fallback(blackboard.get("full_history"), []),
        "manager_plan": _fallback(blackboard.get("manager_plan"), ""),
    }
