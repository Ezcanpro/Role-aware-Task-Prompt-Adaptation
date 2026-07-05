from __future__ import annotations

import json

from communication.granularity_controller import decide_granularity
from communication.role_aware_prompt_adapter import build_role_aware_prompt
from evaluation.code_extractor import extract_python_code
from evaluation.code_runner import run_code_with_tests
from evaluation.metrics import summarize_details
from experiments.run_hierarchical_codegen import run_experiment


def load_json(path: str):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def test_mock_role_aware_runs(tmp_path):
    result = run_experiment("role_aware", "mock", 1, tmp_path)
    assert result["summary"][0]["success_rate"] == 1.0


def test_mock_ablation_runs(tmp_path):
    result = run_experiment("role_aware_low_only", "mock", 1, tmp_path)
    assert result["summary"][0]["success_rate"] == 1.0


def test_code_extractor_extracts_code():
    text = "```python\ndef add(a, b):\n    return a + b\n```"
    assert extract_python_code(text).startswith("def add")


def test_code_runner_success_and_failure():
    assert run_code_with_tests("def add(a, b):\n    return a + b\n", ["assert add(1, 2) == 3"])["success"]
    assert not run_code_with_tests("def add(a, b):\n    return a - b\n", ["assert add(1, 2) == 3"])["success"]


def test_metrics_summary():
    rows = [{"strategy": "x", "success": True, "pass_rate": 1, "total_tokens_estimated": 10, "prompt_tokens_estimated": 5, "completion_tokens_estimated": 5, "avg_message_chars": 20, "receiver_specificity_score_avg": 1, "irrelevant_information_ratio_avg": 0, "latency_seconds": 0.1}]
    assert summarize_details(rows)[0]["tokens_per_success"] == 10


def test_role_aware_prompts_differ():
    task = load_json("data/tasks.json")[0]
    profiles = load_json("data/sub_agent_profiles.json")
    blackboard = {"original_task": task["prompt"], "function_signature": task["signature"], "requirements": task["prompt"], "input_output": "; ".join(task["tests"]), "algorithm_idea": task["algorithm_idea"], "edge_cases": task["edge_cases"], "current_code": "def two_sum(nums, target):\n    return []\n", "test_result": {}, "runtime_error": "", "review_issues": [], "fix_suggestions": [], "full_history": []}
    prompts = {role: build_role_aware_prompt(role, task, blackboard, profiles)["prompt"] for role in ["Coder", "Tester", "Reviewer", "Fixer"]}
    assert len(set(prompts.values())) == 4


def test_granularity_runtime_error_high():
    assert decide_granularity("Coder", {"runtime_error": "Traceback", "test_result": {}}, {"default_granularity": "medium"}) == "high"
