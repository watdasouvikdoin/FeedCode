from app.agent.fake import FakeReviewLLM
from app.agent.graph import ReviewAgent
from app.agent.llm import ReviewLLM
from app.core.config import Settings


def build_llm(settings: Settings) -> ReviewLLM:
    if settings.llm_provider == "gemini":
        from app.agent.gemini import GeminiReviewLLM  # imported lazily: heavy SDK

        if settings.google_api_key is None:  # also enforced by Settings validation
            raise ValueError("GOOGLE_API_KEY is required when LLM_PROVIDER=gemini")
        return GeminiReviewLLM(
            api_key=settings.google_api_key.get_secret_value(),
            model=settings.gemini_model,
            timeout=settings.llm_timeout_seconds,
        )
    return FakeReviewLLM()


def build_review_agent(settings: Settings) -> ReviewAgent:
    return ReviewAgent(build_llm(settings), chunk_max_lines=settings.chunk_max_lines)
