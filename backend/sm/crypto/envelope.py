"""Envelope encryption: per-value DEK wrapped by firm KEK via KmsProvider."""

from __future__ import annotations

import os
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from sm.crypto.kms import KmsProvider


@dataclass(frozen=True)
class EncryptedPayload:
    ciphertext: bytes
    wrapped_dek: bytes
    nonce: bytes


class EnvelopeCrypto:
    def __init__(self, kms: KmsProvider) -> None:
        self._kms = kms

    def encrypt(self, *, firm_id: str, plaintext: bytes) -> EncryptedPayload:
        dek = AESGCM.generate_key(bit_length=256)
        nonce = os.urandom(12)
        ciphertext = AESGCM(dek).encrypt(nonce, plaintext, firm_id.encode("utf-8"))
        wrapped = self._kms.wrap_key(firm_id=firm_id, plaintext_key=dek)
        return EncryptedPayload(ciphertext=ciphertext, wrapped_dek=wrapped, nonce=nonce)

    def decrypt(
        self,
        *,
        firm_id: str,
        ciphertext: bytes,
        wrapped_dek: bytes,
        nonce: bytes,
    ) -> bytes:
        dek = self._kms.unwrap_key(firm_id=firm_id, wrapped_key=wrapped_dek)
        return AESGCM(dek).decrypt(nonce, ciphertext, firm_id.encode("utf-8"))
