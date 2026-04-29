"""
main.py
-------
Entry point for the Job Tracker desktop application.

Run with:
    python main.py

Optional environment variables:
    JOB_TRACKER_DATA_DIR  — override data/CSV directory (default: ~/.job_tracker)
    JOB_TRACKER_CSV_PATH  — override CSV file path
    JOB_TRACKER_LOG_LEVEL — override log level (default: INFO)
"""

from __future__ import annotations

import logging
import logging.handlers
import sys
import tkinter as tk
import tkinter.messagebox as mb

# ── Bootstrap logging before any other imports ──────────────────────────── #

import config  # noqa: E402  (must come before other local imports)

config.DATA_DIR.mkdir(parents=True, exist_ok=True)

_fmt = logging.Formatter(config.LOG_FORMAT, datefmt=config.LOG_DATE_FORMAT)

_file_handler = logging.handlers.RotatingFileHandler(
    config.LOG_PATH,
    maxBytes=2 * 1024 * 1024,   # 2 MB
    backupCount=3,
    encoding="utf-8",
)
_file_handler.setFormatter(_fmt)

_console_handler = logging.StreamHandler(sys.stdout)
_console_handler.setFormatter(_fmt)

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL, logging.INFO),
    handlers=[_file_handler, _console_handler],
)

logger = logging.getLogger(__name__)

# ── Application imports ──────────────────────────────────────────────────── #

from controller import JobTrackerController  # noqa: E402
from csv_handler import CSVHandler            # noqa: E402
from ui import JobTrackerApp                  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────── #

def main() -> None:
    logger.info("=" * 60)
    logger.info("Job Tracker  v%s  starting up", config.APP_VERSION)
    logger.info("Data directory : %s", config.DATA_DIR)
    logger.info("CSV file       : %s", config.CSV_PATH)
    logger.info("Log file       : %s", config.LOG_PATH)
    logger.info("=" * 60)

    try:
        handler = CSVHandler(filepath=config.CSV_PATH, backup_dir=config.BACKUP_DIR)
        controller = JobTrackerController(csv_handler=handler)
    except Exception as exc:
        # Show error before Tk window exists
        root = tk.Tk()
        root.withdraw()
        mb.showerror("Startup Error", f"Failed to initialise data layer:\n\n{exc}")
        root.destroy()
        logger.critical("Failed to initialise: %s", exc, exc_info=True)
        sys.exit(1)

    try:
        app = JobTrackerApp(controller=controller, csv_path=str(config.CSV_PATH))
        app.mainloop()
    except Exception as exc:
        logger.critical("Unhandled exception: %s", exc, exc_info=True)
        sys.exit(1)
    finally:
        logger.info("Job Tracker shut down.")


if __name__ == "__main__":
    main()
