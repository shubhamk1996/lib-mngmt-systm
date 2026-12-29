"""Isolated registration integration tests: SQLite in memory, mocked email.

No production database, real accounts, network, or SMTP provider is used.
"""
import json
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.core.exceptions import AppError
from app.domain.constants import Role
from app.models.entities import User, Librarian
from app.services import registration as reg


@pytest.fixture
def scenario(monkeypatch):
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine, tables=[User.__table__, Librarian.__table__])
    reg.metadata.create_all(engine, tables=[reg.pending, reg.verified_emails])
    clock = [1_800_000_000]
    sent = []
    monkeypatch.setattr(reg.time, "time", lambda: clock[0])
    monkeypatch.setattr(reg, "_send_code", lambda to, name, code, settings: sent.append((to, name, code)))
    settings = SimpleNamespace(secret_key="integration-test-secret", smtp_host="mock", smtp_from="qa@example.com")
    actor = SimpleNamespace(role=Role.LIBRARIAN, id="librarian-qa")
    details = {
        "id": "STU-QA-001", "password": "SecureTest123!", "prn": "PRN-QA-001",
        "name": "QA Student", "user_type": "Student", "course": "Engineering",
        "subcourse": "IT", "year": "FY", "contact": "", "email": "qa@example.com",
    }
    with Session(engine) as db:
        yield SimpleNamespace(db=db, clock=clock, sent=sent, settings=settings, actor=actor, details=details)
    engine.dispose()


def begin(s):
    return reg.start(reg.StartRequest(kind="user", details=s.details), s.actor, s.db, s.settings)


def test_account_created_only_after_correct_otp(scenario):
    s = scenario
    ticket = begin(s)
    assert s.db.get(User, s.details["id"]) is None
    assert len(s.sent) == 1
    assert len(s.sent[0][2]) == 6
    result = reg.verify(reg.VerifyRequest(request_id=ticket.request_id, code=s.sent[0][2]), s.actor, s.db, s.settings)
    assert result["id"] == s.details["id"]
    account = s.db.get(User, s.details["id"])
    assert account is not None
    assert account.password != s.details["password"]
    assert s.db.execute(select(reg.pending)).first() is None


def test_wrong_code_does_not_create_account(scenario):
    s = scenario
    ticket = begin(s)
    wrong = "000000" if s.sent[0][2] != "000000" else "999999"
    with pytest.raises(AppError) as error:
        reg.verify(reg.VerifyRequest(request_id=ticket.request_id, code=wrong), s.actor, s.db, s.settings)
    assert error.value.status_code == 400
    assert s.db.get(User, s.details["id"]) is None
    row = s.db.execute(select(reg.pending)).mappings().one()
    assert row["attempts"] == 1


def test_five_wrong_attempts_lock_registration(scenario):
    s = scenario
    ticket = begin(s)
    wrong = "000000" if s.sent[0][2] != "000000" else "999999"
    for _ in range(5):
        with pytest.raises(AppError):
            reg.verify(reg.VerifyRequest(request_id=ticket.request_id, code=wrong), s.actor, s.db, s.settings)
    with pytest.raises(AppError):
        reg.verify(reg.VerifyRequest(request_id=ticket.request_id, code=s.sent[0][2]), s.actor, s.db, s.settings)
    assert s.db.get(User, s.details["id"]) is None


def test_expired_code_rejected(scenario):
    s = scenario
    ticket = begin(s)
    s.clock[0] += 601
    with pytest.raises(AppError) as error:
        reg.verify(reg.VerifyRequest(request_id=ticket.request_id, code=s.sent[0][2]), s.actor, s.db, s.settings)
    assert error.value.status_code == 400
    assert s.db.get(User, s.details["id"]) is None


def test_resend_cooldown_and_code_rotation(scenario):
    s = scenario
    ticket = begin(s)
    with pytest.raises(AppError) as error:
        reg.resend(reg.ResendRequest(request_id=ticket.request_id), s.actor, s.db, s.settings)
    assert error.value.status_code == 429
    s.clock[0] += 61
    reg.resend(reg.ResendRequest(request_id=ticket.request_id), s.actor, s.db, s.settings)
    assert len(s.sent) == 2
    row = s.db.execute(select(reg.pending)).mappings().one()
    assert row["otp_digest"] == reg._digest(ticket.request_id, s.sent[-1][2], s.settings.secret_key)
    assert row["attempts"] == 0


def test_different_actor_cannot_verify(scenario):
    s = scenario
    ticket = begin(s)
    other = SimpleNamespace(role=Role.LIBRARIAN, id="other-librarian")
    with pytest.raises(AppError) as error:
        reg.verify(reg.VerifyRequest(request_id=ticket.request_id, code=s.sent[0][2]), other, s.db, s.settings)
    assert error.value.status_code == 404
    assert s.db.get(User, s.details["id"]) is None


