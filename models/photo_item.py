from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class PhotoItem:
    """Represents one image loaded into the inspection project."""

    path: str
    filename: str
    selected: bool = False

    @classmethod
    def from_path(cls, path: Path, selected: bool = False) -> "PhotoItem":
        return cls(path=str(path), filename=path.name, selected=selected)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PhotoItem":
        return cls(
            path=str(data.get("path", "")),
            filename=str(data.get("filename", "")),
            selected=bool(data.get("selected", False)),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
