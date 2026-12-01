from urllib.parse import parse_qs, urlparse

import httpx
from bs4 import BeautifulSoup

from app import __version__
from app.models.search_result import SearchResult
from app.utils.logger import logger

# Desktop UA: DuckDuckGo's HTML endpoint returns richer markup for it.
_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)
_DDG_HTML = "https://html.duckduckgo.com/html/"


class DuckDuckGoSearch:
    """Keyless web search via DuckDuckGo's HTML endpoint.

    No API key, account, or self-hosted instance is required, so it works
    out of the box for every user. This is the default web search engine.
    """

    def search(self, query: str, limit: int = 20) -> list[SearchResult]:
        try:
            with httpx.Client(timeout=15.0, follow_redirects=True) as client:
                resp = client.post(
                    _DDG_HTML,
                    data={"q": query},
                    headers={"User-Agent": _USER_AGENT},
                )
                resp.raise_for_status()
                return self._parse_html(resp.text, limit)
        except httpx.HTTPError as e:
            logger.error(f"DuckDuckGo search failed: {e}")
            raise RuntimeError(
                "Web search could not reach DuckDuckGo. "
                "Check your internet connection and try again."
            ) from e

    @staticmethod
    def _decode_href(href: str) -> str:
        """DuckDuckGo wraps result links in a redirect; unwrap the real URL."""
        if href.startswith("//"):
            href = "https:" + href
        parsed = urlparse(href)
        if "duckduckgo.com" in parsed.netloc and parsed.path.startswith("/l/"):
            target = parse_qs(parsed.query).get("uddg")
            if target:
                return target[0]
        return href

    @classmethod
    def _parse_html(cls, html: str, limit: int) -> list[SearchResult]:
        soup = BeautifulSoup(html, "lxml")
        results: list[SearchResult] = []
        for row in soup.select("div.result"):
            link = row.select_one("a.result__a")
            if not link:
                continue
            url = cls._decode_href(link.get("href", ""))
            if not url.startswith("http"):
                continue
            # Skip DuckDuckGo ads / internal links (e.g. y.js ad redirects
            # that don't decode to a real external URL).
            if "duckduckgo.com" in urlparse(url).netloc:
                continue
            snippet = row.select_one("a.result__snippet")
            results.append(
                SearchResult(
                    title=link.get_text(strip=True) or url,
                    url=url,
                    source="Web",
                    description=snippet.get_text(strip=True) if snippet else "",
                )
            )
            if len(results) >= limit:
                break
        return results


class SearxngSearch:
    """Optional web search via a self-hosted or public SearXNG instance.

    SearXNG is free and open source, but it must be *running* somewhere and
    expose its JSON API. Public instances often rate-limit (HTTP 429) or block
    the JSON API (HTTP 403), so this is an opt-in override, not the default.
    """

    def __init__(self, instance_url: str) -> None:
        self.instance_url = instance_url.rstrip("/")

    def search(self, query: str, limit: int = 20) -> list[SearchResult]:
        params = {
            "q": query,
            "format": "json",
            "categories": "general",
            "language": "en",
            "pageno": 1,
        }
        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            resp = client.get(
                f"{self.instance_url}/search",
                params=params,
                headers={"User-Agent": f"HateDownloader/{__version__}"},
            )
        if resp.status_code == 429:
            raise RuntimeError(f"SearXNG instance {self.instance_url} is rate-limiting (HTTP 429).")
        if resp.status_code != 200:
            raise RuntimeError(
                f"SearXNG instance {self.instance_url} returned HTTP {resp.status_code}."
            )
        data = resp.json()
        results = []
        for r in data.get("results", [])[:limit]:
            url = r.get("url", "")
            if not url:
                continue
            results.append(
                SearchResult(
                    title=r.get("title", "Unknown"),
                    url=url,
                    source="Web",
                    description=r.get("content", ""),
                )
            )
        return results


class WebSearchProvider:
    """Web search that works with zero configuration.

    By default it uses DuckDuckGo (keyless). If the user sets a SearXNG
    instance in Settings, that is tried first and DuckDuckGo is the automatic
    fallback whenever the instance fails or returns nothing.
    """

    def __init__(self, instance_url: str = "") -> None:
        self.instance_url = (instance_url or "").strip()
        self.duckduckgo = DuckDuckGoSearch()

    def set_instance(self, url: str) -> None:
        self.instance_url = (url or "").strip()

    def search(self, query: str, limit: int = 20) -> list[SearchResult]:
        if self.instance_url:
            try:
                results = SearxngSearch(self.instance_url).search(query, limit)
                if results:
                    return results
                logger.warning("SearXNG returned no results; falling back to DuckDuckGo")
            except Exception as e:
                logger.warning(f"SearXNG failed ({e}); falling back to DuckDuckGo")
        return self.duckduckgo.search(query, limit)
