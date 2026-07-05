from __future__ import annotations

from communication.granularity_controller import decide_granularity
from communication.information_units import extract_information_units
from communication.prompt_builders import render_units
from evaluation.metrics import compute_irrelevant_information_ratio, compute_receiver_specificity_score


ROLE_TASKS = {
    "Coder": "Implement the target Python function.",
    "Tester": "Generate and execute tests for the current implementation.",
    "Reviewer": "Review the implementation for correctness, robustness, complexity, and signature consistency.",
    "Fixer": "Revise the current code and produce the final executable answer.",
}


GRANULARITY_ALLOWED_UNITS = {
    "low": {"original_task", "function_signature", "requirements", "current_code", "test_result", "review_issues", "fix_suggestions"},
    "medium": {"original_task", "function_signature", "requirements", "input_output", "constraints", "algorithm_idea", "edge_cases", "current_code", "test_result", "review_issues", "fix_suggestions"},
    "high": {"original_task", "task_title", "function_signature", "function_name", "requirements", "input_output", "constraints", "algorithm_idea", "edge_cases", "current_code", "generated_tests", "test_result", "runtime_error", "review_issues", "fix_suggestions"},
}


def _role_constraints(role: str) -> str:
    if role in {"Coder", "Fixer"}:
        return "Return executable Python code only. Keep the required function signature."
    if role == "Tester":
        return "Cover normal, boundary, and likely failure cases."
    if role == "Reviewer":
        return "Check correctness, edge cases, complexity, and signature consistency."
    return "Complete the assigned work."


def build_role_aware_prompt(
    receiver_role: str,
    task: dict,
    blackboard: dict,
    profiles: dict,
    granularity: str | None = None,
) -> dict:
    profile = profiles.get(receiver_role, {})
    resolved_granularity = granularity or decide_granularity(receiver_role, blackboard, profile)
    units = extract_information_units(task, blackboard)
    allowed = GRANULARITY_ALLOWED_UNITS.get(resolved_granularity, GRANULARITY_ALLOWED_UNITS["medium"])
    selected = [
        unit for unit in profile.get("needs", [])
        if unit in units and unit in allowed and units.get(unit) not in (None, "", [], {})
    ]
    prompt = f"""PERFORMATIVE:
request

RECEIVER:
{receiver_role}

TASK:
{ROLE_TASKS.get(receiver_role, profile.get("goal", "Complete the assigned task."))}

CONTEXT:
{render_units(units, selected)}

CONSTRAINTS:
{_role_constraints(receiver_role)}

PREFERRED_FORMAT:
{profile.get("preferred_format", "concise role-specific output")}

OUTPUT_SCHEMA:
{profile.get("output_schema", "role-specific output")}

GRANULARITY:
{resolved_granularity}
"""
    prompt_info = {"prompt": prompt, "selected_information_units": selected, "granularity": resolved_granularity}
    prompt_info["receiver_specificity_score"] = compute_receiver_specificity_score(prompt_info, profile)
    prompt_info["irrelevant_information_ratio"] = compute_irrelevant_information_ratio(prompt_info, profile)
    return prompt_info
