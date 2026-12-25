from datetime import datetime

from sqlalchemy.orm import Session

from app.core import security
from app.core.config import Settings
from app.core.exceptions import UnauthorizedError
from app.domain.constants import Role
from app.models.entities import LoginLog
from app.repositories.library import LibrarianRepository, LoginLogRepository, UserRepository
from app.schemas.auth import CurrentUser, LoginRequest


class AuthService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.librarians = LibrarianRepository(db)
        self.users = UserRepository(db)
        self.logs = LoginLogRepository(db)

    def login(self, data: LoginRequest) -> CurrentUser:
        handlers = {
            Role.ADMIN: self._login_admin,
            Role.LIBRARIAN: self._login_librarian,
            Role.USER: self._login_user,
        }
        return handlers[data.role](data)

    def logout(self, user: CurrentUser) -> None:
        log = self.logs.get(user.log_id) if user.log_id else None
        if log:
            log.logout_time = datetime.now()
            self.db.commit()

    def _login_admin(self, data: LoginRequest) -> CurrentUser:
        name_ok = security.constant_time_equals(data.username, self.settings.admin_username)
        password_ok = security.constant_time_equals(data.password, self.settings.admin_password)
        if not (name_ok and password_ok):
            raise UnauthorizedError("Invalid admin credentials.")
        return CurrentUser(id="admin", name="Master Admin", role=Role.ADMIN)

    def _login_user(self, data: LoginRequest) -> CurrentUser:
        user = self.users.find_by_login(data.username)
        if not user or not user.password or not security.verify_password(data.password, user.password):
            raise UnauthorizedError("Invalid user ID or password.")
        return CurrentUser(id=user.id, name=user.name or user.id, role=Role.USER)

    def _login_librarian(self, data: LoginRequest) -> CurrentUser:
        librarian = self.librarians.find_by_login(data.username)
        stored = librarian and (librarian.password or self.settings.legacy_default_password)
        if not stored or not security.verify_password(data.password, stored):
            raise UnauthorizedError("Invalid librarian credentials.")

        # Upgrade plain-text passwords the first time they are used.
        if not security.is_hashed(librarian.password or ""):
            librarian.password = security.hash_password(data.password)

        name = librarian.name or "Librarian Desk"
        log = self.logs.add(
            LoginLog(librarian_id=librarian.id, librarian_name=name, login_time=datetime.now())
        )
        self.db.commit()
        return CurrentUser(id=librarian.id, name=name, role=Role.LIBRARIAN, log_id=log.id)
