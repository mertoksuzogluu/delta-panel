# -*- coding: utf-8 -*-
"""PLC driver'ları. Protocol adına göre driver örneği döndürür."""
import logging
from typing import Any

from app.core.config import MachineConfig
from app.drivers.base import BasePLCDriver
from app.drivers.modbus_tcp import ModbusTCPDriver
from app.drivers.modbus_rtu import ModbusRTUDriver
from app.drivers.opcua import OPCUADriver
from app.drivers.s7 import S7Driver
from app.drivers.simulate import SimulateDriver

logger = logging.getLogger(__name__)


def create_driver(config: MachineConfig) -> BasePLCDriver:
    """Makine config'ine göre uygun driver'ı oluşturur."""
    protocol = (config.protocol or "").strip().lower()
    if protocol == "modbus_tcp":
        return ModbusTCPDriver(config)
    if protocol == "modbus_rtu":
        return ModbusRTUDriver(config)
    if protocol == "s7":
        return S7Driver(config)
    if protocol == "opcua":
        return OPCUADriver(config)
    if protocol == "simulate":
        return SimulateDriver(config)
    logger.warning("Bilinmeyen protocol '%s', simulate kullanılıyor", protocol)
    return SimulateDriver(config)
