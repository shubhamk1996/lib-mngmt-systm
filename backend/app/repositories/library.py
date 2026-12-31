from collections.abc import Sequence

from sqlalchemy import func, or_, select

from app.domain.constants import LoanStatus
from app.models.entities import Book, Librarian, Loan, LoginLog, User
from app.repositories.base import Repository


def newest_first(model):
    # MySQL and SQLite put NULL last in descending order. Legacy records have
    # no known creation timestamp; use a stable fallback, not invented dates.
    if model is Loan:
        return (model.created_at.desc(), model.issue_date.desc(), model.id.desc())
    return (model.created_at.desc(), model.id.desc())


class BookRepository(Repository[Book]):
    model = Book

    def list(self) -> Sequence[Book]:
        return self.db.scalars(select(Book).order_by(*newest_first(Book))).all()

    def search(self, term: str, limit: int = 30) -> Sequence[Book]:
        # Books on the shelf come first.
        query = (
            select(Book).order_by((Book.available_copies <= 0), *newest_first(Book)).limit(limit)
        )
        if term:
            query = query.where(
                or_(
                    Book.id.contains(term, autoescape=True),
                    Book.title.contains(term, autoescape=True),
                )
            )
        return self.db.scalars(query).all()


class UserRepository(Repository[User]):
    model = User

    def list(self) -> Sequence[User]:
        return self.db.scalars(select(User).order_by(*newest_first(User))).all()

    def find_by_login(self, username: str) -> User | None:
        query = select(User).where(
            or_(User.id == username, func.lower(User.email) == username.lower())
        )
        return self.db.scalars(query).first()

    def search(self, term: str, limit: int = 20) -> Sequence[User]:
        query = select(User).order_by(*newest_first(User)).limit(limit)
        if term:
            query = query.where(
                or_(
                    User.name.contains(term, autoescape=True),
                    User.id.contains(term, autoescape=True),
                    User.prn.contains(term, autoescape=True),
                )
            )
        return self.db.scalars(query).all()


class LibrarianRepository(Repository[Librarian]):
    model = Librarian

    def list(self) -> Sequence[Librarian]:
        return self.db.scalars(select(Librarian).order_by(*newest_first(Librarian))).all()

    def find_by_login(self, username: str) -> Librarian | None:
        query = select(Librarian).where(
            or_(Librarian.id == username, func.lower(Librarian.email) == username.lower())
        )
        return self.db.scalars(query).first()


class LoanRepository(Repository[Loan]):
    model = Loan

    def list(self) -> Sequence[Loan]:
        return self.list_recent()

    def list_recent(self) -> Sequence[Loan]:
        return self.db.scalars(select(Loan).order_by(*newest_first(Loan))).all()

    def for_user(self, user_id: str) -> Sequence[Loan]:
        query = select(Loan).where(Loan.user_id == user_id).order_by(*newest_first(Loan))
        return self.db.scalars(query).all()

    def search(self, term: str) -> Sequence[Loan]:
        columns = (Loan.user_id, Loan.user_name, Loan.book_id, Loan.book_title)
        query = (
            select(Loan)
            .where(or_(*(column.contains(term, autoescape=True) for column in columns)))
            .order_by(*newest_first(Loan))
        )
        return self.db.scalars(query).all()

    def active(self) -> Sequence[Loan]:
        query = select(Loan).where(Loan.status == LoanStatus.ISSUED).order_by(*newest_first(Loan))
        return self.db.scalars(query).all()

    def active_for_user(self, user_id: str) -> Loan | None:
        query = select(Loan).where(Loan.user_id == user_id, Loan.status == LoanStatus.ISSUED)
        return self.db.scalars(query).first()

    def ids_with_prefix(self, prefix: str) -> Sequence[str]:
        return self.db.scalars(select(Loan.id).where(Loan.id.startswith(prefix))).all()


class LoginLogRepository(Repository[LoginLog]):
    model = LoginLog

    def list_recent(self) -> Sequence[LoginLog]:
        return self.db.scalars(select(LoginLog).order_by(LoginLog.id.desc())).all()
