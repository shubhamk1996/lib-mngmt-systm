"""Tables added by sql/upgrade_v3.sql."""

from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ReminderLog(Base):
    __tablename__ = "reminder_log"

    loan_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    days_left: Mapped[int] = mapped_column(primary_key=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class BookRequest(Base):
    __tablename__ = "book_request"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255))
    author: Mapped[str] = mapped_column(String(255), default="")
    branch_code: Mapped[str] = mapped_column(String(10))
    copies: Mapped[int]
    librarian_id: Mapped[str] = mapped_column(String(50))
    librarian_name: Mapped[str] = mapped_column(String(150))
    librarian_remark: Mapped[str] = mapped_column(String(500), default="")
    admin_remark: Mapped[str] = mapped_column(String(500), default="")
    status: Mapped[str] = mapped_column(String(20), default="Pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Newspaper(Base):
    __tablename__ = "newspaper"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150))
    language: Mapped[str] = mapped_column(String(50))
    published_on: Mapped[date] = mapped_column(Date)
    headline: Mapped[str] = mapped_column(String(500), default="")
    link: Mapped[str] = mapped_column(String(500), default="")


class FinePayment(Base):
    __tablename__ = "fine_payment"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    loan_id: Mapped[str] = mapped_column(String(50))
    user_id: Mapped[str] = mapped_column(String(50))
    user_name: Mapped[str] = mapped_column(String(150))
    amount: Mapped[float] = mapped_column(Numeric(10, 2, asdecimal=False))
    method: Mapped[str] = mapped_column(String(10))
    reference: Mapped[str] = mapped_column(String(50), default="")
    status: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Contest(Base):
    __tablename__ = "contest"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(String(1000), default="")
    prize: Mapped[str] = mapped_column(String(200))
    starts_at: Mapped[datetime] = mapped_column(DateTime)
    ends_at: Mapped[datetime] = mapped_column(DateTime)
    # [{"text": str, "options": [str, ...], "answer": int}]
    questions: Mapped[list] = mapped_column(JSON)


class ContestEntry(Base):
    __tablename__ = "contest_entry"

    contest_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    user_name: Mapped[str] = mapped_column(String(150))
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime)
    score: Mapped[int] = mapped_column(default=0)
    seconds: Mapped[int] = mapped_column(default=0)


class Post(Base):
    __tablename__ = "post"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    author_id: Mapped[str] = mapped_column(String(50))
    author_name: Mapped[str] = mapped_column(String(150))
    kind: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    file: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), default="Pending")
    remark: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class PostComment(Base):
    __tablename__ = "post_comment"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    post_id: Mapped[int]
    author_key: Mapped[str] = mapped_column(String(70))
    author_name: Mapped[str] = mapped_column(String(150))
    body: Mapped[str] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class PostLike(Base):
    __tablename__ = "post_like"

    post_id: Mapped[int] = mapped_column(primary_key=True)
    author_key: Mapped[str] = mapped_column(String(70), primary_key=True)
