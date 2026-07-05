from __future__ import annotations

from collections import defaultdict
from statistics import mean
from typing import Iterable


KNOWN_INFORMATION_UNITS = {
    "original_task", "task_title", "function_signature", "function_name", "requirements",
    "input_output", "constraints", "algorithm_idea", "edge_cases", "current_code",
    "generated_tests", "test_result", "runtime_error", "review_issues", "fix_suggestions",
    "final_code", "full_history", "manager_plan",
}


def estimate_tokens(text: str) -> int:
    return max(1, round(len(text or "") / 4)) if text else 0


def compute_receiver_specificity_score(prompt_info: dict, profile: dict) -> float:
    needs = set(profile.get("needs", []))
    if not needs:
        return 0.0
    selected = set(prompt_info.get("selected_information_units", []))
    return round(len(needs & selected) / len(needs), 4)


def compute_irrelevant_information_ratio(prompt_info: dict, profile: dict) -> float:
    selected = [x for x in prompt_info.get("selected_information_units", []) if x in KNOWN_INFORMATION_UNITS]
    if not selected:
        return 0.0
    needs = set(profile.get("needs", []))
    return round(len([x for x in selected if x not in needs]) / len(selected), 4)


def safe_mean(values: Iterable[float | int | None]) -> float:
    clean = [float(v) for v in values if v is not None]
    return round(mean(clean), 4) if clean else 0.0


def summarize_details(details: list[dict]) -> list[dict]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in details:
        grouped[row["strategy"]].append(row)
    summary = []
    for strategy, rows in sorted(grouped.items()):
        success_count = sum(1 for row in rows if row.get("success"))
        total_tokens = sum(row.get("total_tokens_estimated", 0) for row in rows)
        summary.append({
            "strategy": strategy,
            "tasks": len(rows),
            "success_rate": round(success_count / len(rows), 4) if rows else 0.0,
            "avg_pass_rate": safe_mean(row.get("pass_rate", 0) for row in rows),
            "avg_tokens": safe_mean(row.get("total_tokens_estimated", 0) for row in rows),
            "avg_prompt_tokens": safe_mean(row.get("prompt_tokens_estimated", 0) for row in rows),
            "avg_completion_tokens": safe_mean(row.get("completion_tokens_estimated", 0) for row in rows),
            "avg_message_chars": safe_mean(row.get("avg_message_chars", 0) for row in rows),
            "tokens_per_success": round(total_tokens / success_count, 4) if success_count else None,
            "avg_receiver_specificity": safe_mean(row.get("receiver_specificity_score_avg", 0) for row in rows),
            "avg_irrelevant_ratio": safe_mean(row.get("irrelevant_information_ratio_avg", 0) for row in rows),
            "avg_latency": safe_mean(row.get("latency_seconds", 0) for row in rows),
        })
    return summary


def agent_specificity_table(details: list[dict]) -> list[dict]:
    grouped: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for row in details:
        for role, score in row.get("receiver_specificity_by_agent", {}).items():
            grouped[row["strategy"]][role].append(score)
    table = []
    for strategy, roles in sorted(grouped.items()):
        row = {"strategy": strategy}
        scores = []
        for role in ["Coder", "Tester", "Reviewer", "Fixer"]:
            score = safe_mean(roles.get(role, []))
            row[f"{role.lower()}_specificity"] = score
            scores.append(score)
        row["avg_specificity"] = safe_mean(scores)
        table.append(row)
    return table
