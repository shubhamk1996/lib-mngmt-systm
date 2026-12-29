"""Books, users and librarians."""

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import hash_password
from app.domain import rules
from app.domain.constants import BRANCH_NAMES
from app.models.entities import Book, Librarian, User
from app.repositories.library import (
    BookRepository,
    LibrarianRepository,
    LoanRepository,
    UserRepository,
)
from app.schemas.library import (
    BookCreate,
    BookUpdate,
    LibrarianCreate,
    LibrarianUpdate,
    UserCreate,
    UserUpdate,
)


class BookService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.books = BookRepository(db)

    def create(self, data: BookCreate) -> Book:
        if self.books.get(data.id):
            raise ConflictError(f"Book ID '{data.id}' already exists.")
        book = self.books.add(
            Book(
                id=data.id,
                title=data.title,
                author=data.author,
                branch_code=data.branch_code,
                branch_name=BRANCH_NAMES[data.branch_code],
                available_copies=data.copies,
                total_copies=data.copies,
            )
        )
        self.db.commit()
        return book

    def update(self, book_id: str, data: BookUpdate) -> Book:
        book = self.books.get(book_id, for_update=True)
        if not book:
            raise NotFoundError(f"Book '{book_id}' was not found.")
        issued = (book.total_copies or 0) - (book.available_copies or 0)
        if data.total_copies < issued:
            raise ConflictError(f"{issued} copies are issued, so the total cannot be lower.")
        for key, value in data.model_dump().items():
            setattr(book, key, value)
        book.branch_name = BRANCH_NAMES[data.branch_code]
        book.available_copies = data.total_copies - issued
        self.db.commit()
        return book

    def remove_copies(self, book_id: str, copies: int) -> None:
        book = self.books.get(book_id, for_update=True)
        if not book:
            raise NotFoundError(f"Book '{book_id}' was not found.")
        try:
            total, available = rules.copies_after_removal(
                book.total_copies or 0, book.available_copies or 0, copies
            )
        except ValueError as error:
            raise ConflictError(str(error)) from error
        if total <= 0:
            self.books.delete(book)
        else:
            book.total_copies, book.available_copies = total, available
        self.db.commit()


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.loans = LoanRepository(db)

    def create(self, data: UserCreate) -> User:
        if self.users.get(data.id):
            raise ConflictError(f"User ID '{data.id}' already exists.")
        self._check_email(data.email, data.id)
        fields = data.model_dump(exclude={"password"})
        if data.user_type == "Staff":
            fields["year"] = ""
        user = self.users.add(User(**fields, password=hash_password(data.password)))
        self.db.commit()
        return user

    def update(self, user_id: str, data: UserUpdate) -> User:
        user = self.require(user_id)
        if (user.email or "").casefold() != str(data.email).casefold():
            raise ConflictError("Email changes require verification. Use Verify Email.")
        self._check_email(data.email, user_id)
        for key, value in data.model_dump().items():
            setattr(user, key, value)
        if data.user_type == "Staff":
            user.year = ""
        for loan in self.loans.for_user(user_id):
            loan.user_name, loan.prn = data.name, data.prn
        self.db.commit()
        return user

    def set_password(self, user_id: str, password: str) -> None:
        self.require(user_id).password = hash_password(password)
        self.db.commit()

    def delete(self, user_id: str) -> None:
        user = self.require(user_id)
        loan = self.loans.active_for_user(user_id)
        if loan:
            raise ConflictError(f"'{loan.book_title}' is still issued to this user. Return it first.")
        if any(x.fine_amount and not x.fine_paid for x in self.loans.for_user(user_id)):
            raise ConflictError("This user has an unpaid fine.")
        self.users.delete(user)
        self.db.commit()

    def require(self, user_id: str) -> User:
        user = self.users.get(user_id)
        if not user:
            raise NotFoundError(f"User ID '{user_id}' was not found.")
        return user

    def _check_email(self, email: str, user_id: str) -> None:
        other = self.users.find_by_login(email)
        if other and other.id != user_id:
            raise ConflictError("Another user already has this email.")


class LibrarianService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.librarians = LibrarianRepository(db)

    def create(self, data: LibrarianCreate) -> Librarian:
        if self.librarians.get(data.id):
            raise ConflictError(f"Librarian ID '{data.id}' already exists.")
        fields = data.model_dump(exclude={"password"})
        librarian = self.librarians.add(
            Librarian(**fields, status="Active", password=hash_password(data.password))
        )
        self.db.commit()
        return librarian

    def update(self, librarian_id: str, data: LibrarianUpdate) -> Librarian:
        librarian = self._require(librarian_id)
        if (librarian.email or "").casefold() != str(data.email).casefold():
            raise ConflictError("Email changes require verification. Use Verify Email.")
        for key, value in data.model_dump().items():
            setattr(librarian, key, value)
        self.db.commit()
        return librarian

    def set_photo(self, librarian_id: str, filename: str) -> None:
        self._require(librarian_id).photo = filename
        self.db.commit()

    def change_password(self, librarian_id: str, password: str) -> None:
        self._require(librarian_id).password = hash_password(password)
        self.db.commit()

    def delete(self, librarian_id: str) -> None:
        self.librarians.delete(self._require(librarian_id))
        self.db.commit()

    def _require(self, librarian_id: str) -> Librarian:
        librarian = self.librarians.get(librarian_id)
        if not librarian:
            raise NotFoundError(f"Librarian '{librarian_id}' was not found.")
        return librarian
