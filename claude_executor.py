from __future__ import annotations

from typing import AsyncIterator, Optional, Dict, Any
from anthropic import AsyncAnthropic
from config import settings
from errors import AgentError, SchemaValidationError
from validation import validate_output_schema
import json


class ClaudeAgentExecutor:
    def __init__(self, *, model: str):
        if not settings.anthropic_api_key:
            raise AgentError("ANTHROPIC_API_KEY not set")

        self.model = model
        self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def complete(self, prompt: str) -> str:
        resp = await self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.content[0].text
