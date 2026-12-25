from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, TypeAdapter, field_validator, model_validator

from app.schemas.common import ORMModel, RequiredStr, text_up_to
from app.schemas.library import BranchCode, LoanOut, UserOut


class RequestInput(BaseModel):
    title: RequiredStr
    author: str = Field(default="", max_length=255)
    branch_code: BranchCode
    copies: int = Field(ge=1, le=1000)
    librarian_remark: str = Field(default="", max_length=500)


class Remark(BaseModel):
    remark: str = Field(default="", max_length=500)


class Decision(Remark):
    status: Literal["Approved", "Rejected", "Fulfilled"]


class RequestOut(ORMModel):
    id: int
    title: str
    author: str | None
    branch_code: str
    copies: int
    librarian_name: str
    librarian_remark: str | None
    admin_remark: str | None
    status: str
    created_at: datetime


class NewspaperInput(BaseModel):
    name: text_up_to(150)
    language: text_up_to(50)
    published_on: date
    headline: str = Field(default="", max_length=500)
    link: str = Field(default="", max_length=500)

    @field_validator("link")
    @classmethod
    def web_links_only(cls, value: str) -> str:
        # Blocks javascript: and similar links.
        if value:
            TypeAdapter(HttpUrl).validate_python(value)
        return value


class NewspaperOut(ORMModel):
    id: int
    name: str
    language: str
    published_on: date
    headline: str | None
    link: str | None


class PaymentInput(BaseModel):
    loan_id: RequiredStr
    method: Literal["UPI", "Bank"]
    reference: str = Field(pattern=r"^[A-Za-z0-9]{6,30}$")


class PaymentDecision(BaseModel):
    approve: bool


class PaymentOut(ORMModel):
    id: int
    loan_id: str
    user_id: str
    user_name: str
    amount: float
    method: str
    reference: str | None
    status: str
    created_at: datetime


class Question(BaseModel):
    text: RequiredStr
    options: list[RequiredStr] = Field(min_length=4, max_length=4)
    answer: int = Field(ge=0, le=3)


class ContestInput(BaseModel):
    title: text_up_to(200)
    description: str = Field(default="", max_length=1000)
    prize: text_up_to(200)
    starts_at: datetime
    ends_at: datetime
    questions: list[Question] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def ends_after_start(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("The end time must be after the start time.")
        return self


class Answers(BaseModel):
    answers: list[int] = Field(max_length=50)


class PostReview(Remark):
    approve: bool


class CommentInput(BaseModel):
    body: text_up_to(1000)


class Dashboard(BaseModel):
    user: UserOut
    loans: list[LoanOut]
    pending_fine: int
    accruing_fine: int
    payments: list[PaymentOut]
