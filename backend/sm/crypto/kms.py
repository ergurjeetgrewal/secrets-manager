"""Operator-held KEK providers. LocalKms for dev/self-host; AWS/Vault later."""

from __future__ import annotations

import base64
import hashlib
import os
from typing import Protocol, runtime_checkable

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


@runtime_checkable
class KmsProvider(Protocol):
    def wrap_key(self, *, firm_id: str, plaintext_key: bytes) -> bytes:
        """Encrypt a DEK under the firm's KEK."""

    def unwrap_key(self, *, firm_id: str, wrapped_key: bytes) -> bytes:
        """Decrypt a DEK with the firm's KEK."""


class LocalKmsProvider:
    """
    Dev/self-host KMS: one operator-configured master KEK, with per-firm
    derived KEKs via HKDF-like SHA-256(master || firm_id).
    """

    def __init__(self, master_kek: bytes) -> None:
        if len(master_kek) != 32:
            raise ValueError("LocalKmsProvider master KEK must be 32 bytes")
        self._master = master_kek

    @classmethod
    def from_base64(cls, value: str) -> LocalKmsProvider:
        raw = base64.b64decode(value)
        return cls(raw)

    @classmethod
    def generate(cls) -> tuple[LocalKmsProvider, str]:
        key = os.urandom(32)
        return cls(key), base64.b64encode(key).decode("ascii")

    def _firm_kek(self, firm_id: str) -> bytes:
        return hashlib.sha256(self._master + firm_id.encode("utf-8")).digest()

    def wrap_key(self, *, firm_id: str, plaintext_key: bytes) -> bytes:
        kek = self._firm_kek(firm_id)
        nonce = os.urandom(12)
        ct = AESGCM(kek).encrypt(nonce, plaintext_key, firm_id.encode("utf-8"))
        return nonce + ct

    def unwrap_key(self, *, firm_id: str, wrapped_key: bytes) -> bytes:
        if len(wrapped_key) < 13:
            raise ValueError("wrapped_key too short")
        nonce, ct = wrapped_key[:12], wrapped_key[12:]
        kek = self._firm_kek(firm_id)
        return AESGCM(kek).decrypt(nonce, ct, firm_id.encode("utf-8"))
