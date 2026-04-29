"""
csv_handler.py
--------------
Atomic, backup-safe CSV persistence layer for the Job Tracker application.

Design principles
-----------------
* All data is loaded into memory once; writes are always a full rewrite of
  the CSV (safe for files up to ~100 k rows).
* Writes happen atomically: data is first written to a temp file, then
  os.replace() swaps it into place so a crash mid-write never corrupts the
  production file.
* A timestamped backup is created before every write.
* Missing or corrupt files are handled gracefully.
"""

from __future__ import annotations

import csv
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional

from models import CSV_FIELDS, JobApplication

logger = logging.getLogger(__name__)

# Maximum number of backup files to retain
MAX_BACKUPS = 10


class CSVHandler:
    """
    Handles all persistence for :class:`~models.JobApplication` objects.

    Parameters
    ----------
    filepath:
        Path to the primary CSV file.
    backup_dir:
        Directory where timestamped backup files are stored.
        Defaults to a ``backups/`` sub-directory next to the CSV.
    """

    def __init__(self, filepath: str | Path, backup_dir: Optional[str | Path] = None) -> None:
        self.filepath = Path(filepath)
        self.backup_dir = Path(backup_dir) if backup_dir else self.filepath.parent / "backups"

        # Ensure directories exist
        self.filepath.parent.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)

        logger.info("CSVHandler initialised — file: %s", self.filepath)

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def load_all(self) -> list[JobApplication]:
        """
        Load all job applications from the CSV file.

        Returns an empty list if the file does not exist or is empty.
        Rows with unrecognised columns are loaded with default values for
        the missing fields.
        """
        if not self.filepath.exists():
            logger.info("CSV file not found — returning empty dataset.")
            return []

        records: list[JobApplication] = []
        try:
            with self.filepath.open(newline="", encoding="utf-8") as fh:
                reader = csv.DictReader(fh)
                for row_num, row in enumerate(reader, start=2):  # 2 = after header
                    try:
                        app = JobApplication.from_dict(dict(row))
                        records.append(app)
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("Skipping malformed row %d: %s — %s", row_num, row, exc)
        except (OSError, csv.Error) as exc:
            logger.error("Failed to read CSV: %s", exc)
            # Return whatever was read successfully
        logger.info("Loaded %d records from %s", len(records), self.filepath)
        return records

    def save_all(self, records: list[JobApplication]) -> None:
        """
        Atomically write *all* records to the CSV file.

        Steps
        -----
        1. Create a timestamped backup of the current file (if it exists).
        2. Write to a temp file in the same directory.
        3. ``os.replace()`` the temp file into the final location.

        Raises
        ------
        OSError
            If the write fails for any reason.
        """
        self._backup()
        self._atomic_write(records)
        self._prune_backups()
        logger.info("Saved %d records to %s", len(records), self.filepath)

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _atomic_write(self, records: list[JobApplication]) -> None:
        """Write records to a temp file, then atomically replace the target."""
        # Write to a sibling temp file (same filesystem → rename is atomic)
        fd, tmp_path = tempfile.mkstemp(
            dir=self.filepath.parent, suffix=".tmp", prefix=".job_tracker_"
        )
        try:
            with os.fdopen(fd, "w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
                writer.writeheader()
                for record in records:
                    writer.writerow(record.to_dict())
            os.replace(tmp_path, self.filepath)
        except Exception:
            # Clean up temp file on failure
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    def _backup(self) -> None:
        """Copy the current CSV to the backup directory with a timestamp suffix."""
        if not self.filepath.exists():
            return
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{self.filepath.stem}_{timestamp}.bak.csv"
        dest = self.backup_dir / backup_name
        try:
            shutil.copy2(self.filepath, dest)
            logger.debug("Backup created: %s", dest)
        except OSError as exc:
            logger.warning("Could not create backup: %s", exc)

    def _prune_backups(self) -> None:
        """Remove the oldest backup files, keeping only MAX_BACKUPS."""
        try:
            backups = sorted(self.backup_dir.glob("*.bak.csv"), key=lambda p: p.stat().st_mtime)
            for old in backups[:-MAX_BACKUPS]:
                old.unlink(missing_ok=True)
                logger.debug("Pruned old backup: %s", old)
        except OSError as exc:
            logger.warning("Could not prune backups: %s", exc)
