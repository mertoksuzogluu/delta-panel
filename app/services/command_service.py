# -*- coding: utf-8 -*-
"""
Apply handshake ve yazma: Cmd.Target yaz → Cmd.Apply=1 → Busy/Done/Error bekle → audit log.
"""
import logging
import time
from typing import Any

from PySide6.QtCore import QObject, Signal

from app.core.audit import get_audit_connection, log_write_audit
from app.core.config import AppConfig, TagConfig
from app.services.connection_service import ConnectionService

logger = logging.getLogger(__name__)

APPLY_TIMEOUT_SEC = 30.0
POLL_STATUS_MS = 200


class CommandService(QObject):
    """Setpoint Apply akışı ve audit. apply_finished / write_finished sinyalleri."""

    apply_finished = Signal(bool, str)  # success, message
    write_finished = Signal(bool, str)  # tek tag yazma sonucu

    def __init__(self, config: AppConfig, connection_service: ConnectionService):
        super().__init__()
        self.config = config
        self.connection = connection_service
        self._audit_conn = None

    def _tag_by_name(self, name: str) -> TagConfig | None:
        for t in self.config.tags:
            if t.name == name:
                return t
        return None

    def _write_with_audit(self, tag_name: str, new_value: Any, user: str = "operator") -> tuple[bool, str | None]:
        """Tek tag yazar ve audit log'a kaydeder."""
        tag = self._tag_by_name(tag_name)
        if not tag:
            return False, f"Tag bulunamadı: {tag_name}"
        driver = self.connection.get_driver()
        if not driver or not driver.is_connected():
            return False, "Bağlantı yok"
        old_val = None
        try:
            # Eski değeri oku (audit için)
            r = driver.read_tags([tag])
            old_val = r.get(tag_name)
        except Exception:
            pass
        ok, err = driver.write_tag(tag, new_value)
        log_write_audit(
            user_name=user,
            tag_name=tag_name,
            old_value=old_val,
            new_value=new_value,
            result="ok" if ok else "failed",
            error_message=err,
            conn=self._audit_conn,
        )
        return ok, err

    def apply_setpoints(self, setpoint_values: dict[str, Any]) -> None:
        """
        setpoint_values: { "Cmd.Target_mm": 123.4, ... }
        Akış: 1) Cmd tag'lerini yaz 2) Cmd.Apply=1 yaz 3) Busy/Done/Error izle (timeout 30s)
        4) Done ise Apply=0 yap 5) Error ise ErrorCode oku, mesaj gönder.
        """
        driver = self.connection.get_driver()
        if not driver or not driver.is_connected():
            self.apply_finished.emit(False, "Bağlantı yok")
            return

        apply_tag = self._tag_by_name("Cmd.Apply")
        busy_tag = self._tag_by_name("Status.Busy")
        done_tag = self._tag_by_name("Status.Done")
        err_tag = self._tag_by_name("Status.Error")
        errcode_tag = self._tag_by_name("Status.ErrorCode")

        # 1) Setpoint'leri yaz (Cmd.Target_mm vb.)
        for tag_name, value in setpoint_values.items():
            if tag_name == "Cmd.Apply":
                continue
            ok, err = self._write_with_audit(tag_name, value)
            if not ok:
                self.apply_finished.emit(False, f"{tag_name}: {err or 'yazılamadı'}")
                return

        # 2) Cmd.Apply = 1
        if apply_tag:
            ok, err = self._write_with_audit("Cmd.Apply", 1)
            if not ok:
                self.apply_finished.emit(False, f"Apply yazılamadı: {err}")
                return

        # 3) Busy/Done/Error takip (timeout 30s)
        deadline = time.monotonic() + APPLY_TIMEOUT_SEC
        while time.monotonic() < deadline:
            time.sleep(POLL_STATUS_MS / 1000.0)
            status = driver.read_tags([t for t in (busy_tag, done_tag, err_tag) if t])
            done = status.get("Status.Done") if done_tag else False
            err_flag = status.get("Status.Error") if err_tag else False
            if done:
                break
            if err_flag:
                code = 0
                if errcode_tag:
                    r = driver.read_tags([errcode_tag])
                    code = r.get("Status.ErrorCode") or 0
                if apply_tag:
                    driver.write_tag(apply_tag, 0)
                self.apply_finished.emit(False, f"PLC hata (kod: {code})")
                return
        else:
            if apply_tag:
                driver.write_tag(apply_tag, 0)
            self.apply_finished.emit(False, "Zaman aşımı (30s)")
            return

        # 4) Done -> Apply = 0
        if apply_tag:
            driver.write_tag(apply_tag, 0)
        self.apply_finished.emit(True, "Uygulandı")

    def get_writable_tags(self) -> list[TagConfig]:
        """Yazılabilir tag'ler: coil ve holding_register."""
        return [t for t in self.config.tags if t.area in ("coil", "holding_register")]

    def write_single_tag(self, tag_name: str, value: Any) -> None:
        """Tek bir tag'e doğrudan yazar (Apply handshake yok). Audit log'a yazılır."""
        ok, err = self._write_with_audit(tag_name, value)
        self.write_finished.emit(ok, err or ("Yazıldı" if ok else "Hata"))
