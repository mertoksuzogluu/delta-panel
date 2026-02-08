# -*- coding: utf-8 -*-
"""
Tag okuma servisi: periyodik okuma, son değerleri tutma, UI'ye sinyal.
"""
import logging
from datetime import datetime
from typing import Any

from PySide6.QtCore import QObject, Signal

from app.core.config import AppConfig, TagConfig
from app.core.tag_model import TagValue, tag_value_from_config
from app.services.connection_service import ConnectionService

logger = logging.getLogger(__name__)


class TagService(QObject):
    """Tag'leri okur, son değerleri tutar. tags_updated sinyali ile UI güncellenir."""

    tags_updated = Signal(dict)  # { tag_name: TagValue } veya { tag_name: value }
    last_read_time_updated = Signal(str)
    connection_lost = Signal()

    def __init__(self, config: AppConfig, connection_service: ConnectionService):
        super().__init__()
        self.config = config
        self.connection = connection_service
        self._last_values: dict[str, TagValue] = {}

    def get_all_tags_config(self) -> list[TagConfig]:
        return list(self.config.tags)

    def get_last_values(self) -> dict[str, Any]:
        """Son okunan değerler (tag_name -> value)."""
        return {k: v.value for k, v in self._last_values.items()}

    def get_last_value(self, tag_name: str) -> Any | None:
        return self._last_values.get(tag_name).value if self._last_values.get(tag_name) else None

    def read_once(self) -> None:
        """Tüm tag'leri bir kez oku, _last_values ve sinyali güncelle."""
        driver = self.connection.get_driver()
        if not driver or not driver.is_connected():
            self.last_read_time_updated.emit("—")
            return
        tags = self.config.tags
        if not tags:
            return
        try:
            raw = driver.read_tags(tags)
        except Exception as e:
            logger.exception("read_once: %s", e)
            self.connection_lost.emit()
            return
        for tag in tags:
            val = raw.get(tag.name)
            quality = "good" if val is not None else "bad"
            self._last_values[tag.name] = tag_value_from_config(tag, val if val is not None else 0, quality)
        self.tags_updated.emit(self.get_last_values())
        self.last_read_time_updated.emit(datetime.now().strftime("%H:%M:%S"))
