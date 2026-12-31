from datetime import date, datetime

import pytest
from sqlalchemy import create_engine, null
from sqlalchemy.orm import Session

from app.api.routes.newspapers import list_newspapers
from app.core.database import Base
from app.domain.display import display_date
from app.models.entities import Book, Librarian, Loan, User
from app.models.features import Contest, Newspaper
from app.repositories.library import (
    BookRepository,
    LibrarianRepository,
    LoanRepository,
    UserRepository,
)
from app.services.contests import ContestService
from app.services.payments import FineService
from app.services.reminders import build_mail

OLD = datetime(2026, 12, 1, 10)
NEW = datetime(2026, 12, 1, 11)


@pytest.fixture
def db():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


@pytest.mark.parametrize(
    "model,repo,fields",
    [
        (Book, BookRepository, {"title": "Test book"}),
        (User, UserRepository, {"name": "Test user"}),
        (Librarian, LibrarianRepository, {"name": "Test librarian"}),
    ],
)
def test_manual_ids_do_not_determine_creation_order(db, model, repo, fields):
    db.add_all(
        [
            model(id="ZZZ-legacy", created_at=null(), **fields),
            model(id="ZZZ-old", created_at=OLD, **fields),
            model(id="AAA-new", created_at=NEW, **fields),
        ]
    )
    db.commit()
    assert [row.id for row in repo(db).list()] == ["AAA-new", "ZZZ-old", "ZZZ-legacy"]

    # Updating a row must not promote it to the newest position.
    older = db.get(model, "ZZZ-old")
    field = next(iter(fields))
    setattr(older, field, "Updated")
    db.commit()
    assert older.created_at == OLD
    assert [row.id for row in repo(db).list()] == ["AAA-new", "ZZZ-old", "ZZZ-legacy"]

    # Normal inserts automatically receive a database creation timestamp.
    auto = model(id="000-auto", **fields)
    db.add(auto)
    db.commit()
    assert auto.created_at is not None


def test_all_loan_views_and_unpaid_fines_use_creation_order(db):
    common = dict(user_id="user", book_title="Book", fine_amount=25, fine_paid=False)
    db.add_all(
        [
            Loan(
                id="ZZ-legacy",
                created_at=null(),
                issue_date=date(2026, 12, 5),
                status="Returned",
                **common,
            ),
            Loan(
                id="ZZ-old",
                created_at=OLD,
                issue_date=date(2026, 12, 10),
                status="Returned",
                **common,
            ),
            Loan(
                id="AA-new",
                created_at=NEW,
                issue_date=date(2026, 12, 1),
                status="Returned",
                **common,
            ),
            Loan(id="ZZ-issued", created_at=OLD, status="Issued", **common),
            Loan(id="AA-issued", created_at=NEW, status="Issued", **common),
        ]
    )
    db.commit()
    repo = LoanRepository(db)
    expected = ["AA-new", "AA-issued", "ZZ-old", "ZZ-issued", "ZZ-legacy"]
    assert [r.id for r in repo.list_recent()] == expected
    assert [r.id for r in repo.for_user("user")] == expected
    assert [r.id for r in repo.search("Book")] == expected
    assert [r.id for r in repo.active()] == ["AA-issued", "ZZ-issued"]
    assert [r.id for r in FineService(db).unpaid()] == ["AA-new", "ZZ-old", "ZZ-legacy"]


def test_search_options_remain_newest_first_with_available_books_prioritized(db):
    db.add_all(
        [
            Book(id="Z", title="Test available old", created_at=OLD, available_copies=1),
            Book(id="A", title="Test available new", created_at=NEW, available_copies=1),
            Book(id="B", title="Test unavailable", created_at=NEW, available_copies=0),
            User(id="Z", name="Test Z old", created_at=OLD),
            User(id="A", name="Test A new", created_at=NEW),
        ]
    )
    db.commit()
    assert [r.id for r in BookRepository(db).search("Test")] == ["A", "Z", "B"]
    assert [r.id for r in UserRepository(db).search("Test")] == ["A", "Z"]


def test_newspaper_and_contest_creation_order_not_event_date(db):
    db.add_all(
        [
            Newspaper(id=1, name="First", language="English", published_on=date(2026, 12, 31)),
            Newspaper(id=2, name="Second", language="English", published_on=date(2026, 12, 1)),
            Contest(id=1, title="First", prize="Prize", starts_at=NEW, ends_at=NEW, questions=[]),
            Contest(id=2, title="Second", prize="Prize", starts_at=OLD, ends_at=OLD, questions=[]),
        ]
    )
    db.commit()
    assert [r.id for r in list_newspapers(db)] == [2, 1]
    assert [r["id"] for r in ContestService(db).list(None)] == [2, 1]


def test_display_date_and_reminder_message():
    due = date(2026, 12, 31)
    assert display_date(due) == "31/12/2026"
    assert display_date(None) == "—"
    loan = Loan(id="test", user_name="Test", book_title="Test Book", due_date=due)
    mail = build_mail("user@example.com", "library@example.com", loan, 0)
    assert "31/12/2026" in mail.get_body(("plain",)).get_content()
    assert "31/12/2026" in mail.get_body(("html",)).get_content()
