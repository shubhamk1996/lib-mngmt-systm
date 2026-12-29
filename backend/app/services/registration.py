"""OTP-gated registration: no account exists until email ownership is proven."""
import hashlib
import hmac
import json
import secrets
import smtplib
import time
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import BigInteger, Column, Integer, MetaData, String, Table, Text, delete, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import Settings, get_settings
from app.core.database import engine, get_db
from app.core.exceptions import AppError, ForbiddenError
from app.core.security import hash_password
from app.domain.constants import Role
from app.models.entities import Librarian, User
from app.repositories.library import LibrarianRepository, UserRepository
from app.schemas.auth import CurrentUser
from app.schemas.library import LibrarianCreate, UserCreate
from app.services.mail_templates import verification_mail
from app.services.reminders import send

metadata = MetaData()
pending = Table(
    "pending_registration", metadata,
    Column("id", String(36), primary_key=True),
    Column("actor", String(100), nullable=False),
    Column("kind", String(20), nullable=False),
    Column("account_id", String(50), nullable=False),
    Column("email", String(150), nullable=False),
    Column("payload", Text, nullable=False),
    Column("otp_digest", String(64), nullable=False),
    Column("expires_at", BigInteger, nullable=False),
    Column("sent_at", BigInteger, nullable=False),
    Column("attempts", Integer, nullable=False, default=0),
)
router = APIRouter(prefix="/registration", tags=["registration"])

def ensure_registration_table():
    metadata.create_all(engine, tables=[pending])

def _actor(user: CurrentUser) -> str:
    return f"{user.role.value}:{user.id}"

def _check_kind(kind: str, actor: CurrentUser):
    if (kind == "librarian" and actor.role is Role.ADMIN) or (kind == "user" and actor.role is Role.LIBRARIAN):
        return
    raise ForbiddenError("You cannot register this account type.")

def _digest(request_id: str, code: str, secret: str) -> str:
    return hmac.new(secret.encode(), f"{request_id}:{code}".encode(), hashlib.sha256).hexdigest()

class StartRequest(BaseModel):
    kind: str
    details: dict

class Ticket(BaseModel):
    request_id: str
    email: str
    expires_in: int = 600

class VerifyRequest(BaseModel):
    request_id: str
    code: str = Field(pattern=r"^[0-9]{6}$")

class ResendRequest(BaseModel):
    request_id: str

def _send_code(to: str, name: str, code: str, settings: Settings):
    if not settings.brevo_api_key and not settings.smtp_host:
        raise AppError("Email delivery is not configured. Registration is unavailable.", status_code=503)
    sender = settings.smtp_from or settings.smtp_user
    if not sender:
        raise AppError("Email sender is not configured.", status_code=503)
    try:
        send(verification_mail(to, sender, name, code), settings)
    except (OSError, smtplib.SMTPException) as exc:
        raise AppError("Unable to send verification email. Please retry.", status_code=503) from exc

