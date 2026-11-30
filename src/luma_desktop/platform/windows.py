"""Windows-specific identity and directory conventions."""

import ctypes
from ctypes import wintypes
import os
from pathlib import Path

from luma_desktop import APP_ID, APP_NAME
from luma_desktop.storage.paths import AppPaths


def application_paths() -> AppPaths:
    return AppPaths(config=_app_directory("APPDATA"), local=_app_directory("LOCALAPPDATA"))


def _app_directory(variable: str) -> Path:
    value = os.environ.get(variable)
    if not value or not Path(value).is_absolute():
        raise OSError(f"Windows 未提供有效的 %{variable}% 路径。")
    return Path(value) / APP_NAME


def register_taskbar_identity() -> None:
    register = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
    register.argtypes = [wintypes.LPCWSTR]
    register.restype = wintypes.LONG
    result = register(APP_ID)
    if result < 0:
        raise OSError(f"无法设置 Windows 应用标识（0x{result & 0xFFFFFFFF:08X}）。")
