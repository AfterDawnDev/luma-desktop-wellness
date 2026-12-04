"""Translate Windows clock and power notifications at the Qt boundary."""

from collections.abc import Callable
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QTimer


def is_nonclient_activation(event_type, message) -> bool:
    if bytes(event_type) != b"windows_generic_MSG" or not int(message):
        return False
    return wintypes.MSG.from_address(int(message)).message == 0x0086  # WM_NCACTIVATE


def system_event(message: int, parameter: int) -> str | None:
    if message == 0x001E:  # WM_TIMECHANGE
        return "clock"
    if message == 0x0218:  # WM_POWERBROADCAST
        return {4: "suspend", 7: "resume", 18: "resume"}.get(parameter)
    return None


class WindowsEvents(QAbstractNativeEventFilter):
    def __init__(self, notify: Callable[[str], None]) -> None:
        super().__init__()
        self._notify = notify

    def nativeEventFilter(self, event_type, message):
        if bytes(event_type) in (b"windows_generic_MSG", b"windows_dispatcher_MSG") and int(message):
            native = wintypes.MSG.from_address(int(message))
            event = system_event(native.message, native.wParam)
            if event is not None:
                QTimer.singleShot(0, lambda event=event: self._notify(event))
        return False, 0
