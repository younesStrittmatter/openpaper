from __future__ import annotations

import os
from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.openpaper_brain.backend import BrainBackend
    from app.openpaper_coworker.backend import Coworker, CoworkerMessage


def _learn_note_path() -> str:
    return os.environ.get("OPENPAPER_LEARN_NOTE_PATH", "me/reviewing.md").lstrip("/")


def distill_patterns(
    coworker: Coworker,
    *,
    marks_excerpt: str,
    doc_label: str,
) -> str:
    """Ask the coworker for a short bullet list of review patterns."""

    prompt = (
        "You read highlight marks from one document. "
        "Reply with 3 to 6 markdown bullets. Each bullet is one pattern: "
        "writing habits the reader flagged, recurring worries, or citation habits. "
        "Stay concrete. No preamble.\n\n"
        f"Document: {doc_label}\n\nMarks:\n{marks_excerpt}"
    )
    messages: list[CoworkerMessage] = [{"role": "user", "content": prompt}]
    return coworker.chat(messages)


def append_learned(
    brain: BrainBackend,
    *,
    doc_label: str,
    bullets_markdown: str,
    when: date | None = None,
) -> str:
    """Append distilled bullets to the learning note with an HTML comment marker."""

    day = (when or date.today()).isoformat()
    path = _learn_note_path()
    block = (
        f"\n\n<!-- learned {day} from {doc_label} -->\n"
        f"{bullets_markdown.strip()}\n"
    )
    brain.append_to_note(path, block)
    return path


def distill_and_append(
    coworker: Coworker,
    brain: BrainBackend,
    *,
    marks_excerpt: str,
    doc_label: str,
) -> tuple[str, str]:
    """Run ``distill_patterns`` then ``append_learned``. Returns ``(bullets, path)``."""

    bullets = distill_patterns(coworker, marks_excerpt=marks_excerpt, doc_label=doc_label)
    path = append_learned(brain, doc_label=doc_label, bullets_markdown=bullets)
    return bullets, path
