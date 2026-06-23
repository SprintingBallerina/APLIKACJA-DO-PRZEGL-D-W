from __future__ import annotations

import logging
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Callable

from models.photo_item import PhotoItem


LOGGER = logging.getLogger(__name__)


class PreviewFrame(ttk.Frame):
    """Large scaled image preview with navigation controls."""

    MAX_WIDTH = 1000
    MAX_HEIGHT = 700

    def __init__(
        self,
        master: tk.Misc,
        on_previous: Callable[[], None],
        on_next: Callable[[], None],
    ) -> None:
        super().__init__(master, padding=6)
        self.on_previous = on_previous
        self.on_next = on_next
        self.photo: PhotoItem | None = None
        self._image_ref: ImageTk.PhotoImage | None = None

        self.preview_label = ttk.Label(self, text="No image selected", anchor=tk.CENTER)
        self.preview_label.pack(fill=tk.BOTH, expand=True)
        self.preview_label.bind("<Configure>", lambda _event: self._render())

        controls = ttk.Frame(self)
        controls.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(controls, text="Previous", command=self.on_previous).pack(side=tk.LEFT)
        ttk.Button(controls, text="Next", command=self.on_next).pack(side=tk.RIGHT)

    def set_photo(self, photo: PhotoItem | None) -> None:
        self.photo = photo
        self._render()

    def _render(self) -> None:
        if self.photo is None:
            self.preview_label.configure(text="No image selected", image="")
            self._image_ref = None
            return

        path = Path(self.photo.path)
        try:
            from PIL import Image, ImageTk, UnidentifiedImageError

            with Image.open(path) as image:
                image = image.copy()
        except ImportError as exc:
            raise RuntimeError(
                "Pillow is required to render photo previews. Install the dependencies from requirements.txt."
            ) from exc
        except (UnidentifiedImageError, OSError, PermissionError) as exc:
            LOGGER.warning("Could not preview image %s: %s", path, exc)
            self.preview_label.configure(text=f"Could not open image:\n{path.name}", image="")
            self._image_ref = None
            return

        available_width = max(1, min(self.preview_label.winfo_width(), self.MAX_WIDTH))
        available_height = max(1, min(self.preview_label.winfo_height(), self.MAX_HEIGHT))
        image.thumbnail((available_width, available_height))
        self._image_ref = ImageTk.PhotoImage(image)
        self.preview_label.configure(image=self._image_ref, text="")
