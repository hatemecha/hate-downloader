from app.core.web_search import DuckDuckGoSearch, WebSearchProvider

_REDIRECT = "//duckduckgo.com/l/?uddg=https%3A%2F%2Farchive.org%2Fmusic&amp;rut=x"
SAMPLE_HTML = f"""
<html><body>
  <div class="result results_links results_links_deep">
    <a class="result__a" href="{_REDIRECT}">
      Free Music Archive
    </a>
    <a class="result__snippet">Listen to and download free music.</a>
  </div>
  <div class="result">
    <a class="result__a" href="https://example.com/song.mp4">Direct MP4 song</a>
    <a class="result__snippet">A direct media link.</a>
  </div>
  <div class="result result--ad">
    <a class="result__a" href="//duckduckgo.com/y.js?ad_domain=envato.com">Sponsored</a>
    <a class="result__snippet">Ad.</a>
  </div>
</body></html>
"""


class TestDuckDuckGoParse:

    def test_parses_results(self) -> None:
        results = DuckDuckGoSearch._parse_html(SAMPLE_HTML, limit=20)
        assert len(results) == 2
        assert {r.url for r in results} == {
            "https://archive.org/music",
            "https://example.com/song.mp4",
        }
        assert results[0].title == "Free Music Archive"
        assert results[0].url == "https://archive.org/music"
        assert results[0].description == "Listen to and download free music."
        assert results[0].source == "Web"

    def test_decodes_redirect_href(self) -> None:
        href = "//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.org%2Fx&rut=y"
        assert DuckDuckGoSearch._decode_href(href) == "https://example.org/x"

    def test_direct_href_passthrough(self) -> None:
        assert DuckDuckGoSearch._decode_href("https://a.com/b") == "https://a.com/b"

    def test_limit_is_respected(self) -> None:
        results = DuckDuckGoSearch._parse_html(SAMPLE_HTML, limit=1)
        assert len(results) == 1

    def test_ads_and_internal_links_skipped(self) -> None:
        results = DuckDuckGoSearch._parse_html(SAMPLE_HTML, limit=20)
        assert all("duckduckgo.com" not in r.url for r in results)


class TestWebSearchProviderRouting:

    def test_empty_instance_uses_duckduckgo(self, monkeypatch) -> None:
        provider = WebSearchProvider("")
        called = {}

        def fake_ddg(query, limit=20):
            called["ddg"] = True
            return ["ddg-result"]

        monkeypatch.setattr(provider.duckduckgo, "search", fake_ddg)
        assert provider.search("q") == ["ddg-result"]
        assert called.get("ddg") is True

    def test_searxng_failure_falls_back_to_duckduckgo(self, monkeypatch) -> None:
        provider = WebSearchProvider("https://my.searxng.example")

        def boom(query, limit=20):
            raise RuntimeError("HTTP 429")

        monkeypatch.setattr("app.core.web_search.SearxngSearch.search", boom)
        monkeypatch.setattr(provider.duckduckgo, "search", lambda q, limit=20: ["fallback"])
        assert provider.search("q") == ["fallback"]

    def test_searxng_used_when_it_returns_results(self, monkeypatch) -> None:
        provider = WebSearchProvider("https://my.searxng.example")
        monkeypatch.setattr(
            "app.core.web_search.SearxngSearch.search",
            lambda self, q, limit=20: ["searxng-result"],
        )
        monkeypatch.setattr(
            provider.duckduckgo, "search",
            lambda q, limit=20: (_ for _ in ()).throw(AssertionError("should not fall back")),
        )
        assert provider.search("q") == ["searxng-result"]
