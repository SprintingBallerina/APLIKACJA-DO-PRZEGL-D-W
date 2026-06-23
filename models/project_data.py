from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from models.note_item import NoteItem


@dataclass(slots=True)
class ProjectData:
    """Serializable project state stored in project.inspektor JSON files."""

    project_name: str = ""
    source_folder: str = ""
    selected_photos: list[str] = field(default_factory=list)
    notes: list[NoteItem] = field(default_factory=list)
    table: list[dict[str, Any]] = field(default_factory=list)
    settings: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ProjectData":
        notes = [NoteItem.from_dict(item) for item in data.get("notes", [])]
        table = data.get("table", [])
        if not isinstance(table, list):
            table = []
        return cls(
            project_name=str(data.get("project_name", "")),
            source_folder=str(data.get("source_folder", "")),
            selected_photos=[str(photo) for photo in data.get("selected_photos", [])],
            notes=notes,
            table=table,
            settings=dict(data.get("settings", {})),
        )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["notes"] = [note.to_dict() for note in self.notes]
        return data

    def refresh_table_from_notes(self) -> None:
        self.table = [
            {
                "item_id": note.item_id,
                "photos": list(note.photos),
                "description": note.description,
                "notes": note.notes,
            }
            for note in self.notes
        ]
