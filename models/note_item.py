from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4


def _timestamp() -> str:
    return datetime.now().isoformat(timespec="seconds")


@dataclass(slots=True)
class NoteItem:
    """Structured note assigned to one or more photos."""

    photos: list[str]
    description: str
    notes: str = ""
    item_id: str = field(default_factory=lambda: uuid4().hex)
    created_at: str = field(default_factory=_timestamp)
    updated_at: str = field(default_factory=_timestamp)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "NoteItem":
        return cls(
            photos=[str(photo) for photo in data.get("photos", [])],
            description=str(data.get("description", "")),
            notes=str(data.get("notes", "")),
            item_id=str(data.get("item_id") or uuid4().hex),
            created_at=str(data.get("created_at") or _timestamp()),
            updated_at=str(data.get("updated_at") or _timestamp()),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def touch(self) -> None:
        self.updated_at = _timestamp()
