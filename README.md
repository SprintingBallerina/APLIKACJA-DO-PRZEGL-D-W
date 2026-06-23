# Asystent Protokołów Budowlanych

Windows desktop application for building inspectors. It loads a folder of
inspection photos, lets the inspector select one or many photos, records a voice
note, transcribes Polish speech to text, and stores structured data for later
report generation.

## Features

- Tkinter desktop GUI for Windows 10/11.
- Startup dialog: `Choose photo folder`.
- Supported image formats: `jpg`, `jpeg`, `png`, `bmp`.
- Scrollable thumbnail gallery with single-click, Ctrl-click, Shift-click, and
  checkbox selection.
- Large proportional image preview with Previous/Next buttons and left/right
  keyboard navigation.
- Unlimited microphone recording.
- Speech-to-text priority:
  1. `faster-whisper` model `base` running locally.
  2. `openai-whisper` model `base` running locally.
  3. `speech_recognition` Google recognition with `language="pl-PL"`.
- Editable note editor with Ctrl+C, Ctrl+V, and Ctrl+A.
- Table with columns: Photos, Description, Notes.
- JSON project persistence in `project.inspektor`.
- Autosave every 30 seconds.
- Close prompt when the project has unsaved changes.
- Exports:
  - `notes.csv` using `;` separator and `utf-8-sig` encoding.
  - `notes.xlsx`.
  - `report_ai.md`.
  - `report_ai.json`.
- Settings stored in `settings/settings.json`.
- Folder drag-and-drop when `tkinterdnd2` is installed.
- Logging to `settings/app.log`.

## Project structure

```text
app.py

core/
    photo_manager.py
    project_manager.py
    speech_manager.py
    export_manager.py
    settings_manager.py

ui/
    main_window.py
    gallery_frame.py
    preview_frame.py
    note_frame.py
    table_frame.py
    toolbar.py

models/
    photo_item.py
    note_item.py
    project_data.py

assets/
    icons/

projects/
exports/
settings/
```

## Installation on Windows 10/11

1. Install Python 3.13 or newer from:

   <https://www.python.org/downloads/windows/>

   During installation, enable **Add python.exe to PATH**.

2. Open PowerShell in the project folder.

3. Create and activate a virtual environment:

   ```powershell
   py -3.13 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

4. Install dependencies:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

5. Run the application:

   ```powershell
   python app.py
   ```

## Whisper notes

The first transcription uses `faster-whisper` with the `base` model. The model is
loaded locally and may be downloaded by the library the first time it is used.
After the model is cached, transcription can work offline.

If local Whisper is not available, the application falls back to Google speech
recognition through the `speech_recognition` package. That fallback requires an
internet connection.

## Usage

1. Start the application.
2. Choose a folder containing inspection photos.
3. Select one or more photos in the gallery.
4. Click **🎤 Record**.
5. Click **■ Stop** when finished.
6. Review or edit the transcribed description.
7. Click **Save note** to assign the note to the selected photos.
8. Double-click the **Notes** column in the table to edit manual notes.
9. Use **Save** or **Save as** to write the project JSON file.
10. Use **Export** to generate CSV, XLSX, Markdown, and JSON report data.

## Project file

Projects are saved as JSON files with the `.inspektor` extension. The default
path is:

```text
projects/project.inspektor
```

The project contains:

- source folder
- selected photos
- notes
- table data
- settings snapshot

## Export formats

`report_ai.md` format:

```markdown
# Inspection Report

## Group 1

Photos:
IMG001.jpg
IMG002.jpg

Description:
text...

Notes:
text...
```

`report_ai.json` format:

```json
{
  "project_name": "",
  "source_folder": "",
  "items": [
    {
      "photos": [],
      "description": "",
      "notes": ""
    }
  ]
}
```

## Troubleshooting

- **Missing microphone**: check Windows microphone privacy permissions and input
  device settings.
- **Whisper unavailable**: reinstall `faster-whisper` and verify that the model
  can be downloaded or is already cached.
- **No internet**: Google recognition fallback will fail without internet access.
- **Damaged image**: unreadable images are skipped and listed in a warning.
- **Locked files or missing permissions**: run the application from a folder where
  the user has read/write permissions.
- **Empty folder**: the application shows an error and exits at startup.
