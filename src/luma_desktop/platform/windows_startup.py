"""User-level start-on-login entry, kept behind a Windows adapter."""

from pathlib import Path
import sys

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "Luma"


class WinRegistry:
    """Current-user registry access. winreg is imported only when used."""

    def read(self, key: str, name: str) -> str | None:
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
                value, _ = winreg.QueryValueEx(handle, name)
        except FileNotFoundError:
            return None
        return value if isinstance(value, str) else None

    def write(self, key: str, name: str, value: str) -> None:
        import winreg

        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as handle:
            winreg.SetValueEx(handle, name, 0, winreg.REG_SZ, value)

    def delete(self, key: str, name: str) -> None:
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as handle:
                winreg.DeleteValue(handle, name)
        except FileNotFoundError:
            pass


def startup_command() -> str:
    """The sign-in command for this installation: the executable plus module when not frozen."""
    executable = Path(sys.executable)
    if getattr(sys, "frozen", False):
        return f'"{executable}"'
    pythonw = executable.with_name("pythonw.exe")
    if pythonw.exists():
        executable = pythonw
    return f'"{executable}" -m luma_desktop'


class StartupEntry:
    """The per-user Run entry. `set_enabled` rewrites a stale command."""

    def __init__(
        self, registry=None, command: str | None = None,
        key: str = RUN_KEY, name: str = VALUE_NAME,
    ) -> None:
        self.registry = registry if registry is not None else WinRegistry()
        self.command = command if command is not None else startup_command()
        self.key = key
        self.name = name

    @property
    def supported(self) -> bool:
        return sys.platform == "win32"

    def is_enabled(self) -> bool:
        return self.registry.read(self.key, self.name) is not None

    def is_current(self) -> bool:
        return self.registry.read(self.key, self.name) == self.command

    def set_enabled(self, enabled: bool) -> None:
        if enabled:
            if not self.is_current():
                self.registry.write(self.key, self.name, self.command)
        elif self.is_enabled():
            self.registry.delete(self.key, self.name)
