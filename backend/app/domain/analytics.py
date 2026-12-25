"""Chart data for the dashboards."""

from collections import Counter
from collections.abc import Iterable
from datetime import date, timedelta
from typing import Any

from app.domain.constants import ANALYTICS_RANGES

TOP_BOOKS = 5
DAILY_UP_TO = 31  # longer ranges are grouped by month


def _buckets(start: date, today: date) -> tuple[str, list[str]]:
    days = (today - start).days + 1
    fmt = "%Y-%m-%d" if days <= DAILY_UP_TO else "%Y-%m"
    labels = dict.fromkeys((start + timedelta(n)).strftime(fmt) for n in range(days))
    return fmt, list(labels)


def build_analytics(
    loans: Iterable[Any],
    book_branches: Iterable[str | None],
    user_branches: Iterable[str | None],
    range_key: str,
    today: date,
) -> dict:
    start = today - timedelta(days=ANALYTICS_RANGES[range_key] - 1)
    fmt, labels = _buckets(start, today)
    issued = dict.fromkeys(labels, 0)
    fines = dict.fromkeys(labels, 0.0)
    statuses: Counter[str] = Counter()
    borrows: Counter[str] = Counter()
    titles: dict[str, str] = {}

    for loan in loans:
        if loan.issue_date and start <= loan.issue_date <= today:
            issued[loan.issue_date.strftime(fmt)] += 1
            statuses[loan.status or "Unknown"] += 1
            if loan.book_id:
                borrows[loan.book_id] += 1
                titles[loan.book_id] = loan.book_title or loan.book_id
        fine_date = loan.return_date
        if loan.fine_paid and fine_date and start <= fine_date <= today:
            fines[fine_date.strftime(fmt)] += float(loan.fine_amount or 0)

    return {
        "status_breakdown": dict(statuses),
        "circulation_trend": {"labels": labels, "values": [issued[k] for k in labels]},
        "fines_trend": {"labels": labels, "values": [round(fines[k], 2) for k in labels]},
        "branch_books": dict(Counter(code or "N/A" for code in book_branches)),
        "branch_users": dict(Counter(code or "N/A" for code in user_branches)),
        "top_books": [
            {"book_id": book_id, "title": titles[book_id], "count": count}
            for book_id, count in borrows.most_common(TOP_BOOKS)
        ],
    }
