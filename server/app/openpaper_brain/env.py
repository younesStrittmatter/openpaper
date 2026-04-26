from __future__ import annotations

import os

from app.openpaper_brain.obsidian import ObsidianBrain


def obsidian_brain_from_env() -> ObsidianBrain | None:
    """Build ObsidianBrain when ``BRAIN_API_TOKEN`` is set, else ``None``."""

    token = os.environ.get("BRAIN_API_TOKEN", "").strip()
    if not token:
        return None
    base = os.environ.get("BRAIN_BASE_URL", "https://127.0.0.1:27124").rstrip("/")
    verify = os.environ.get("BRAIN_TLS_VERIFY", "").lower() in ("1", "true", "yes")
    return ObsidianBrain(base_url=base, api_token=token, verify_tls=verify)
