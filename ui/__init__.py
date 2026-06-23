from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ui.main_window import MainWindow

__all__ = ["MainWindow"]


def __getattr__(name: str) -> Any:
    if name != "MainWindow":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    value = getattr(import_module("ui.main_window"), name)
    globals()[name] = value
    return value
