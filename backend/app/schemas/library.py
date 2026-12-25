from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import Identifier, ORMModel, Password, RequiredStr, text_up_to

BranchCode = Literal["CO", "IT", "ME", "CE", "EE"]


class BookCreate(BaseModel):
    id: Identifier
    title: RequiredStr
    author: RequiredStr
    branch_code: BranchCode = "CO"
    copies: int = Field(ge=1, le=10000)


class BookOut(ORMModel):
    id: str
    title: str | None
    author: str | None
    branch_code: str | None
    available_copies: int
    total_copies: int


UserType = Literal["Student", "Staff"]


class UserUpdate(BaseModel):
    prn: text_up_to(50)
    name: text_up_to(150)
    user_type: UserType = "Student"
    course: RequiredStr
    subcourse: RequiredStr
    year: Literal["", "FY", "SY", "TY", "Final"] = ""
    contact: str = Field(default="", pattern=r"^(\+?[0-9 ]{7,15})?$")
    email: EmailStr

    @field_validator("course", "subcourse")
    @classmethod
    def short_enough(cls, value: str) -> str:
        if len(value) > 100:
            raise ValueError("Use at most 100 characters.")
        return value


class UserCreate(UserUpdate):
    id: Identifier
    password: Password


class UserOut(ORMModel):
    id: str
    prn: str | None
    name: str | None
    user_type: str
    course: str | None
    subcourse: str | None
    year: str | None
    contact: str | None
    email: str | None


class Option(BaseModel):
    value: str
    label: str
    disabled: bool = False


class LibrarianUpdate(BaseModel):
    name: text_up_to(150)
    email: EmailStr
    shift: Literal["Morning", "Evening", "Full Day"] = "Morning"


class LibrarianCreate(LibrarianUpdate):
    id: Identifier
    password: Password


class PasswordChange(BaseModel):
    password: Password


class OwnPasswordChange(BaseModel):
    current: str
    password: Password


class BookUpdate(BaseModel):
    title: RequiredStr
    author: RequiredStr
    branch_code: BranchCode
    total_copies: int = Field(ge=1, le=10000)


class LibrarianOut(ORMModel):
    photo: str | None = None
    id: str
    name: str | None
    email: str | None
    shift: str | None
    status: str | None


class IssueRequest(BaseModel):
    user_id: Identifier
    book_id: Identifier


class ReturnRequest(BaseModel):
    loan_id: Identifier
    fine_collected: bool = False


class LoanOut(ORMModel):
    id: str
    user_id: str | None
    prn: str | None
    user_name: str | None
    book_id: str | None
    book_title: str | None
    issue_date: date | None
    due_date: date | None
    return_date: date | None
    status: str | None
    fine_amount: float | None
    fine_paid: bool = False
    days_overdue: int = 0
    fine_estimate: int = 0


class ProfileSummary(BaseModel):
    total_transactions: int
    currently_issued: int
    total_fine_paid: float


class UserProfile(BaseModel):
    user: UserOut
    transactions: list[LoanOut]
    summary: ProfileSummary


class LoginLogOut(ORMModel):
    id: int
    librarian_id: str | None
    librarian_name: str | None
    login_time: datetime | None
    logout_time: datetime | None


class Stats(BaseModel):
    total_books: int
    total_users: int
    total_librarians: int
    active_issued: int
    overdue_count: int
    total_fine_collected: float
