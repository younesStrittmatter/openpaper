from __future__ import annotations

import httpx
import pytest
import respx

from app.openpaper_brain.obsidian import ObsidianBrain


@pytest.fixture
def brain() -> ObsidianBrain:
    b = ObsidianBrain(
        base_url="https://127.0.0.1:27124",
        api_token="test-token",
        verify_tls=False,
    )
    yield b
    b.close()


@respx.mock
def test_get_note_404_raises(brain: ObsidianBrain) -> None:
    respx.get("https://127.0.0.1:27124/vault/note.md").mock(
        return_value=httpx.Response(404)
    )
    with pytest.raises(FileNotFoundError):
        brain.get_note("note.md")


@respx.mock
def test_get_put_roundtrip(brain: ObsidianBrain) -> None:
    respx.get("https://127.0.0.1:27124/vault/x.md").mock(
        return_value=httpx.Response(200, text="hello")
    )
    assert brain.get_note("x.md") == "hello"

    route = respx.put("https://127.0.0.1:27124/vault/y.md").mock(
        return_value=httpx.Response(204)
    )
    brain.put_note("y.md", "body")
    assert route.called


@respx.mock
def test_search_simple(brain: ObsidianBrain) -> None:
    respx.post(url__regex=r".*/search/simple/.*").mock(
        return_value=httpx.Response(200, json=["a.md", "b.md"])
    )
    hits = brain.search("q", "simple")
    assert [h["path"] for h in hits] == ["a.md", "b.md"]


@respx.mock
def test_resolve_link() -> None:
    b = ObsidianBrain(
        base_url="https://127.0.0.1:27124",
        api_token="t",
        verify_tls=False,
    )
    try:
        assert b.resolve_link("[[Foo|bar]]") == "Foo.md"
    finally:
        b.close()
