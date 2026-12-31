"""Warning mails on day 6 and day 7 of a loan."""

import asyncio
import json
import logging
import smtplib
import urllib.request
from datetime import date
from email.message import EmailMessage

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.domain import rules
from app.domain.constants import FINE_PER_DAY_INR
from app.domain.display import display_date
from app.models.entities import Loan
from app.models.features import ReminderLog
from app.repositories.library import LoanRepository, UserRepository

from app.services.mail_templates import reminder_html

logger = logging.getLogger(__name__)
CHECK_EVERY_SECONDS = 3600


def build_mail(to: str, sender: str, loan: Loan, days_left: int) -> EmailMessage:
    when = "today" if days_left == 0 else "tomorrow"
    mail = EmailMessage()
    mail["To"], mail["From"] = to, sender
    mail["Subject"] = f"Library book due {when}: {loan.book_title}"
    mail.set_content(
        f"Hello {loan.user_name},\n\n"
        f"'{loan.book_title}' is due {when} ({display_date(loan.due_date)}).\n"
        f"If it is not submitted by the due date, a charge of Rs. {FINE_PER_DAY_INR} per day "
        "applies until you return it.\n\nAutoStack Library"
    )
    mail.add_alternative(reminder_html(loan.user_name or 'Member', loan.book_title or 'Library book', display_date(loan.due_date), when, FINE_PER_DAY_INR), subtype="html")
    return mail


def brevo_request(mail: EmailMessage, api_key: str) -> urllib.request.Request:
    body = {
        "sender": {"email": mail["From"], "name": "AutoStack Library"},
        "to": [{"email": mail["To"]}],
        "subject": mail["Subject"],
        "textContent": mail.get_body(preferencelist=("plain",)).get_content(),
        "htmlContent": mail.get_body(preferencelist=("html",)).get_content() if mail.get_body(preferencelist=("html",)) else None,
    }
    return urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(body).encode(),
        headers={"api-key": api_key, "content-type": "application/json"},
    )


def send(mail: EmailMessage, settings: Settings) -> None:
    if settings.brevo_api_key:
        # A rejected request raises HTTPError, an OSError, so the caller retries it.
        with urllib.request.urlopen(brevo_request(mail, settings.brevo_api_key), timeout=20):
            return
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
        server.starttls()
        if settings.smtp_user:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(mail)


def send_due_reminders(db: Session, settings: Settings, today: date | None = None) -> int:
    """Safe to run repeatedly: each loan gets each warning once."""
    if not (settings.smtp_host or settings.brevo_api_key):
        return 0
    today = today or date.today()
    users = UserRepository(db)
    sent = 0
    for loan in LoanRepository(db).active():
        days_left = rules.reminder_due(loan.due_date, today)
        user = users.get(loan.user_id) if days_left is not None else None
        if not user or not user.email or db.get(ReminderLog, (loan.id, days_left)):
            continue
        # Claim first, so two server processes cannot both send.
        claim = ReminderLog(loan_id=loan.id, days_left=days_left)
        db.add(claim)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            continue
        try:
            sender = settings.smtp_from or settings.smtp_user
            send(build_mail(user.email, sender, loan, days_left), settings)
            sent += 1
        except (OSError, smtplib.SMTPException):
            logger.exception("Reminder for %s failed; will retry", loan.id)
            db.delete(claim)
            db.commit()
    return sent


def run_once() -> int:
    with SessionLocal() as db:
        return send_due_reminders(db, get_settings())


async def reminder_loop() -> None:
    while True:
        try:
            await asyncio.to_thread(run_once)
        except Exception:  # the loop must survive a database outage
            logger.exception("Reminder check failed")
        await asyncio.sleep(CHECK_EVERY_SECONDS)


if __name__ == "__main__":
    print(f"Sent {run_once()} reminder(s).")
