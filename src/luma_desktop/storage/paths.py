"""Shared application paths, independent of the desktop toolkit."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppPaths:
    config: Path
    local: Path

    @property
    def settings(self) -> Path:
        return self.config / "config.json"

    @property
    def instance_lock(self) -> Path:
        return self.local / "luma.lock"

    @property
    def log(self) -> Path:
        return self.local / "logs" / "luma.log"

    @property
    def database(self) -> Path:
        return self.local / "data" / "luma.db"

    @property
    def cache(self) -> Path:
        return self.local / "cache"

    @property
    def display_recovery(self) -> Path:
        return self.local / "recovery" / "display-session.json"
