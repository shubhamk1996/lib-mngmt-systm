from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_librarian, require_member
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.features import Newspaper
from app.schemas.common import Message
from app.schemas.features import NewspaperInput, NewspaperOut

router = APIRouter(prefix="/newspapers", tags=["newspapers"])
desk_only = [Depends(require_librarian)]


def _get(db: Session, paper_id: int) -> Newspaper:
    paper = db.get(Newspaper, paper_id)
    if not paper:
        raise NotFoundError("Newspaper not found.")
    return paper


@router.get("", response_model=list[NewspaperOut], dependencies=[Depends(require_member)])
def list_newspapers(db: Session = Depends(get_db)):
    query = select(Newspaper).order_by(Newspaper.published_on.desc(), Newspaper.name)
    return db.scalars(query).all()


@router.post("", response_model=Message, status_code=201, dependencies=desk_only)
def add_newspaper(data: NewspaperInput, db: Session = Depends(get_db)):
    db.add(Newspaper(**data.model_dump()))
    db.commit()
    return Message(message="Newspaper added.")


@router.put("/{paper_id}", response_model=Message, dependencies=desk_only)
def edit_newspaper(paper_id: int, data: NewspaperInput, db: Session = Depends(get_db)):
    paper = _get(db, paper_id)
    for key, value in data.model_dump().items():
        setattr(paper, key, value)
    db.commit()
    return Message(message="Newspaper updated.")


@router.delete("/{paper_id}", response_model=Message, dependencies=desk_only)
def delete_newspaper(paper_id: int, db: Session = Depends(get_db)):
    db.delete(_get(db, paper_id))
    db.commit()
    return Message(message="Newspaper removed.")
