from __future__ import annotations

import logging
from pathlib import Path

from models.photo_item import PhotoItem


LOGGER = logging.getLogger(__name__)


class PhotoManager:
    """Loads and tracks photos from an inspection source folder."""

    SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}

    def __init__(self) -> None:
        self.source_folder: Path | None = None
        self.photos: list[PhotoItem] = []
        self.load_warnings: list[str] = []

    def load_folder(self, folder: str | Path, selected_photos: list[str] | None = None) -> list[PhotoItem]:
        source = Path(folder).expanduser().resolve()
        selected = set(selected_photos or [])
        self.load_warnings = []

        if not source.exists():
            raise FileNotFoundError(f"Folder does not exist: {source}")
        if not source.is_dir():
            raise NotADirectoryError(f"Path is not a folder: {source}")

        photos: list[PhotoItem] = []
        for path in sorted(source.iterdir(), key=lambda item: item.name.lower()):
            if not path.is_file() or path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
                continue
            if self._is_readable_image(path):
                photos.append(PhotoItem.from_path(path, selected=path.name in selected))

        self.source_folder = source
        self.photos = photos
        return photos

    def selected_filenames(self) -> list[str]:
        return [photo.filename for photo in self.photos if photo.selected]

    def select_only(self, index: int) -> None:
        for idx, photo in enumerate(self.photos):
            photo.selected = idx == index

    def select_range(self, start: int, end: int) -> None:
        low, high = sorted((start, end))
        for idx, photo in enumerate(self.photos):
            if low <= idx <= high:
                photo.selected = True

    def toggle_selection(self, index: int) -> None:
        if 0 <= index < len(self.photos):
            self.photos[index].selected = not self.photos[index].selected

    def set_selection(self, filenames: list[str]) -> None:
        selected = set(filenames)
        for photo in self.photos:
            photo.selected = photo.filename in selected

    def index_for_filename(self, filename: str) -> int | None:
        for idx, photo in enumerate(self.photos):
            if photo.filename == filename:
                return idx
        return None

    def _is_readable_image(self, path: Path) -> bool:
        try:
            from PIL import Image, UnidentifiedImageError

            with Image.open(path) as image:
                image.verify()
            return True
        except ImportError as exc:
            raise RuntimeError(
                "Pillow is required to load image folders. Install the dependencies from requirements.txt."
            ) from exc
        except (UnidentifiedImageError, OSError, PermissionError) as exc:
            warning = f"{path.name}: {exc}"
            self.load_warnings.append(warning)
            LOGGER.warning("Skipping unreadable image %s: %s", path, exc)
            return False
