from __future__ import annotations

from abc import ABC, abstractmethod


class BaseLLMClient(ABC):
    model_name: str

    @abstractmethod
    def generate(self, role: str, prompt: str, task: dict, blackboard: dict) -> dict:
        """Generate role-specific content."""
