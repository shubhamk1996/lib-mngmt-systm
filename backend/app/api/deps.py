from fastapi import Cookie, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.core.sessions import active_session
from app.domain.constants import Role
from app.repositories.library import LibrarianRepository, UserRepository
from app.schemas.auth import CurrentUser

SESSION_COOKIE = "library_session"


def get_current_user(
    token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CurrentUser:
    claims = decode_token(token, settings.secret_key) if token else None
    if not claims or not token or not active_session(db, token):
        raise UnauthorizedError("Please sign in.")
    user = CurrentUser.model_validate(claims)
    # A removed librarian loses access immediately.
    if user.role is Role.LIBRARIAN and not LibrarianRepository(db).get(user.id):
        raise UnauthorizedError("This account no longer exists.")
    if user.role is Role.USER and not UserRepository(db).get(user.id):
        raise UnauthorizedError("This account no longer exists.")
    return user


def require_roles(*roles: Role):
    def checker(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in roles:
            raise ForbiddenError("You do not have access to this action.")
        return user

    return checker


require_admin = require_roles(Role.ADMIN)
require_librarian = require_roles(Role.LIBRARIAN)
require_staff = require_roles(Role.ADMIN, Role.LIBRARIAN)
require_user = require_roles(Role.USER)
# Library content shared by the desk and its members.
require_member = require_roles(Role.LIBRARIAN, Role.USER)
