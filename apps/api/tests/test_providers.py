"""Unit tests: provider abstraction and deterministic mock. No network."""

from app.providers.base import LLMProvider, LLMRequest
from app.providers.mock import MockProvider


def test_mock_is_provider() -> None:
    assert isinstance(MockProvider(), LLMProvider)


def test_mock_deterministic() -> None:
    provider = MockProvider()
    request = LLMRequest(
        task_id="t-1",
        system_prompt="sys",
        user_input={"jd_text": "synthetic sample"},
        prompt_version="1",
    )
    first = provider.complete_json(request)
    second = provider.complete_json(request)
    assert first == second
    assert first.model == "mock-deterministic-0"
    assert first.provider == "mock"
    assert first.prompt_version == "1"


def test_mock_output_depends_on_input() -> None:
    provider = MockProvider()
    a = provider.complete_json(LLMRequest(task_id="a", system_prompt="s", user_input={"x": 1}))
    b = provider.complete_json(LLMRequest(task_id="b", system_prompt="s", user_input={"x": 2}))
    assert a.output != b.output
    assert a.output["echo"] == {"x": 1}
    assert a.output["mock"] is True