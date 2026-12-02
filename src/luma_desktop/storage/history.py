"""SQLite reminder history initialized with ordered, transactional migrations."""

from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
import sqlite3

from luma_desktop.reminders.scheduler import Action, BREAK_KINDS, Kind


def completed_rests(counts: dict[Kind, int]) -> int:
    """Group existing activity records with completed breaks for display."""
    return sum(counts.get(kind, 0) for kind in (*BREAK_KINDS, Kind.ACTIVITY))


@dataclass(frozen=True)
class DailyTotals:
    """Completed and responded prompt counts for one local day."""

    completed: dict[Kind, int] = field(default_factory=dict)
    responded: dict[Kind, int] = field(default_factory=dict)

    @property
    def completion_rate(self) -> float | None:
        """Completed share of answered prompts. None when nothing was answered."""
        answered = sum(self.responded.values())
        if answered == 0:
            return None
        return sum(self.completed.values()) / answered


class ReminderHistory:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, timeout=0.5)
        try:
            with self._db:
                self._db.execute("BEGIN IMMEDIATE")
                version = self._db.execute("PRAGMA user_version").fetchone()[0]
                if version == 0:
                    self._db.execute("""
                        CREATE TABLE reminder_events (
                            id INTEGER PRIMARY KEY,
                            kind TEXT NOT NULL,
                            action TEXT NOT NULL,
                            recorded_at TEXT NOT NULL,
                            local_day TEXT NOT NULL
                        )
                    """)
                    self._db.execute("CREATE INDEX reminders_by_day ON reminder_events(local_day)")
                    self._db.execute("PRAGMA user_version = 1")
                elif version != 1:
                    raise sqlite3.DatabaseError("Unsupported Luma history schema")
        except sqlite3.Error:
            self.close()
            raise

    def record(self, kind: Kind, action: Action, local_now: datetime) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO reminder_events (kind, action, recorded_at, local_day) VALUES (?, ?, ?, ?)",
                (kind, action, local_now.isoformat(), local_now.date().isoformat()),
            )

    def completed(self, day: date) -> dict[Kind, int]:
        rows = self._db.execute(
            "SELECT kind, COUNT(*) FROM reminder_events WHERE local_day = ? AND action = ? GROUP BY kind",
            (day.isoformat(), Action.COMPLETE),
        )
        kinds = {kind.value: kind for kind in Kind}
        return {kinds[kind]: count for kind, count in rows if kind in kinds}

    def daily_totals(self, first_day: date, last_day: date) -> dict[date, DailyTotals]:
        """Totals per day in the inclusive range. Days without events are omitted."""
        rows = self._db.execute(
            "SELECT local_day, kind, action, COUNT(*) FROM reminder_events "
            "WHERE local_day BETWEEN ? AND ? GROUP BY local_day, kind, action",
            (first_day.isoformat(), last_day.isoformat()),
        )
        kinds = {kind.value: kind for kind in Kind}
        buckets: dict[date, dict[str, dict[Kind, int]]] = {}
        for day_text, kind_text, action_text, count in rows:
            kind = kinds.get(kind_text)
            if kind is None:
                continue
            bucket = buckets.setdefault(date.fromisoformat(day_text), {"completed": {}, "responded": {}})
            bucket["responded"][kind] = bucket["responded"].get(kind, 0) + count
            if action_text == Action.COMPLETE:
                bucket["completed"][kind] = bucket["completed"].get(kind, 0) + count
        return {day: DailyTotals(**bucket) for day, bucket in buckets.items()}

    def close(self) -> None:
        self._db.close()
