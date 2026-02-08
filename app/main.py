# -*- coding: utf-8 -*-
"""
Mertsis PLC Panel — giriş noktası.
"""
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from app.core.audit import setup_app_logging
from app.ui.main_window import MainWindow


def main() -> None:
    # Proje kökü: app/main.py -> parents[1] = mertsis-plc-panel
    root = Path(__file__).resolve().parents[1]
    setup_app_logging(root / "logs")

    app = QApplication(sys.argv)
    app.setApplicationName("Mertsis PLC Panel")
    app.setOrganizationName("Mertsis")

    # Config yolu: komut satırı argümanı veya varsayılan
    config_path = root / "configs" / "machine_example.yaml"
    if len(sys.argv) > 1:
        p = Path(sys.argv[1])
        config_path = (root / p) if not p.is_absolute() else p

    win = MainWindow(config_path)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
