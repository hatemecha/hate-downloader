# Hate Downloader

[Español](README.es.md)

Desktop app to search, analyze, and download **public** media with [yt-dlp](https://github.com/yt-dlp/yt-dlp). It looks up YouTube, Internet Archive, and direct file links on web pages.

This is a personal, maintainer-led project. It is not a service, it has no telemetry, and it does not bypass DRM, paywalls, or private access.

## Download (Windows)

Releases ship a zip with `HateDownloader.exe` so casual users do not need Python.

1. Open [Releases](https://github.com/hatemecha/hate-downloader/releases).
2. Download `HateDownloader-windows.zip`.
3. Extract it and run `HateDownloader.exe`.

SmartScreen may warn because the binaries are not code-signed. FFmpeg is still required to merge audio and video or convert formats, and the app can install it from **Tools → Dependencies**. YouTube also requires Deno 2.3+ or Node.js 22+.

## What it does

- Download a public link as video or original audio.
- Queue downloads with progress, speed, and ETA.
- Search YouTube, Internet Archive, and the web.
- Analyze a link first: preset, format, codec, or subtitles.
- Scan a page for direct video or audio links.
- Keep a local download history.
- Check and install Deno, FFmpeg, and aria2c, and update yt-dlp in source installs.

## What it does not do

- Bypass DRM, paywalls, or site protection.
- Download from Netflix, Disney+, Prime Video, Spotify, or similar services.
- Download a full playlist or channel in one click (one video URL at a time).
- Access private or age-restricted content unless you supply your own cookies.

## Run from source

Requires Python 3.10+ on Windows 10/11, Linux, or macOS. Python 3.12 or 3.13 is recommended.

```bash
git clone https://github.com/hatemecha/hate-downloader.git
cd hate-downloader
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

On Linux, install FFmpeg from your package manager. On macOS, use Homebrew.

## Development

```bash
pip install -r requirements-dev.txt
ruff check .
pytest -q
python run.py --self-test
```

Native package: `pip install ".[build]"` and `python scripts/build_exe.py`.

## Data and privacy

No telemetry. Outbound requests happen only for searches, analysis, thumbnails, downloads, optional tool installs, and source-mode yt-dlp updates. Settings, history, logs, and helper tools stay in the per-user directories chosen by `platformdirs`.

## Known limits

- yt-dlp extractors break when sites change, so the app has to stay updated.
- FFmpeg is required for conversions and for merging separate audio and video streams.
- Web search needs DuckDuckGo or a configured SearXNG instance.
- Community binaries are not code-signed.

## License

MIT for this project's own code. Bundled and downloaded third-party software keeps its own terms in [THIRD_PARTY.md](THIRD_PARTY.md).
