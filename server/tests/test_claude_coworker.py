from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import anthropic
import pytest

from app.openpaper_coworker.claude import ClaudeCoworker


def test_chat_returns_text() -> None:
    msg = MagicMock()
    msg.content = [MagicMock(type="text", text="hi there")]

    client = MagicMock()
    client.messages.create.return_value = msg

    cw = ClaudeCoworker(client=client)
    out = cw.chat([{"role": "user", "content": "yo"}])
    assert out == "hi there"
    client.messages.create.assert_called_once()


@pytest.mark.asyncio
async def test_stream_yields_chunks() -> None:
    class _Stream:
        async def __aenter__(self) -> "_Stream":
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        @property
        def text_stream(self):  # noqa: ANN201
            async def gen() -> Any:
                yield "a"
                yield "b"

            return gen()

    async_client = MagicMock()
    async_client.messages.stream.return_value = _Stream()

    cw = ClaudeCoworker(client=MagicMock(), async_client=async_client)
    parts: list[str] = []
    async for chunk in cw.stream([{"role": "user", "content": "x"}]):
        parts.append(chunk)
    assert parts == ["a", "b"]
