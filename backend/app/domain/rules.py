"""Pure business rules. No database or web framework imports."""

from collections.abc import Iterable
from datetime import date

from app.domain.constants import FINE_PER_DAY_INR, REMINDER_DAYS_BEFORE_DUE


def days_overdue(due_date: date | None, on: date) -> int:
    if due_date is None:
        return 0
    return max(0, (on - due_date).days)


def fine_for(due_date: date | None, on: date) -> int:
    return days_overdue(due_date, on) * FINE_PER_DAY_INR


def next_sequence_id(existing_ids: Iterable[str], year: int) -> str:
    """Return the next TXN-<year>-<n> ID, based on the highest one in use."""
    prefix = f"TXN-{year}-"
    highest = 0
    for value in existing_ids:
        suffix = value.removeprefix(prefix)
        if value.startswith(prefix) and suffix.isdigit():
            highest = max(highest, int(suffix))
    return f"{prefix}{highest + 1:04d}"


def copies_after_removal(total: int, available: int, remove: int) -> tuple[int, int]:
    """Only copies on the shelf can be removed; issued copies must come back first."""
    if remove < 1:
        raise ValueError("Copies to remove must be at least 1.")
    if remove > available:
        raise ValueError(f"Only {available} copies are on the shelf; the rest are issued.")
    return total - remove, available - remove


def reminder_due(due_date: date | None, on: date) -> int | None:
    """Days left (1 or 0) if a warning mail is owed today, otherwise None."""
    if due_date is None:
        return None
    left = (due_date - on).days
    return left if left in REMINDER_DAYS_BEFORE_DUE else None


def quiz_score(correct: list[int], answers: list[int]) -> int:
    return sum(a == c for c, a in zip(correct, answers, strict=False))
