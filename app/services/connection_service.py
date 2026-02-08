# -*- coding: utf-8 -*-
"""
PLC bağlantı yönetimi: connect, disconnect, reconnect, durum.
"""
import logging
from typing import Callable

from app.core.config import AppConfig
from app.drivers import create_driver
from app.drivers.base import BasePLCDriver

logger = logging.getLogger(__name__)


class ConnectionService:
    """Tek makine bağlantısı. Driver oluşturur, bağlanır/koparır."""

    def __init__(self, config: AppConfig):
        self.config = config
        self._driver: BasePLCDriver | None = None
        self._on_status_change: Callable[[bool], None] | None = None

    def get_driver(self) -> BasePLCDriver | None:
        return self._driver

    def set_on_status_change(self, callback: Callable[[bool], None]) -> None:
        """Bağlantı durumu değişince (connected/disconnected) çağrılacak."""
        self._on_status_change = callback

    def connect(self) -> bool:
        """Driver oluşturup bağlanır. Önceki driver varsa kapatır."""
        self.disconnect()
        self._driver = create_driver(self.config.machine)
        ok = self._driver.connect()
        if self._on_status_change:
            self._on_status_change(ok)
        return ok

    def disconnect(self) -> None:
        if self._driver:
            self._driver.disconnect()
            self._driver = None
        if self._on_status_change:
            self._on_status_change(False)

    def reconnect(self) -> bool:
        """Koparıp tekrar bağlanır."""
        return self.connect()

    def is_connected(self) -> bool:
        return self._driver is not None and self._driver.is_connected()
