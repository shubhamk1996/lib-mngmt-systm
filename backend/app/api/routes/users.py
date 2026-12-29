from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_librarian
from app.core.database import get_db
from app.repositories.library import UserRepository
from app.schemas.common import Message
from app.schemas.library import Option, PasswordChange, UserCreate, UserOut, UserProfile, UserUpdate
from app.services.catalog import UserService
from app.core.exceptions import AppError
from app.services.circulation import CirculationService

router = APIRouter(prefix="/users", tags=["users"], dependencies=[Depends(require_librarian)])


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)):
    return UserRepository(db).list()


@router.get("/options", response_model=list[Option])
def user_options(q: str = Query(default="", max_length=50), db: Session = Depends(get_db)):
    return [
        Option(value=u.id, label=f"{u.name} · {u.user_type} · {u.id}")
        for u in UserRepository(db).search(q.strip())
    ]


@router.post("", response_model=UserOut, status_code=201)
def create_user(data: UserCreate, db: Session = Depends(get_db)):
    raise AppError("Use verified registration to add a user. No account was created.")


@router.put("/{user_id}", response_model=UserOut)
def update_user(user_id: str, data: UserUpdate, db: Session = Depends(get_db)):
    return UserService(db).update(user_id, data)


@router.put("/{user_id}/password", response_model=Message)
def set_password(user_id: str, data: PasswordChange, db: Session = Depends(get_db)):
    UserService(db).set_password(user_id, data.password)
    return Message(message=f"Password updated for '{user_id}'.")


@router.get("/{user_id}/profile", response_model=UserProfile)
def user_profile(user_id: str, db: Session = Depends(get_db)):
    return CirculationService(db).user_profile(user_id)


@router.delete("/{user_id}", response_model=Message)
def delete_user(user_id: str, db: Session = Depends(get_db)):
    UserService(db).delete(user_id)
    return Message(message=f"Removed user '{user_id}'.")
