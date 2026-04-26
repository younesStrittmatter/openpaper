from __future__ import annotations

from typing import Literal, Protocol, TypedDict, runtime_checkable

SearchMode = Literal["simple", "smart"]


class BrainHit(TypedDict, total=False):
    """One search hit from the brain vault."""

    path: str
    score: float
    snippet: str


@runtime_checkable
class BrainBackend(Protocol):
    """Read and write markdown in a brain vault (Obsidian, future Logseq, etc.)."""

    def get_note(self, path: str) -> str:
        """Return note body. Raises FileNotFoundError when missing."""

    def put_note(self, path: str, content: str) -> None:
        """Create or replace a note at vault-relative path."""

    def append_to_note(self, path: str, content: str) -> None:
        """Append bytes to the end of a note (creates file if missing)."""

    def search(self, query: str, mode: SearchMode) -> list[BrainHit]:
        """Search the vault. ``smart`` may use richer queries when supported."""

    def list_dir(self, directory: str) -> list[str]:
        """List note paths under a vault-relative directory prefix."""

    def resolve_link(self, wikilink: str) -> str:
        """Turn ``[[Note]]`` or ``[[Note|alias]]`` into a vault-relative path."""
