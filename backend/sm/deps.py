from functools import lru_cache

from sm.crypto.envelope import EnvelopeCrypto
from sm.crypto.kms import LocalKmsProvider
from sm.settings import get_settings


@lru_cache
def get_kms() -> LocalKmsProvider:
    settings = get_settings()
    if settings.local_kek_base64:
        return LocalKmsProvider.from_base64(settings.local_kek_base64)
    # Deterministic fallback for local tests when env is unset — NOT for production.
    # 32 zero bytes only when debug / tests; still require explicit key in non-debug.
    if settings.debug:
        return LocalKmsProvider(b"\x00" * 32)
    raise RuntimeError(
        "SM_LOCAL_KEK_BASE64 is required. Generate with: "
        'python -c "import os,base64; print(base64.b64encode(os.urandom(32)).decode())"'
    )


def get_envelope_crypto() -> EnvelopeCrypto:
    return EnvelopeCrypto(get_kms())


def clear_kms_cache() -> None:
    get_kms.cache_clear()
