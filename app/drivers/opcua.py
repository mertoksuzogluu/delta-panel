# -*- coding: utf-8 -*-
"""
OPC UA driver placeholder. İleride opcua kütüphanesi ile implement edilecek.
Adapter arayüzü (base.BasePLCDriver) korunacak.
"""
import logging
from typing import Any

from app.core.config import MachineConfig, TagConfig
from app.drivers.base import BasePLCDriver

logger = logging.getLogger(__name__)


class OPCUADriver(BasePLCDriver):
    """OPC UA driver — şu an placeholder."""

    def __init__(self, config: MachineConfig):
        self.config = config
        self._connected = False

    def connect(self) -> bool:
        logger.warning("OPC UA driver henüz implemente edilmedi")
        self._connected = False
        return False

    def disconnect(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def read_tags(self, tags: list[TagConfig]) -> dict[str, Any]:
        return {t.name: None for t in tags}

    def write_tag(self, tag: TagConfig, value: Any) -> tuple[bool, str | None]:
        return False, "OPC UA driver henüz implemente edilmedi"
