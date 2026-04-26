from __future__ import annotations

import json
import logging
import urllib.parse
from typing import Any

import httpx

from app.openpaper_brain.backend import BrainHit, SearchMode

logger = logging.getLogger(__name__)


class ObsidianBrain:
    """BrainBackend backed by the Obsidian Local REST API plugin."""

    def __init__(
        self,
        *,
        base_url: str,
        api_token: str,
        verify_tls: bool = False,
        timeout_s: float = 30.0,
    ) -> None:
        self._base = base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=self._base,
            headers={"Authorization": f"Bearer {api_token}"},
            verify=verify_tls,
            timeout=timeout_s,
        )

    def close(self) -> None:
        self._client.close()

    def _vault_path(self, path: str) -> str:
        rel = path.lstrip("/")
        parts = rel.split("/")
        encoded = "/".join(urllib.parse.quote(p, safe="") for p in parts)
        return f"/vault/{encoded}"

    def get_note(self, path: str) -> str:
        r = self._client.get(self._vault_path(path))
        if r.status_code == httpx.codes.NOT_FOUND:
            raise FileNotFoundError(path)
        r.raise_for_status()
        return r.text

    def put_note(self, path: str, content: str) -> None:
        r = self._client.put(
            self._vault_path(path),
            content=content,
            headers={"Content-Type": "text/markdown"},
        )
        r.raise_for_status()

    def append_to_note(self, path: str, content: str) -> None:
        try:
            current = self.get_note(path)
        except FileNotFoundError:
            self.put_note(path, content)
            return
        self.put_note(path, current + content)

    def search(self, query: str, mode: SearchMode) -> list[BrainHit]:
        if mode == "smart":
            return self._search_smart(query)
        return self._search_simple(query)

    def _search_simple(self, query: str) -> list[BrainHit]:
        q = urllib.parse.quote(query)
        r = self._client.post(f"/search/simple/?query={q}")
        r.raise_for_status()
        data: Any = r.json()
        if not isinstance(data, list):
            return []
        out: list[BrainHit] = []
        for item in data:
            if isinstance(item, str):
                out.append({"path": item})
            elif isinstance(item, dict):
                path = str(item.get("path") or item.get("file") or "")
                if not path:
                    continue
                hit: BrainHit = {"path": path}
                if "score" in item and isinstance(item["score"], (int, float)):
                    hit["score"] = float(item["score"])
                if "snippet" in item and isinstance(item["snippet"], str):
                    hit["snippet"] = item["snippet"]
                out.append(hit)
        return out

    def _search_smart(self, query: str) -> list[BrainHit]:
        """Structured search. Falls back to simple search when Dataview is unavailable."""

        try:
            r = self._client.post(
                "/search/",
                content=f"LIST FROM \"\" WHERE contains(file.name, \"{query}\") LIMIT 25",
                headers={"Content-Type": "application/vnd.olrapi.dataview.dql+txt"},
            )
            if r.status_code >= 400:
                return self._search_simple(query)
            data = r.json()
            if not isinstance(data, list):
                return self._search_simple(query)
            out: list[BrainHit] = []
            for row in data:
                if isinstance(row, dict) and row.get("file"):
                    out.append({"path": str(row["file"])})
            return out or self._search_simple(query)
        except (httpx.HTTPError, json.JSONDecodeError, TypeError) as e:
            logger.debug("smart search failed, using simple: %s", e)
            return self._search_simple(query)

    def list_dir(self, directory: str) -> list[str]:
        d = directory.strip().strip("/")
        if d:
            enc = "/".join(urllib.parse.quote(p, safe="") for p in d.split("/") if p)
            prefix = f"/vault/{enc}/"
        else:
            prefix = "/vault/"
        r = self._client.get(prefix)
        r.raise_for_status()
        try:
            data = r.json()
        except json.JSONDecodeError:
            return []
        if isinstance(data, list):
            return [str(x) for x in data]
        return []

    def resolve_link(self, wikilink: str) -> str:
        raw = wikilink.strip()
        if raw.startswith("[[") and raw.endswith("]]"):
            raw = raw[2:-2]
        if "|" in raw:
            raw = raw.split("|", 1)[0].strip()
        if not raw.endswith(".md"):
            raw = f"{raw}.md"
        return raw.lstrip("/")
