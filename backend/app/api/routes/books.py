from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_librarian, require_staff
from app.core.database import get_db
from app.repositories.library import BookRepository
from app.schemas.common import Message
from app.schemas.library import BookCreate, BookOut, BookUpdate, Option
from app.services.catalog import BookService

router = APIRouter(prefix="/books", tags=["books"])
desk_only = [Depends(require_librarian)]


@router.get("", response_model=list[BookOut], dependencies=[Depends(require_staff)])
def list_books(db: Session = Depends(get_db)):
    return BookRepository(db).list()


@router.get("/options", response_model=list[Option], dependencies=desk_only)
def book_options(q: str = Query(default="", max_length=50), db: Session = Depends(get_db)):
    return [
        Option(
            value=b.id,
            label=f"{b.id} · {b.title} ({max(b.available_copies, 0)} available)",
            disabled=b.available_copies <= 0,
        )
        for b in BookRepository(db).search(q.strip())
    ]


@router.post("", response_model=BookOut, status_code=201, dependencies=desk_only)
def create_book(data: BookCreate, db: Session = Depends(get_db)):
    return BookService(db).create(data)


@router.put("/{book_id}", response_model=BookOut, dependencies=desk_only)
def update_book(book_id: str, data: BookUpdate, db: Session = Depends(get_db)):
    return BookService(db).update(book_id, data)


@router.delete("/{book_id}", response_model=Message, dependencies=desk_only)
def remove_copies(book_id: str, copies: int = Query(ge=1), db: Session = Depends(get_db)):
    BookService(db).remove_copies(book_id, copies)
    return Message(message=f"Removed {copies} copies of '{book_id}'.")
