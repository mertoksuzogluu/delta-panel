# -*- coding: utf-8 -*-
"""
PLC driver soyut taban sınıfı. Tüm protokoller (Modbus, S7, OPC UA) bu arayüzü uygular.
"""
from abc import ABC, abstractmethod
from typing import Any

from app.core.config import TagConfig


class BasePLCDriver(ABC):
    """Adapter pattern: tüm driver'lar connect/disconnect, read_tags, write_tag sağlar."""

    @abstractmethod
    def connect(self) -> bool:
        """PLC'ye bağlan. Başarılı ise True."""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """Bağlantıyı kapat."""
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """Bağlantı canlı mı?"""
        pass

    @abstractmethod
    def read_tags(self, tags: list[TagConfig]) -> dict[str, Any]:
        """
        Verilen tag listesini oku. Döner: { tag_name: value }.
        Okunamayan tag'ler için de key olabilir, value None veya exception bilgisi.
        """
        pass

    @abstractmethod
    def write_tag(self, tag: TagConfig, value: Any) -> tuple[bool, str | None]:
        """
        Tek tag yaz. (başarılı_mı, hata_mesajı).
        """
        pass
