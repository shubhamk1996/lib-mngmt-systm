from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_admin, require_librarian, require_staff
from app.core.database import get_db
from app.schemas.auth import CurrentUser
from app.schemas.common import Message
from app.schemas.features import Decision, Remark, RequestInput, RequestOut
from app.services.requests import BookRequestService

router = APIRouter(prefix="/book-requests", tags=["book requests"])


@router.get("", response_model=list[RequestOut], dependencies=[Depends(require_staff)])
def list_requests(db: Session = Depends(get_db)):
    return BookRequestService(db).list()


@router.post("", response_model=Message, status_code=201)
def create_request(
    data: RequestInput,
    user: CurrentUser = Depends(require_librarian),
    db: Session = Depends(get_db),
):
    BookRequestService(db).create(data, user)
    return Message(message="Request sent to the admin.")


@router.put("/{request_id}", response_model=Message, dependencies=[Depends(require_librarian)])
def update_request(request_id: int, data: RequestInput, db: Session = Depends(get_db)):
    BookRequestService(db).update(request_id, data)
    return Message(message="Request updated.")


@router.put(
    "/{request_id}/remark", response_model=Message, dependencies=[Depends(require_librarian)]
)
def librarian_remark(request_id: int, data: Remark, db: Session = Depends(get_db)):
    BookRequestService(db).set_librarian_remark(request_id, data.remark)
    return Message(message="Remark saved.")


@router.post("/{request_id}/decision", response_model=Message, dependencies=[Depends(require_admin)])
def decide(request_id: int, data: Decision, db: Session = Depends(get_db)):
    BookRequestService(db).decide(request_id, data.status, data.remark)
    return Message(message=f"Request marked {data.status}.")
