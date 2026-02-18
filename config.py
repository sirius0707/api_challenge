from __future__ import annotations
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    anthropic_api_key: str | None = os.getenv("ANTHROPIC_API_KEY")
    claude_model: str = os.getenv("CLAUDE_MODEL", "claude-haiku-4-5")
    request_timeout_s: float = float(os.getenv("REQUEST_TIMEOUT_S", "120"))


settings = Settings()