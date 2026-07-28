"""Persistent user preferences for the scientific calculator."""

import json
from pathlib import Path


class SettingsStore:
    """Load and save backward-compatible calculator preferences."""

    DEFAULTS: dict[str, object] = {
        "theme": "dark",
        "sound_enabled": True,
        "history_enabled": True,
        "font_size": 34,
    }

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or Path(__file__).resolve().parent / "data" / "settings.json"

    def load(self) -> dict[str, object]:
        """Return validated settings, falling back safely for missing values."""
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
            saved = {}
        if not isinstance(saved, dict):
            saved = {}

        settings = dict(self.DEFAULTS)
        if saved.get("theme") in {"dark", "light"}:
            settings["theme"] = saved["theme"]
        if isinstance(saved.get("sound_enabled"), bool):
            settings["sound_enabled"] = saved["sound_enabled"]
        if isinstance(saved.get("history_enabled"), bool):
            settings["history_enabled"] = saved["history_enabled"]
        if isinstance(saved.get("font_size"), int):
            settings["font_size"] = min(42, max(20, saved["font_size"]))
        return settings

    def save(self, settings: dict[str, object]) -> None:
        """Persist the supported preference keys."""
        valid = {
            key: settings.get(key, default)
            for key, default in self.DEFAULTS.items()
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(valid, indent=2), encoding="utf-8")
