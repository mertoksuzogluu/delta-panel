# -*- coding: utf-8 -*-
"""
Siemens S7 driver placeholder. İleride snap7 veya benzeri ile implement edilecek.
Adapter arayüzü (base.BasePLCDriver) korunacak.
"""
import logging
from typing import Any

from app.core.config import MachineConfig, TagConfig
from app.drivers.base import BasePLCDriver

logger = logging.getLogger(__name__)


class S7Driver(BasePLCDriver):
    """S7 PLC driver — şu an placeholder. connect/read/write NotImplemented."""

    def __init__(self, config: MachineConfig):
        self.config = config
        self._connected = False

    def connect(self) -> bool:
        logger.warning("S7 driver henüz implemente edilmedi")
        self._connected = False
        return False

    def disconnect(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def read_tags(self, tags: list[TagConfig]) -> dict[str, Any]:
        return {t.name: None for t in tags}

    def write_tag(self, tag: TagConfig, value: Any) -> tuple[bool, str | None]:
        return False, "S7 driver henüz implemente edilmedi"
