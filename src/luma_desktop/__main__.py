"""Run Luma from its installed package or source tree."""

import logging
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from luma_desktop import APP_ID, APP_NAME
from luma_desktop.core.application import run_application
from luma_desktop.platform.windows import application_paths, register_taskbar_identity


def main() -> int:
    if sys.platform != "win32":
        print("此版本的 Luma 支持 Windows 10/11。", file=sys.stderr)
        return 1
    try:
        register_taskbar_identity()
    except OSError as error:
        logging.warning("%s", error)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationDomain(APP_ID)
    app.setDesktopFileName(APP_ID)
    try:
        return run_application(app, application_paths())
    except OSError as error:
        QMessageBox.critical(None, APP_NAME, f"无法启动 Luma。\n{error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
