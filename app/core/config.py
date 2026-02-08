# -*- coding: utf-8 -*-
"""
Makine ve tag konfigürasyonu. YAML/JSON'dan pydantic modelleriyle yüklenir.
"""
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field


class TagConfig(BaseModel):
    """Tek bir tag tanımı (adres, tip, ölçek vb.)."""
    name: str
    type: Literal["float", "int", "bool"]
    area: Literal["coil", "discrete_input", "holding_register", "input_register"]
    address: int
    scale: float = 1.0
    endian: Literal["big", "little"] = "big"
    words: int = 1  # float için genelde 2


class SetpointUIConfig(BaseModel):
    """UI'de setpoint alanı tanımı."""
    tag: str
    label: str
    min: float = 0.0
    max: float = 10000.0
    step: float = 1.0
    unit: str = ""


class MachineConfig(BaseModel):
    """Makine bağlantı ve tag listesi."""
    name: str
    protocol: Literal["modbus_tcp", "modbus_rtu", "s7", "opcua", "simulate"]
    host: str = "127.0.0.1"
    port: int = 502
    unit_id: int = 1
    poll_ms: int = 300
    timeout_sec: float = 2.0
    retry_count: int = 2
    # Modbus RTU (seri) — Delta 14SS2 vb.
    serial_port: str | None = None  # COM3; yoksa host kullanılır
    serial_baud: int = 9600
    serial_bytesize: int = 7
    serial_parity: Literal["E", "N", "O"] = "E"
    serial_stopbits: int = 1


class UIConfig(BaseModel):
    """UI öğeleri (setpoint listesi vb.)."""
    setpoints: list[SetpointUIConfig] = Field(default_factory=list)


class AppConfig(BaseModel):
    """Tüm uygulama konfigürasyonu (machine + tags + ui)."""
    machine: MachineConfig
    tags: list[TagConfig] = Field(default_factory=list)
    ui: UIConfig = Field(default_factory=UIConfig)


def load_config(path: str | Path) -> AppConfig:
    """YAML veya JSON dosyasından konfigürasyon yükler."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config dosyası bulunamadı: {path}")
    raw = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".yaml", ".yml"):
        data = yaml.safe_load(raw)
    else:
        import json
        data = json.loads(raw)
    return AppConfig.model_validate(data)
