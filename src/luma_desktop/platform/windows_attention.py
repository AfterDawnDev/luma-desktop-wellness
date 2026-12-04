"""Read the current Windows session's availability without tracking apps."""

import ctypes
from ctypes import wintypes
import os


class _LastInput(ctypes.Structure):
    _fields_ = [("size", wintypes.UINT), ("milliseconds", wintypes.DWORD)]


class _MonitorInfo(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD), ("bounds", wintypes.RECT),
        ("work", wintypes.RECT), ("flags", wintypes.DWORD),
    ]


def attention() -> tuple[float, bool]:
    """Return idle seconds and whether a reminder should be suppressed."""
    user = ctypes.windll.user32
    get_input = user.GetLastInputInfo
    get_input.argtypes = [ctypes.POINTER(_LastInput)]
    get_input.restype = wintypes.BOOL
    current_tick = ctypes.windll.kernel32.GetTickCount
    current_tick.restype = wintypes.DWORD
    current_tick.argtypes = []
    last_input = _LastInput(ctypes.sizeof(_LastInput))
    idle = 0.0
    if get_input(ctypes.byref(last_input)):
        elapsed = (current_tick() - last_input.milliseconds) & 0xFFFFFFFF
        if elapsed < 0x80000000:
            idle = elapsed / 1000

    query = ctypes.windll.shell32.SHQueryUserNotificationState
    query.argtypes = [ctypes.POINTER(ctypes.c_int)]
    query.restype = wintypes.LONG
    state = ctypes.c_int()
    suppress = query(ctypes.byref(state)) == 0 and state.value in (1, 2, 3, 4, 6)
    return idle, suppress or _fullscreen_window(user)


def _fullscreen_window(user) -> bool:
    foreground = user.GetForegroundWindow
    foreground.argtypes = []
    foreground.restype = wintypes.HWND
    window = foreground()
    if not window:
        return False
    process = wintypes.DWORD()
    window_process = user.GetWindowThreadProcessId
    window_process.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    window_process.restype = wintypes.DWORD
    window_process(window, ctypes.byref(process))
    if process.value == os.getpid():
        return False
    window_class = user.GetClassNameW
    window_class.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    window_class.restype = ctypes.c_int
    name = ctypes.create_unicode_buffer(128)
    window_class(window, name, len(name))
    if name.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
        return False

    monitor_from_window = user.MonitorFromWindow
    monitor_from_window.argtypes = [wintypes.HWND, wintypes.DWORD]
    monitor_from_window.restype = wintypes.HANDLE
    monitor = monitor_from_window(window, 2)
    get_monitor = user.GetMonitorInfoW
    get_monitor.argtypes = [wintypes.HANDLE, ctypes.POINTER(_MonitorInfo)]
    get_monitor.restype = wintypes.BOOL
    info = _MonitorInfo()
    info.size = ctypes.sizeof(info)
    get_rect = user.GetWindowRect
    get_rect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    get_rect.restype = wintypes.BOOL
    rect = wintypes.RECT()
    if not monitor or not get_monitor(monitor, ctypes.byref(info)) or not get_rect(window, ctypes.byref(rect)):
        return False
    bounds = info.bounds
    # A normal maximized window reserves the taskbar work area.
    return all(abs(getattr(bounds, edge) - getattr(rect, edge)) <= 2
               for edge in ("top", "bottom", "left", "right"))
