"""Windows display path and GDI backend. Importing it does not write to a display."""

import ctypes as c
from ctypes import wintypes

from luma_desktop.display.gamma import Monitor, Ramp


U32 = c.c_uint32
I32 = c.c_int32
RAMP = c.c_uint16 * 768


class _Luid(c.Structure):
    _fields_ = [("low", U32), ("high", I32)]


class _Source(c.Structure):
    _fields_ = [("adapter", _Luid), ("id", U32), ("mode", U32), ("status", U32)]


class _Target(c.Structure):
    _fields_ = [("adapter", _Luid), ("id", U32), ("mode", U32), ("technology", U32),
                ("rotation", U32), ("scaling", U32), ("refresh_rate", U32 * 2),
                ("scan", U32), ("available", I32), ("status", U32)]


class _Path(c.Structure):
    _fields_ = [("source", _Source), ("target", _Target), ("flags", U32)]


class _Mode(c.Structure):
    # DISPLAYCONFIG_MODE_INFO. The union's largest member is the 48-byte target mode.
    _fields_ = [("type", U32), ("id", U32), ("adapter", _Luid), ("mode", c.c_uint64 * 6)]


class _Header(c.Structure):
    _fields_ = [("type", U32), ("size", U32), ("adapter", _Luid), ("id", U32)]


class _SourceName(c.Structure):
    _fields_ = [("header", _Header), ("name", c.c_wchar * 32)]


class _TargetName(c.Structure):
    _fields_ = [("header", _Header), ("flags", U32), ("technology", U32),
                ("manufacturer", c.c_uint16), ("product", c.c_uint16), ("connector", U32),
                ("label", c.c_wchar * 64), ("path", c.c_wchar * 128)]


class _AdvancedColor(c.Structure):
    _fields_ = [("header", _Header), ("flags", U32), ("encoding", U32), ("bits", U32)]


class _AdvancedColor2(c.Structure):
    _fields_ = _AdvancedColor._fields_ + [("mode", U32)]


class WindowsGammaBackend:
    def __init__(self) -> None:
        user, gdi = c.windll.user32, c.windll.gdi32
        self._sizes = user.GetDisplayConfigBufferSizes
        self._sizes.argtypes = [U32, c.POINTER(U32), c.POINTER(U32)]
        self._sizes.restype = I32
        self._paths = user.QueryDisplayConfig
        self._paths.argtypes = [
            U32, c.POINTER(U32), c.POINTER(_Path), c.POINTER(U32), c.POINTER(_Mode), c.c_void_p,
        ]
        self._paths.restype = I32
        self._info = user.DisplayConfigGetDeviceInfo
        self._info.argtypes = [c.POINTER(_Header)]
        self._info.restype = I32

        self._create = gdi.CreateDCW
        self._create.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR, c.c_void_p]
        self._create.restype = wintypes.HDC
        self._delete = gdi.DeleteDC
        self._delete.argtypes = [wintypes.HDC]
        self._delete.restype = wintypes.BOOL
        self._get_gamma, self._set_gamma = gdi.GetDeviceGammaRamp, gdi.SetDeviceGammaRamp
        for function in (self._get_gamma, self._set_gamma):
            function.argtypes = [wintypes.HDC, c.POINTER(RAMP)]
            function.restype = wintypes.BOOL

    def _active_paths(self) -> list[_Path]:
        for _ in range(3):
            paths, modes = U32(), U32()
            result = self._sizes(2, c.byref(paths), c.byref(modes))
            if result != 0:
                break
            if not paths.value or not modes.value:
                return []
            path_buffer, mode_buffer = (_Path * paths.value)(), (_Mode * modes.value)()
            result = self._paths(2, c.byref(paths), path_buffer, c.byref(modes), mode_buffer, None)
            if result == 0:
                return list(path_buffer[:paths.value])
            if result != 122:  # ERROR_INSUFFICIENT_BUFFER after a topology change.
                break
        raise OSError(f"Windows 无法核对显示器配置（{result}）。")

    def _device_info(self, output, request: int, path) -> bool:
        output.header = _Header(request, c.sizeof(output), path.adapter, path.id)
        return self._info(c.byref(output.header)) == 0

    def _color_status(self, target: _Target) -> str:
        modern = _AdvancedColor2()
        if self._device_info(modern, 15, target):
            return "HDR 或高级色彩已启用" if modern.mode != 0 or modern.flags & 2 else ""
        legacy = _AdvancedColor()
        if not self._device_info(legacy, 9, target):
            return "无法核实 HDR／高级色彩状态"
        return "HDR 或高级色彩已启用" if legacy.flags & 6 else ""

    def monitors(self) -> list[Monitor]:
        result = []
        for index, path in enumerate(self._active_paths(), start=1):
            source, target = _SourceName(), _TargetName()
            has_source = self._device_info(source, 1, path.source)
            has_target = self._device_info(target, 2, path.target)
            blocked = ""
            if not (has_source and has_target and path.target.available):
                blocked = "无法确认显示路径"
            else:
                blocked = self._color_status(path.target)
            result.append(Monitor(target.path.casefold(), source.name,
                                  target.label or f"显示器 {index}", blocked))
        return result

    def _gamma(self, monitor: Monitor, values: RAMP, function) -> None:
        dc = self._create(monitor.source, monitor.source, None, None)
        if not dc:
            raise OSError("驱动无法打开显示设备")
        try:
            if not function(dc, c.byref(values)):
                raise OSError("驱动拒绝访问 Gamma 曲线")
        finally:
            self._delete(dc)

    def read(self, monitor: Monitor) -> Ramp:
        values = RAMP()
        self._gamma(monitor, values, self._get_gamma)
        return tuple(values)

    def write(self, monitor: Monitor, ramp: Ramp) -> None:
        paths = [item for item in self.monitors() if item.source == monitor.source]
        if len(paths) != 1 or paths[0].identity != monitor.identity or paths[0].blocked:
            raise OSError("显示设备或色彩模式已改变，已停止写入")
        self._gamma(monitor, RAMP(*ramp), self._set_gamma)
