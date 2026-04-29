"""
models.py
---------
Data models for the Job Tracker application.
Defines the JobApplication dataclass and related enumerations.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Optional


class ApplicationStatus(str, Enum):
    """Valid statuses for a job application."""
    APPLIED = "Applied"
    INTERVIEWING = "Interviewing"
    OFFER = "Offer"
    REJECTED = "Rejected"

    @classmethod
    def values(cls) -> list[str]:
        """Return all status values as strings."""
        return [s.value for s in cls]


# CSV column order — must stay in sync with csv_handler
CSV_FIELDS: list[str] = [
    "id",
    "company_name",
    "job_title",
    "location",
    "job_link",
    "status",
    "date_applied",
    "notes",
]


@dataclass
class JobApplication:
    """Represents a single job application record."""

    company_name: str
    job_title: str
    status: str = ApplicationStatus.APPLIED.value
    location: str = ""
    job_link: str = ""
    date_applied: str = field(default_factory=lambda: date.today().isoformat())
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # ------------------------------------------------------------------ #
    #  Validation                                                          #
    # ------------------------------------------------------------------ #

    def validate(self) -> list[str]:
        """
        Validate the record.

        Returns
        -------
        list[str]
            A (possibly empty) list of human-readable error messages.
        """
        errors: list[str] = []

        if not self.company_name.strip():
            errors.append("Company name is required.")
        if not self.job_title.strip():
            errors.append("Job title is required.")
        if self.status not in ApplicationStatus.values():
            errors.append(
                f"Status must be one of: {', '.join(ApplicationStatus.values())}."
            )
        if self.date_applied:
            try:
                datetime.strptime(self.date_applied, "%Y-%m-%d")
            except ValueError:
                errors.append("Date applied must be in YYYY-MM-DD format.")

        return errors

    # ------------------------------------------------------------------ #
    #  Serialisation helpers                                               #
    # ------------------------------------------------------------------ #

    def to_dict(self) -> dict[str, str]:
        """Serialise to a flat dict matching CSV_FIELDS order."""
        return {
            "id": self.id,
            "company_name": self.company_name,
            "job_title": self.job_title,
            "location": self.location,
            "job_link": self.job_link,
            "status": self.status,
            "date_applied": self.date_applied,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict[str, str]) -> "JobApplication":
        """Deserialise from a flat dict (e.g. a CSV row)."""
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            company_name=data.get("company_name", ""),
            job_title=data.get("job_title", ""),
            location=data.get("location", ""),
            job_link=data.get("job_link", ""),
            status=data.get("status", ApplicationStatus.APPLIED.value),
            date_applied=data.get("date_applied", date.today().isoformat()),
            notes=data.get("notes", ""),
        )

    def matches_query(self, query: str, status_filter: Optional[str] = None) -> bool:
        """
        Return True if the record matches the search query and optional status filter.

        Parameters
        ----------
        query:
            Substring to search for in company_name and job_title (case-insensitive).
        status_filter:
            If provided, the application's status must equal this value.
        """
        q = query.strip().lower()
        text_match = (
            not q
            or q in self.company_name.lower()
            or q in self.job_title.lower()
            or q in self.location.lower()
        )
        status_match = (
            not status_filter
            or status_filter == "All"
            or self.status == status_filter
        )
        return text_match and status_match

    def __eq__(self, other: object) -> bool:  # type: ignore[override]
        if not isinstance(other, JobApplication):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
