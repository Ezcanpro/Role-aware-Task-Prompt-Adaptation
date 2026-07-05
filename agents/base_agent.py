from __future__ import annotations

from llm.client import BaseLLMClient


class BaseAgent:
    role = "Base"

    def __init__(self, client: BaseLLMClient) -> None:
        self.client = client

    def call_llm(self, prompt: str, task: dict, blackboard: dict) -> dict:
        return self.client.generate(self.role, prompt, task, blackboard)
