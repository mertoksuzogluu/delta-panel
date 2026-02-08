# -*- coding: utf-8 -*-
"""
Yeniden kullanılabilir UI bileşenleri: bağlantı ışığı, tag tablosu, setpoint form, log alanı.
"""
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QGroupBox,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QDoubleSpinBox,
    QHBoxLayout,
    QComboBox,
    QLineEdit,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor


def connection_light_widget(parent: QWidget) -> tuple[QFrame, QLabel, QPushButton]:
    """Bağlantı durumu etiketi (yeşil/kırmızı) + Reconnect butonu. (frame, label, button) döner."""
    frame = QFrame(parent)
    layout = QHBoxLayout(frame)
    label = QLabel("Bağlantı: —")
    label.setStyleSheet("font-weight: bold; padding: 4px;")
    btn = QPushButton("Yeniden Bağlan")
    layout.addWidget(label)
    layout.addWidget(btn)
    return frame, label, btn


def update_connection_light(label: QLabel, connected: bool) -> None:
    """Bağlantı etiketini günceller (renk + metin)."""
    if connected:
        label.setText("Bağlantı: Bağlı")
        label.setStyleSheet("font-weight: bold; padding: 4px; background: #0a0; color: white; border-radius: 4px;")
    else:
        label.setText("Bağlantı: Bağlı Değil")
        label.setStyleSheet("font-weight: bold; padding: 4px; background: #c00; color: white; border-radius: 4px;")


class TagTableWidget(QTableWidget):
    """Canlı tag değerleri tablosu: Tag adı | Değer | Birim (opsiyonel)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setColumnCount(3)
        self.setHorizontalHeaderLabels(["Tag", "Değer", "Birim"])
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def set_tags(self, tag_values: dict, units: dict[str, str] | None = None) -> None:
        """tag_values: { name: value }. units: { name: "mm" }."""
        units = units or {}
        self.setRowCount(len(tag_values))
        for row, (name, value) in enumerate(tag_values.items()):
            self.setItem(row, 0, QTableWidgetItem(name))
            self.setItem(row, 1, QTableWidgetItem(str(value)))
            self.setItem(row, 2, QTableWidgetItem(units.get(name, "")))


class SetpointGroup(QGroupBox):
    """Setpoint input'lar + Apply butonu. value_changed ve apply_clicked sinyalleri yerine get_values/apply_callback kullanılabilir."""

    def __init__(self, parent=None):
        super().__init__("Setpoint", parent)
        self.setLayout(QGridLayout())
        self._inputs: dict[str, QDoubleSpinBox] = {}
        self._apply_btn = QPushButton("Uygula (Apply)")
        self._apply_btn.setMinimumHeight(36)

    def set_setpoints(self, setpoints: list[dict]) -> None:
        """setpoints: [ {"tag": "Cmd.Target_mm", "label": "Hedef (mm)", "min": 0, "max": 2000, "step": 0.1}, ... ]"""
        layout = self.layout()
        for i, w in enumerate(list(self._inputs.values())):
            layout.removeWidget(w)
        self._inputs.clear()
        for i, sp in enumerate(setpoints):
            tag = sp.get("tag", "")
            label = sp.get("label", tag)
            min_v = sp.get("min", 0)
            max_v = sp.get("max", 10000)
            step = sp.get("step", 1.0)
            layout.addWidget(QLabel(label), i, 0)
            spin = QDoubleSpinBox()
            spin.setRange(min_v, max_v)
            spin.setSingleStep(step)
            spin.setDecimals(2)
            self._inputs[tag] = spin
            layout.addWidget(spin, i, 1)
        layout.addWidget(self._apply_btn, len(setpoints), 0, 1, 2)

    def get_values(self) -> dict[str, float]:
        return {tag: spin.value() for tag, spin in self._inputs.items()}

    def get_apply_button(self) -> QPushButton:
        return self._apply_btn


class DirectWriteGroup(QGroupBox):
    """Tek tag doğrudan yazma: tag seçimi + değer girişi + Yaz butonu."""

    def __init__(self, parent=None):
        super().__init__("PLC'ye doğrudan yaz (tag seç → değer gir → Yaz)", parent)
        layout = QHBoxLayout(self)
        layout.addWidget(QLabel("Tag:"))
        self.tag_combo = QComboBox()
        self.tag_combo.setMinimumWidth(180)
        layout.addWidget(self.tag_combo)
        layout.addWidget(QLabel("Değer:"))
        self.value_edit = QLineEdit()
        self.value_edit.setPlaceholderText("Sayı veya 0/1 (bool)")
        self.value_edit.setMinimumWidth(100)
        layout.addWidget(self.value_edit)
        self.write_btn = QPushButton("Yaz")
        self.write_btn.setMinimumHeight(28)
        layout.addWidget(self.write_btn)

    def set_writable_tags(self, tag_names: list[str]) -> None:
        self.tag_combo.clear()
        self.tag_combo.addItems(tag_names)

    def get_selected_tag(self) -> str:
        return self.tag_combo.currentText() or ""

    def get_value_text(self) -> str:
        return self.value_edit.text().strip()

    def get_write_button(self) -> QPushButton:
        return self.write_btn


class LogArea(QTextEdit):
    """Son N event gösteren salt okunur log. append_log(msg, level) ile eklenir."""

    MAX_LINES = 20

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumHeight(120)

    def append_log(self, msg: str, level: str = "info") -> None:
        from datetime import datetime
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        self.append(line)
        full = self.toPlainText()
        lines = [l for l in full.split("\n") if l.strip()]
        if len(lines) > self.MAX_LINES:
            self.setPlainText("\n".join(lines[-self.MAX_LINES:]))
