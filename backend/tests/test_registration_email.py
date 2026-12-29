"""Regression tests for OTP registration, authorization and branded email.

These are isolated tests; a real email-provider and database integration run
is still required before production deployment.
"""
import re
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.core.exceptions import AppError, ForbiddenError
from app.domain.constants import Role
from app.services.mail_templates import verification_mail, reminder_html
from app.services.registration import (
    VerifyRequest, _actor, _check_kind, _digest, _send_code,
)


def test_verification_message_has_html_and_plain_text():
    mail = verification_mail("user@example.com", "library@example.com", "Student", "123456")
    plain = mail.get_body(preferencelist=("plain",)).get_content()
    html = mail.get_body(preferencelist=("html",)).get_content()
    assert "123456" in plain
    assert "Smart Library" in html
    assert "background:#171719" in html
    assert "Code requested" in html
    assert mail["Subject"] == "Your temporary Smart Library verification code"
    assert all(c in html for c in "123456")
    assert "10 minutes" in html


def test_mail_escapes_user_input():
    html = reminder_html("<script>", "<b>book</b>", "2026-12-29", "today", 5)
    assert "<script>" not in html and "<b>book</b>" not in html
    assert "&lt;script&gt;" in html


def test_code_digest_binds_request_id_and_secret():
    a = _digest("id1", "123456", "s" * 32)
    assert re.fullmatch("[a-f0-9]{64}", a)
    assert a != _digest("id2", "123456", "s" * 32)
    assert a != _digest("id1", "123456", "t" * 32)
    assert a != _digest("id1", "123457", "s" * 32)


@pytest.mark.parametrize("code", ["", "12345", "1234567", "abcdef", "12 456", "１２３４５６"])
def test_verification_rejects_invalid_code_format(code):
    with pytest.raises(ValidationError):
        VerifyRequest(request_id="req", code=code)


def test_verification_accepts_six_digits_including_leading_zero():
    assert VerifyRequest(request_id="req", code="000001").code == "000001"


@pytest.mark.parametrize(
    ("kind", "role", "allowed"),
    [
        ("librarian", Role.ADMIN, True),
        ("librarian", Role.LIBRARIAN, False),
        ("user", Role.LIBRARIAN, True),
        ("user", Role.ADMIN, False),
        ("unknown", Role.ADMIN, False),
    ],
)
def test_registration_role_permissions(kind, role, allowed):
    actor = SimpleNamespace(role=role, id="actor-1")
    if allowed:
        assert _check_kind(kind, actor) is None
    else:
        with pytest.raises(ForbiddenError):
            _check_kind(kind, actor)


def test_actor_identity_includes_role_and_id():
    admin = SimpleNamespace(role=Role.ADMIN, id="same")
    librarian = SimpleNamespace(role=Role.LIBRARIAN, id="same")
    assert _actor(admin) != _actor(librarian)


def test_registration_requires_email_provider():
    settings = SimpleNamespace(brevo_api_key=None, smtp_host=None, smtp_from=None, smtp_user=None)
    with pytest.raises(AppError) as error:
        _send_code("student@example.com", "Student", "123456", settings)
    assert error.value.status_code == 503


def test_registration_requires_sender_even_with_provider():
    settings = SimpleNamespace(brevo_api_key="test-key", smtp_host=None, smtp_from=None, smtp_user=None)
    with pytest.raises(AppError) as error:
        _send_code("student@example.com", "Student", "123456", settings)
    assert error.value.status_code == 503
