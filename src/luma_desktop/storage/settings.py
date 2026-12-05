"""Versioned configuration with atomic writes."""

from dataclasses import asdict, dataclass, fields
import json
from math import isfinite
from pathlib import Path

from luma_desktop.display.schedule import LOWEST_KELVIN, upgrade_schedule

from .atomic import write_json
from .preferences import DisplayPreferences, ReminderPreferences


SCHEMA_VERSION = 1


class SettingsError(ValueError):
    """The configuration cannot be used safely."""


@dataclass(frozen=True)
class Settings:
    start_in_tray: bool = False
    start_on_login: bool = False
    reminders: ReminderPreferences = ReminderPreferences()
    display: DisplayPreferences = DisplayPreferences(work_time=True)
    display_enabled: bool = True


class SettingsStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> Settings:
        data = self._read()
        return self._decode(data)

    def initialize(self) -> Settings:
        if not self.path.exists():
            self.save(Settings())
        return self.load()

    def save(self, settings: Settings) -> None:
        if type(settings.start_in_tray) is not bool:
            raise SettingsError("启动到托盘必须是开或关。")
        if type(settings.start_on_login) is not bool:
            raise SettingsError("开机启动必须是开或关。")
        if type(settings.display_enabled) is not bool:
            raise SettingsError("色温开关的格式无效。")
        data = self._read()
        self._decode(data)
        try:
            settings.reminders.policies()
            settings.display.validate()
        except ValueError as error:
            raise SettingsError(str(error)) from error
        data["start_in_tray"] = settings.start_in_tray
        data["start_on_login"] = settings.start_on_login
        data["display_enabled"] = settings.display_enabled
        for key in ("reminders", "display"):
            data.setdefault(key, {}).update(asdict(getattr(settings, key)))
        write_json(self.path, data)

    def _read(self) -> dict:
        try:
            data = json.loads(
                self.path.read_text(encoding="utf-8"),
                parse_constant=_invalid_constant,
                parse_float=_finite_float,
            )
        except FileNotFoundError:
            return {"schema_version": SCHEMA_VERSION}
        except SettingsError:
            raise
        except (ValueError, RecursionError) as error:
            raise SettingsError("无法读取配置格式。") from error

        if not isinstance(data, dict):
            raise SettingsError("配置文件的内容格式无效。")
        version = data.get("schema_version")
        if type(version) is not int or version != SCHEMA_VERSION:
            raise SettingsError("此版本暂不支持配置文件的版本。")
        if type(data.get("start_in_tray", False)) is not bool:
            raise SettingsError("启动到托盘必须是开或关。")
        if type(data.get("start_on_login", False)) is not bool:
            raise SettingsError("开机启动必须是开或关。")
        if type(data.get("display_enabled", True)) is not bool:
            raise SettingsError("色温开关的格式无效。")
        return data

    @staticmethod
    def _decode(data: dict) -> Settings:
        sections = {}
        for key, model in (("reminders", ReminderPreferences), ("display", DisplayPreferences)):
            values = data.get(key, {})
            if not isinstance(values, dict):
                raise SettingsError(f"配置段 {key} 的格式无效。")
            known = {field.name: values[field.name] for field in fields(model) if field.name in values}
            if key == "display" and "automatic" not in known:
                # Older profiles record their chosen mode in the automatic flag.
                known.setdefault("work_time", Settings.display.work_time)
            if key == "display":
                manual = known.get("manual_kelvin")
                if type(manual) is int and manual < LOWEST_KELVIN:
                    known.setdefault("min_kelvin", 2500)
            if key == "display" and "schedule" in known:
                schedule = known["schedule"]
                if not isinstance(schedule, list) or not all(isinstance(stage, list) for stage in schedule):
                    raise SettingsError("作息色温的时间或温度格式无效。")
                try:
                    known["schedule"] = upgrade_schedule(tuple(tuple(stage) for stage in schedule))
                except ValueError as error:
                    raise SettingsError(str(error)) from error
            sections[key] = model(**known)
        settings = Settings(
            start_in_tray=data.get("start_in_tray", False),
            start_on_login=data.get("start_on_login", False),
            display_enabled=data.get("display_enabled", True),
            **sections,
        )
        try:
            settings.reminders.policies()
            settings.display.validate()
        except ValueError as error:
            raise SettingsError(str(error)) from error
        return settings


def _invalid_constant(value: str) -> None:
    raise SettingsError(f"配置中含无法使用的值：{value}。")


def _finite_float(value: str) -> float:
    number = float(value)
    if not isfinite(number):
        raise SettingsError("配置中的数字超出支持范围。")
    return number
