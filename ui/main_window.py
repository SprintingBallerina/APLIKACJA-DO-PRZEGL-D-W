from __future__ import annotations

import logging
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD

    _BaseTk = TkinterDnD.Tk
    DND_AVAILABLE = True
except Exception:
    DND_FILES = "DND_Files"
    _BaseTk = tk.Tk
    DND_AVAILABLE = False

from core.export_manager import ExportManager
from core.photo_manager import PhotoManager
from core.project_manager import ProjectManager
from core.settings_manager import SettingsManager
from core.speech_manager import SpeechManager, TranscriptionResult
from models.note_item import NoteItem
from models.project_data import ProjectData
from ui.gallery_frame import GalleryFrame
from ui.note_frame import NoteFrame
from ui.preview_frame import PreviewFrame
from ui.table_frame import TableFrame
from ui.toolbar import Toolbar


LOGGER = logging.getLogger(__name__)


class MainWindow(_BaseTk):
    """Main application window for Asystent Protokołów Budowlanych."""

    AUTOSAVE_MS = 30_000

    def __init__(self) -> None:
        super().__init__()
        self.title("Asystent Protokołów Budowlanych")
        self.minsize(1100, 700)

        self.settings_manager = SettingsManager()
        self.photo_manager = PhotoManager()
        self.project_manager = ProjectManager()
        self.export_manager = ExportManager()
        self.speech_manager = SpeechManager()

        self.project = ProjectData()
        self.project_file = self.project_manager.default_project_path()
        self.current_index: int | None = None
        self.project_changed = False
        self._syncing_ui = False
        self.speech_status = "Idle"
        self.save_status = "Not saved"
        self._startup_complete = False

        self._build_layout()
        self._restore_window_settings()
        self._register_shortcuts()
        self._register_drag_and_drop()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(200, self._startup_choose_folder)
        self.after(self.AUTOSAVE_MS, self._autosave)

    def _build_layout(self) -> None:
        self.toolbar = Toolbar(
            self,
            on_open_folder=self.open_folder_dialog,
            on_open_project=self.open_project_dialog,
            on_save_project=self.save_project,
            on_save_project_as=self.save_project_as_dialog,
            on_export=self.export_dialog,
        )
        self.toolbar.pack(side=tk.TOP, fill=tk.X)

        self.paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self.paned.pack(fill=tk.BOTH, expand=True)

        self.gallery = GalleryFrame(
            self.paned,
            on_current_changed=self._on_gallery_current_changed,
            on_selection_changed=self._on_gallery_selection_changed,
        )
        self.preview = PreviewFrame(self.paned, on_previous=self.previous_photo, on_next=self.next_photo)

        self.right_panel = ttk.PanedWindow(self.paned, orient=tk.VERTICAL)
        self.note_frame = NoteFrame(
            self.right_panel,
            on_record=self.start_recording,
            on_stop=self.stop_recording,
            on_save=self.save_note,
            on_clear=self.clear_note,
        )
        self.table_frame = TableFrame(
            self.right_panel,
            on_note_selected=self._on_table_note_selected,
            on_notes_changed=self._on_table_notes_changed,
        )
        self.right_panel.add(self.note_frame, weight=1)
        self.right_panel.add(self.table_frame, weight=2)

        self.paned.add(self.gallery, weight=1)
        self.paned.add(self.preview, weight=4)
        self.paned.add(self.right_panel, weight=2)

        self.status_var = tk.StringVar(value="")
        self.status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self._update_status_bar()

    def _restore_window_settings(self) -> None:
        geometry = self.settings_manager.get("window_size", "1400x850")
        self.geometry(str(geometry))

    def _register_shortcuts(self) -> None:
        self.bind_all("<Left>", self._handle_left_key)
        self.bind_all("<Right>", self._handle_right_key)
        self.bind_all("<Control-s>", lambda _event: self.save_project())
        self.bind_all("<Control-S>", lambda _event: self.save_project())

    def _register_drag_and_drop(self) -> None:
        if not DND_AVAILABLE:
            LOGGER.info("tkinterdnd2 is not available; drag and drop is disabled")
            return
        try:
            self.drop_target_register(DND_FILES)
            self.dnd_bind("<<Drop>>", self._on_drop)
        except tk.TclError as exc:
            LOGGER.warning("Could not enable drag and drop: %s", exc)

    def _startup_choose_folder(self) -> None:
        self._startup_complete = True
        initial_folder = self.settings_manager.get("last_opened_folder", str(Path.home()))
        folder = filedialog.askdirectory(title="Choose photo folder", initialdir=initial_folder)
        if not folder:
            last_project = self.settings_manager.get("last_project")
            if last_project and messagebox.askyesno(
                "Open last project",
                "No folder selected. Open the last project instead?",
            ):
                self._load_project(Path(last_project))
                return
            self.destroy()
            return
        self._load_folder(Path(folder), initial=True)

    def open_folder_dialog(self) -> None:
        if not self._confirm_before_replacing_project():
            return
        initial_folder = self.settings_manager.get("last_opened_folder", str(Path.home()))
        folder = filedialog.askdirectory(title="Choose photo folder", initialdir=initial_folder)
        if folder:
            self._load_folder(Path(folder), initial=False)

    def open_project_dialog(self) -> None:
        if not self._confirm_before_replacing_project():
            return
        path = filedialog.askopenfilename(
            title="Open project",
            filetypes=[("Inspector project", "*.inspektor"), ("JSON files", "*.json"), ("All files", "*.*")],
            initialdir="projects",
        )
        if path:
            self._load_project(Path(path))

    def save_project(self) -> None:
        self._save_project(self.project_file, silent=False)

    def save_project_as_dialog(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Save project as",
            defaultextension=".inspektor",
            initialfile="project.inspektor",
            initialdir="projects",
            filetypes=[("Inspector project", "*.inspektor"), ("All files", "*.*")],
        )
        if path:
            self._save_project(Path(path), silent=False)

    def export_dialog(self) -> None:
        if not self.project.notes:
            messagebox.showwarning("Nothing to export", "There are no saved notes to export.")
            return
        destination = filedialog.askdirectory(title="Choose export folder", initialdir="exports")
        if not destination:
            return
        try:
            self._sync_project_state()
            output_dir = self.export_manager.export_all(self.project, destination)
            messagebox.showinfo("Export complete", f"Exported files to:\n{output_dir}")
        except PermissionError as exc:
            LOGGER.exception("Export failed due to permissions")
            messagebox.showerror("Export error", f"Missing permissions while exporting:\n{exc}")
        except OSError as exc:
            LOGGER.exception("Export failed")
            messagebox.showerror("Export error", f"Could not export files:\n{exc}")

    def previous_photo(self) -> None:
        if not self.photo_manager.photos:
            return
        index = self.current_index if self.current_index is not None else 0
        self._set_current_photo(max(0, index - 1))

    def next_photo(self) -> None:
        if not self.photo_manager.photos:
            return
        index = self.current_index if self.current_index is not None else -1
        self._set_current_photo(min(len(self.photo_manager.photos) - 1, index + 1))

    def _handle_left_key(self, event: tk.Event) -> str | None:
        if self._event_from_text_input(event):
            return None
        self.previous_photo()
        return "break"

    def _handle_right_key(self, event: tk.Event) -> str | None:
        if self._event_from_text_input(event):
            return None
        self.next_photo()
        return "break"

    def start_recording(self) -> None:
        try:
            self.speech_manager.start_recording()
            self.note_frame.set_recording(True)
            self._set_speech_status("Recording...")
        except RuntimeError as exc:
            LOGGER.exception("Recording could not start")
            messagebox.showerror("Microphone error", str(exc))
            self._set_speech_status("Microphone error")

    def stop_recording(self) -> None:
        try:
            audio_path = self.speech_manager.stop_recording()
        except RuntimeError as exc:
            LOGGER.exception("Recording could not stop")
            self.note_frame.set_recording(False)
            self._set_speech_status("Recording error")
            messagebox.showerror("Recording error", str(exc))
            return

        self.note_frame.set_recording(False)
        self.note_frame.set_status("Converting speech to text...")
        self._set_speech_status("Transcribing")
        self.speech_manager.transcribe_async(
            audio_path,
            on_complete=lambda result: self.after(0, self._on_transcription_complete, result, audio_path),
            on_status=lambda status: self.after(0, self._set_speech_status, status),
        )

    def save_note(self) -> None:
        description = self.note_frame.get_text()
        if not description:
            messagebox.showwarning("Empty note", "Record or enter note text before saving.")
            return

        photos = self.photo_manager.selected_filenames()
        if not photos and self.current_index is not None:
            photos = [self.photo_manager.photos[self.current_index].filename]
        if not photos:
            messagebox.showwarning("No photos selected", "Select at least one photo for this note.")
            return

        note_id = self.table_frame.selected_note_id()
        note = self._find_note(note_id) if note_id else self._find_note_by_photos(photos)
        if note is None:
            note = NoteItem(photos=list(photos), description=description)
            self.project.notes.append(note)
        else:
            note.photos = list(photos)
            note.description = description
            note.touch()

        self.table_frame.upsert_note(note)
        self._mark_project_changed("Unsaved changes")
        self._update_status_bar()

    def clear_note(self) -> None:
        self.note_frame.clear()

    def _load_folder(
        self,
        folder: Path,
        initial: bool,
        project: ProjectData | None = None,
    ) -> None:
        try:
            selected_photos = project.selected_photos if project else []
            photos = self.photo_manager.load_folder(folder, selected_photos=selected_photos)
        except (FileNotFoundError, NotADirectoryError, PermissionError, OSError) as exc:
            LOGGER.exception("Could not load folder")
            messagebox.showerror("Folder error", f"Could not load photo folder:\n{exc}")
            if initial:
                self.destroy()
            return

        if not photos:
            messagebox.showerror(
                "No images",
                "Folder contains no supported images (jpg, jpeg, png, bmp).",
            )
            if initial:
                self.destroy()
            return

        if self.photo_manager.load_warnings:
            messagebox.showwarning(
                "Some images were skipped",
                "The following images could not be loaded:\n\n"
                + "\n".join(self.photo_manager.load_warnings[:20]),
            )

        if project is None:
            self.project_manager.project_path = ProjectManager.DEFAULT_PROJECT_PATH
            self.project = ProjectData(
                project_name=folder.name,
                source_folder=str(folder),
                selected_photos=[],
                settings={"window_size": self.geometry()},
            )
            self.project_file = self.project_manager.default_project_path()
            self.save_status = "Not saved"
            self.project_changed = False
        else:
            self.project = project
            self.project_file = self.project_manager.default_project_path()
            self.save_status = "Loaded"
            self.project_changed = False

        self.settings_manager.update({"last_opened_folder": str(folder)})
        self.gallery.set_photos(photos)
        self.table_frame.set_notes(self.project.notes)
        self._set_current_photo(0)
        self._update_status_bar()

    def _load_project(self, path: Path) -> None:
        try:
            project = self.project_manager.load_project(path)
        except ValueError as exc:
            messagebox.showerror("Project error", str(exc))
            return
        except OSError as exc:
            messagebox.showerror("Project error", f"Could not open project:\n{exc}")
            return

        source_folder = Path(project.source_folder)
        if not source_folder.exists():
            messagebox.showerror("Missing folder", f"Project photo folder does not exist:\n{source_folder}")
            return

        self.project_file = path
        self.settings_manager.update({"last_project": str(path)})
        self._load_folder(source_folder, initial=False, project=project)
        self.project_file = path
        self.project_manager.project_path = path
        self.save_status = "Loaded"
        self.project_changed = False
        self._update_status_bar()

    def _save_project(self, path: Path, silent: bool) -> bool:
        try:
            self._sync_project_state()
            saved_path = self.project_manager.save_project(self.project, path)
            self.project_file = saved_path
            self.settings_manager.update(
                {
                    "last_project": str(saved_path),
                    "last_opened_folder": self.project.source_folder,
                    "window_size": self.geometry(),
                }
            )
            self.project_changed = False
            self.save_status = "Saved"
            self._update_status_bar()
            if not silent:
                messagebox.showinfo("Project saved", f"Project saved to:\n{saved_path}")
            return True
        except PermissionError as exc:
            LOGGER.exception("Could not save project due to permissions")
            messagebox.showerror("Save error", f"Missing permissions while saving:\n{exc}")
        except OSError as exc:
            LOGGER.exception("Could not save project")
            messagebox.showerror("Save error", f"Could not save project:\n{exc}")
        self.save_status = "Save failed"
        self._update_status_bar()
        return False

    def _sync_project_state(self) -> None:
        source_folder = self.photo_manager.source_folder
        self.project.source_folder = str(source_folder) if source_folder else self.project.source_folder
        if not self.project.project_name and source_folder:
            self.project.project_name = source_folder.name
        self.project.selected_photos = self.photo_manager.selected_filenames()
        self.project.settings = {
            "window_size": self.geometry(),
            "last_opened_folder": self.project.source_folder,
            "last_project": str(self.project_file),
        }
        self.project.refresh_table_from_notes()

    def _autosave(self) -> None:
        if self.project_changed and self.project.source_folder:
            LOGGER.info("Autosaving project")
            self._save_project(self.project_file, silent=True)
            self.save_status = "Autosaved"
            self._update_status_bar()
        self.after(self.AUTOSAVE_MS, self._autosave)

    def _set_current_photo(self, index: int | None) -> None:
        if index is None or not self.photo_manager.photos:
            self.current_index = None
            self.preview.set_photo(None)
            self.gallery.set_current_index(None)
            return
        index = max(0, min(index, len(self.photo_manager.photos) - 1))
        self.current_index = index
        self.preview.set_photo(self.photo_manager.photos[index])
        self.gallery.set_current_index(index)
        self._update_status_bar()

    def _on_gallery_current_changed(self, index: int) -> None:
        self._set_current_photo(index)

    def _on_gallery_selection_changed(self) -> None:
        if not self._syncing_ui:
            self._mark_project_changed("Unsaved changes")
        self._update_status_bar()

    def _on_table_note_selected(self, note_id: str) -> None:
        note = self._find_note(note_id)
        if note is None:
            return
        self._syncing_ui = True
        try:
            self.note_frame.set_text(note.description)
            self.photo_manager.set_selection(note.photos)
            first_index = self.photo_manager.index_for_filename(note.photos[0]) if note.photos else None
            if first_index is not None:
                self._set_current_photo(first_index)
            else:
                self.gallery.refresh_selection_state()
        finally:
            self._syncing_ui = False
        self._update_status_bar()

    def _on_table_notes_changed(self, note_id: str, notes: str) -> None:
        note = self._find_note(note_id)
        if note is not None:
            note.notes = notes
            note.touch()
            self._mark_project_changed("Unsaved changes")

    def _on_transcription_complete(self, result: TranscriptionResult, audio_path: Path) -> None:
        try:
            audio_path.unlink(missing_ok=True)
        except OSError:
            LOGGER.debug("Could not remove temporary audio file %s", audio_path)

        self.note_frame.set_status("")
        if result.text:
            self.note_frame.append_text(result.text)
            self._set_speech_status(f"Transcribed via {result.engine}")
            return

        self._set_speech_status("Transcription failed")
        messagebox.showwarning(
            "Speech recognition failed",
            "Could not convert speech to text.\n\n"
            "Check whether Whisper is installed locally or internet access is available for Google recognition.\n\n"
            f"Details: {result.error or 'unknown error'}",
        )

    def _on_drop(self, event: tk.Event) -> None:
        data = getattr(event, "data", "")
        paths = self.tk.splitlist(data)
        if not paths:
            return
        folder = Path(paths[0])
        if folder.is_file():
            folder = folder.parent
        if not folder.is_dir():
            messagebox.showwarning("Invalid drop", "Drop a folder containing inspection photos.")
            return
        if self._confirm_before_replacing_project():
            self._load_folder(folder, initial=False)

    def _confirm_before_replacing_project(self) -> bool:
        if not self.project_changed:
            return True
        answer = messagebox.askyesnocancel(
            "Unsaved changes",
            "Project has unsaved changes. Save before continuing?",
        )
        if answer is None:
            return False
        if answer:
            return self._save_project(self.project_file, silent=True)
        return True

    def _on_close(self) -> None:
        if not self._confirm_before_replacing_project():
            return
        if self.speech_manager.is_recording:
            try:
                self.speech_manager.stop_recording()
            except RuntimeError:
                pass
        try:
            self.settings_manager.update(
                {
                    "window_size": self.geometry(),
                    "last_opened_folder": self.project.source_folder,
                    "last_project": str(self.project_file),
                }
            )
        except OSError:
            LOGGER.warning("Could not save window settings")
        self.destroy()

    def _mark_project_changed(self, status: str) -> None:
        self.project_changed = True
        self.save_status = status
        self._update_status_bar()

    def _set_speech_status(self, status: str) -> None:
        self.speech_status = status
        if self.speech_manager.is_recording:
            self.note_frame.set_status("Recording...")
        elif status.startswith(("Transcribing", "Trying")):
            self.note_frame.set_status(status)
        elif status.startswith("Transcribed") or status == "Transcription failed":
            self.note_frame.set_status("")
        self._update_status_bar()

    def _update_status_bar(self) -> None:
        source_folder = str(self.photo_manager.source_folder) if self.photo_manager.source_folder else "-"
        photo_count = len(self.photo_manager.photos)
        selected_count = len(self.photo_manager.selected_filenames())
        project_file = str(self.project_file) if self.project_file else "-"
        self.status_var.set(
            f"Folder: {source_folder} | "
            f"Photos: {photo_count} | "
            f"Selected: {selected_count} | "
            f"Project file: {project_file} | "
            f"Speech status: {self.speech_status} | "
            f"Save status: {self.save_status}"
        )

    def _find_note(self, note_id: str | None) -> NoteItem | None:
        if note_id is None:
            return None
        return next((note for note in self.project.notes if note.item_id == note_id), None)

    def _find_note_by_photos(self, photos: list[str]) -> NoteItem | None:
        target = tuple(photos)
        return next((note for note in self.project.notes if tuple(note.photos) == target), None)

    def _event_from_text_input(self, event: tk.Event) -> bool:
        widget = event.widget
        return isinstance(widget, (tk.Entry, tk.Text, ttk.Entry, ttk.Spinbox, ttk.Combobox))
