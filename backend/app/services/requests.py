from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.domain.constants import REQUEST_TRANSITIONS, RequestStatus
from app.models.features import BookRequest
from app.schemas.auth import CurrentUser
from app.schemas.features import RequestInput


class BookRequestService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[BookRequest]:
        return list(self.db.scalars(select(BookRequest).order_by(BookRequest.id.desc())))

    def create(self, data: RequestInput, librarian: CurrentUser) -> None:
        self.db.add(
            BookRequest(
                **data.model_dump(), librarian_id=librarian.id, librarian_name=librarian.name
            )
        )
        self.db.commit()

    def update(self, request_id: int, data: RequestInput) -> None:
        item = self._get(request_id)
        if item.status != RequestStatus.PENDING:
            raise ConflictError("Only pending requests can be edited.")
        for key, value in data.model_dump().items():
            setattr(item, key, value)
        self.db.commit()

    def set_librarian_remark(self, request_id: int, remark: str) -> None:
        self._get(request_id).librarian_remark = remark
        self.db.commit()

    def decide(self, request_id: int, status: str, remark: str) -> None:
        item = self._get(request_id)
        # The same status again only updates the admin's remark.
        allowed = REQUEST_TRANSITIONS.get(RequestStatus(item.status), set())
        if status != item.status and RequestStatus(status) not in allowed:
            raise ConflictError(f"A {item.status} request cannot become {status}.")
        item.status, item.admin_remark = status, remark
        self.db.commit()

    def _get(self, request_id: int) -> BookRequest:
        item = self.db.get(BookRequest, request_id, with_for_update=True)
        if not item:
            raise NotFoundError("Request not found.")
        return item
