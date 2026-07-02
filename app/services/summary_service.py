"""Email thread summarization service.

This module orchestrates the email summarization workflow, including
retrieving emails, calling AI models, encrypting results, and caching.
"""

import json
from typing import Dict, Any

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Email, EmailSummary
from app.services.cache_service import cache_service
from app.services.encryption_service import encryption_service
from app.services.gemini_service import GeminiError, gemini_service

CACHE_TTL = 60 * 60  # 1h


class SummaryService:
    """Manages email summarization workflow.

    Handles email retrieval, AI-based summarization, encryption,
    storage, and caching of email thread summaries.

    Attributes:
        db: Async database session for persistence operations.
    """

    def __init__(self, db: AsyncSession):
        """Initialize the summary service.

        Args:
            db: AsyncSession for database operations.
        """
        self.db = db

    async def _load_emails_for_client(self, client_id: int):
        """Retrieve all emails for a specific client.

        Args:
            client_id: Client ID to load emails for.

        Returns:
            list: Email records ordered by sent_at timestamp.
        """
        q = select(Email).where(Email.client_id == client_id).order_by(Email.sent_at)
        result = await self.db.execute(q)
        emails = result.scalars().all()
        return emails

    def _build_prompt(self, emails) -> str:
        """Construct AI prompt from email thread.

        Args:
            emails: List of Email objects to summarize.

        Returns:
            str: Formatted prompt for the AI model.
        """
        parts = []
        for e in emails:
            parts.append(
                f"From: {e.sender}\nTo: {e.receiver}\nDate: {e.sent_at}\nSubject: {e.subject}\nBody: {e.body}\n---\n"
            )
        combined = "\n".join(parts)
        prompt = (
            "You are an assistant that extracts structured information from an email thread. "
            "Return a JSON object with keys: actors, concluded_discussions, open_action_items. "
            "Be concise.\n\n" + combined
        )
        return prompt

    async def generate_summary(self, client_id: int) -> Dict[str, Any]:
        """Generate a new summary for a client's emails.

        Retrieves emails, calls AI model, validates response, encrypts,
        stores in database, and caches the summary.

        Args:
            client_id: Client ID to generate summary for.

        Returns:
            dict: Decrypted summary content.

        Raises:
            ValueError: If no emails found for the client.
            GeminiError: If AI model call fails or returns invalid data.
        """
        try:
            emails = await self._load_emails_for_client(client_id)
            if not emails:
                logger.error("No emails found for client %s", client_id)
                raise ValueError("Empty email thread")

            logger.debug("Building prompt for client {} with {} emails", client_id, len(emails))
            prompt = self._build_prompt(emails)
            
            logger.debug("Calling gemini_service for client {}", client_id)
            resp = await gemini_service.call_gemini(prompt)
            logger.debug("Gemini response received for client {}: {}", client_id, list(resp.keys()))

            # Validate
            if not all(
                k in resp for k in ("actors", "concluded_discussions", "open_action_items")
            ):
                logger.error("Gemini response missing keys for client %s: %s", client_id, resp)
                raise GeminiError("Missing keys in Gemini response")

            payload = {
                "actors": resp["actors"],
                "concluded_discussions": resp["concluded_discussions"],
                "open_action_items": resp["open_action_items"],
            }

            logger.debug("Payload constructed for client {}: actors={}", client_id, payload["actors"])

            # Encrypt and store
            plaintext = json.dumps(payload).encode()
            encrypted = encryption_service.encrypt(plaintext)
            logger.debug("Payload encrypted for client {}", client_id)

            # Upsert EmailSummary
            q = select(EmailSummary).where(EmailSummary.client_id == client_id)
            r = await self.db.execute(q)
            existing = r.scalars().first()
            email_count = len(emails)
            
            if existing:
                logger.debug("Updating existing summary for client {}", client_id)
                existing.encrypted_summary = encrypted
                existing.email_count = email_count
                await self.db.flush()
                summary_obj = existing
            else:
                logger.debug("Creating new summary for client {}", client_id)
                summary_obj = EmailSummary(
                    client_id=client_id,
                    encrypted_summary=encrypted,
                    email_count=email_count,
                )
                self.db.add(summary_obj)
                await self.db.flush()

            logger.debug("Flushed database for client {}", client_id)

            # Update cache with plaintext JSON
            cache_key = f"summary:{client_id}"
            await cache_service.set(cache_key, payload, ttl=CACHE_TTL)
            logger.debug("Cache updated for client {}", client_id)

            await self.db.commit()
            logger.debug("Database committed for client {}", client_id)
            
            return payload
        except GeminiError as e:
            logger.exception("GeminiError while generating summary for client {}", client_id)
            raise
        except Exception as e:
            logger.exception("Unexpected error generating summary for client {}: {}", client_id, type(e).__name__)
            raise

    def _is_placeholder_summary(self, payload: dict) -> bool:
        """Detect placeholder or generic mock summaries that should be regenerated."""
        actors = payload.get("actors")
        if not isinstance(actors, list) or len(actors) == 0:
            return True
        generic = ["Accountant", "Client"]
        return actors == generic

    async def get_summary(self, client_id: int) -> Dict[str, Any]:
        """Retrieve summary for a client, generating if necessary.

        Attempts to load from cache first, then database, then generates new.

        Args:
            client_id: Client ID to get summary for.

        Returns:
            dict: Decrypted summary content.

        Raises:
            Exception: If decryption or retrieval fails.
        """
        try:
            logger.debug("Getting summary for client {}", client_id)
            
            cache_key = f"summary:{client_id}"
            cached = await cache_service.get(cache_key)
            if cached:
                logger.debug("Summary cache hit for client {}", client_id)
                return cached

            logger.debug("Summary cache miss for client {}, checking database", client_id)

            # Load from DB
            q = select(EmailSummary).where(EmailSummary.client_id == client_id)
            r = await self.db.execute(q)
            summary = r.scalars().first()
            if not summary:
                logger.debug("No summary in database for client {}, generating new", client_id)
                return await self.generate_summary(client_id)

            logger.debug("Summary found in database for client {}, decrypting", client_id)
            
            # decrypt
            try:
                plaintext = encryption_service.decrypt(summary.encrypted_summary).decode()
            except Exception as e:
                logger.exception("Decryption failed for client {}: {}", client_id, type(e).__name__)
                # Try to regenerate if decryption fails
                logger.info("Regenerating summary after decryption failure for client {}", client_id)
                return await self.generate_summary(client_id)

            payload = json.loads(plaintext)
            if self._is_placeholder_summary(payload):
                logger.debug("Placeholder summary detected; regenerating for client {}", client_id)
                return await self.generate_summary(client_id)

            logger.debug("Valid summary found for client {}, populating cache", client_id)
            # populate cache
            await cache_service.set(cache_key, payload, ttl=CACHE_TTL)
            return payload
        except Exception as e:
            logger.exception("Unexpected error in get_summary for client {}: {}", client_id, type(e).__name__)
            raise


async def get_summary_service(db: AsyncSession):
    """Factory function for dependency injection.

    Args:
        db: AsyncSession for dependency injection.

    Returns:
        SummaryService: Initialized service instance.
    """
    return SummaryService(db)
