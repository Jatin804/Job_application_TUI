"""
config.py
---------
Centralised configuration for the Job Tracker application.

Values can be overridden by environment variables so the app works without
any file-system side effects in test / CI environments.
"""

from __future__ import annotations

import os
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────── #

#: Root data directory (can be overridden via JOB_TRACKER_DATA_DIR env var)
DATA_DIR: Path = Path(
    os.environ.get("JOB_TRACKER_DATA_DIR", Path.home() / ".job_tracker")
)

#: Primary CSV file path (can be overridden via JOB_TRACKER_CSV_PATH env var)
CSV_PATH: Path = Path(
    os.environ.get("JOB_TRACKER_CSV_PATH", DATA_DIR / "applications.csv")
)

#: Backup directory
BACKUP_DIR: Path = DATA_DIR / "backups"

#: Log file path
LOG_PATH: Path = DATA_DIR / "job_tracker.log"

# ── UI ─────────────────────────────────────────────────────────────────── #

APP_TITLE = "Job Tracker"
APP_VERSION = "1.0.0"
WINDOW_MIN_WIDTH = 960
WINDOW_MIN_HEIGHT = 600
PAGE_SIZE = 50          # rows per page in the table view

# ── Logging ────────────────────────────────────────────────────────────── #

LOG_LEVEL = os.environ.get("JOB_TRACKER_LOG_LEVEL", "INFO").upper()
LOG_FORMAT = "%(asctime)s  %(levelname)-8s  %(name)s  —  %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
