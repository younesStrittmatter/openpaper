from __future__ import annotations

from app.openpaper_brain.backend import BrainHit, SearchMode
from app.openpaper_sync.marks_to_vault import MarkContext, append_mark, review_note_rel_path


class DictBrain:
    """In-memory BrainBackend for unit tests."""

    def __init__(self) -> None:
        self.files: dict[str, str] = {}

    def get_note(self, path: str) -> str:
        if path not in self.files:
            raise FileNotFoundError(path)
        return self.files[path]

    def put_note(self, path: str, content: str) -> None:
        self.files[path] = content

    def append_to_note(self, path: str, content: str) -> None:
        cur = self.files.get(path, "")
        self.files[path] = cur + content

    def search(self, query: str, mode: SearchMode) -> list[BrainHit]:
        _ = (query, mode)
        return []

    def list_dir(self, directory: str) -> list[str]:
        _ = directory
        return []

    def resolve_link(self, wikilink: str) -> str:
        return wikilink.strip("[] ").split("|")[0] + ".md"


def test_review_note_rel_path_slug() -> None:
    p = review_note_rel_path("Hello: World!")
    assert p.startswith("projects/openpaper/reviews/")
    assert p.endswith(".review.md")


def test_append_mark_creates_shell_and_m1() -> None:
    brain = DictBrain()
    ctx = MarkContext(
        paper_title="Sample Paper",
        doc_path_hint="./sample.pdf",
        provider="anthropic",
        model="claude-test",
    )
    path = append_mark(
        brain,
        ctx,
        quote="first quote",
        user_note="note one",
        page_number=3,
    )
    body = brain.files[path]
    assert "## Marks" in body
    assert "### m1" in body
    assert "PDF p. 3" in body
    assert "> first quote" in body
    assert "note one" in body


def test_append_mark_increments_index() -> None:
    brain = DictBrain()
    ctx = MarkContext(
        paper_title="Another",
        doc_path_hint="./a.pdf",
        provider="anthropic",
        model="claude-test",
    )
    append_mark(brain, ctx, quote="a", user_note="", page_number=1)
    append_mark(brain, ctx, quote="b", user_note="", page_number=2)
    body = brain.files[review_note_rel_path("Another")]
    assert "### m1" in body
    assert "### m2" in body
