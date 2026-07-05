from __future__ import annotations

from communication.information_units import extract_information_units
from communication.prompt_builders import render_units
from evaluation.metrics import KNOWN_INFORMATION_UNITS, compute_irrelevant_information_ratio, compute_receiver_specificity_score


def build_full_context_prompt(receiver_role: str, task: dict, blackboard: dict, profiles: dict) -> dict:
    profile = profiles.get(receiver_role, {})
    units = extract_information_units(task, blackboard)
    selected = [unit for unit in sorted(KNOWN_INFORMATION_UNITS) if unit in units]
    prompt = f"""You are {receiver_role}. The Manager is using FULL CONTEXT DISPATCH.

FULL_CONTEXT:
{render_units(units, selected)}

INSTRUCTION:
Complete your role-specific work.
"""
    info = {"prompt": prompt, "selected_information_units": selected, "granularity": "high"}
    info["receiver_specificity_score"] = compute_receiver_specificity_score(info, profile)
    info["irrelevant_information_ratio"] = compute_irrelevant_information_ratio(info, profile)
    return info
