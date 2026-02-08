# -*- coding: utf-8 -*-
"""
Ana pencere: makine seçimi, bağlantı ışığı, tag tablosu, setpoint + Apply, log alanı.
"""
import logging
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QMainWindow,
    QMessageBox,
    QStatusBar,
    QVBoxLayout,
    QWidget,
    QHBoxLayout,
    QLabel,
)
from PySide6.QtCore import QTimer, QThread

from app.core.config import load_config, AppConfig
from app.core.scheduler import PollingScheduler
from app.services.connection_service import ConnectionService
from app.services.tag_service import TagService
from app.services.command_service import CommandService
from app.ui.widgets import (
    connection_light_widget,
    update_connection_light,
    TagTableWidget,
    SetpointGroup,
    DirectWriteGroup,
    LogArea,
)

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    def __init__(self, config_path: str | Path | None = None):
        super().__init__()
        self.setWindowTitle("Mertsis PLC Panel — Operatör")
        self.setMinimumSize(700, 550)

        # Config yükle (varsayılan: configs/machine_example.yaml)
        if config_path is None:
            config_path = Path(__file__).resolve().parents[2] / "configs" / "machine_example.yaml"
        self.config_path = Path(config_path)
        try:
            self.config = load_config(self.config_path)
        except Exception as e:
            logger.exception("Config yüklenemedi: %s", e)
            QMessageBox.critical(self, "Hata", f"Konfigürasyon yüklenemedi:\n{e}")
            self.config = None
            central = QWidget()
            central.setLayout(QVBoxLayout())
            central.layout().addWidget(QLabel("Config hatası. configs/machine_example.yaml kontrol edin."))
            self.setCentralWidget(central)
            return

        # Servisler
        self.connection_service = ConnectionService(self.config)
        self.tag_service = TagService(self.config, self.connection_service)
        self.command_service = CommandService(self.config, self.connection_service)

        # UI
        central = QWidget()
        layout = QVBoxLayout(central)

        # Üst: makine + bağlantı + reconnect
        top = QHBoxLayout()
        top.addWidget(QLabel("Makine:"))
        self.machine_combo = QComboBox()
        self.machine_combo.addItem(self.config.machine.name)
        self.machine_combo.setEnabled(False)
        top.addWidget(self.machine_combo)
        conn_frame, self.conn_label, self.reconnect_btn = connection_light_widget(self)
        top.addWidget(conn_frame)
        layout.addLayout(top)

        # Son okuma zamanı
        self.last_read_label = QLabel("Son okuma: —")
        layout.addWidget(self.last_read_label)

        # Orta: tag tablosu
        self.tag_table = TagTableWidget()
        layout.addWidget(self.tag_table)

        # Setpoint + Apply
        setpoints_config = [
            {"tag": sp.tag, "label": sp.label, "min": sp.min, "max": sp.max, "step": sp.step}
            for sp in self.config.ui.setpoints
        ]
        self.setpoint_group = SetpointGroup()
        self.setpoint_group.set_setpoints(setpoints_config)
        layout.addWidget(self.setpoint_group)

        # Doğrudan tag yazma (eşzamanlı okuma sırasında tek tag yaz)
        self.direct_write_group = DirectWriteGroup()
        writable = self.command_service.get_writable_tags()
        self.direct_write_group.set_writable_tags([t.name for t in writable])
        self._writable_tags = {t.name: t for t in writable}
        layout.addWidget(self.direct_write_group)

        # Alt: log
        self.log_area = LogArea()
        layout.addWidget(QLabel("Olay / Uyarı"))
        layout.addWidget(self.log_area)

        self.setCentralWidget(central)
        self.statusBar().showMessage("Hazır")

        # Sinyal bağlantıları
        self.connection_service.set_on_status_change(self._on_connection_status)
        self.tag_service.tags_updated.connect(self._on_tags_updated)
        self.tag_service.last_read_time_updated.connect(self.last_read_label.setText)
        self.tag_service.connection_lost.connect(self._on_connection_lost)
        self.command_service.apply_finished.connect(self._on_apply_finished)
        self.command_service.write_finished.connect(self._on_write_finished)
        self.reconnect_btn.clicked.connect(self._do_reconnect)
        self.setpoint_group.get_apply_button().clicked.connect(self._do_apply)
        self.direct_write_group.get_write_button().clicked.connect(self._do_direct_write)

        # Scheduler: periyodik okuma
        self.scheduler = PollingScheduler(
            self.config.machine.poll_ms,
            self.tag_service.read_once,
            name="plc_poll",
        )
        self.scheduler.start_qt(QTimer)

        # İlk bağlantı
        self.log_area.append_log("Uygulama başlatıldı.")
        if self.connection_service.connect():
            self.log_area.append_log("PLC'ye bağlanıldı.")
        else:
            self.log_area.append_log("PLC bağlantısı kurulamadı. 'Yeniden Bağlan' deneyin veya simulate modunda çalışıyor olabilir.", "warn")

    def _on_connection_status(self, connected: bool) -> None:
        update_connection_light(self.conn_label, connected)

    def _on_connection_lost(self) -> None:
        self.log_area.append_log("Bağlantı kaybedildi.", "warn")

    def _on_tags_updated(self, tag_values: dict) -> None:
        self.tag_table.set_tags(tag_values)

    def _on_apply_finished(self, success: bool, message: str) -> None:
        if success:
            self.log_area.append_log("Apply başarılı.")
            self.statusBar().showMessage("Uygulandı")
        else:
            self.log_area.append_log(f"Apply hatası: {message}", "error")
            self.statusBar().showMessage(message)
            QMessageBox.warning(self, "Apply", message)

    def _on_write_finished(self, success: bool, message: str) -> None:
        if success:
            self.log_area.append_log("Tag yazıldı.")
            self.statusBar().showMessage("Yazıldı")
        else:
            self.log_area.append_log(f"Yazma hatası: {message}", "error")
            self.statusBar().showMessage(message)

    def _do_direct_write(self) -> None:
        tag_name = self.direct_write_group.get_selected_tag()
        if not tag_name:
            self.log_area.append_log("Tag seçin.")
            return
        text = self.direct_write_group.get_value_text()
        if not text:
            self.log_area.append_log("Değer girin.")
            return
        tag_config = self._writable_tags.get(tag_name)
        if not tag_config:
            return
        try:
            if tag_config.type == "bool":
                value = text.lower() in ("1", "true", "evet", "on", "yes")
            elif tag_config.type == "float":
                value = float(text.replace(",", "."))
            else:
                value = int(float(text))
        except ValueError:
            self.log_area.append_log("Geçersiz değer (sayı veya 0/1).")
            return
        self.log_area.append_log(f"Yazılıyor: {tag_name} = {value}")
        thread = QThread(self)
        thread.started.connect(lambda: self.command_service.write_single_tag(tag_name, value))
        thread.start()

    def _do_reconnect(self) -> None:
        self.log_area.append_log("Yeniden bağlanılıyor...")
        if self.connection_service.reconnect():
            self.log_area.append_log("Bağlantı kuruldu.")
        else:
            self.log_area.append_log("Bağlantı kurulamadı.")

    def _do_apply(self) -> None:
        values = self.setpoint_group.get_values()
        if not values:
            self.log_area.append_log("Setpoint değeri girilmedi.")
            return
        self.log_area.append_log(f"Apply gönderiliyor: {values}")
        self.statusBar().showMessage("Apply bekleniyor...")
        # Uzun süren handshake UI'yi dondurmasın diye ayrı thread'de çalıştır
        thread = QThread(self)
        thread.started.connect(lambda: self.command_service.apply_setpoints(values))
        self.command_service.apply_finished.connect(thread.quit)
        thread.start()

    def closeEvent(self, event) -> None:
        self.scheduler.stop()
        self.connection_service.disconnect()
        event.accept()
