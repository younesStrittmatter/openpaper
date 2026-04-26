from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.openpaper_brain.backend import BrainBackend


def _slugify(title: str, max_len: int = 80) -> str:
    base = title.strip().lower() if title.strip() else "untitled"
    base = re.sub(r"[^\w\s-]", "", base, flags=re.ASCII)
    base = re.sub(r"[-\s]+", "-", base).strip("-")
    return (base or "untitled")[:max_len]


def _next_mark_index(body: str) -> int:
    found = re.findall(r"(?m)^### m(\d+)\b", body)
    if not found:
        return 1
    return max(int(x) for x in found) + 1


def _ensure_review_shell(
    *,
    doc_title: str,
    doc_path_hint: str,
    provider: str,
    model: str,
) -> str:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return (
        "---\n"
        "audience: ai\n"
        "schema: review-notes\n"
        f"doc_path: {doc_path_hint}\n"
        f"provider: {provider}\n"
        f"model: {model}\n"
        f"updated: {today}\n"
        "---\n\n"
        f"# Review notes: {doc_title}\n\n"
        "## Marks\n\n"
        "## Derived\n\n"
        "_Auto generated content may appear below this line._\n"
    )


def _insert_mark_under_marks(body: str, block: str) -> str:
    if "## Marks" not in body:
        body = body.rstrip() + "\n\n## Marks\n\n"
    if "## Derived" in body:
        before, after = body.split("## Derived", 1)
        return f"{before.rstrip()}\n{block}\n\n## Derived{after}"
    return f"{body.rstrip()}\n{block}\n"


@dataclass(frozen=True)
class MarkContext:
    paper_title: str
    doc_path_hint: str
    provider: str
    model: str


def review_note_rel_path(paper_title: str) -> str:
    prefix = os.environ.get(
        "OPENPAPER_VAULT_REVIEW_PREFIX", "projects/openpaper/reviews"
    ).strip("/")
    return f"{prefix}/{_slugify(paper_title)}.review.md"


def append_mark(
    brain: BrainBackend,
    ctx: MarkContext,
    *,
    quote: str,
    user_note: str,
    page_number: int | None,
) -> str:
    """Append one highlight mark to the sidecar review note. Returns vault-relative path."""

    path = review_note_rel_path(ctx.paper_title)
    try:
        body = brain.get_note(path)
    except FileNotFoundError:
        body = _ensure_review_shell(
            doc_title=ctx.paper_title,
            doc_path_hint=ctx.doc_path_hint,
            provider=ctx.provider,
            model=ctx.model,
        )

    idx = _next_mark_index(body)
    page_part = f"PDF p. {page_number}" if page_number is not None else "PDF page unknown"
    header = f"m{idx}"
    quote_lines = quote.strip().splitlines() or [""]
    quoted = "\n".join(f"> {line}" if line else ">" for line in quote_lines)
    note_block = f"\n{user_note.strip()}\n" if user_note.strip() else "\n"
    block = (
        f"### {header}  ({page_part})\n\n"
        f"{quoted}\n"
        f"{note_block}"
    )
    new_body = _insert_mark_under_marks(body, block)
    brain.put_note(path, new_body)
    return path
