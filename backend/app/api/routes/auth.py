from fastapi import APIRouter, Cookie, Depends, Response, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import SESSION_COOKIE, get_current_user, require_admin
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import TooManyRequestsError
from app.core.rate_limit import login_limiter
from app.core.security import create_token, decode_token
from app.core.sessions import register_session, revoke_session
from app.domain.constants import Role
from app.repositories.library import LibrarianRepository
from app.schemas.auth import CurrentUser, LoginRequest
from app.schemas.common import Message
from app.services.auth import AuthService
from app.services.files import IMAGES, save_upload
from pathlib import Path

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=CurrentUser)
def login(
    data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    key = (data.role.value, data.username.lower())
    if not login_limiter.allow(key):
        raise TooManyRequestsError("Too many attempts. Please wait a minute and try again.")
    user = AuthService(db, settings).login(data)
    login_limiter.reset(key)
    token = create_token(
        user.model_dump(mode="json", exclude={"photo_url"}),
        settings.secret_key,
        settings.session_days,
    )
    claims = decode_token(token, settings.secret_key)
    assert claims is not None
    register_session(db, token, int(claims["exp"]))
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_days * 86400,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return user


@router.post("/logout", response_model=Message)
def logout(
    response: Response,
    token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    claims = decode_token(token, settings.secret_key) if token else None
    if claims and token and revoke_session(db, token):
        AuthService(db, settings).logout(CurrentUser.model_validate(claims))
    response.delete_cookie(SESSION_COOKIE)
    return Message(message="Signed out.")


@router.get("/me", response_model=CurrentUser)
def me(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role is Role.ADMIN:
        from app.core.config import get_settings
        folder = Path(get_settings().upload_dir)
        pointer = folder / 'admin_photo.txt'
        if pointer.is_file():
            name = pointer.read_text().strip()
            if name:
                user.photo_url = f'/api/files/{name}'
    if user.role is Role.LIBRARIAN:
        librarian = LibrarianRepository(db).get(user.id)
        if librarian and librarian.photo:
            user.photo_url = f"/api/files/{librarian.photo}"
    return user


@router.put("/admin-photo")
def update_admin_photo(photo: UploadFile, _: CurrentUser = Depends(require_admin),
                       settings: Settings = Depends(get_settings)):
    filename = save_upload(photo, IMAGES)
    folder = Path(settings.upload_dir)
    folder.mkdir(parents=True, exist_ok=True)
    pointer = folder / "admin_photo.txt"
    temporary = folder / "admin_photo.tmp"
    temporary.write_text(filename)
    temporary.replace(pointer)
    return {"message": "Admin photo updated.", "photo_url": f"/api/files/{filename}"}
