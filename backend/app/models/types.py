from datetime import date

from sqlalchemy import Date
from sqlalchemy.types import TypeDecorator


class FlexibleDate(TypeDecorator):
    """Reads DATE columns, and older text columns holding YYYY-MM-DD."""

    impl = Date
    cache_ok = True

    def process_result_value(self, value, dialect):
        if isinstance(value, str):
            try:
                return date.fromisoformat(value[:10])
            except ValueError:
                return None
        return value
