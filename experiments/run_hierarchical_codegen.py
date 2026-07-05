from __future__ import annotations

import csv
import json
import time
from datetime import datetime
from pathlib import Path

from agents import CoderAgent, FixerAgent, ReviewerAgent, TesterAgent
from agents.manager_agent import ManagerAgent
from baselines import build_fixed_prompt, build_full_context_prompt, build_pact_style_prompt
from communication.blackboard import Blackboard
from communication.granularity_controller import decide_granularity
from communication.information_units import extract_information_units
from communication.prompt_builders import render_units, summarize_prompt
from communication.role_aware_prompt_adapter import GRANULARITY_ALLOWED_UNITS, ROLE_TASKS, build_role_aware_prompt
from config import DEFAULT_MODEL_NAME
from evaluation.evaluator import evaluate_final_code
from evaluation.metrics import compute_irrelevant_information_ratio, compute_receiver_specificity_score, estimate_tokens, safe_mean, summarize_details
from llm import MockClient, OpenAIClient


CORE_STRATEGIES = ["full_context", "fixed_prompt", "pact_style", "role_aware"]
ABLATION_STRATEGIES = ["role_aware_no_granularity", "role_aware_low_only", "role_aware_no_profile"]
STRATEGIES = [*CORE_STRATEGIES, *ABLATION_STRATEGIES]
ROLES = ["Coder", "Tester", "Reviewer", "Fixer"]
GENERIC_NO_PROFILE_UNITS = ["original_task", "function_signature", "requirements", "input_output", "constraints", "algorithm_idea", "edge_cases", "current_code", "test_result", "runtime_error", "review_issues", "fix_suggestions"]


