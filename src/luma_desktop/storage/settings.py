"""Versioned configuration with atomic writes."""

from dataclasses import dataclass
import json
from math import isfinite
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


SCHEMA_VERSION = 1


class SettingsError(ValueError):
    """The configuration cannot be used safely."""


@dataclass(frozen=True)
class Settings:
    start_in_tray: bool = False


class SettingsStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> Settings:
        data = self._read()
        return Settings(start_in_tray=data.get("start_in_tray", False))

    def initialize(self) -> Settings:
        if not self.path.exists():
            self.save(Settings())
        return self.load()

    def save(self, settings: Settings) -> None:
        if type(settings.start_in_tray) is not bool:
            raise SettingsError("启动到托盘必须是开或关。")
        data = self._read()
        data["start_in_tray"] = settings.start_in_tray
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = None
        try:
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", dir=self.path.parent,
                prefix=".luma-config-", suffix=".tmp", delete=False,
            ) as handle:
                temp_path = Path(handle.name)
                json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, self.path)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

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
        return data


def _invalid_constant(value: str) -> None:
    raise SettingsError(f"配置中含无法使用的值：{value}。")


def _finite_float(value: str) -> float:
    number = float(value)
    if not isfinite(number):
        raise SettingsError("配置中的数字超出支持范围。")
    return number
