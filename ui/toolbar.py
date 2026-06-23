from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable


class Toolbar(ttk.Frame):
    """Top action bar for project, folder, and export commands."""

    def __init__(
        self,
        master: tk.Misc,
        on_open_folder: Callable[[], None],
        on_open_project: Callable[[], None],
        on_save_project: Callable[[], None],
        on_save_project_as: Callable[[], None],
        on_export: Callable[[], None],
    ) -> None:
        super().__init__(master, padding=(6, 4))
        self._add_button("Open folder", on_open_folder)
        self._add_button("Open project", on_open_project)
        self._add_separator()
        self._add_button("Save", on_save_project)
        self._add_button("Save as", on_save_project_as)
        self._add_separator()
        self._add_button("Export", on_export)

    def _add_button(self, text: str, command: Callable[[], None]) -> None:
        button = ttk.Button(self, text=text, command=command)
        button.pack(side=tk.LEFT, padx=(0, 4))

    def _add_separator(self) -> None:
        separator = ttk.Separator(self, orient=tk.VERTICAL)
        separator.pack(side=tk.LEFT, fill=tk.Y, padx=6)
