from __future__ import annotations

import logging
import os
import uuid
from app.openpaper_brain.env import obsidian_brain_from_env
from app.openpaper_sync.marks_to_vault import MarkContext, append_mark

logger = logging.getLogger(__name__)


def sync_user_highlight_to_vault(
    *,
    paper_title: str | None,
    paper_file_url: str | None,
    raw_text: str,
    page_number: int | None,
    highlight_id: uuid.UUID,
) -> None:
    """Best effort sync of one user highlight into the Obsidian review sidecar."""

    brain = obsidian_brain_from_env()
    if brain is None:
        return
    try:
        title = paper_title or "Untitled paper"
        doc_hint = paper_file_url or "./paper.pdf"
        provider = os.environ.get("OPENPAPER_MARK_PROVIDER", "anthropic")
        model = os.environ.get("LLM_MODEL", "claude-sonnet-4-6")
        ctx = MarkContext(
            paper_title=title,
            doc_path_hint=doc_hint,
            provider=provider,
            model=model,
        )
        append_mark(
            brain,
            ctx,
            quote=raw_text,
            user_note="",
            page_number=page_number,
        )
    except Exception:
        logger.exception("vault sync failed for highlight %s", highlight_id)
    finally:
        brain.close()
