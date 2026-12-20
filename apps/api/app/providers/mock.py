"""Deterministic mock provider for tests and offline development.

Never calls a real model or the network. Identical requests produce identical
responses, so tests are reproducible.
"""

from typing import Any

from app.providers.base import LLMProvider, LLMRequest, LLMResponse


class MockProvider(LLMProvider):
    name = "mock"

    def complete_json(self, request: LLMRequest) -> LLMResponse:
        output: dict[str, Any] = {
            "task_id": request.task_id,
            "echo": request.user_input,
            "mock": True,
        }
        return LLMResponse(
            task_id=request.task_id,
            output=output,
            model="mock-deterministic-0",
            provider=self.name,
            prompt_version=request.prompt_version,
        )
