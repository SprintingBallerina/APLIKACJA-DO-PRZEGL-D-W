from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from core.export_manager import ExportManager
    from core.photo_manager import PhotoManager
    from core.project_manager import ProjectManager
    from core.settings_manager import SettingsManager
    from core.speech_manager import SpeechManager

__all__ = [
    "ExportManager",
    "PhotoManager",
    "ProjectManager",
    "SettingsManager",
    "SpeechManager",
]

_EXPORTS = {
    "ExportManager": ("core.export_manager", "ExportManager"),
    "PhotoManager": ("core.photo_manager", "PhotoManager"),
    "ProjectManager": ("core.project_manager", "ProjectManager"),
    "SettingsManager": ("core.settings_manager", "SettingsManager"),
    "SpeechManager": ("core.speech_manager", "SpeechManager"),
}


def __getattr__(name: str) -> Any:
    if name not in _EXPORTS:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    module_name, attribute = _EXPORTS[name]
    value = getattr(import_module(module_name), attribute)
    globals()[name] = value
    return value
