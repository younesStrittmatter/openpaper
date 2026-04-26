from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from typing import Any, Literal
from urllib.parse import quote

import httpx

logger = logging.getLogger(__name__)

MatchLevel = Literal["match", "partial", "mismatch", "not_found"]


@dataclass(frozen=True)
class CitationCheckResult:
    level: MatchLevel
    confidence: float
    source: str
    metadata: dict[str, Any]


def _norm(s: str | None) -> str:
    if not s:
        return ""
    return re.sub(r"\s+", " ", s).strip().lower()


def _semantic_scholar_lookup(query: str) -> dict[str, Any] | None:
    key = os.environ.get("SEMANTIC_SCHOLAR_API_KEY", "").strip()
    headers = {"x-api-key": key} if key else {}
    url = "https://api.semanticscholar.org/graph/v1/paper/search"
    params = {"query": query, "limit": 1, "fields": "title,year,authors"}
    try:
        with httpx.Client(timeout=20.0) as client:
            r = client.get(url, params=params, headers=headers)
            if r.status_code != 200:
                return None
            data = r.json()
            items = data.get("data") or []
            if not items:
                return None
            return items[0]
    except httpx.HTTPError as e:
        logger.debug("semantic scholar error: %s", e)
        return None


def _crossref_lookup(doi: str) -> dict[str, Any] | None:
    clean = doi.strip()
    if clean.lower().startswith("doi:"):
        clean = clean[4:].strip()
    try:
        with httpx.Client(timeout=20.0) as client:
            r = client.get(f"https://api.crossref.org/works/{quote(clean, safe='')}")
            if r.status_code != 200:
                return None
            payload = r.json()
            msg = payload.get("message")
            return msg if isinstance(msg, dict) else None
    except httpx.HTTPError as e:
        logger.debug("crossref error: %s", e)
        return None


def _is_probable_doi(ref: str) -> bool:
    return bool(re.match(r"^10\.\d{4,9}/\S+$", ref.strip()))


def _title_from_record(record: dict[str, Any]) -> str:
    t = record.get("title")
    if isinstance(t, list) and t:
        return str(t[0])
    if isinstance(t, str):
        return t
    return ""


def _year_from_record(record: dict[str, Any], source: str) -> int | None:
    if source == "semantic_scholar":
        y = record.get("year")
        if y is not None:
            try:
                return int(y)
            except (TypeError, ValueError):
                return None
        return None
    issued = record.get("issued") or record.get("published-print")
    if isinstance(issued, dict):
        parts = issued.get("date-parts")
        if isinstance(parts, list) and parts and isinstance(parts[0], list):
            try:
                return int(parts[0][0])
            except (TypeError, ValueError, IndexError):
                return None
    return None


def _authors_from_record(record: dict[str, Any], source: str) -> list[str]:
    authors: list[str] = []
    if source == "semantic_scholar":
        raw = record.get("authors")
        if not isinstance(raw, list):
            return authors
        for a in raw:
            if isinstance(a, dict) and a.get("name"):
                authors.append(str(a["name"]))
        return authors
    raw = record.get("author")
    if not isinstance(raw, list):
        return authors
    for a in raw:
        if not isinstance(a, dict):
            continue
        given = str(a.get("given") or "").strip()
        family = str(a.get("family") or "").strip()
        name = f"{given} {family}".strip()
        if name:
            authors.append(name)
    return authors


def check(
    reference: str,
    *,
    claimed_title: str | None = None,
    claimed_year: int | None = None,
    claimed_authors: list[str] | None = None,
) -> CitationCheckResult:
    """Resolve a citation string or DOI and compare to optional claimed fields."""

    ref = reference.strip()
    if not ref:
        return CitationCheckResult(
            level="not_found", confidence=0.0, source="none", metadata={}
        )

    record: dict[str, Any] | None = None
    source = "semantic_scholar"

    if _is_probable_doi(ref):
        record = _crossref_lookup(ref)
        source = "crossref"
        if not record:
            record = _semantic_scholar_lookup(ref)
            source = "semantic_scholar"
    else:
        record = _semantic_scholar_lookup(ref)
        if not record:
            record = _crossref_lookup(ref)
            source = "crossref"

    if not record:
        return CitationCheckResult(
            level="not_found", confidence=0.0, source=source, metadata={}
        )

    title = _title_from_record(record)
    year = _year_from_record(record, source)
    authors = _authors_from_record(record, source)
    meta: dict[str, Any] = {"title": title, "year": year, "authors": authors}

    scores: list[float] = []
    if claimed_title:
        nt = _norm(title)
        ct = _norm(claimed_title)
        if nt and ct:
            if nt == ct or nt in ct or ct in nt:
                scores.append(1.0)
            else:
                overlap = len(set(nt.split()) & set(ct.split()))
                total = max(len(ct.split()), 1)
                scores.append(min(1.0, overlap / total))
    if claimed_year is not None and year is not None:
        scores.append(1.0 if claimed_year == year else 0.0)
    if claimed_authors and authors:
        ca = {_norm(x) for x in claimed_authors if x}
        aa = {_norm(x) for x in authors}
        if ca & aa:
            scores.append(len(ca & aa) / max(len(ca), 1))
        else:
            scores.append(0.0)

    confidence = sum(scores) / max(len(scores), 1) if scores else 0.7

    if not scores:
        level: MatchLevel = "partial"
    elif confidence >= 0.9:
        level = "match"
    elif confidence >= 0.45:
        level = "partial"
    else:
        level = "mismatch"

    return CitationCheckResult(
        level=level, confidence=confidence, source=source, metadata=meta
    )
