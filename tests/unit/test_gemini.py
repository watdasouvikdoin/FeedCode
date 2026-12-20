"""GeminiReviewLLM with the LangChain client replaced: no network, no API key."""

import pytest

from app.agent import gemini
from app.agent.factory import build_llm
from app.agent.fake import FakeReviewLLM
from app.agent.llm import LLMUnavailableError
from tests.conftest import make_settings


class StubChat:
    def __init__(self, reply=None, error=None, **kwargs):
        self.kwargs = kwargs
        self.reply, self.error = reply, error
        self.messages = None

    def invoke(self, messages):
        self.messages = messages
        if self.error:
            raise self.error

        class Message:
            content = self.reply

        return Message()


def make(monkeypatch, **stub_kwargs):
    created = {}

    def factory(**kwargs):
        created["chat"] = StubChat(**stub_kwargs, **kwargs)
        return created["chat"]

    monkeypatch.setattr(gemini, "ChatGoogleGenerativeAI", factory)
    llm = gemini.GeminiReviewLLM(api_key="test-key", model="gemini-test", timeout=5)
    return llm, created["chat"]


def test_configures_client_for_json_and_returns_text(monkeypatch):
    llm, chat = make(monkeypatch, reply='{"findings": []}')
    assert llm.generate("system", "user") == '{"findings": []}'
    assert chat.kwargs["response_mime_type"] == "application/json"
    assert chat.kwargs["temperature"] == 0
    assert [m.content for m in chat.messages] == ["system", "user"]
    assert llm.model_name == "gemini-test"


def test_joins_content_parts(monkeypatch):
    llm, _ = make(monkeypatch, reply=[{"type": "text", "text": '{"a": '}, "1}"])
    assert llm.generate("s", "u") == '{"a": 1}'


def test_provider_errors_become_llm_unavailable(monkeypatch):
    llm, _ = make(monkeypatch, error=TimeoutError("slow"))
    with pytest.raises(LLMUnavailableError, match="TimeoutError"):
        llm.generate("s", "u")


def test_error_description_is_short_and_redacted(monkeypatch):
    error = RuntimeError(
        "503 UNAVAILABLE. {'error': {'code': 503, 'message': 'This model is currently "
        "experiencing high demand.', 'status': 'UNAVAILABLE'}} key=" + "AIza" + "x" * 35
    )
    llm, _ = make(monkeypatch, error=error)
    with pytest.raises(LLMUnavailableError) as info:
        llm.generate("s", "u")
    assert "AIza" not in str(info.value)
    assert str(info.value) == (
        "RuntimeError: 503 UNAVAILABLE: This model is currently experiencing high demand."
    )


def test_factory_picks_provider(monkeypatch):
    monkeypatch.setattr(gemini, "ChatGoogleGenerativeAI", lambda **kw: StubChat(**kw))
    assert isinstance(build_llm(make_settings()), FakeReviewLLM)
    llm = build_llm(make_settings(llm_provider="gemini", google_api_key="k", gemini_model="m"))
    assert isinstance(llm, gemini.GeminiReviewLLM)
    assert llm.model_name == "m"
