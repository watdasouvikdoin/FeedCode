"""Real ReviewLLM backed by Google Gemini through LangChain. Never used in CI."""

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.agent.llm import LLMUnavailableError


class GeminiReviewLLM:
    def __init__(self, api_key: str, model: str, timeout: float = 60.0):
        self.model_name = model
        self._chat = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=0,
            timeout=timeout,
            max_retries=2,  # SDK-level retries for transient 429/5xx
            response_mime_type="application/json",  # ask Gemini for JSON-only output
        )

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        try:
            message = self._chat.invoke(
                [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
            )
        except Exception as exc:  # network, auth, quota, safety block: all mean "no answer"
            raise LLMUnavailableError(f"{type(exc).__name__}") from exc
        content = message.content
        if isinstance(content, list):  # some models return a list of content parts
            content = "".join(
                part.get("text", "") if isinstance(part, dict) else str(part) for part in content
            )
        return str(content)
