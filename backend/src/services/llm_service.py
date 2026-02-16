"""
LLM service abstraction — thin wrapper around Anthropic Python SDK.
Isolates LLM dependency to a single module for easy mocking and swapping.
"""
import logging

from pydantic import BaseModel

from src.config import get_settings

logger = logging.getLogger(__name__)


class LLMResponse(BaseModel):
    """Response from the LLM service."""
    text: str
    input_tokens: int
    output_tokens: int


class LLMServiceError(Exception):
    """Raised when the LLM service encounters an error."""

    def __init__(self, message: str, retry_after: int | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class LLMService:
    """Thin wrapper around Anthropic AsyncAnthropic client."""

    def __init__(self):
        settings = get_settings()
        # Lazy import to avoid import errors when anthropic is not installed
        from anthropic import AsyncAnthropic
        self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        self._model = settings.anthropic_model

    async def generate(self, system_prompt: str, user_message: str) -> LLMResponse:
        """
        Send a structured prompt to the LLM and return the response.

        Args:
            system_prompt: System-level instructions (role, output format).
            user_message: User-level message with variable data.

        Returns:
            LLMResponse with text, input_tokens, output_tokens.

        Raises:
            LLMServiceError: If the API call fails.
        """
        try:
            response = await self._client.messages.create(
                model=self._model,
                max_tokens=2048,
                system=system_prompt,
                messages=[{"role": "user", "content": user_message}],
            )
            return LLMResponse(
                text=response.content[0].text,
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
            )
        except Exception as e:
            logger.error("LLM service error: %s", str(e))
            raise LLMServiceError(
                message=f"AI service unavailable: {str(e)}",
                retry_after=30,
            ) from e


# Singleton
_service: LLMService | None = None


def get_llm_service() -> LLMService:
    """Get or create singleton LLMService instance."""
    global _service
    if _service is None:
        _service = LLMService()
    return _service
