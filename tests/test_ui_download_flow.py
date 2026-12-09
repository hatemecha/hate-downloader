import json
import os
import shutil
import subprocess
import threading
import time
from functools import partial
from http.server import BaseHTTPRequestHandler, SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QDialog
from yt_dlp import YoutubeDL
from yt_dlp.extractor.common import InfoExtractor

from app.db.database import Database
from app.models.download_job import JobStatus
from app.models.search_result import SearchResult
from app.ui.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    return QApplication.instance() or QApplication([])


def wait_until(app, predicate, timeout=15):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.processEvents()
        if predicate():
            return True
        time.sleep(0.02)
    return False


def test_analyze_and_download_direct_media_through_window(qapp, monkeypatch, tmp_path):
    payload = b"test media payload" * 100

    class Handler(BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()

        def do_GET(self):
            self.do_HEAD()
            self.wfile.write(payload)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    db = Database()
    db.close()
    monkeypatch.setattr("app.db.database.get_db_path", lambda: tmp_path / "test.db")
    monkeypatch.setattr(MainWindow, "_check_deps_async", lambda self: None)
    window = MainWindow()
    window.settings.addmetadata = False
    window.settings.writethumbnail = False
    window.settings.default_folder = str(tmp_path / "downloads")
    window.result_card.set_download_folder(window.settings.default_folder)
    window.show()
    try:
        url = f"http://127.0.0.1:{server.server_port}/fixture.mp4"
        assert not window.url_panel.provider_combo.isVisible()
        assert window.url_panel.media_combo.currentText() == "Video"
        window.url_panel.set_advanced(True)
        window.url_panel.input.setText(url)
        assert window.url_panel.action_btn.text() == "Analyze"
        window.url_panel.action_btn.click()
        assert wait_until(qapp, lambda: window.result_card.get_media_info() is not None)
        window.result_card.download_btn.click()
        assert wait_until(qapp, lambda: bool(window.download_manager.get_queue()))
        assert wait_until(
            qapp,
            lambda: window.download_manager.get_queue()[0].status
            in (JobStatus.COMPLETED, JobStatus.FAILED),
        )
        job = window.download_manager.get_queue()[0]
        assert job.status == JobStatus.COMPLETED, job.error_message
        assert next((tmp_path / "downloads").glob("*.mp4")).read_bytes() == payload
        window.resize(900, 600)
        qapp.processEvents()
        assert window.tabs.indexOf(window.search_panel) >= 0
        assert window.tabs.currentWidget() is window.search_panel
        assert window.format_selector.isVisible()
        combo = window.result_card.format_combo
        assert combo.height() >= combo.sizeHint().height()
        combo_bottom = combo.mapTo(window, QPoint(0, combo.height())).y()
        folder_top = window.result_card.folder_input.mapTo(window, QPoint(0, 0)).y()
        assert folder_top >= combo_bottom
        button = window.result_card.download_btn
        button_bottom = button.mapTo(window.result_card, QPoint(0, button.height())).y()
        assert button_bottom <= window.result_card.height()
        button_in_window = button.mapTo(window, QPoint(0, button.height())).y()
        options_top = window.format_selector.mapTo(window, QPoint(0, 0)).y()
        assert button_in_window <= options_top
        window.url_panel.input.setText(url + "?new=1")
        assert window.result_card.get_media_info() is None
    finally:
        wait_until(qapp, lambda: not window.download_manager._active_count)
        window.close()
        db.close()
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=2)


@pytest.fixture
def basic_window(qapp, monkeypatch, tmp_path):
    db = Database()
    db.close()
    monkeypatch.setattr("app.db.database.get_db_path", lambda: tmp_path / "basic.db")
    monkeypatch.setattr(MainWindow, "_check_deps_async", lambda self: None)
    window = MainWindow()
    window.settings.default_folder = str(tmp_path / "downloads")
    window.settings.addmetadata = False
    window.show()
    try:
        yield window
    finally:
        window.download_manager.cancel_all()
        if window._video_dialog is not None:
            window._video_dialog[1].reject()
        wait_until(qapp, lambda: not window.download_manager._active_count and not window._workers)
        window.close()
        db.close()


@pytest.fixture(scope="module")
def media_files(tmp_path_factory):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg and FFprobe are required to verify media files")
    root = tmp_path_factory.mktemp("media")
    for filename, size, video_codec, audio_codec in (
        ("low.mp4", "320x180", "mpeg4", "aac"),
        ("high.webm", "640x360", "libvpx", "libopus"),
        ("high.mkv", "640x360", "mpeg4", "aac"),
    ):
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=size={size}:rate=12",
                "-f", "lavfi", "-i", "sine=frequency=440", "-t", "0.4", "-c:v", video_codec,
                "-c:a", audio_codec, str(root / filename),
            ],
            check=True,
        )
    return root


