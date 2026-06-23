from __future__ import annotations

import tkinter as tk
from tkinter import scrolledtext, ttk
from typing import Callable

from models.note_item import NoteItem


class TableFrame(ttk.LabelFrame):
    """Editable table of photo groups, descriptions, and user notes."""

    def __init__(
        self,
        master: tk.Misc,
        on_note_selected: Callable[[str], None],
        on_notes_changed: Callable[[str, str], None],
    ) -> None:
        super().__init__(master, text="Table", padding=6)
        self.on_note_selected = on_note_selected
        self.on_notes_changed = on_notes_changed
        self._notes_by_id: dict[str, NoteItem] = {}

        columns = ("photos", "description", "notes")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("photos", text="Photos")
        self.tree.heading("description", text="Description")
        self.tree.heading("notes", text="Notes")
        self.tree.column("photos", width=160, minwidth=120, stretch=True)
        self.tree.column("description", width=260, minwidth=160, stretch=True)
        self.tree.column("notes", width=180, minwidth=120, stretch=True)

        yscroll = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        xscroll = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>", self._on_double_click)

    def set_notes(self, notes: list[NoteItem]) -> None:
        self._notes_by_id = {note.item_id: note for note in notes}
        for item in self.tree.get_children():
            self.tree.delete(item)
        for note in notes:
            self._insert_or_update(note)

    def upsert_note(self, note: NoteItem) -> None:
        self._notes_by_id[note.item_id] = note
        self._insert_or_update(note)
        self.tree.selection_set(note.item_id)
        self.tree.see(note.item_id)

    def selected_note_id(self) -> str | None:
        selection = self.tree.selection()
        return str(selection[0]) if selection else None

    def _insert_or_update(self, note: NoteItem) -> None:
        values = (
            ", ".join(note.photos),
            note.description,
            note.notes,
        )
        if self.tree.exists(note.item_id):
            self.tree.item(note.item_id, values=values)
        else:
            self.tree.insert("", tk.END, iid=note.item_id, values=values)

    def _on_select(self, _event: tk.Event) -> None:
        note_id = self.selected_note_id()
        if note_id:
            self.on_note_selected(note_id)

    def _on_double_click(self, event: tk.Event) -> None:
        region = self.tree.identify_region(event.x, event.y)
        column = self.tree.identify_column(event.x)
        if region != "cell" or column != "#3":
            return
        note_id = self.selected_note_id()
        if not note_id:
            return
        note = self._notes_by_id.get(note_id)
        if note is None:
            return
        self._open_notes_editor(note)

    def _open_notes_editor(self, note: NoteItem) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Edit notes")
        dialog.geometry("520x320")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        text = scrolledtext.ScrolledText(dialog, wrap=tk.WORD, undo=True)
        text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        text.insert("1.0", note.notes)

        buttons = ttk.Frame(dialog, padding=(8, 0, 8, 8))
        buttons.pack(fill=tk.X)

        def save() -> None:
            new_notes = text.get("1.0", tk.END).strip()
            note.notes = new_notes
            note.touch()
            self._insert_or_update(note)
            self.on_notes_changed(note.item_id, new_notes)
            dialog.destroy()

        ttk.Button(buttons, text="Save", command=save).pack(side=tk.RIGHT)
        ttk.Button(buttons, text="Cancel", command=dialog.destroy).pack(side=tk.RIGHT, padx=(0, 4))
