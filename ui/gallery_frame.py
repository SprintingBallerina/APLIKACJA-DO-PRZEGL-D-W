from __future__ import annotations

import logging
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Callable

from models.photo_item import PhotoItem


LOGGER = logging.getLogger(__name__)


class GalleryFrame(ttk.Frame):
    """Scrollable thumbnail gallery with click and checkbox selection."""

    CTRL_MASK = 0x0004
    SHIFT_MASK = 0x0001

    def __init__(
        self,
        master: tk.Misc,
        on_current_changed: Callable[[int], None],
        on_selection_changed: Callable[[], None],
    ) -> None:
        super().__init__(master)
        self.photos: list[PhotoItem] = []
        self.current_index: int | None = None
        self.anchor_index: int | None = None
        self.on_current_changed = on_current_changed
        self.on_selection_changed = on_selection_changed
        self._thumb_refs: list[ImageTk.PhotoImage] = []
        self._row_widgets: list[tk.Frame] = []
        self._check_vars: list[tk.BooleanVar] = []

        self.canvas = tk.Canvas(self, borderwidth=0, highlightthickness=0, width=220)
        self.scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self.inner_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)

    def set_photos(self, photos: list[PhotoItem]) -> None:
        self.photos = photos
        self.current_index = 0 if photos else None
        self.anchor_index = self.current_index
        self._rebuild()

    def set_current_index(self, index: int | None) -> None:
        self.current_index = index
        if index is not None:
            self.anchor_index = index
            self._scroll_to_index(index)
        self.refresh_selection_state()

    def refresh_selection_state(self) -> None:
        for idx, photo in enumerate(self.photos):
            if idx < len(self._check_vars):
                self._check_vars[idx].set(photo.selected)
        for idx, row in enumerate(self._row_widgets):
            background = "#d9ecff" if idx == self.current_index else "#ffffff"
            row.configure(bg=background)
            for child in row.winfo_children():
                try:
                    child.configure(bg=background)
                except tk.TclError:
                    pass

    def _rebuild(self) -> None:
        for child in self.inner.winfo_children():
            child.destroy()
        self._thumb_refs = []
        self._row_widgets = []
        self._check_vars = []

        for idx, photo in enumerate(self.photos):
            self._add_photo_row(idx, photo)
        self.refresh_selection_state()

    def _add_photo_row(self, index: int, photo: PhotoItem) -> None:
        row = tk.Frame(self.inner, bg="#ffffff", padx=4, pady=4)
        row.pack(fill=tk.X, expand=True)
        row.bind("<Button-1>", lambda event, idx=index: self._on_row_click(event, idx))

        variable = tk.BooleanVar(value=photo.selected)
        checkbox = tk.Checkbutton(
            row,
            variable=variable,
            command=lambda idx=index: self._on_checkbox(idx),
            bg="#ffffff",
            activebackground="#ffffff",
        )
        checkbox.pack(side=tk.LEFT)

        thumbnail = self._load_thumbnail(Path(photo.path))
        image_label = tk.Label(row, image=thumbnail, bg="#ffffff")
        image_label.image = thumbnail
        image_label.pack(side=tk.LEFT, padx=(2, 6))
        image_label.bind("<Button-1>", lambda event, idx=index: self._on_row_click(event, idx))

        text_label = tk.Label(
            row,
            text=photo.filename,
            anchor="w",
            justify=tk.LEFT,
            wraplength=90,
            bg="#ffffff",
        )
        text_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        text_label.bind("<Button-1>", lambda event, idx=index: self._on_row_click(event, idx))

        self._thumb_refs.append(thumbnail)
        self._row_widgets.append(row)
        self._check_vars.append(variable)

    def _load_thumbnail(self, path: Path) -> ImageTk.PhotoImage:
        try:
            from PIL import Image, ImageTk, UnidentifiedImageError

            with Image.open(path) as image:
                image.thumbnail((100, 80))
                thumbnail = image.copy()
        except ImportError as exc:
            raise RuntimeError(
                "Pillow is required to render photo thumbnails. Install the dependencies from requirements.txt."
            ) from exc
        except (UnidentifiedImageError, OSError, PermissionError) as exc:
            LOGGER.warning("Could not create thumbnail for %s: %s", path, exc)
            thumbnail = Image.new("RGB", (100, 80), color="#cccccc")
        return ImageTk.PhotoImage(thumbnail)

    def _on_checkbox(self, index: int) -> None:
        if 0 <= index < len(self.photos):
            self.photos[index].selected = self._check_vars[index].get()
            self.current_index = index
            self.anchor_index = index
            self.refresh_selection_state()
            self.on_current_changed(index)
            self.on_selection_changed()

    def _on_row_click(self, event: tk.Event, index: int) -> None:
        if event.state & self.SHIFT_MASK and self.anchor_index is not None:
            start, end = sorted((self.anchor_index, index))
            for idx in range(start, end + 1):
                self.photos[idx].selected = True
        elif event.state & self.CTRL_MASK:
            self.photos[index].selected = not self.photos[index].selected
            self.anchor_index = index
        else:
            for idx, photo in enumerate(self.photos):
                photo.selected = idx == index
            self.anchor_index = index

        self.current_index = index
        self.refresh_selection_state()
        self.on_current_changed(index)
        self.on_selection_changed()

    def _scroll_to_index(self, index: int) -> None:
        if not self._row_widgets:
            return
        self.update_idletasks()
        row = self._row_widgets[index]
        top = row.winfo_y()
        height = max(self.inner.winfo_height(), 1)
        self.canvas.yview_moveto(top / height)

    def _on_inner_configure(self, _event: tk.Event) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event: tk.Event) -> None:
        self.canvas.itemconfigure(self.inner_id, width=event.width)

    def _on_mousewheel(self, event: tk.Event) -> None:
        if event.num == 4:
            self.canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self.canvas.yview_scroll(1, "units")
        elif event.delta:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
