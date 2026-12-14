"""OCR client initialization.

Recognition helpers are not implemented yet; the client is created eagerly at
startup so that a missing API key fails fast, as in the original script.
"""

from __future__ import annotations

from .config import Config


def create_mistral_client(config: Config):
    """Return a Mistral client when OCR_PROVIDER=mistral, otherwise None."""
    if config.ocr_provider != "mistral":
        return None
    if not config.mistral_api_key:
        raise RuntimeError("MISTRAL_API_KEY не установлен, а OCR_PROVIDER=mistral")
    try:
        from mistralai import Mistral
    except ImportError as exc:  # pragma: no cover - optional at runtime
        raise RuntimeError(
            "Пакет mistralai не установлен (pip install -r requirements.txt)"
        ) from exc
    return Mistral(api_key=config.mistral_api_key)
