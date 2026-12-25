"""Issuing, returning and looking up loans."""

from collections.abc import Sequence
from datetime import date, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.domain import rules
from app.domain.constants import LOAN_PERIOD_DAYS, LoanStatus
from app.models.entities import Loan
from app.repositories.library import BookRepository, LoanRepository, UserRepository
from app.schemas.library import LoanOut, ProfileSummary, UserOut, UserProfile
from app.services.payments import FineService

ID_ATTEMPTS = 3


def to_loan_out(loan: Loan, today: date | None = None) -> LoanOut:
    item = LoanOut.model_validate(loan)
    if loan.status == LoanStatus.ISSUED:
        today = today or date.today()
        item.days_overdue = rules.days_overdue(loan.due_date, today)
        item.fine_estimate = rules.fine_for(loan.due_date, today)
    return item


class CirculationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.books = BookRepository(db)
        self.users = UserRepository(db)
        self.loans = LoanRepository(db)

    def list_loans(self, search: str = "") -> list[LoanOut]:
        loans: Sequence[Loan] = self.loans.search(search) if search else self.loans.list_recent()
        return [to_loan_out(loan) for loan in loans]

    def issue(self, user_id: str, book_id: str) -> Loan:
        # Two desks can pick the same transaction number at once, so retry.
        for _ in range(ID_ATTEMPTS):
            try:
                return self._issue_once(user_id, book_id)
            except IntegrityError:
                self.db.rollback()
        raise ConflictError("The desk is busy. Please try again.")

    def _issue_once(self, user_id: str, book_id: str) -> Loan:
        # Row locks stop two requests taking the last copy or lending twice.
        book = self.books.get(book_id, for_update=True)
        if not book:
            raise NotFoundError(f"Book ID '{book_id}' was not found in the catalog.")
        if (book.available_copies or 0) <= 0:
            raise ConflictError(f"No copies of '{book.title}' are currently available.")
        user = self.users.get(user_id, for_update=True)
        if not user:
            raise NotFoundError(f"User ID '{user_id}' was not found.")
        active = self.loans.active_for_user(user_id)
        if active:
            raise ConflictError(
                f"{user.name} already has '{active.book_title}'. "
                "Return it before issuing another book."
            )

        today = date.today()
        existing = self.loans.ids_with_prefix(f"TXN-{today.year}-")
        loan = self.loans.add(
            Loan(
                id=rules.next_sequence_id(existing, today.year),
                user_id=user.id,
                prn=user.prn,
                user_name=user.name,
                branch=user.subcourse,
                year=user.year,
                division=user.division,
                book_id=book.id,
                book_title=book.title,
                issue_date=today,
                due_date=today + timedelta(days=LOAN_PERIOD_DAYS),
                status=LoanStatus.ISSUED.value,
                fine_amount=0,
                fine_paid=False,
            )
        )
        book.available_copies -= 1
        self.db.commit()
        return loan

    def return_book(self, loan_id: str, fine_collected: bool) -> Loan:
        loan = self.loans.get(loan_id, for_update=True)
        if not loan or loan.status != LoanStatus.ISSUED:
            raise NotFoundError("This book is not currently issued.")
        today = date.today()
        loan.status = LoanStatus.RETURNED.value
        loan.return_date = today
        loan.fine_amount = rules.fine_for(loan.due_date, today)
        loan.fine_paid = bool(loan.fine_amount) and fine_collected
        if loan.fine_paid:
            FineService(self.db).record_cash(loan)
        book = self.books.get(loan.book_id, for_update=True) if loan.book_id else None
        if book:
            book.available_copies = min(book.total_copies, book.available_copies + 1)
        self.db.commit()
        return loan

    def user_profile(self, user_id: str) -> UserProfile:
        user = self.users.get(user_id)
        if not user:
            raise NotFoundError("User not found.")
        loans = [to_loan_out(loan) for loan in self.loans.for_user(user_id)]
        summary = ProfileSummary(
            total_transactions=len(loans),
            currently_issued=sum(loan.status == LoanStatus.ISSUED for loan in loans),
            total_fine_paid=round(sum(x.fine_amount or 0 for x in loans if x.fine_paid), 2),
        )
        return UserProfile(user=UserOut.model_validate(user), transactions=loans, summary=summary)