@pytest.fixture
def media_site(media_files, monkeypatch):
    handler = partial(SimpleHTTPRequestHandler, directory=str(media_files))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        extracted = []
        mp4 = {
            "url": f"{base}/low.mp4", "format_id": "low", "ext": "mp4", "width": 320,
            "height": 180, "vcodec": "mpeg4", "acodec": "aac",
        }
        webm = {
            "url": f"{base}/high.webm", "format_id": "high", "ext": "webm", "width": 640,
            "height": 360, "vcodec": "vp8", "acodec": "opus",
        }

        class LocalFixtureIE(InfoExtractor):
            _VALID_URL = r"http://127\.0\.0\.1:\d+/(?P<id>fixture-[\w-]+)$"

            def _real_extract(self, url):
                fixture_id = self._match_id(url)
                extracted.append(fixture_id)
                if fixture_id == "fixture-playlist":
                    return self.playlist_result(
                        [self.url_result(f"{base}/fixture-mp4")], fixture_id, "Local playlist"
                    )
                cases = {
                    "fixture-mp4": [mp4],
                    "fixture-choice": [mp4, webm],
                    "fixture-original": [webm],
                    "fixture-remux": [{
                        **mp4, "url": f"{base}/high.mkv", "ext": "mkv", "format_id": "mkv",
                        "width": 640, "height": 360,
                    }],
                }
                return {
                    "id": fixture_id, "title": f"Local {fixture_id}", "formats": cases[fixture_id]
                }

        class FixtureYoutubeDL(YoutubeDL):
            def __init__(self, params):
                super().__init__(params, auto_init=False)
                self.add_info_extractor(LocalFixtureIE())
                self.add_default_info_extractors()

        monkeypatch.setattr("app.core.download_manager.yt_dlp.YoutubeDL", FixtureYoutubeDL)
        try:
            yield base, extracted
        finally:
            server.shutdown()
            thread.join(timeout=2)


@pytest.mark.parametrize(
    ("fixture", "media", "button", "expected"),
    [
        ("mp4", "video", None, (".mp4", {"audio": "aac", "video": "mpeg4"}, 180)),
        ("mp4", "audio", None, (".m4a", {"audio": "aac"}, None)),
        ("remux", "video", None, (".mp4", {"audio": "aac", "video": "mpeg4"}, 360)),
        ("choice", "video", "MP4", (".mp4", {"audio": "aac", "video": "mpeg4"}, 180)),
        ("choice", "video", "Original", (".webm", {"audio": "opus", "video": "vp8"}, 360)),
        ("choice", "video", "Cancel", None),
        ("original", "video", "Original", (".webm", {"audio": "opus", "video": "vp8"}, 360)),
        ("playlist", "video", None, None),
    ],
)
def test_basic_media_from_input(qapp, basic_window, media_site, fixture, media, button, expected):
    window = basic_window
    base, extracted = media_site
    window.url_panel.media_combo.setCurrentIndex(window.url_panel.media_combo.findData(media))
    window.url_panel.set_text(f"{base}/fixture-{fixture}")
    assert window.url_panel.action_btn.text() == "Download"
    window.url_panel.input.returnPressed.emit()

    if button:
        assert wait_until(qapp, lambda: window._video_dialog is not None)
        _, dialog = window._video_dialog
        choice_labels = [choice.text().replace("&", "") for choice in dialog.buttons()]
        assert any("640x360" in label and "WEBM" in label for label in choice_labels)
        assert any(label.startswith("MP4") for label in choice_labels) == (fixture == "choice")
        for choice in dialog.buttons():
            if choice.text().replace("&", "").startswith(button):
                choice.click()
                break
        else:
            pytest.fail(f"Missing {button} button in {choice_labels}")

    assert wait_until(qapp, lambda: not window.download_manager._active_count)
    assert extracted == [f"fixture-{fixture}"]
    (job,) = window.download_manager.get_queue()
    if expected is None:
        assert job.status == (JobStatus.CANCELLED if button == "Cancel" else JobStatus.FAILED)
        if fixture == "playlist":
            assert "link to a single video" in job.error_message
        assert not list(Path(job.folder).iterdir())
        return

    assert job.status == JobStatus.COMPLETED, job.error_message
    assert window.downloads_repo.get_by_id(job.id).title == f"Local fixture-{fixture}"
    (download,) = Path(job.folder).iterdir()
    suffix, codecs, height = expected
    assert download.suffix == suffix
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(download)],
        check=True,
        capture_output=True,
        text=True,
    )
    streams = json.loads(probe.stdout)["streams"]
    assert {stream["codec_type"]: stream["codec_name"] for stream in streams} == codecs
    video_height = next((s["height"] for s in streams if s["codec_type"] == "video"), None)
    assert video_height == height


