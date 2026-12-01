import re

from yt_dlp.utils import int_or_none

from app.core.ytdlp_service import YtDlpService
from app.models.search_result import SearchResult


class YouTubeSearchProvider:
    def __init__(self) -> None:
        self.ytdlp = YtDlpService()

    def search(self, query: str, limit: int = 20) -> list[SearchResult]:
        results = []
        for entry in self.ytdlp.search(query, limit):
            if not isinstance(entry, dict):
                continue
            url = entry.get("webpage_url") or entry.get("url") or entry.get("id") or ""
            if not isinstance(url, str):
                continue
            if re.fullmatch(r"[\w-]{11}", url, flags=re.ASCII):
                url = f"https://www.youtube.com/watch?v={url}"
            if not url.startswith(("https://", "http://")):
                continue
            results.append(
                SearchResult(
                    title=entry.get("title") or "Unknown",
                    url=url,
                    duration=int_or_none(entry.get("duration")) or 0,
                    uploader=entry.get("uploader") or entry.get("channel") or "",
                    thumbnail=entry.get("thumbnail") or "",
                    source="YouTube",
                    extractor=entry.get("extractor") or "youtube",
                    description=entry.get("description") or "",
                )
            )
        return results
