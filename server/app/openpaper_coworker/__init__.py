"""LLM coworkers behind a single interface."""

from app.openpaper_coworker.backend import Coworker, CoworkerMessage
from app.openpaper_coworker.claude import ClaudeCoworker

__all__ = ["Coworker", "CoworkerMessage", "ClaudeCoworker"]
