from __future__ import annotations

from communication.information_units import extract_information_units
from communication.prompt_builders import render_units
from evaluation.metrics import compute_irrelevant_information_ratio, compute_receiver_specificity_score


PACT_SELECTED_UNITS = ["original_task", "function_signature", "requirements", "input_output", "constraints", "current_code", "test_result", "runtime_error", "review_issues", "fix_suggestions"]


def build_pact_style_prompt(receiver_role: str, task: dict, blackboard: dict, profiles: dict) -> dict:
    profile = profiles.get(receiver_role, {})
    units = extract_information_units(task, blackboard)
    selected = [unit for unit in PACT_SELECTED_UNITS if unit in units]
    prompt = f"""ACTION:
Continue the code generation task according to your assigned role: {receiver_role}.

STATE:
{render_units(units, selected)}

RESULT:
Produce the required output for {receiver_role}.
"""
    info = {"prompt": prompt, "selected_information_units": selected, "granularity": "medium"}
    info["receiver_specificity_score"] = compute_receiver_specificity_score(info, profile)
    info["irrelevant_information_ratio"] = compute_irrelevant_information_ratio(info, profile)
    return info
