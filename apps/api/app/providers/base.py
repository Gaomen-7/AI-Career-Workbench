"""Vendor-agnostic LLM provider interface.

Structured JSON in / JSON out, following docs/PROMPT_LIBRARY.md calling protocol.
No vendor SDK types leak through this interface.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class LLMRequest:
    task_id: str
    system_prompt: str
    user_input: dict[str, Any] = field(default_factory=dict)
    prompt_version: str = "0"


@dataclass(frozen=True)
class LLMResponse:
    task_id: str
    output: dict[str, Any]
    model: str
    provider: str
    prompt_version: str


class LLMProvider(ABC):
    """Abstract provider. Implementations must enforce timeouts/retries/budgets
    when real vendors are added (post-P0)."""

    name: str

    @abstractmethod
    def complete_json(self, request: LLMRequest) -> LLMResponse:
        """Return a structured JSON output for the given request."""
        raise NotImplementedError
