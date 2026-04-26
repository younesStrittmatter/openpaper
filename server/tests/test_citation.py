from __future__ import annotations

import httpx
import pytest
import respx

from app.openpaper_sync import citation


@respx.mock
def test_check_not_found() -> None:
    respx.get("https://api.semanticscholar.org/graph/v1/paper/search").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    respx.get(url__regex=r"https://api\.crossref\.org/works/.*").mock(
        return_value=httpx.Response(404)
    )
    r = citation.check("totally unknown xyzabc")
    assert r.level == "not_found"


@respx.mock
def test_check_semantic_scholar_match_year() -> None:
    respx.get("https://api.semanticscholar.org/graph/v1/paper/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": [
                    {
                        "title": "Attention Is All You Need",
                        "year": 2017,
                        "authors": [{"name": "Ashish Vaswani"}],
                    }
                ]
            },
        )
    )
    r = citation.check(
        "attention is all you need",
        claimed_title="Attention Is All You Need",
        claimed_year=2017,
        claimed_authors=["Ashish Vaswani"],
    )
    assert r.level == "match"
    assert r.confidence >= 0.9
