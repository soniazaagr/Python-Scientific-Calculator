"""Persistent storage for completed calculator operations."""

import json
from datetime import datetime
from pathlib import Path


class CalculationHistory:
    """Load and save calculator-history entries in the application data folder."""

    MAX_ENTRIES = 20

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or Path(__file__).resolve().parent / "data" / "history.json"

    def load(self) -> list[dict[str, str]]:
        """Return up to the newest valid saved entries and repair invalid storage."""
        try:
            saved_history = json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
            self._write([])
            return []

        if not isinstance(saved_history, list):
            self._write([])
            return []
        history = [
            entry
            for entry in saved_history
            if isinstance(entry, dict)
            and isinstance(entry.get("expression"), str)
            and isinstance(entry.get("result"), str)
        ]
        history = history[-self.MAX_ENTRIES :]
        timestamp = datetime.now()
        for entry in history:
            try:
                datetime.strptime(
                    f"{entry.get('date', '')} {entry.get('time', '')}",
                    "%Y-%m-%d %H:%M:%S",
                )
            except (TypeError, ValueError):
                entry["date"] = timestamp.strftime("%Y-%m-%d")
                entry["time"] = timestamp.strftime("%H:%M:%S")
        if history != saved_history:
            self._write(history)
        return history

    def add(self, history: list[dict[str, str]], expression: str, result: str) -> None:
        """Append one completed calculation and retain only the newest entries."""
        completed_at = datetime.now()
        history.append(
            {
                "expression": expression,
                "result": result,
                "date": completed_at.strftime("%Y-%m-%d"),
                "time": completed_at.strftime("%H:%M:%S"),
            }
        )
        del history[: -self.MAX_ENTRIES]
        self._write(history)

    def clear(self, history: list[dict[str, str]]) -> None:
        """Remove every in-memory and persisted history entry."""
        history.clear()
        self._write(history)

    def _write(self, history: list[dict[str, str]]) -> None:
        """Create the data file's parent directory and write valid JSON history."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(history, indent=2), encoding="utf-8")
