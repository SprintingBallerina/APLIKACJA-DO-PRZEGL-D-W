from __future__ import annotations

import tkinter as tk
from tkinter import scrolledtext, ttk
from typing import Callable


class NoteFrame(ttk.LabelFrame):
    """Voice note controls and editable transcription text."""

    def __init__(
        self,
        master: tk.Misc,
        on_record: Callable[[], None],
        on_stop: Callable[[], None],
        on_save: Callable[[], None],
        on_clear: Callable[[], None],
    ) -> None:
        super().__init__(master, text="Voice note", padding=6)
        self.on_record = on_record
        self.on_stop = on_stop
        self.on_save = on_save
        self.on_clear = on_clear

        controls = ttk.Frame(self)
        controls.pack(fill=tk.X, pady=(0, 6))
        self.record_button = ttk.Button(controls, text="🎤 Record", command=self.on_record)
        self.record_button.pack(side=tk.LEFT, padx=(0, 4))
        self.stop_button = ttk.Button(controls, text="■ Stop", command=self.on_stop, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT)
        self.status_label = ttk.Label(controls, text="")
        self.status_label.pack(side=tk.LEFT, padx=(10, 0))

        self.text = scrolledtext.ScrolledText(self, wrap=tk.WORD, height=10, undo=True)
        self.text.pack(fill=tk.BOTH, expand=True)
        self.text.bind("<Control-a>", self._select_all)
        self.text.bind("<Control-A>", self._select_all)

        buttons = ttk.Frame(self)
        buttons.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(buttons, text="Save note", command=self.on_save).pack(side=tk.LEFT)
        ttk.Button(buttons, text="Clear note", command=self.on_clear).pack(side=tk.LEFT, padx=(4, 0))

    def set_recording(self, recording: bool) -> None:
        self.record_button.configure(state=tk.DISABLED if recording else tk.NORMAL)
        self.stop_button.configure(state=tk.NORMAL if recording else tk.DISABLED)
        self.set_status("Recording..." if recording else "")

    def set_status(self, text: str) -> None:
        self.status_label.configure(text=text)

    def get_text(self) -> str:
        return self.text.get("1.0", tk.END).strip()

    def set_text(self, value: str) -> None:
        self.text.delete("1.0", tk.END)
        self.text.insert("1.0", value)

    def append_text(self, value: str) -> None:
        current = self.get_text()
        self.set_text(f"{current}\n{value}".strip() if current else value)

    def clear(self) -> None:
        self.text.delete("1.0", tk.END)

    def _select_all(self, _event: tk.Event) -> str:
        self.text.tag_add(tk.SEL, "1.0", tk.END)
        self.text.mark_set(tk.INSERT, "1.0")
        self.text.see(tk.INSERT)
        return "break"
