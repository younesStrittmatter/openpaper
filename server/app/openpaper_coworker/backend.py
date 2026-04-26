from __future__ import annotations

from typing import Any, AsyncIterator, Protocol, TypedDict, runtime_checkable


class CoworkerMessage(TypedDict, total=False):
    role: str
    content: str | list[dict[str, Any]]


@runtime_checkable
class Coworker(Protocol):
    """Abstract coworker for chat, streaming, vision, and tool use."""

    def chat(self, messages: list[CoworkerMessage]) -> str: ...

    def stream(self, messages: list[CoworkerMessage]) -> AsyncIterator[str]: ...

    def vision(
        self,
        messages: list[CoworkerMessage],
        images_b64: list[tuple[str, str]],
    ) -> str:
        """``images_b64`` entries are ``(media_type, base64_data)``."""

    def tool_call(
        self,
        messages: list[CoworkerMessage],
        tool_name: str,
        tool_input_schema: dict[str, Any],
        tool_input: dict[str, Any],
    ) -> dict[str, Any]:
        """One assistant round trip that invokes a single tool."""
