from __future__ import annotations

from agents.base_agent import BaseAgent


class ReviewerAgent(BaseAgent):
    role = "Reviewer"

    def run(self, prompt: str, task: dict, blackboard: dict) -> dict:
        response = self.call_llm(prompt, task, blackboard)
        test_result = blackboard.get("test_result", {})
        if isinstance(test_result, dict) and test_result.get("success") is False:
            issues = [test_result.get("error_message", "Tests failed.")]
            suggestions = ["Repair the implementation while preserving the required signature."]
        else:
            issues = []
            suggestions = ["No blocking issue found."]
        return {"raw_output": response.get("content", ""), "issues": issues, "fix_suggestions": suggestions, "usage": response.get("usage", {}), "error": response.get("error", "")}
