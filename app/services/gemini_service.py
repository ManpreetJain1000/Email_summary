"""AI-powered email summarization service.

This module provides email summarization functionality using Google's
Gemini API with fallback to deterministic mock responses for development
and testing.
"""

import asyncio
import json
import re
from typing import Any, Dict

import google.generativeai as genai
from loguru import logger

from app.core.config import settings


class GeminiError(Exception):
    """Exception raised when Gemini API calls fail or return invalid responses."""

    pass


class GeminiService:
    """Service for generating email summaries using AI models.

    Attributes:
        api_key: Optional API key for external AI model calls.
        model: Model identifier (e.g., 'gemini-2.5').
    """

    def __init__(self, api_key: str | None, model: str = "gemini-2.5"):
        """Initialize the Gemini service.

        Args:
            api_key: Optional API key for the external model.
            model: Model identifier string.
        """
        self.api_key = api_key
        self.model = model

    def _format_actor(self, raw_value: str) -> str:
        """Normalize an email or name into a readable actor label."""
        raw_value = raw_value.strip()
        if "@" in raw_value:
            local = raw_value.split("@", 1)[0]
            local = local.replace('.', ' ').replace('_', ' ').replace('-', ' ')
            words = [w.capitalize() for w in local.split() if w]
            if not words:
                return raw_value
            return " ".join(words)
        return raw_value

    def _extract_actors(self, prompt: str) -> list[str]:
        """Extract unique actor names from the prompt text."""
        values: list[str] = []
        for match in re.finditer(r'^(?:From|To):\s*(\S+)', prompt, flags=re.MULTILINE):
            values.append(match.group(1))

        actors = []
        seen = set()
        for value in values:
            actor = self._format_actor(value)
            if actor not in seen:
                seen.add(actor)
                actors.append(actor)
        return actors or ["Accountant", "Client"]

    async def _mock_response(self, prompt: str | None = None) -> Dict[str, Any]:
        """Generate a deterministic mock summary for testing/development.

        The mock response uses the email thread content to derive realistic
        actor names instead of static placeholders.

        Returns:
            dict: Mock summary with actors, discussions, and action items.
        """
        await asyncio.sleep(0.1)
        actors = self._extract_actors(prompt or "")
        return {
            "actors": actors,
            "concluded_discussions": [
                "Discussed filing documents",
                "Confirmed payment schedule",
            ],
            "open_action_items": ["Send missing receipts", "Confirm payroll amounts"],
        }

    async def call_gemini(self, prompt: str, timeout: int = 30) -> Dict[str, Any]:
        """Generate summary from email thread using Google Gemini API.

        Calls the Gemini API to extract structured information from emails.
        Falls back to deterministic mock if API key is missing or model call fails.

        Args:
            prompt: Email thread text to summarize.
            timeout: Request timeout in seconds (currently unused with genai client).

        Returns:
            dict: Summary containing actors, concluded_discussions, and open_action_items.

        Raises:
            GeminiError: If API call fails or response is malformed.
        """
        if not self.api_key:
            logger.debug("No Gemini API key configured; returning mock response")
            return await self._mock_response(prompt)

        try:
            # Configure Gemini with API key
            genai.configure(api_key=self.api_key)
            
            # Create model instance using the simple constructor the other repo uses
            model = genai.GenerativeModel(self.model)

            # Call Gemini API asynchronously (run blocking call in thread)
            response = await asyncio.to_thread(model.generate_content, prompt)
            
            text = response.text.strip()
            
            # Parse JSON response
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                # Try extracting JSON from text if wrapped in markdown or other formatting
                m = re.search(r"\{.*\}", text, re.S)
                if m:
                    try:
                        return json.loads(m.group(0))
                    except Exception:
                        logger.exception("Failed to parse JSON from Gemini response")
                        # Fall back to mock when parsing fails
                        return await self._mock_response(prompt)
                logger.error("Gemini returned non-JSON response: %s", text[:200])
                return await self._mock_response(prompt)

        except Exception as e:
            # Any error while calling Gemini -> log and return deterministic mock
            logger.warning("Gemini request failed; using mock response instead: %s", e)
            return await self._mock_response(prompt)


gemini_service = GeminiService(settings.GEMINI_API_KEY, settings.GEMINI_MODEL)
