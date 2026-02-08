# -*- coding: utf-8 -*-
"""
Yazma işlemleri için audit log. SQLite + rotating text log.
"""
import logging
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

# Rotating file handler için
from logging.handlers import RotatingFileHandler

# Varsayılan log dizini (uygulama köküne göre)
AUDIT_DB_NAME = "audit.db"
LOG_DIR = Path(__file__).resolve().parents[2] / "logs"


def _ensure_log_dir():
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def get_audit_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Audit SQLite bağlantısı. Tabloyu yoksa oluşturur."""
    _ensure_log_dir()
    db_path = db_path or (LOG_DIR / AUDIT_DB_NAME)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            user_name TEXT NOT NULL,
            tag_name TEXT NOT NULL,
            old_value TEXT,
            new_value TEXT NOT NULL,
            result TEXT NOT NULL,
            error_message TEXT
        )
    """)
    conn.commit()
    return conn


def log_write_audit(
    user_name: str,
    tag_name: str,
    old_value: Any,
    new_value: Any,
    result: Literal["ok", "failed"],
    error_message: str | None = None,
    conn: sqlite3.Connection | None = None,
) -> None:
    """Tek bir yazma işlemini audit log'a yazar."""
    ts = datetime.now().isoformat()
    row = (ts, user_name, tag_name, str(old_value), str(new_value), result, error_message)
    if conn:
        conn.execute(
            "INSERT INTO audit_log (ts, user_name, tag_name, old_value, new_value, result, error_message) VALUES (?,?,?,?,?,?,?)",
            row,
        )
        conn.commit()
    else:
        with audit_connection() as c:
            c.execute(
                "INSERT INTO audit_log (ts, user_name, tag_name, old_value, new_value, result, error_message) VALUES (?,?,?,?,?,?,?)",
                row,
            )
            c.commit()


@contextmanager
def audit_connection(db_path: Path | None = None):
    """Context manager ile audit DB bağlantısı."""
    conn = get_audit_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


def setup_app_logging(log_dir: Path | None = None) -> None:
    """Uygulama geneli rotating text log ayarlar."""
    _ensure_log_dir()
    log_dir = log_dir or LOG_DIR
    log_file = log_dir / "plc_panel.log"
    handler = RotatingFileHandler(log_file, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
