from __future__ import annotations

from agents.base_agent import BaseAgent
from evaluation.code_extractor import extract_python_code


class FixerAgent(BaseAgent):
    role = "Fixer"

    def run(self, prompt: str, task: dict, blackboard: dict) -> dict:
        response = self.call_llm(prompt, task, blackboard)
        raw = response.get("content", "")
        final_code = extract_python_code(raw) or blackboard.get("current_code", "")
        return {"raw_output": raw, "final_code": final_code, "usage": response.get("usage", {}), "error": response.get("error", "")}
