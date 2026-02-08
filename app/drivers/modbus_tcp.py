# -*- coding: utf-8 -*-
"""
Modbus TCP driver. pymodbus ile holding/input register, coil, discrete input okuma/yazma.
Float/int/bool, endian ve word order destekli.
"""
import logging
import struct
import threading
from typing import Any

from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ModbusException

from app.core.config import MachineConfig, TagConfig
from app.drivers.base import BasePLCDriver

logger = logging.getLogger(__name__)


class ModbusTCPDriver(BasePLCDriver):
    """Modbus TCP üzerinden tag okuma/yazma. Adresler 1-based (örn. 40001 = holding reg 0)."""

    def __init__(self, config: MachineConfig):
        self.config = config
        self._client: ModbusTcpClient | None = None
        self._lock = threading.Lock()  # Okuma/yazma eşzamanlı olmasın, tek istek aynı anda

    def connect(self) -> bool:
        try:
            self._client = ModbusTcpClient(
                host=self.config.host,
                port=self.config.port,
                timeout=self.config.timeout_sec,
            )
            connected = self._client.connect()
            if connected:
                logger.info("Modbus TCP connected to %s:%s", self.config.host, self.config.port)
            return connected
        except Exception as e:
            logger.exception("Modbus TCP connect failed: %s", e)
            return False

    def disconnect(self) -> None:
        if self._client:
            try:
                self._client.close()
            except Exception as e:
                logger.warning("Modbus disconnect: %s", e)
            self._client = None

    def is_connected(self) -> bool:
        return self._client is not None and self._client.connected

    def _address_0based(self, tag: TagConfig) -> int:
        """Modbus'ta register adresleri 0-based. 40001 -> 0."""
        if tag.area == "holding_register" and tag.address >= 40001:
            return tag.address - 40001
        if tag.area == "input_register" and tag.address >= 30001:
            return tag.address - 30001
        if tag.area == "coil" and tag.address >= 1:
            return tag.address - 1
        if tag.area == "discrete_input" and tag.address >= 1:
            return tag.address - 1
        return tag.address

    def read_tags(self, tags: list[TagConfig]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        unit_id = self.config.unit_id
        if not self._client or not self._client.connected:
            for t in tags:
                result[t.name] = None
            return result
        with self._lock:
            return self._read_tags_impl(tags, unit_id)

    def _read_tags_impl(self, tags: list[TagConfig], unit_id: int) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for tag in tags:
            try:
                addr = self._address_0based(tag)
                if not self._client or not self._client.connected:
                    result[tag.name] = None
                    continue
                if tag.area == "coil":
                    rr = self._client.read_coils(addr, 1, slave=unit_id)
                    if rr.isError():
                        result[tag.name] = None
                        continue
                    result[tag.name] = bool(rr.bits[0]) if rr.bits else False
                elif tag.area == "discrete_input":
                    rr = self._client.read_discrete_inputs(addr, 1, slave=unit_id)
                    if rr.isError():
                        result[tag.name] = None
                        continue
                    result[tag.name] = bool(rr.bits[0] if rr.bits else False)
                elif tag.area == "holding_register":
                    count = tag.words
                    rr = self._client.read_holding_registers(addr, count, slave=unit_id)
                    if rr.isError():
                        result[tag.name] = None
                        continue
                    regs = rr.registers
                    if tag.type == "float" and count >= 2:
                        result[tag.name] = self._regs_to_float(regs, tag) * tag.scale
                    elif tag.type == "int":
                        result[tag.name] = int(regs[0]) * int(tag.scale) if tag.scale != 1 else int(regs[0])
                    else:
                        result[tag.name] = regs[0] * tag.scale
                elif tag.area == "input_register":
                    count = tag.words
                    rr = self._client.read_input_registers(addr, count, slave=unit_id)
                    if rr.isError():
                        result[tag.name] = None
                        continue
                    regs = rr.registers
                    if tag.type == "float" and count >= 2:
                        result[tag.name] = self._regs_to_float(regs, tag) * tag.scale
                    elif tag.type == "int":
                        result[tag.name] = int(regs[0]) * int(tag.scale) if tag.scale != 1 else int(regs[0])
                    else:
                        result[tag.name] = regs[0] * tag.scale
                else:
                    result[tag.name] = None
            except Exception as e:
                logger.debug("read tag %s: %s", tag.name, e)
                result[tag.name] = None
        return result

    def _regs_to_float(self, regs: list, tag: TagConfig) -> float:
        """İki 16-bit register'ı float'a çevirir (endian ayarlı)."""
        if len(regs) < 2:
            return 0.0
        if tag.endian == "big":
            # Big-endian: ilk register high word
            buf = struct.pack(">HH", regs[0], regs[1])
        else:
            buf = struct.pack("<HH", regs[0], regs[1])
        return struct.unpack(">f", buf)[0]

    def _float_to_regs(self, value: float, tag: TagConfig) -> list[int]:
        """Float'ı iki 16-bit register'a çevirir."""
        buf = struct.pack(">f", value)
        if tag.endian == "big":
            return list(struct.unpack(">HH", buf))
        return list(struct.unpack("<HH", buf))

    def write_tag(self, tag: TagConfig, value: Any) -> tuple[bool, str | None]:
        if not self._client or not self._client.connected:
            return False, "Bağlantı yok"
        with self._lock:
            return self._write_tag_impl(tag, value)
        return False, "Hata"

    def _write_tag_impl(self, tag: TagConfig, value: Any) -> tuple[bool, str | None]:
        try:
            addr = self._address_0based(tag)
            unit_id = self.config.unit_id
            if not self._client or not self._client.connected:
                return False, "Bağlantı yok"
            if tag.area == "coil":
                val = bool(value)
                wr = self._client.write_coil(addr, val, slave=unit_id)
                if wr.isError():
                    return False, str(wr)
                return True, None
            if tag.area == "holding_register":
                if tag.type == "float":
                    regs = self._float_to_regs(float(value) / tag.scale, tag)
                    wr = self._client.write_registers(addr, regs, slave=unit_id)
                else:
                    v = int(value) if tag.scale == 1 else int(float(value) / tag.scale)
                    wr = self._client.write_register(addr, v, slave=unit_id)
                if wr.isError():
                    return False, str(wr)
                return True, None
            return False, "Yazma desteklenmeyen alan: " + tag.area
        except ModbusException as e:
            return False, str(e)
        except Exception as e:
            logger.exception("write_tag %s: %s", tag.name, e)
            return False, str(e)