def load_json(path: str | Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def make_client(provider: str):
    if provider == "mock":
        return MockClient()
    if provider == "openai":
        return OpenAIClient()
    raise ValueError(f"Unsupported provider: {provider}")


def build_role_aware_no_profile_prompt(receiver_role: str, task: dict, blackboard: dict, profiles: dict) -> dict:
    units = extract_information_units(task, blackboard)
    profile = profiles.get(receiver_role, {})
    granularity = decide_granularity(receiver_role, blackboard, profile)
    allowed = GRANULARITY_ALLOWED_UNITS.get(granularity, GRANULARITY_ALLOWED_UNITS["medium"])
    selected = [unit for unit in GENERIC_NO_PROFILE_UNITS if unit in allowed and units.get(unit) not in (None, "", [], {})]
    prompt = f"""PERFORMATIVE:
request

RECEIVER:
{receiver_role}

TASK:
{ROLE_TASKS.get(receiver_role, "Complete the assigned task.")}

CONTEXT:
{render_units(units, selected)}

OUTPUT_SCHEMA:
role-specific output

GRANULARITY:
{granularity}

ABLATION:
role_aware_no_profile
"""
    info = {"prompt": prompt, "selected_information_units": selected, "granularity": granularity}
    info["receiver_specificity_score"] = compute_receiver_specificity_score(info, profile)
    info["irrelevant_information_ratio"] = compute_irrelevant_information_ratio(info, profile)
    return info


def build_prompt_info(strategy: str, role: str, task: dict, board: Blackboard, profiles: dict) -> dict:
    blackboard = board.to_dict()
    if strategy == "full_context":
        return build_full_context_prompt(role, task, blackboard, profiles)
    if strategy == "fixed_prompt":
        return build_fixed_prompt(role, task, blackboard, profiles)
    if strategy == "pact_style":
        return build_pact_style_prompt(role, task, blackboard, profiles)
    if strategy == "role_aware":
        return build_role_aware_prompt(role, task, blackboard, profiles)
    if strategy == "role_aware_no_granularity":
        profile = profiles.get(role, {})
        return build_role_aware_prompt(role, task, blackboard, profiles, granularity=profile.get("default_granularity", "medium"))
    if strategy == "role_aware_low_only":
        return build_role_aware_prompt(role, task, blackboard, profiles, granularity="low")
    if strategy == "role_aware_no_profile":
        return build_role_aware_no_profile_prompt(role, task, blackboard, profiles)
    raise ValueError(f"Unsupported strategy: {strategy}")


def _usage_or_estimate(output: dict, prompt: str) -> dict:
    usage = output.get("usage") or {}
    prompt_tokens = usage.get("prompt_tokens", estimate_tokens(prompt))
    completion_tokens = usage.get("completion_tokens", estimate_tokens(output.get("raw_output", "")))
    return {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens, "total_tokens": usage.get("total_tokens", prompt_tokens + completion_tokens)}


def run_single_task(strategy: str, task: dict, provider: str, client, profiles: dict) -> tuple[dict, list[dict]]:
    board = Blackboard.from_task(task, ManagerAgent().make_plan(task))
    agents = {"Coder": CoderAgent(client), "Tester": TesterAgent(client), "Reviewer": ReviewerAgent(client), "Fixer": FixerAgent(client)}
    prompt_infos: dict[str, dict] = {}
    outputs: dict[str, dict] = {}
    prompt_records: list[dict] = []
    total_prompt_tokens = total_completion_tokens = total_tokens = 0
    message_lengths: list[int] = []
    started = time.perf_counter()

    for role in ROLES:
        prompt_info = build_prompt_info(strategy, role, task, board, profiles)
        prompt_infos[role] = prompt_info
        prompt = prompt_info["prompt"]
        output = agents[role].run(prompt, task, board.to_dict())
        outputs[role] = output
        usage = _usage_or_estimate(output, prompt)
        total_prompt_tokens += usage["prompt_tokens"]
        total_completion_tokens += usage["completion_tokens"]
        total_tokens += usage["total_tokens"]
        message_lengths.extend([len(prompt), len(output.get("raw_output", ""))])

        if role == "Coder":
            board.update(current_code=output.get("code", ""))
        elif role == "Tester":
            test_result = output.get("test_result", {})
            board.update(generated_tests=output.get("generated_tests", []), test_result=test_result, runtime_error=test_result.get("error_message", "") if isinstance(test_result, dict) else "")
        elif role == "Reviewer":
            board.update(review_issues=output.get("issues", []), fix_suggestions=output.get("fix_suggestions", []))
        elif role == "Fixer":
            board.update(final_code=output.get("final_code", ""))
        board.record_agent_output(role, {"raw_output": output.get("raw_output", ""), "error": output.get("error", "")})
        prompt_records.append({"task_id": task.get("task_id"), "strategy": strategy, "role": role, "prompt": prompt, "selected_information_units": prompt_info.get("selected_information_units", [])})

    final_code = board.get("final_code") or board.get("current_code", "")
    evaluation = evaluate_final_code(task, final_code)
    receiver_specificity = {role: prompt_infos[role].get("receiver_specificity_score", 0.0) for role in ROLES}
    irrelevant = {role: prompt_infos[role].get("irrelevant_information_ratio", 0.0) for role in ROLES}
    total_tests = evaluation.get("total_tests", 0)
    passed_tests = evaluation.get("passed_tests", 0)
    detail = {
        "task_id": task.get("task_id"),
        "title": task.get("title"),
        "strategy": strategy,
        "provider": provider,
        "model": getattr(client, "model_name", DEFAULT_MODEL_NAME.get(provider, provider)),
        "success": bool(evaluation.get("success")),
        "passed_tests": passed_tests,
        "total_tests": total_tests,
        "pass_rate": round(passed_tests / total_tests, 4) if total_tests else 0.0,
        "runtime_error": evaluation.get("error_message", ""),
        "final_code": final_code,
        "total_tokens_estimated": total_tokens,
        "prompt_tokens_estimated": total_prompt_tokens,
        "completion_tokens_estimated": total_completion_tokens,
        "avg_message_chars": round(sum(message_lengths) / len(message_lengths), 4) if message_lengths else 0,
        "total_message_chars": sum(message_lengths),
        "latency_seconds": round(time.perf_counter() - started, 4),
        "tokens_per_success": total_tokens if evaluation.get("success") else None,
        "receiver_specificity_score_avg": safe_mean(receiver_specificity.values()),
        "irrelevant_information_ratio_avg": safe_mean(irrelevant.values()),
        "receiver_specificity_by_agent": receiver_specificity,
        "irrelevant_information_ratio_by_agent": irrelevant,
        "selected_information_units_by_agent": {role: prompt_infos[role].get("selected_information_units", []) for role in ROLES},
        "coder_prompt": prompt_infos["Coder"]["prompt"],
        "tester_prompt": prompt_infos["Tester"]["prompt"],
        "reviewer_prompt": prompt_infos["Reviewer"]["prompt"],
        "fixer_prompt": prompt_infos["Fixer"]["prompt"],
        "coder_output": outputs["Coder"].get("raw_output", ""),
        "tester_output": outputs["Tester"].get("raw_output", ""),
        "reviewer_output": outputs["Reviewer"].get("raw_output", ""),
        "fixer_output": outputs["Fixer"].get("raw_output", ""),
    }
    return detail, prompt_records


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def markdown_table(headers: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["--" for _ in headers]) + " |"]
    lines.extend("| " + " | ".join(str(x) for x in row) + " |" for row in rows)
    return "\n".join(lines)


