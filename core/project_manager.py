from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from models.project_data import ProjectData


LOGGER = logging.getLogger(__name__)


class ProjectManager:
    """Reads and writes project.inspektor files."""

    DEFAULT_PROJECT_PATH = Path("projects/project.inspektor")

    def __init__(self, default_path: str | Path | None = None) -> None:
        self.project_path = Path(default_path) if default_path else self.DEFAULT_PROJECT_PATH

    def default_project_path(self) -> Path:
        return self.project_path

    def save_project(self, project: ProjectData, path: str | Path | None = None) -> Path:
        target = Path(path) if path else self.project_path
        target.parent.mkdir(parents=True, exist_ok=True)
        project.refresh_table_from_notes()
        payload = project.to_dict()
        try:
            tmp_path = target.with_suffix(target.suffix + ".tmp")
            tmp_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            tmp_path.replace(target)
            self.project_path = target
            LOGGER.info("Saved project to %s", target)
            return target
        except OSError as exc:
            LOGGER.error("Could not save project %s: %s", target, exc)
            raise

    def load_project(self, path: str | Path) -> ProjectData:
        source = Path(path)
        try:
            data: dict[str, Any] = json.loads(source.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            LOGGER.error("Invalid project JSON %s: %s", source, exc)
            raise ValueError(f"Invalid project file: {source}") from exc
        except OSError as exc:
            LOGGER.error("Could not read project %s: %s", source, exc)
            raise
        self.project_path = source
        project = ProjectData.from_dict(data)
        project.refresh_table_from_notes()
        return project
