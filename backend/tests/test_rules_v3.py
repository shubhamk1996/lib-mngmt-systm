from datetime import date, timedelta
from types import SimpleNamespace

from app.domain import rules
from app.domain.analytics import build_analytics
from app.domain.constants import LOAN_PERIOD_DAYS

ISSUED = date(2026, 1, 1)
DUE = ISSUED + timedelta(days=LOAN_PERIOD_DAYS)


def test_due_after_seven_days_and_warnings_on_day_six_and_seven():
    assert DUE == date(2026, 1, 8)
    owed = [rules.reminder_due(DUE, ISSUED + timedelta(n)) for n in range(5, 10)]
    assert owed == [None, 1, 0, None, None]


def test_five_rupees_per_day_after_due_date():
    assert rules.fine_for(DUE, DUE) == 0
    assert rules.fine_for(DUE, DUE + timedelta(days=4)) == 20


def test_quiz_score():
    assert rules.quiz_score([1, 2, 3], [1, 0, 3]) == 2
    assert rules.quiz_score([1, 2], []) == 0


def test_analytics_range_filters_and_buckets():
    loan = SimpleNamespace(
        status="Returned",
        issue_date=date(2026, 1, 1),
        return_date=date(2026, 1, 20),
        fine_amount=60,
        fine_paid=True,
        book_id="B1",
        book_title="Maths",
    )
    today = date(2026, 1, 20)
    week = build_analytics([loan], ["CO"], ["Computer"], "7d", today)
    assert len(week["circulation_trend"]["labels"]) == 7
    assert sum(week["circulation_trend"]["values"]) == 0
    assert sum(week["fines_trend"]["values"]) == 60
    year = build_analytics([loan], ["CO"], ["Computer"], "1y", today)
    assert sum(year["circulation_trend"]["values"]) == 1
    assert len(year["circulation_trend"]["labels"]) == 13
