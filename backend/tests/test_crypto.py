from sm.crypto.envelope import EnvelopeCrypto
from sm.crypto.kms import LocalKmsProvider


def test_envelope_round_trip():
    kms = LocalKmsProvider(b"k" * 32)
    crypto = EnvelopeCrypto(kms)
    firm_id = "firm-1"
    plaintext = b"super-secret-value"

    payload = crypto.encrypt(firm_id=firm_id, plaintext=plaintext)
    assert payload.ciphertext != plaintext
    assert len(payload.nonce) == 12

    out = crypto.decrypt(
        firm_id=firm_id,
        ciphertext=payload.ciphertext,
        wrapped_dek=payload.wrapped_dek,
        nonce=payload.nonce,
    )
    assert out == plaintext


def test_envelope_wrong_firm_fails():
    kms = LocalKmsProvider(b"k" * 32)
    crypto = EnvelopeCrypto(kms)
    payload = crypto.encrypt(firm_id="a", plaintext=b"x")
    try:
        crypto.decrypt(
            firm_id="b",
            ciphertext=payload.ciphertext,
            wrapped_dek=payload.wrapped_dek,
            nonce=payload.nonce,
        )
        raised = False
    except Exception:
        raised = True
    assert raised


def test_local_kms_wrap_unwrap():
    kms, b64 = LocalKmsProvider.generate()
    assert len(b64) > 0
    dek = b"d" * 32
    wrapped = kms.wrap_key(firm_id="f1", plaintext_key=dek)
    assert kms.unwrap_key(firm_id="f1", wrapped_key=wrapped) == dek
