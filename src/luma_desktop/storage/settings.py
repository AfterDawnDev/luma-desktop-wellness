"""Versioned configuration with atomic writes."""

from dataclasses import asdict, dataclass, fields
import json
from math import isfinite
from pathlib import Path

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
    display: DisplayPreferences = DisplayPreferences()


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
        data = self._read()
        self._decode(data)
        try:
            settings.reminders.policies()
            settings.display.validate()
        except ValueError as error:
            raise SettingsError(str(error)) from error
        data["start_in_tray"] = settings.start_in_tray
        data["start_on_login"] = settings.start_on_login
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
        return data

    @staticmethod
    def _decode(data: dict) -> Settings:
        sections = {}
        for key, model in (("reminders", ReminderPreferences), ("display", DisplayPreferences)):
            values = data.get(key, {})
            if not isinstance(values, dict):
                raise SettingsError(f"配置段 {key} 的格式无效。")
            sections[key] = model(**{field.name: values[field.name] for field in fields(model)
                                      if field.name in values})
        settings = Settings(
            start_in_tray=data.get("start_in_tray", False),
            start_on_login=data.get("start_on_login", False),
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
