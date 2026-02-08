# -*- coding: utf-8 -*-
"""
Tag runtime modeli: config'ten gelen tanım + anlık değer ve kalite bilgisi.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.core.config import TagConfig


@dataclass
class TagValue:
    """Bir tag'in anlık değeri ve okuma zamanı."""
    name: str
    value: Any  # float, int, bool
    timestamp: datetime = field(default_factory=datetime.now)
    quality: str = "good"  # good, bad, stale
    raw_error: str | None = None


def tag_value_from_config(tag_config: TagConfig, value: Any, quality: str = "good") -> TagValue:
    """TagConfig + ham değerden TagValue oluşturur."""
    return TagValue(
        name=tag_config.name,
        value=value,
        timestamp=datetime.now(),
        quality=quality,
    )
