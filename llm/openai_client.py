from __future__ import annotations

import os

from evaluation.metrics import estimate_tokens
from llm.client import BaseLLMClient


class OpenAIClient(BaseLLMClient):
    def __init__(self, api_key: str | None = None, base_url: str | None = None, model: str | None = None) -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL", "")
        self.model_name = model or os.getenv("OPENAI_MODEL", "your-model-name")

    def generate(self, role: str, prompt: str, task: dict, blackboard: dict) -> dict:
        if not self.api_key or self.api_key == "your_api_key_here":
            content = "ERROR: OPENAI_API_KEY is not configured."
            return {"content": content, "usage": self._estimated_usage(prompt, content), "model": self.model_name, "error": content}
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.api_key, base_url=self.base_url)
            kwargs = {
                "model": self.model_name,
                "messages": [
                    {"role": "system", "content": "Follow the assigned multi-agent role strictly."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            }
            disable_thinking = os.getenv("OPENAI_DISABLE_THINKING", "").lower() in {"1", "true", "yes"}
            if disable_thinking or "qwen" in self.model_name.lower():
                kwargs["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}
            response = client.chat.completions.create(**kwargs)
            content = response.choices[0].message.content or ""
            usage_obj = getattr(response, "usage", None)
            usage = {
                "prompt_tokens": getattr(usage_obj, "prompt_tokens", None) or estimate_tokens(prompt),
                "completion_tokens": getattr(usage_obj, "completion_tokens", None) or estimate_tokens(content),
                "total_tokens": getattr(usage_obj, "total_tokens", None) or estimate_tokens(prompt) + estimate_tokens(content),
            }
            return {"content": content, "usage": usage, "model": self.model_name, "error": ""}
        except Exception as exc:
            content = f"ERROR: OpenAI-compatible request failed: {type(exc).__name__}: {exc}"
            return {"content": content, "usage": self._estimated_usage(prompt, content), "model": self.model_name, "error": str(exc)}

    @staticmethod
    def _estimated_usage(prompt: str, content: str) -> dict:
        prompt_tokens = estimate_tokens(prompt)
        completion_tokens = estimate_tokens(content)
        return {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens, "total_tokens": prompt_tokens + completion_tokens}
