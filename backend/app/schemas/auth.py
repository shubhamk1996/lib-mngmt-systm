from pydantic import BaseModel

from app.domain.constants import Role
from app.schemas.common import RequiredStr


class LoginRequest(BaseModel):
    username: RequiredStr
    password: str
    role: Role


class CurrentUser(BaseModel):
    id: str
    name: str
    role: Role
    log_id: int | None = None
    photo_url: str | None = None
