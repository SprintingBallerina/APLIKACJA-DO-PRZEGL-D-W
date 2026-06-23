from __future__ import annotations

import csv
import json
import logging
from pathlib import Path

from models.project_data import ProjectData


LOGGER = logging.getLogger(__name__)


class ExportManager:
    """Creates CSV, Excel, Markdown, and JSON outputs for report generation."""

    def __init__(self, export_root: str | Path = "exports") -> None:
        self.export_root = Path(export_root)

    def export_all(self, project: ProjectData, destination: str | Path | None = None) -> Path:
        output_dir = Path(destination) if destination else self.export_root
        output_dir.mkdir(parents=True, exist_ok=True)

        rows = [
            {
                "Photos": ", ".join(note.photos),
                "Description": note.description,
                "Notes": note.notes,
            }
            for note in project.notes
        ]

        self._write_csv(output_dir / "notes.csv", rows)
        self._write_xlsx(output_dir / "notes.xlsx", rows)
        self._write_markdown(output_dir / "report_ai.md", project)
        self._write_json(output_dir / "report_ai.json", project)
        LOGGER.info("Exported project files to %s", output_dir)
        return output_dir

    def _write_csv(self, path: Path, rows: list[dict[str, str]]) -> None:
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=["Photos", "Description", "Notes"],
                delimiter=";",
            )
            writer.writeheader()
            writer.writerows(rows)

    def _write_xlsx(self, path: Path, rows: list[dict[str, str]]) -> None:
        try:
            import pandas as pd
        except ImportError as exc:
            raise RuntimeError(
                "pandas is required to export Excel files. Install the dependencies from requirements.txt."
            ) from exc

        dataframe = pd.DataFrame(rows, columns=["Photos", "Description", "Notes"])
        try:
            dataframe.to_excel(path, index=False, engine="openpyxl")
        except ImportError as exc:
            raise RuntimeError(
                "openpyxl is required to export Excel files. Install the dependencies from requirements.txt."
            ) from exc

    def _write_markdown(self, path: Path, project: ProjectData) -> None:
        lines: list[str] = ["# Inspection Report", ""]
        for index, note in enumerate(project.notes, start=1):
            lines.extend(
                [
                    f"## Group {index}",
                    "",
                    "Photos:",
                    *note.photos,
                    "",
                    "Description:",
                    note.description,
                    "",
                    "Notes:",
                    note.notes,
                    "",
                ]
            )
        path.write_text("\n".join(lines), encoding="utf-8")

    def _write_json(self, path: Path, project: ProjectData) -> None:
        payload = {
            "project_name": project.project_name,
            "source_folder": project.source_folder,
            "items": [
                {
                    "photos": list(note.photos),
                    "description": note.description,
                    "notes": note.notes,
                }
                for note in project.notes
            ],
        }
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
