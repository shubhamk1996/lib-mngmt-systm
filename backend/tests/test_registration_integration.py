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
    reg.metadata.create_all(engine, tables=[reg.pending])
    clock = [1_800_000_000]
    sent = []
    monkeypatch.setattr(reg.time, "time", lambda: clock[0])
    monkeypatch.setattr(reg, "_send_code", lambda to, name, code, settings: sent.append((to, name, code)))
    settings = SimpleNamespace(secret_key="integration-test-secret", smtp_host="mock", smtp_from="qa@example.test")
    actor = SimpleNamespace(role=Role.LIBRARIAN, id="librarian-qa")
    details = {
        "id": "STU-QA-001", "password": "SecureTest123!", "prn": "PRN-QA-001",
        "name": "QA Student", "user_type": "Student", "course": "Engineering",
        "subcourse": "IT", "year": "FY", "contact": "", "email": "qa@example.test",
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
