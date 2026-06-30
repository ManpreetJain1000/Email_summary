"""Unit tests for the Gemini AI service.

This module tests mock response generation when no API key is configured.
"""

import asyncio
import pytest
from app.services.gemini_service import GeminiService


@pytest.mark.asyncio
async def test_gemini_mock_response():
    """Test that mock response is returned when no API key is configured.

    Verifies that the service returns a deterministic mock summary
    containing expected keys for development and testing.
    """
    svc = GeminiService(api_key=None, model="test-model")
    resp = await svc.call_gemini("hello world")
    assert (
        "actors" in resp
        and "concluded_discussions" in resp
        and "open_action_items" in resp
    )
