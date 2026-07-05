from __future__ import annotations

from communication.information_units import extract_information_units
from communication.prompt_builders import render_units
from evaluation.metrics import compute_irrelevant_information_ratio, compute_receiver_specificity_score


FIXED_SELECTED_UNITS = ["original_task", "function_signature", "requirements", "current_code", "test_result", "review_issues", "fix_suggestions"]


def build_fixed_prompt(receiver_role: str, task: dict, blackboard: dict, profiles: dict) -> dict:
    profile = profiles.get(receiver_role, {})
    units = extract_information_units(task, blackboard)
    selected = [unit for unit in FIXED_SELECTED_UNITS if unit in units]
    prompt = f"""You are a sub-agent in a multi-agent code generation system.

ROLE:
{receiver_role}

TASK SUMMARY AND CURRENT STATE:
{render_units(units, selected)}

Please complete your role-specific work.
"""
    info = {"prompt": prompt, "selected_information_units": selected, "granularity": "medium"}
    info["receiver_specificity_score"] = compute_receiver_specificity_score(info, profile)
    info["irrelevant_information_ratio"] = compute_irrelevant_information_ratio(info, profile)
    return info
