"""Symmetric encryption service using Fernet from cryptography library.

This module provides encryption/decryption functionality for storing sensitive
data (like email summaries) in the database with at-rest data protection.
"""

from cryptography.fernet import Fernet, InvalidToken
from app.core.config import settings
from loguru import logger


class EncryptionService:
    """Handles symmetric encryption and decryption of data.

    This service uses Fernet (symmetric encryption) to securely store
    and retrieve encrypted data from the database.

    Attributes:
        _fernet: Fernet cipher initialized with the configured key.
    """

    def __init__(self, key: str):
        """Initialize the encryption service.

        Args:
            key: Base64-encoded Fernet key for encryption/decryption.
        """
        self._fernet = Fernet(key.encode())

    def encrypt(self, plaintext: bytes) -> str:
        """Encrypt plaintext data.

        Args:
            plaintext: Raw bytes to encrypt.

        Returns:
            str: Base64-encoded encrypted token (ciphertext).

        Raises:
            Exception: If encryption fails.
        """
        try:
            token = self._fernet.encrypt(plaintext)
            return token.decode()
        except Exception as e:
            logger.exception("Encryption failed")
            raise

    def decrypt(self, token: str) -> bytes:
        """Decrypt encrypted data.

        Args:
            token: Encrypted token string (output from encrypt()).

        Returns:
            bytes: Decrypted plaintext data.

        Raises:
            InvalidToken: If the token is malformed or tampered.
            Exception: If decryption fails.
        """
        try:
            return self._fernet.decrypt(token.encode())
        except InvalidToken:
            logger.exception("Invalid encryption token")
            raise
        except Exception:
            logger.exception("Decryption failed")
            raise


encryption_service = EncryptionService(settings.FERNET_KEY)
