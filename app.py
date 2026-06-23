from __future__ import annotations

import logging
from pathlib import Path


def _show_error_dialog(title: str, message: str) -> bool:
    try:
        from tkinter import messagebox
    except Exception:
        return False

    messagebox.showerror(title, message)
    return True


def configure_logging() -> None:
    log_dir = Path("settings")
    log_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_dir / "app.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def main() -> None:
    configure_logging()
    try:
        from ui.main_window import MainWindow

        app = MainWindow()
        app.mainloop()
    except Exception as exc:
        logging.exception("Application crashed")
        if not _show_error_dialog("Application error", f"Unexpected error:\n{exc}"):
            raise


if __name__ == "__main__":
    main()
