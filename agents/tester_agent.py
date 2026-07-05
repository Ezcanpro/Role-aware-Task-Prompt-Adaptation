from __future__ import annotations

from agents.base_agent import BaseAgent
from evaluation.code_runner import run_code_with_tests


class TesterAgent(BaseAgent):
    role = "Tester"

    def run(self, prompt: str, task: dict, blackboard: dict) -> dict:
        response = self.call_llm(prompt, task, blackboard)
        tests = task.get("tests", [])
        result = run_code_with_tests(blackboard.get("current_code", ""), tests)
        return {"raw_output": response.get("content", ""), "generated_tests": tests, "test_result": result, "usage": response.get("usage", {}), "error": response.get("error", "")}
