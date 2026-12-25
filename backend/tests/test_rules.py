from datetime import date

import pytest

from app.domain import rules


def test_fine_is_zero_until_after_due_date():
    due = date(2026, 1, 10)
    assert rules.fine_for(due, date(2026, 1, 10)) == 0
    assert rules.fine_for(due, date(2026, 1, 13)) == 15
    assert rules.fine_for(None, date(2026, 1, 13)) == 0


def test_next_sequence_id_uses_highest_number():
    ids = ["TXN-2026-0002", "TXN-2026-0009", "TXN-2025-0050", "TXN-2026-bad"]
    assert rules.next_sequence_id(ids, 2026) == "TXN-2026-0010"
    assert rules.next_sequence_id([], 2027) == "TXN-2027-0001"


def test_only_shelf_copies_can_be_removed():
    assert rules.copies_after_removal(10, 8, 3) == (7, 5)
    with pytest.raises(ValueError):
        rules.copies_after_removal(10, 2, 3)
    with pytest.raises(ValueError):
        rules.copies_after_removal(10, 2, 0)
