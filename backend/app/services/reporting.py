from datetime import date

from sqlalchemy.orm import Session

from app.domain import rules
from app.domain.analytics import build_analytics
from app.domain.constants import LoanStatus
from app.repositories.library import (
    BookRepository,
    LibrarianRepository,
    LoanRepository,
    UserRepository,
)
from app.schemas.library import Stats


class ReportingService:
    def __init__(self, db: Session) -> None:
        self.books = BookRepository(db)
        self.users = UserRepository(db)
        self.librarians = LibrarianRepository(db)
        self.loans = LoanRepository(db)

    def stats(self) -> Stats:
        loans = self.loans.list()
        active = [loan for loan in loans if loan.status == LoanStatus.ISSUED]
        today = date.today()
        return Stats(
            total_books=self.books.count(),
            total_users=self.users.count(),
            total_librarians=self.librarians.count(),
            active_issued=len(active),
            overdue_count=sum(rules.days_overdue(loan.due_date, today) > 0 for loan in active),
            total_fine_collected=sum(float(x.fine_amount or 0) for x in loans if x.fine_paid),
        )

    def analytics(self, range_key: str) -> dict:
        return build_analytics(
            self.loans.list(),
            [book.branch_code for book in self.books.list()],
            [user.subcourse for user in self.users.list()],
            range_key,
            date.today(),
        )
