"""Display-independent gamma rules and a crash recovery journal."""

from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Protocol

from luma_desktop.storage.atomic import write_json


Ramp = tuple[int, ...]


@dataclass(frozen=True)
class Monitor:
    identity: str
    source: str
    label: str
    blocked: str = ""


class GammaBackend(Protocol):
    def monitors(self) -> list[Monitor]: ...
    def read(self, monitor: Monitor) -> Ramp: ...
    def write(self, monitor: Monitor, ramp: Ramp) -> None: ...


@dataclass(frozen=True)
class DisplayStatus:
    message: str
    applied: int = 0
    recovery_pending: bool = False
    blocked: bool = False
    verified_kelvins: tuple[int, ...] = ()


@dataclass(frozen=True)
class _Recovery:
    original: Ramp
    previous: Ramp
    target: Ramp


def _as_ramp(values) -> Ramp:
    if not isinstance(values, (list, tuple)) or len(values) != 768:
        raise ValueError("色彩曲线长度无效。")
    if any(type(value) is not int or not 0 <= value <= 65535 for value in values):
        raise ValueError("色彩曲线数值无效。")
    return tuple(values)


def _matches(left: Ramp, right: Ramp) -> bool:
    # Some devices return the eight significant bits in a different 16-bit representation.
    return all(abs(a - b) <= 257 for a, b in zip(left, right, strict=True))