def test_search_uses_youtube_and_download_requires_selection(qapp, basic_window, monkeypatch):
    window = basic_window
    searched = []
    result = SearchResult(title="A result", url="https://youtu.be/jNQXAC9IVRw", source="YouTube")

    def search(_manager, query):
        searched.append(query)
        return [result]

    monkeypatch.setattr("app.core.search_manager.SearchManager.search_youtube", search)
    downloads = []
    monkeypatch.setattr(window, "_start_download", downloads.append)
    window.url_panel.set_text("kitten videos")
    assert window.url_panel.action_btn.text() == "Search"
    window.url_panel.action_btn.click()
    assert wait_until(qapp, lambda: window.search_panel.results_list.count() == 1)
    assert searched == ["kitten videos"]
    window.search_panel.results_list.setCurrentRow(0)
    assert not downloads
    window.search_panel.result_btn.click()
    assert len(downloads) == 1
    assert downloads[0].url == result.url
    assert downloads[0].title == result.title


@pytest.mark.parametrize("kind", ["search", "analyze"])
def test_input_edit_discards_late_worker_response(qapp, basic_window, monkeypatch, kind):
    window = basic_window
    started = threading.Event()
    finish = threading.Event()

    if kind == "search":
        def delayed(_manager, _query):
            started.set()
            assert finish.wait(3)
            return [SearchResult(title="Old", url="https://example.com")]

        monkeypatch.setattr("app.core.search_manager.SearchManager.search_youtube", delayed)
        text = "old query"
    else:
        def delayed(_service, url, _opts):
            started.set()
            assert finish.wait(3)
            return {"id": "old", "url": url, "title": "Old"}

        monkeypatch.setattr("app.core.ytdlp_service.YtDlpService.extract_info", delayed)
        window.url_panel.set_advanced(True)
        text = "https://example.com/old.mp4"

    try:
        window.url_panel.set_text(text)
        window.url_panel.action_btn.click()
        assert started.wait(2)
        window.url_panel.set_text("something else")
        window.url_panel.set_text(text)
    finally:
        finish.set()
    assert wait_until(qapp, lambda: not window._workers)
    assert window.result_card.get_media_info() is None
    assert window.search_panel.results_list.count() == 0


@pytest.mark.parametrize("fails", [False, True])
def test_search_distinguishes_no_results_from_network_failure(
    qapp, basic_window, monkeypatch, fails
):
    def search(_service, _query, _limit):
        if fails:
            raise RuntimeError("Connection lost")
        return []

    monkeypatch.setattr("app.core.ytdlp_service.YtDlpService.search", search)
    basic_window.url_panel.set_text("example query")
    basic_window.url_panel.action_btn.click()
    assert wait_until(qapp, lambda: not basic_window._workers)
    expected = "Search failed: Connection lost" if fails else "No results"
    assert basic_window.search_panel.status_label.text() == expected


def test_video_choices_are_serial_and_cancelled_on_exit(
    qapp, basic_window, media_site, monkeypatch
):
    base, _ = media_site
    window = basic_window
    window.url_panel.set_text(f"{base}/fixture-choice")
    window.url_panel.action_btn.click()
    assert wait_until(qapp, lambda: window._video_dialog is not None)
    first_id, first_dialog = window._video_dialog

    window.url_panel.set_text(f"{base}/fixture-original")
    window.url_panel.action_btn.click()
    assert wait_until(qapp, lambda: len(window._video_choices) == 1)
    assert window._video_dialog == (first_id, first_dialog)
    window.queue_panel.cancel_requested.emit(first_id)
    assert wait_until(qapp, lambda: window._video_dialog is not None)
    assert window._video_dialog[0] != first_id

    monkeypatch.setattr("app.ui.dialogs.ConfirmDialog.exec", lambda _: QDialog.DialogCode.Accepted)
    window.close()
    assert wait_until(qapp, lambda: not window.download_manager._active_count)
    assert window._video_dialog is None
    assert all(job.status == JobStatus.CANCELLED for job in window.download_manager.get_queue())


def test_basic_audio_and_video_can_share_a_folder(qapp, basic_window, media_site):
    window = basic_window
    base, _ = media_site
    window.url_panel.set_text(f"{base}/fixture-mp4")
    window.url_panel.action_btn.click()
    assert wait_until(qapp, lambda: not window.download_manager._active_count)
    (video_job,) = window.download_manager.get_queue()
    assert video_job.status == JobStatus.COMPLETED, video_job.error_message
    (video,) = Path(video_job.folder).iterdir()
    original_bytes = video.read_bytes()

    window.url_panel.media_combo.setCurrentIndex(window.url_panel.media_combo.findData("audio"))
    window.url_panel.action_btn.click()
    assert wait_until(qapp, lambda: not window.download_manager._active_count)
    audio_job = window.download_manager.get_queue()[-1]
    assert audio_job.status == JobStatus.COMPLETED, audio_job.error_message
    assert video.read_bytes() == original_bytes
    assert video.with_name(f"{video.stem} (audio).m4a").is_file()
