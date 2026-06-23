from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any


LOGGER = logging.getLogger(__name__)


class SettingsManager:
    """Persists user preferences in settings/settings.json."""

    def __init__(self, settings_path: str | Path = "settings/settings.json") -> None:
        self.settings_path = Path(settings_path)
        self.settings: dict[str, Any] = {}
        self.load()

    def load(self) -> dict[str, Any]:
        if not self.settings_path.exists():
            self.settings = {}
            return self.settings
        try:
            self.settings = json.loads(self.settings_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            LOGGER.warning("Could not load settings: %s", exc)
            self.settings = {}
        return self.settings

    def save(self) -> None:
        try:
            self.settings_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.settings_path.with_suffix(".tmp")
            tmp_path.write_text(
                json.dumps(self.settings, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            tmp_path.replace(self.settings_path)
        except OSError as exc:
            LOGGER.error("Could not save settings: %s", exc)
            raise

    def get(self, key: str, default: Any = None) -> Any:
        return self.settings.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.settings[key] = value
        self.save()

    def update(self, values: dict[str, Any]) -> None:
        self.settings.update(values)
        self.save()