def build_comparison_markdown(summary: list[dict], prompt_records: list[dict], provider: str) -> str:
    rows = [[r["strategy"], r["tasks"], r["success_rate"], r["avg_tokens"], r["avg_receiver_specificity"], r["avg_irrelevant_ratio"]] for r in summary]
    return "# 实验结果对比表\n\n" + markdown_table(["strategy", "tasks", "success_rate", "avg_tokens", "specificity", "irrelevant_ratio"], rows) + "\n"


def build_conclusion(summary: list[dict], provider: str) -> str:
    return "# 实验结论\n\n当前结果用于个人实验分析，真实结论需要结合任务规模和模型设置继续验证。\n"


def run_experiment(strategy: str = "all", provider: str = "mock", limit: int = 10, output_dir: str | Path = "results") -> dict:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    tasks = load_json("data/tasks.json")
    profiles = load_json("data/sub_agent_profiles.json")
    selected = STRATEGIES if strategy == "all" else [strategy]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    all_details: list[dict] = []
    all_prompts: list[dict] = []
    for item in selected:
        client = make_client(provider)
        details = []
        prompts = []
        for task in tasks[:limit]:
            detail, prompt_records = run_single_task(item, task, provider, client, profiles)
            details.append(detail)
            prompts.extend(prompt_records)
        write_json(output_path / f"detail_{item}_{timestamp}.json", details)
        write_csv(output_path / f"detail_{item}_{timestamp}.csv", details)
        with (output_path / f"prompts_{item}_{timestamp}.jsonl").open("w", encoding="utf-8") as file:
            for record in prompts:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
        all_details.extend(details)
        all_prompts.extend(prompts)
    summary = summarize_details(all_details)
    write_csv(output_path / "summary.csv", summary)
    write_json(output_path / "summary.json", summary)
    (output_path / "comparison_table.md").write_text(build_comparison_markdown(summary, all_prompts, provider), encoding="utf-8")
    (output_path / "conclusion.md").write_text(build_conclusion(summary, provider), encoding="utf-8")
    (output_path / "run_log.md").write_text(f"# Run Log\n\nprovider={provider}\nstrategy={strategy}\nlimit={limit}\n", encoding="utf-8")
    return {"summary": summary, "details": all_details, "prompt_records": all_prompts, "output_dir": str(output_path)}
