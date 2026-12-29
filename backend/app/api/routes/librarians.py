from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.database import get_db
from app.repositories.library import LibrarianRepository, LoginLogRepository
from app.schemas.common import Message
from app.schemas.library import (
    LibrarianCreate,
    LibrarianOut,
    LibrarianUpdate,
    LoginLogOut,
    PasswordChange,
)
from app.services.catalog import LibrarianService
from app.core.exceptions import AppError
from app.services.files import IMAGES, save_upload

router = APIRouter(tags=["librarians"], dependencies=[Depends(require_admin)])


@router.get("/librarians", response_model=list[LibrarianOut])
def list_librarians(db: Session = Depends(get_db)):
    return LibrarianRepository(db).list()


@router.post("/librarians", response_model=LibrarianOut, status_code=201)
def create_librarian(data: LibrarianCreate, db: Session = Depends(get_db)):
    raise AppError("Use verified registration to add a librarian. No account was created.")


@router.put("/librarians/{librarian_id}", response_model=LibrarianOut)
def update_librarian(librarian_id: str, data: LibrarianUpdate, db: Session = Depends(get_db)):
    return LibrarianService(db).update(librarian_id, data)


@router.put("/librarians/{librarian_id}/photo", response_model=Message)
def upload_photo(librarian_id: str, photo: UploadFile, db: Session = Depends(get_db)):
    LibrarianService(db).set_photo(librarian_id, save_upload(photo, IMAGES))
    return Message(message="Photo updated.")


@router.put("/librarians/{librarian_id}/password", response_model=Message)
def change_password(librarian_id: str, data: PasswordChange, db: Session = Depends(get_db)):
    LibrarianService(db).change_password(librarian_id, data.password)
    return Message(message=f"Password updated for '{librarian_id}'.")


@router.delete("/librarians/{librarian_id}", response_model=Message)
def delete_librarian(librarian_id: str, db: Session = Depends(get_db)):
    LibrarianService(db).delete(librarian_id)
    return Message(message=f"Removed librarian '{librarian_id}'.")


@router.get("/login-activity", response_model=list[LoginLogOut])
def login_activity(db: Session = Depends(get_db)):
    return LoginLogRepository(db).list_recent()
