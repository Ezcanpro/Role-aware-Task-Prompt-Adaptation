from __future__ import annotations

from agents.base_agent import BaseAgent
from evaluation.code_extractor import extract_python_code


class CoderAgent(BaseAgent):
    role = "Coder"

    def run(self, prompt: str, task: dict, blackboard: dict) -> dict:
        response = self.call_llm(prompt, task, blackboard)
        raw = response.get("content", "")
        return {"raw_output": raw, "code": extract_python_code(raw), "usage": response.get("usage", {}), "error": response.get("error", "")}
