"""Unit tests for the encryption service.

This module tests symmetric encryption and decryption roundtrip functionality.
"""

import pytest
from app.services.encryption_service import EncryptionService
from cryptography.fernet import Fernet


def test_encrypt_decrypt_roundtrip():
    """Test that encryption and decryption produce the original data.

    Verifies that plaintext can be encrypted and then decrypted back to
    the original value.
    """
    key = Fernet.generate_key().decode()
    svc = EncryptionService(key)
    plaintext = b'{"foo": "bar"}'
    token = svc.encrypt(plaintext)
    assert isinstance(token, str)
    out = svc.decrypt(token)
    assert out == plaintext
