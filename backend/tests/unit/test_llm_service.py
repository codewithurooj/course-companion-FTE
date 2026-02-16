"""
Unit tests for LLM service abstraction.
TDD RED phase: Tests must FAIL before implementation.
All tests mock the Anthropic client — zero real API calls.
"""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.services.llm_service import LLMService, LLMResponse, LLMServiceError


class TestLLMService:
    """Unit tests for the LLM service wrapper."""

    @pytest.mark.asyncio
    async def test_generate_returns_llm_response(self):
        """Successful generate returns LLMResponse with text and tokens."""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text='{"result": "test"}')]
        mock_response.usage = MagicMock(input_tokens=100, output_tokens=50)

        with patch("src.services.llm_service.LLMService.__init__", return_value=None):
            service = LLMService.__new__(LLMService)
            service._client = AsyncMock()
            service._client.messages.create = AsyncMock(return_value=mock_response)
            service._model = "test-model"

            result = await service.generate("system prompt", "user message")

            assert isinstance(result, LLMResponse)
            assert result.text == '{"result": "test"}'
            assert result.input_tokens == 100
            assert result.output_tokens == 50

    @pytest.mark.asyncio
    async def test_api_error_raises_llm_service_error(self):
        """API errors are wrapped as LLMServiceError."""
        with patch("src.services.llm_service.LLMService.__init__", return_value=None):
            service = LLMService.__new__(LLMService)
            service._client = AsyncMock()
            service._client.messages.create = AsyncMock(
                side_effect=Exception("API connection failed")
            )
            service._model = "test-model"

            with pytest.raises(LLMServiceError, match="AI service unavailable"):
                await service.generate("system prompt", "user message")

    @pytest.mark.asyncio
    async def test_error_includes_retry_after(self):
        """LLMServiceError includes retry_after hint."""
        with patch("src.services.llm_service.LLMService.__init__", return_value=None):
            service = LLMService.__new__(LLMService)
            service._client = AsyncMock()
            service._client.messages.create = AsyncMock(
                side_effect=Exception("Rate limited")
            )
            service._model = "test-model"

            with pytest.raises(LLMServiceError) as exc_info:
                await service.generate("system", "user")
            assert exc_info.value.retry_after == 30