@router.post("/start", response_model=Ticket)
def start(data: StartRequest, actor: CurrentUser = Depends(get_current_user),
          db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    _check_kind(data.kind, actor)
    form = LibrarianCreate.model_validate(data.details) if data.kind == "librarian" else UserCreate.model_validate(data.details)
    repo = LibrarianRepository(db) if data.kind == "librarian" else UserRepository(db)
    if repo.get(form.id):
        raise AppError("This account ID already exists.", status_code=409)
    if data.kind == "user" and UserRepository(db).find_by_login(str(form.email)):
        raise AppError("Email is already registered.", status_code=409)
    if data.kind == "librarian" and any(x.email and x.email.lower() == str(form.email).lower() for x in LibrarianRepository(db).list()):
        raise AppError("Email is already registered.", status_code=409)
    now = int(time.time())
    db.execute(delete(pending).where(pending.c.expires_at <= now))
    existing = db.execute(select(pending.c.sent_at).where(
        pending.c.actor == _actor(actor), pending.c.kind == data.kind,
        pending.c.email == str(form.email))).first()
    if existing and now - existing.sent_at < 60:
        raise AppError("Please wait 60 seconds before requesting another code.", status_code=429)
    # Retire any earlier code for this actor, kind and address.
    db.execute(delete(pending).where(pending.c.actor == _actor(actor),
        pending.c.kind == data.kind, pending.c.email == str(form.email)))
    request_id = str(uuid.uuid4())
    code = f"{secrets.randbelow(1000000):06d}"
    values = form.model_dump(mode="json", exclude={"password"})
    values["password"] = hash_password(form.password)
    _send_code(str(form.email), str(form.name), code, settings)
    db.execute(pending.insert().values(id=request_id, actor=_actor(actor), kind=data.kind,
        account_id=form.id, email=str(form.email), payload=json.dumps(values),
        otp_digest=_digest(request_id, code, settings.secret_key),
        expires_at=now + 600, sent_at=now, attempts=0))
    db.commit()
    return Ticket(request_id=request_id, email=str(form.email))

@router.post("/verify")
def verify(data: VerifyRequest, actor: CurrentUser = Depends(get_current_user),
           db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    row = db.execute(select(pending).where(pending.c.id == data.request_id).with_for_update()).mappings().first()
    if not row or row["actor"] != _actor(actor):
        raise AppError("Verification request not found.", status_code=404)
    _check_kind(row["kind"], actor)
    now = int(time.time())
    if now >= row["expires_at"] or row["attempts"] >= 5:
        db.execute(delete(pending).where(pending.c.id == data.request_id))
        db.commit()
        raise AppError("Code expired or too many attempts. Start again.", status_code=400)
    if not hmac.compare_digest(row["otp_digest"], _digest(data.request_id, data.code, settings.secret_key)):
        db.execute(pending.update().where(pending.c.id == data.request_id).values(attempts=row["attempts"] + 1))
        db.commit()
        raise AppError("Incorrect verification code.", status_code=400)
    fields = json.loads(row["payload"])
    if row["kind"] == "librarian":
        if LibrarianRepository(db).get(row["account_id"]) or any(x.email and x.email.lower() == row["email"].lower() for x in LibrarianRepository(db).list()):
            raise AppError("Librarian ID or email already exists.", status_code=409)
        db.add(Librarian(**fields, status="Active"))
    else:
        if UserRepository(db).get(row["account_id"]) or UserRepository(db).find_by_login(row["email"]):
            raise AppError("User ID or email already exists.", status_code=409)
        if fields.get("user_type") == "Staff":
            fields["year"] = ""
        db.add(User(**fields))
    db.execute(delete(pending).where(pending.c.id == data.request_id))
    db.commit()
    return {"message": "Email verified. Account registered.", "id": row["account_id"]}

@router.post("/resend")
def resend(data: ResendRequest, actor: CurrentUser = Depends(get_current_user),
           db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    row = db.execute(select(pending).where(pending.c.id == data.request_id).with_for_update()).mappings().first()
    if not row or row["actor"] != _actor(actor):
        raise AppError("Verification request not found.", status_code=404)
    _check_kind(row["kind"], actor)
    now = int(time.time())
    if now >= row["expires_at"]:
        raise AppError("Registration expired. Start again.", status_code=400)
    if now - row["sent_at"] < 60:
        raise AppError("Please wait 60 seconds before resending.", status_code=429)
    code = f"{secrets.randbelow(1000000):06d}"
    _send_code(row["email"], json.loads(row["payload"]).get("name", "Member"), code, settings)
    db.execute(pending.update().where(pending.c.id == data.request_id).values(
        otp_digest=_digest(data.request_id, code, settings.secret_key),
        sent_at=now, expires_at=now + 600, attempts=0))
    db.commit()
    return {"message": "New code sent."}
