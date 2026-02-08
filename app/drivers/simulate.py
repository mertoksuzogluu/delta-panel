# -*- coding: utf-8 -*-
"""
Simulate driver: PLC yokken UI testi. Rastgele/ sabit değerler döner, yazma in-memory.
"""
import logging
import random
from typing import Any

from app.core.config import MachineConfig, TagConfig
from app.drivers.base import BasePLCDriver

logger = logging.getLogger(__name__)


class SimulateDriver(BasePLCDriver):
    """Fake PLC: okuma rastgele veya sabit, yazma bellekte tutulur."""

    def __init__(self, config: MachineConfig):
        self.config = config
        self._connected = True  # Her zaman "bağlı" göster
        self._memory: dict[str, Any] = {}  # tag_name -> son yazılan değer

    def connect(self) -> bool:
        self._connected = True
        logger.info("Simulate driver: connected (fake)")
        return True

    def disconnect(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def read_tags(self, tags: list[TagConfig]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for tag in tags:
            if tag.name in self._memory:
                result[tag.name] = self._memory[tag.name]
            elif tag.type == "bool":
                result[tag.name] = random.choice([True, False])
            elif tag.type == "int":
                result[tag.name] = random.randint(0, 100)
            elif tag.type == "float":
                result[tag.name] = round(random.uniform(0, 2000) * tag.scale, 2)
            else:
                result[tag.name] = 0
        return result

    def write_tag(self, tag: TagConfig, value: Any) -> tuple[bool, str | None]:
        self._memory[tag.name] = value
        logger.debug("Simulate write %s = %s", tag.name, value)
        return True, None
