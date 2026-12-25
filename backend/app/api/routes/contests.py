from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_librarian, require_member, require_user
from app.core.database import get_db
from app.domain.constants import Role
from app.schemas.auth import CurrentUser
from app.schemas.common import Message
from app.schemas.features import Answers, ContestInput
from app.services.contests import ContestService

router = APIRouter(prefix="/contests", tags=["contests"])
desk_only = [Depends(require_librarian)]


@router.get("")
def list_contests(user: CurrentUser = Depends(require_member), db: Session = Depends(get_db)):
    return ContestService(db).list(user.id if user.role is Role.USER else None)


@router.post("", response_model=Message, status_code=201, dependencies=desk_only)
def create_contest(data: ContestInput, db: Session = Depends(get_db)):
    ContestService(db).save(data)
    return Message(message="Contest created.")


@router.get("/{contest_id}/questions", dependencies=desk_only)
def questions(contest_id: int, db: Session = Depends(get_db)) -> list[dict]:
    return ContestService(db).get(contest_id).questions


@router.put("/{contest_id}", response_model=Message, dependencies=desk_only)
def edit_contest(contest_id: int, data: ContestInput, db: Session = Depends(get_db)):
    ContestService(db).save(data, contest_id)
    return Message(message="Contest updated.")


@router.delete("/{contest_id}", response_model=Message, dependencies=desk_only)
def delete_contest(contest_id: int, db: Session = Depends(get_db)):
    ContestService(db).delete(contest_id)
    return Message(message="Contest deleted.")


@router.post("/{contest_id}/start")
def start(
    contest_id: int, user: CurrentUser = Depends(require_user), db: Session = Depends(get_db)
) -> list[dict]:
    return ContestService(db).start(contest_id, user)


@router.post("/{contest_id}/submit", response_model=Message)
def submit(
    contest_id: int,
    data: Answers,
    user: CurrentUser = Depends(require_user),
    db: Session = Depends(get_db),
):
    score = ContestService(db).submit(contest_id, user.id, data.answers)
    return Message(message=f"Submitted. You scored {score}.")


@router.get("/{contest_id}/leaderboard", dependencies=[Depends(require_member)])
def leaderboard(contest_id: int, db: Session = Depends(get_db)) -> list[dict]:
    return ContestService(db).leaderboard(contest_id)
