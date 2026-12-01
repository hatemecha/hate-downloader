import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QThread
from PySide6.QtWidgets import QApplication, QMainWindow

from app.ui.main_window import MainWindow


class ShortWorker(QThread):
    def run(self) -> None:
        self.msleep(30)


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _drain_events_until(predicate, timeout: float = 1.0) -> None:
    app = _app()
    deadline = time.monotonic() + timeout
    while not predicate() and time.monotonic() < deadline:
        app.processEvents()
        QThread.msleep(5)
    app.processEvents()


def test_main_window_keeps_workers_alive_until_they_finish() -> None:
    _app()
    window = MainWindow.__new__(MainWindow)
    QMainWindow.__init__(window)
    window._workers = set()

    first = ShortWorker()
    second = ShortWorker()
    window._start_worker(first)
    window._start_worker(second)

    assert window._workers == {first, second}
    _drain_events_until(lambda: not window._workers)
    assert not window._workers


def test_finished_analyze_worker_does_not_block_the_next_one() -> None:
    """deleteLater must not leave a dead QThread that crashes the next Analyze."""
    _app()
    window = MainWindow.__new__(MainWindow)
    QMainWindow.__init__(window)
    window._workers = set()
    window._closing = False

    window._analyze_worker = ShortWorker()
    window._start_worker(window._analyze_worker)
    _drain_events_until(lambda: window._analyze_worker is None)

    assert window._analyze_worker is None
    assert not MainWindow._worker_busy(window._analyze_worker)

    nxt = ShortWorker()
    window._analyze_worker = nxt
    window._start_worker(nxt)
    assert MainWindow._worker_busy(nxt) or nxt in window._workers
    _drain_events_until(lambda: window._analyze_worker is None)
    assert window._analyze_worker is None
