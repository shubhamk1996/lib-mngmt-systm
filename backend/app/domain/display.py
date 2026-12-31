"""Human-facing date formatting (API date values remain ISO 8601)."""

from datetime import date


def display_date(value: date | None) -> str:
    return value.strftime("%d/%m/%Y") if value else "—"
