"""Isolated checks for secure codes and accessible HTML email."""
from app.services.mail_templates import verification_mail, reminder_html
from app.services.registration import _digest
import re

def test_verification_message_has_html_and_plain_text():
    mail = verification_mail("user@example.com", "library@example.com", "Student", "123456")
    assert "123456" in mail.get_body(preferencelist=("plain",)).get_content()
    html = mail.get_body(preferencelist=("html",)).get_content()
    assert "AutoStack Library" in html
    assert all(c in html for c in "123456")
    assert "10 minutes" in html

def test_mail_escapes_user_input():
    html = reminder_html("<script>", "<b>book</b>", "2026-12-29", "today", 5)
    assert "<script>" not in html and "<b>book</b>" not in html
    assert "&lt;script&gt;" in html

def test_code_digest_binds_request_id_and_secret():
    a = _digest("id1", "123456", "s"*32)
    assert re.fullmatch("[a-f0-9]{64}", a)
    assert a != _digest("id2", "123456", "s"*32)
    assert a != _digest("id1", "123456", "t"*32)
    assert a != _digest("id1", "123457", "s"*32)
