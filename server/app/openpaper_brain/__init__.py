"""Vault backends for syncing Open Paper marks into a second brain."""

from app.openpaper_brain.backend import BrainBackend, BrainHit, SearchMode
from app.openpaper_brain.obsidian import ObsidianBrain

__all__ = [
    "BrainBackend",
    "BrainHit",
    "SearchMode",
    "ObsidianBrain",
]
