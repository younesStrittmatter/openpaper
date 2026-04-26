from __future__ import annotations

import json
import os
from typing import Any, AsyncIterator

import anthropic

from app.openpaper_coworker.backend import CoworkerMessage


def _default_model() -> str:
    return os.environ.get("LLM_MODEL", "claude-sonnet-4-6")


class ClaudeCoworker:
    """Coworker backed by the Anthropic Messages API."""

    def __init__(
        self,
        *,
        client: anthropic.Anthropic | None = None,
        async_client: anthropic.AsyncAnthropic | None = None,
    ) -> None:
        key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        self._client = client or anthropic.Anthropic(api_key=key or None)
        self._async_client = async_client or anthropic.AsyncAnthropic(api_key=key or None)
        self._model = _default_model()

    def chat(self, messages: list[CoworkerMessage]) -> str:
        params = self._to_api_params(messages)
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            messages=params["messages"],
        )
        return self._text_from_message(msg)

    async def stream(self, messages: list[CoworkerMessage]) -> AsyncIterator[str]:
        params = self._to_api_params(messages)
        async with self._async_client.messages.stream(
            model=self._model,
            max_tokens=4096,
            messages=params["messages"],
        ) as stream:
            async for text in stream.text_stream:
                yield text

    def vision(
        self,
        messages: list[CoworkerMessage],
        images_b64: list[tuple[str, str]],
    ) -> str:
        blocks: list[dict[str, Any]] = []
        for media_type, data in images_b64:
            blocks.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": data,
                    },
                }
            )
        last = messages[-1] if messages else {"role": "user", "content": ""}
        user_text = last.get("content", "")
        if isinstance(user_text, list):
            user_text = json.dumps(user_text)
        blocks.append({"type": "text", "text": str(user_text)})
        prior = self._to_api_params(messages[:-1]) if messages else {"messages": []}
        vision_messages = [
            *prior["messages"],
            {"role": "user", "content": blocks},
        ]
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            messages=vision_messages,
        )
        return self._text_from_message(msg)

    def tool_call(
        self,
        messages: list[CoworkerMessage],
        tool_name: str,
        tool_input_schema: dict[str, Any],
        tool_input: dict[str, Any],
    ) -> dict[str, Any]:
        tool = {
            "name": tool_name,
            "description": tool_input_schema.get("description", tool_name),
            "input_schema": tool_input_schema.get(
                "input_schema", {"type": "object", "properties": {}, "required": []}
            ),
        }
        params = self._to_api_params(messages)
        first = self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            messages=params["messages"],
            tools=[tool],
        )
        tool_use_id = ""
        for block in first.content:
            if block.type == "tool_use" and block.name == tool_name:
                tool_use_id = block.id
                break
        if not tool_use_id:
            return {"error": "model did not return a tool_use block"}
        follow = self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            messages=[
                *params["messages"],
                {"role": "assistant", "content": first.content},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": tool_use_id,
                            "content": json.dumps(tool_input),
                        }
                    ],
                },
            ],
            tools=[tool],
        )
        return {"assistant": self._text_from_message(follow), "tool_use_id": tool_use_id}

    def _to_api_params(
        self, messages: list[CoworkerMessage]
    ) -> dict[str, list[dict[str, Any]]]:
        out: list[dict[str, Any]] = []
        for m in messages:
            role = m.get("role", "user")
            content = m.get("content", "")
            if role not in ("user", "assistant"):
                role = "user"
            if isinstance(content, list):
                out.append({"role": role, "content": content})
            else:
                out.append({"role": role, "content": str(content)})
        return {"messages": out}

    def _text_from_message(self, msg: anthropic.types.Message) -> str:
        parts: list[str] = []
        for block in msg.content:
            if block.type == "text":
                parts.append(block.text)
        return "".join(parts).strip()