def test_repeat_registration_email_blocked(scenario):
    s = scenario
    begin(s)
    with pytest.raises(AppError) as error:
        begin(s)
    assert error.value.status_code == 429
    assert len(s.sent) == 1


def test_pending_registration_in_directory_after_popup_closes(scenario):
    s = scenario
    ticket = begin(s)
    state = reg.registration_state(s.actor, s.db)
    assert state["pending"][0]["request_id"] == ticket.request_id
    assert state["pending"][0]["id"] == s.details["id"]
    assert state["verified"] == {}
    assert s.db.get(User, s.details["id"]) is None


def test_correct_otp_records_verified_email(scenario):
    s = scenario
    ticket = begin(s)
    reg.verify(reg.VerifyRequest(request_id=ticket.request_id, code=s.sent[-1][2]), s.actor, s.db, s.settings)
    state = reg.registration_state(s.actor, s.db)
    assert state["verified"][s.details["id"]] == s.details["email"]
    assert not state["pending"]


def test_email_change_requires_otp_and_keeps_original_until_verified(scenario):
    s = scenario
    ticket = begin(s)
    reg.verify(reg.VerifyRequest(request_id=ticket.request_id, code=s.sent[-1][2]), s.actor, s.db, s.settings)
    old_email = s.db.get(User, s.details["id"]).email
    change = reg.start_email_verification(
        reg.EmailStartRequest(kind="user", account_id=s.details["id"], email="new@example.com"),
        s.actor, s.db, s.settings
    )
    assert s.db.get(User, s.details["id"]).email == old_email
    assert reg.registration_state(s.actor, s.db)["verified"][s.details["id"]] == old_email
    wrong = "000000" if s.sent[-1][2] != "000000" else "999999"
    with pytest.raises(AppError):
        reg.verify(reg.VerifyRequest(request_id=change.request_id, code=wrong), s.actor, s.db, s.settings)
    assert s.db.get(User, s.details["id"]).email == old_email
    reg.verify(reg.VerifyRequest(request_id=change.request_id, code=s.sent[-1][2]), s.actor, s.db, s.settings)
    assert s.db.get(User, s.details["id"]).email == "new@example.com"
    assert reg.registration_state(s.actor, s.db)["verified"][s.details["id"]] == "new@example.com"


def test_changed_email_code_cannot_be_verified_by_other_actor(scenario):
    s = scenario
    ticket = begin(s)
    reg.verify(reg.VerifyRequest(request_id=ticket.request_id, code=s.sent[-1][2]), s.actor, s.db, s.settings)
    change = reg.start_email_verification(
        reg.EmailStartRequest(kind="user", account_id=s.details["id"], email="new@example.com"),
        s.actor, s.db, s.settings
    )
    other = SimpleNamespace(role=Role.LIBRARIAN, id="another")
    with pytest.raises(AppError) as error:
        reg.verify(reg.VerifyRequest(request_id=change.request_id, code=s.sent[-1][2]), other, s.db, s.settings)
    assert error.value.status_code == 404
    assert s.db.get(User, s.details["id"]).email == s.details["email"]


def test_direct_edit_cannot_bypass_email_verification(scenario):
    from app.services.catalog import UserService, LibrarianService
    from app.core.exceptions import ConflictError
    from app.schemas.library import UserUpdate, LibrarianUpdate
    s = scenario
    ticket = begin(s)
    reg.verify(reg.VerifyRequest(request_id=ticket.request_id, code=s.sent[-1][2]), s.actor, s.db, s.settings)
    unchanged = dict(s.details)
    unchanged.pop("id")
    unchanged.pop("password")
    unchanged["email"] = "bypass@example.com"
    with pytest.raises(ConflictError):
        UserService(s.db).update(s.details["id"], UserUpdate.model_validate(unchanged))
    assert s.db.get(User, s.details["id"]).email == s.details["email"]
    librarian = Librarian(id="LIB-QA", name="QA Librarian", email="lib@example.com", shift="Morning", status="Active")
    s.db.add(librarian)
    s.db.commit()
    with pytest.raises(ConflictError):
        LibrarianService(s.db).update("LIB-QA", LibrarianUpdate(
            name="QA Librarian", email="changed@example.com", shift="Morning"
        ))
    assert s.db.get(Librarian, "LIB-QA").email == "lib@example.com"


def test_email_change_expires_without_mutating_account(scenario):
    s = scenario
    ticket = begin(s)
    reg.verify(reg.VerifyRequest(request_id=ticket.request_id, code=s.sent[-1][2]), s.actor, s.db, s.settings)
    change = reg.start_email_verification(
        reg.EmailStartRequest(kind="user", account_id=s.details["id"], email="new@example.com"),
        s.actor, s.db, s.settings
    )
    s.clock[0] += 601
    with pytest.raises(AppError) as error:
        reg.verify(reg.VerifyRequest(request_id=change.request_id, code=s.sent[-1][2]), s.actor, s.db, s.settings)
    assert error.value.status_code == 400
    assert s.db.get(User, s.details["id"]).email == s.details["email"]