def warmer(original: Ramp, kelvin: int) -> Ramp:
    """Interpolate a practical RGB warming curve relative to the captured baseline."""
    if not 2500 <= kelvin <= 6500:
        raise ValueError("色温超出了 2500–6500 K 范围。")
    # Practical relative RGB gains, not a measured monitor white point.
    anchors = [(2500, .64, .35), (3500, .77, .58), (4500, .87, .76),
               (5500, .94, .90), (6500, 1., 1.)]
    for (low, g0, b0), (high, g1, b1) in zip(anchors, anchors[1:]):
        if kelvin <= high:
            progress = (kelvin - low) / (high - low)
            gains = (1., g0 + progress * (g1 - g0), b0 + progress * (b1 - b0))
            return tuple(round(value * gains[index // 256]) for index, value in enumerate(original))
    raise ValueError("Unreachable temperature")


class GammaService:
    def __init__(self, backend: GammaBackend, journal: Path) -> None:
        self.backend = backend
        self.journal = journal
        self._records: dict[str, _Recovery] = {}
        self._verified_kelvins: dict[str, int] = {}
        self._journal_error = ""
        try:
            data = json.loads(journal.read_text(encoding="utf-8"))
            if data["version"] != 1 or not isinstance(data["monitors"], dict):
                raise ValueError("unsupported display recovery")
            self._records = {
                key: _Recovery(*(_as_ramp(value[field]) for field in ("original", "previous", "target")))
                for key, value in data["monitors"].items()
            }
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            self._journal_error = "无法读取上次显示恢复记录，已停用 Luma 色温。"
        self.needs_recovery = bool(self._records or self._journal_error)

    def _save(self, identity: str, entry: _Recovery | None) -> None:
        records = self._records.copy()
        if entry is None:
            records.pop(identity, None)
        else:
            records[identity] = entry
        if records:
            write_json(self.journal, {
                "version": 1, "monitors": {key: vars(value) for key, value in records.items()},
            })
        else:
            self.journal.unlink(missing_ok=True)
        self._records = records

    def _safe_monitors(self) -> tuple[list[Monitor], list[str]]:
        monitors = self.backend.monitors()
        source_counts = Counter(monitor.source for monitor in monitors)
        identities = Counter(monitor.identity for monitor in monitors)
        safe, notes = [], []
        for monitor in monitors:
            reason = monitor.blocked
            if not monitor.identity or not monitor.source:
                reason = reason or "无法确认设备身份"
            elif identities[monitor.identity] > 1 or source_counts[monitor.source] > 1:
                reason = reason or "镜像或共享显示路径"
            if reason:
                notes.append(f"{monitor.label}：{reason}")
            else:
                safe.append(monitor)
        if not monitors:
            notes.append("找不到可信任的显示器。")
        return safe, notes

    def inspect(self) -> DisplayStatus:
        safe, notes = self._safe_monitors()
        notes[:0] = [f"{monitor.label}：可尝试使用 Gamma" for monitor in safe]
        return DisplayStatus("\n".join(notes), recovery_pending=self.needs_recovery)

    def apply(self, kelvin: int) -> DisplayStatus:
        if self.needs_recovery:
            return DisplayStatus(self._journal_error or "上次的显示设置待恢复，请先点击恢复。",
                                 recovery_pending=True, blocked=True)
        safe, notes = self._safe_monitors()
        verified = []
        interrupted = False
        for monitor in safe:
            try:
                effective = self._apply_one(monitor, kelvin)
                verified.append(effective)
                if effective != kelvin:
                    notes.append(f"{monitor.label}：驱动未应用 {kelvin} K，继续使用 {effective} K。")
            except (OSError, ValueError) as error:
                interrupted |= monitor.identity in self._records
                notes.append(f"{monitor.label}：{error}")
        absent = self._records.keys() - {monitor.identity for monitor in safe}
        if absent:
            notes.append("部分已设置的显示器已断开，或进入了 HDR／高级色彩。")
        applied = len(verified)
        prefix = f"{applied} 台显示器已核对，目标色温 {kelvin} K。" if applied else "色温未应用。"
        return DisplayStatus(
            "\n".join((prefix, *notes)), applied,
            blocked=bool(absent or interrupted or not applied),
            verified_kelvins=tuple(verified),
        )

    def _apply_one(self, monitor: Monitor, kelvin: int) -> int:
        current = _as_ramp(self.backend.read(monitor))
        record = self._records.get(monitor.identity)
        previous_kelvin = self._verified_kelvins.get(monitor.identity)
        if record is not None and not _matches(current, record.target):
            raise OSError("颜色已被系统或其他程序更改，暂停写入")
        original = record.original if record else current
        desired = warmer(original, kelvin)
        if _matches(current, desired):
            self._verified_kelvins[monitor.identity] = kelvin
            return kelvin
        if record is None and any(
            abs(current[index] - current[channel * 256 + index]) > 2048
            for channel in (1, 2) for index in (128, 192, 255)
        ):
            raise OSError("检测到可能已有校色或夜间模式，未覆盖")
        self._save(monitor.identity, _Recovery(original, current, desired))
        write_error = None
        try:
            self.backend.write(monitor, desired)
        except (OSError, ValueError) as error:
            write_error = error
        observed = _as_ramp(self.backend.read(monitor))
        if _matches(observed, desired):
            self._verified_kelvins[monitor.identity] = kelvin
            return kelvin
        if _matches(observed, current):
            self._save(monitor.identity, record)
            if previous_kelvin is not None:
                return previous_kelvin
        else:
            self._restore_one(monitor)
        raise OSError("驱动未应用所请求的色温") from write_error

    def _restore_one(self, monitor: Monitor) -> None:
        record = self._records[monitor.identity]
        current = _as_ramp(self.backend.read(monitor))
        if current != record.original:
            if not (_matches(current, record.target) or _matches(current, record.previous)):
                raise OSError("当前曲线不属于 Luma，已保留当前显示设置")
            self.backend.write(monitor, record.original)
            if not _matches(_as_ramp(self.backend.read(monitor)), record.original):
                raise OSError("驱动未确认恢复原始曲线")
        self._save(monitor.identity, None)
        self._verified_kelvins.pop(monitor.identity, None)

    def restore(self, *, explicit: bool = False) -> DisplayStatus:
        if self._journal_error:
            return DisplayStatus(self._journal_error, recovery_pending=True, blocked=True)
        self._verified_kelvins.clear()
        if not self._records:
            return DisplayStatus("色温已关闭。")
        if self.needs_recovery and not explicit:
            return DisplayStatus("上次的显示设置待恢复。", recovery_pending=True, blocked=True)
        safe, _ = self._safe_monitors()
        notes = []
        for monitor in safe:
            if monitor.identity not in self._records:
                continue
            try:
                self._restore_one(monitor)
            except (OSError, ValueError) as error:
                notes.append(f"{monitor.label}：{error}")
        self.needs_recovery = bool(self._records)
        if self.needs_recovery:
            notes.append("仍有显示器待恢复。请检查连接、HDR 或其他调色软件后再试。")
        return DisplayStatus(" ".join(notes) or "已恢复 Luma 改动过的显示器。",
                             recovery_pending=self.needs_recovery, blocked=self.needs_recovery)
