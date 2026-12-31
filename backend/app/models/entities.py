"""ORM models mapped onto the existing table and column names."""

from datetime import date, datetime

from sqlalchemy import DateTime, Numeric, String, func
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.types import FlexibleDate


class CreatedRecord:
    """Immutable database-generated creation time; NULL means pre-migration history."""

    created_at: Mapped[datetime | None] = mapped_column(
        DateTime().with_variant(DATETIME(fsp=6), "mysql"),
        nullable=True,
        server_default=func.current_timestamp(),
    )


class Book(CreatedRecord, Base):
    __tablename__ = "book"

    id: Mapped[str] = mapped_column("Book_ID", String(50), primary_key=True)
    title: Mapped[str | None] = mapped_column("Book_Title", String(255))
    author: Mapped[str | None] = mapped_column("Author", String(255))
    branch_code: Mapped[str | None] = mapped_column("Branch_Code", String(10))
    branch_name: Mapped[str | None] = mapped_column("Branch_Name", String(100))
    available_copies: Mapped[int] = mapped_column("Available_Copies", default=0)
    total_copies: Mapped[int] = mapped_column("Total_Copies", default=0)


class User(CreatedRecord, Base):
    """Students and staff. The table keeps its old name so existing data is untouched."""

    __tablename__ = "student"

    id: Mapped[str] = mapped_column("Student_ID", String(50), primary_key=True)
    prn: Mapped[str | None] = mapped_column("Enrollment_PRN", String(50))
    name: Mapped[str | None] = mapped_column("Student_Name", String(150))
    user_type: Mapped[str] = mapped_column("User_Type", String(10), default="Student")
    course: Mapped[str | None] = mapped_column("Course", String(100))
    subcourse: Mapped[str | None] = mapped_column("Branch_Name", String(100))
    year: Mapped[str | None] = mapped_column("Year", String(10))
    division: Mapped[str | None] = mapped_column("Division", String(10))
    contact: Mapped[str | None] = mapped_column("Contact_No", String(20))
    email: Mapped[str | None] = mapped_column("Email", String(150))
    password: Mapped[str | None] = mapped_column("Password", String(255))


class Librarian(CreatedRecord, Base):
    __tablename__ = "librarian"

    id: Mapped[str] = mapped_column("Librarian_ID", String(50), primary_key=True)
    name: Mapped[str | None] = mapped_column("Librarian_Name", String(150))
    email: Mapped[str | None] = mapped_column("Email", String(150))
    shift: Mapped[str | None] = mapped_column("Shift", String(30))
    status: Mapped[str | None] = mapped_column("Status", String(30))
    password: Mapped[str | None] = mapped_column("Password", String(255))
    photo: Mapped[str | None] = mapped_column("Photo", String(100))


class Loan(CreatedRecord, Base):
    __tablename__ = "transaction"

    id: Mapped[str] = mapped_column("Transaction_ID", String(50), primary_key=True)
    user_id: Mapped[str | None] = mapped_column("Student_ID", String(50))
    prn: Mapped[str | None] = mapped_column("Enrollment_PRN", String(50))
    user_name: Mapped[str | None] = mapped_column("Student_Name", String(150))
    branch: Mapped[str | None] = mapped_column("Branch", String(100))
    year: Mapped[str | None] = mapped_column("Year", String(10))
    division: Mapped[str | None] = mapped_column("Division", String(10))
    book_id: Mapped[str | None] = mapped_column("Book_ID", String(50))
    book_title: Mapped[str | None] = mapped_column("Book_Title", String(255))
    issue_date: Mapped[date | None] = mapped_column("Issue_Date", FlexibleDate)
    due_date: Mapped[date | None] = mapped_column("Due_Date", FlexibleDate)
    return_date: Mapped[date | None] = mapped_column("Return_Date", FlexibleDate)
    status: Mapped[str | None] = mapped_column("Status", String(20))
    fine_amount: Mapped[float | None] = mapped_column(
        "Fine_Amount_INR", Numeric(10, 2, asdecimal=False)
    )
    fine_paid: Mapped[bool] = mapped_column("Fine_Paid", default=False)


class LoginLog(Base):
    __tablename__ = "login_log"

    id: Mapped[int] = mapped_column("Log_ID", primary_key=True, autoincrement=True)
    librarian_id: Mapped[str | None] = mapped_column("Librarian_ID", String(50))
    librarian_name: Mapped[str | None] = mapped_column("Librarian_Name", String(150))
    login_time: Mapped[datetime | None] = mapped_column("Login_Time", DateTime)
    logout_time: Mapped[datetime | None] = mapped_column("Logout_Time", DateTime)
