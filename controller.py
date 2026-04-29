"""
controller.py
-------------
Business-logic layer for the Job Tracker application.

Sits between the UI and the CSV data layer.  All mutation methods keep the
in-memory cache consistent with the on-disk state so the UI never has to
call ``load_all`` after every operation.
"""

from __future__ import annotations

import logging
from typing import Optional

from csv_handler import CSVHandler
from models import ApplicationStatus, JobApplication

logger = logging.getLogger(__name__)


class DuplicateApplicationError(Exception):
    """Raised when an application that would create a duplicate is submitted."""


class ValidationError(Exception):
    """Raised when a JobApplication fails field-level validation."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("\n".join(errors))


class JobTrackerController:
    """
    Manages the collection of :class:`~models.JobApplication` objects.

    Parameters
    ----------
    csv_handler:
        The persistence backend.
    """

    def __init__(self, csv_handler: CSVHandler) -> None:
        self._handler = csv_handler
        self._records: list[JobApplication] = []
        self._load()

    # ------------------------------------------------------------------ #
    #  Data loading                                                        #
    # ------------------------------------------------------------------ #

    def _load(self) -> None:
        """(Re)load all records from disk into the in-memory cache."""
        self._records = self._handler.load_all()
        logger.debug("Cache populated with %d records.", len(self._records))

    def refresh(self) -> None:
        """Reload from disk (e.g. if the CSV was edited externally)."""
        self._load()

    # ------------------------------------------------------------------ #
    #  CRUD                                                                #
    # ------------------------------------------------------------------ #

    def add(self, app: JobApplication) -> JobApplication:
        """
        Validate, de-duplicate, persist, and cache a new application.

        Raises
        ------
        ValidationError
            If required fields are missing or malformed.
        DuplicateApplicationError
            If an identical (company, role, date) entry already exists.
        """
        self._validate(app)
        self._check_duplicate(app)

        self._records.append(app)
        self._persist()
        logger.info("Added application: %s @ %s", app.job_title, app.company_name)
        return app

    def update(self, updated: JobApplication) -> JobApplication:
        """
        Replace the record with the same ``id`` in cache and on disk.

        Raises
        ------
        ValueError
            If no record with the given id exists.
        ValidationError
            If the updated record is invalid.
        DuplicateApplicationError
            If the update would create a duplicate.
        """
        self._validate(updated)

        idx = self._index_of(updated.id)
        if idx is None:
            raise ValueError(f"No application found with id={updated.id!r}")

        # Allow same-record updates (duplicate check must exclude self)
        self._check_duplicate(updated, exclude_id=updated.id)

        self._records[idx] = updated
        self._persist()
        logger.info("Updated application id=%s", updated.id)
        return updated

    def delete(self, app_id: str) -> None:
        """
        Remove the record with the given id from cache and disk.

        Raises
        ------
        ValueError
            If no record with the given id exists.
        """
        idx = self._index_of(app_id)
        if idx is None:
            raise ValueError(f"No application found with id={app_id!r}")
        removed = self._records.pop(idx)
        self._persist()
        logger.info("Deleted application: %s @ %s", removed.job_title, removed.company_name)

    # ------------------------------------------------------------------ #
    #  Querying                                                            #
    # ------------------------------------------------------------------ #

    def get_all(self) -> list[JobApplication]:
        """Return a shallow copy of all cached records."""
        return list(self._records)

    def get_by_id(self, app_id: str) -> Optional[JobApplication]:
        """Return the record with the given id, or None."""
        idx = self._index_of(app_id)
        return self._records[idx] if idx is not None else None

    def search(
        self,
        query: str = "",
        status_filter: str = "All",
        sort_by: str = "date_applied",
        sort_asc: bool = False,
    ) -> list[JobApplication]:
        """
        Filter and sort the in-memory cache.

        Parameters
        ----------
        query:
            Substring matched against company_name, job_title, and location.
        status_filter:
            ``"All"`` or one of :class:`~models.ApplicationStatus` values.
        sort_by:
            Field name to sort by (``"date_applied"`` or ``"company_name"``).
        sort_asc:
            ``True`` for ascending, ``False`` for descending.
        """
        filtered = [r for r in self._records if r.matches_query(query, status_filter)]

        reverse = not sort_asc
        if sort_by == "company_name":
            filtered.sort(key=lambda r: r.company_name.lower(), reverse=reverse)
        else:  # default: date_applied
            filtered.sort(key=lambda r: r.date_applied, reverse=reverse)

        return filtered

    def export_filtered(
        self,
        filepath: str,
        query: str = "",
        status_filter: str = "All",
        sort_by: str = "date_applied",
        sort_asc: bool = False,
    ) -> int:
        """
        Write the current filtered view to *filepath* as a CSV.

        Returns the number of rows exported.
        """
        import csv as _csv
        from models import CSV_FIELDS

        results = self.search(query, status_filter, sort_by, sort_asc)
        with open(filepath, "w", newline="", encoding="utf-8") as fh:
            writer = _csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
            writer.writeheader()
            for r in results:
                writer.writerow(r.to_dict())
        logger.info("Exported %d records to %s", len(results), filepath)
        return len(results)

    # ------------------------------------------------------------------ #
    #  Statistics                                                          #
    # ------------------------------------------------------------------ #

    def status_counts(self) -> dict[str, int]:
        """Return a mapping of status → count for all records."""
        counts: dict[str, int] = {s: 0 for s in ApplicationStatus.values()}
        for r in self._records:
            if r.status in counts:
                counts[r.status] += 1
        return counts

    # ------------------------------------------------------------------ #
    #  Private helpers                                                     #
    # ------------------------------------------------------------------ #

    def _index_of(self, app_id: str) -> Optional[int]:
        for i, r in enumerate(self._records):
            if r.id == app_id:
                return i
        return None

    def _validate(self, app: JobApplication) -> None:
        errors = app.validate()
        if errors:
            raise ValidationError(errors)

    def _check_duplicate(
        self, app: JobApplication, exclude_id: Optional[str] = None
    ) -> None:
        for r in self._records:
            if exclude_id and r.id == exclude_id:
                continue
            if (
                r.company_name.strip().lower() == app.company_name.strip().lower()
                and r.job_title.strip().lower() == app.job_title.strip().lower()
                and r.date_applied == app.date_applied
            ):
                raise DuplicateApplicationError(
                    f"An application for '{app.job_title}' at '{app.company_name}' "
                    f"on {app.date_applied} already exists."
                )

    def _persist(self) -> None:
        self._handler.save_all(self._records)
