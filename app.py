from __future__ import annotations

import logging
from pathlib import Path
from tkinter import messagebox

from ui.main_window import MainWindow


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
        app = MainWindow()
        app.mainloop()
    except Exception as exc:
        logging.exception("Application crashed")
        messagebox.showerror("Application error", f"Unexpected error:\n{exc}")


if __name__ == "__main__":
    main()
