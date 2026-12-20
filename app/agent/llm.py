"""The LLM sits behind this small interface so the agent never depends on a vendor SDK.

Production uses GeminiReviewLLM (app/agent/gemini.py); tests and offline runs use
FakeReviewLLM (app/agent/fake.py). Both return the model's raw text, which the agent's
validate step parses and checks.
"""

from typing import Protocol


class LLMUnavailableError(RuntimeError):
    """The provider could not be reached or refused the request (timeout, 5xx, quota)."""


class ReviewLLM(Protocol):
    model_name: str

    def generate(self, system_prompt: str, user_prompt: str) -> str: ...
