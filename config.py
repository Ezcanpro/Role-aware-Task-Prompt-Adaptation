from __future__ import annotations

import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv

    load_dotenv()
except ModuleNotFoundError:
    pass


@dataclass(frozen=True)
class Settings:
    model_provider: str = os.getenv("MODEL_PROVIDER", "mock")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_base_url: str = os.getenv(
        "OPENAI_BASE_URL", "https://your-openai-compatible-endpoint.example/v1"
    )
    openai_model: str = os.getenv("OPENAI_MODEL", "your-model-name")


SETTINGS = Settings()
DEFAULT_MODEL_NAME = {"mock": "mock-rule-based", "openai": SETTINGS.openai_model}
