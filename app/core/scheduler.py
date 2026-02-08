# -*- coding: utf-8 -*-
"""
Periyodik okuma için basit scheduler. Qt timer veya threading ile kullanılabilir.
"""
import logging
from typing import Callable

logger = logging.getLogger(__name__)


class PollingScheduler:
    """
    Belirli aralıklarla callback çağırır. Qt ortamında QTimer ile kullanılır;
    thread kullanıyorsanız sleep ile de çalıştırılabilir.
    """

    def __init__(self, interval_ms: int, callback: Callable[[], None], name: str = "poll"):
        self.interval_ms = interval_ms
        self.callback = callback
        self.name = name
        self._running = False
        self._timer = None

    def start_qt(self, qt_timer_class) -> None:
        """PySide6/PyQt QTimer ile başlatır. qt_timer_class = QTimer."""
        if self._timer is not None:
            self.stop()
        self._timer = qt_timer_class()
        self._timer.timeout.connect(self._tick)
        self._timer.start(self.interval_ms)
        self._running = True
        logger.info("%s scheduler started (interval=%d ms)", self.name, self.interval_ms)

    def _tick(self) -> None:
        if not self._running:
            return
        try:
            self.callback()
        except Exception as e:
            logger.exception("%s scheduler tick error: %s", self.name, e)

    def stop(self) -> None:
        self._running = False
        if self._timer is not None:
            try:
                self._timer.stop()
            except Exception:
                pass
            self._timer = None
        logger.info("%s scheduler stopped", self.name)
