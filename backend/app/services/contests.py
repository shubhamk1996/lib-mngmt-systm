from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.domain import rules
from app.models.features import Contest, ContestEntry
from app.schemas.auth import CurrentUser
from app.schemas.features import ContestInput


def state(contest: Contest, now: datetime) -> str:
    if now < contest.starts_at:
        return "Upcoming"
    return "Open" if now <= contest.ends_at else "Closed"


class ContestService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self, user_id: str | None) -> list[dict]:
        now = datetime.now()
        query = select(Contest).order_by(Contest.starts_at.desc())
        result = []
        for contest in self.db.scalars(query):
            entry = self.db.get(ContestEntry, (contest.id, user_id)) if user_id else None
            board = self.leaderboard(contest.id)
            item = {
                key: getattr(contest, key)
                for key in ("id", "title", "description", "prize", "starts_at", "ends_at")
            }
            item.update(
                state=state(contest, now),
                question_count=len(contest.questions),
                entries=len(board),
                my_score=entry.score if entry and entry.submitted_at else None,
                attempted=bool(entry and entry.submitted_at),
                winner=board[0]["user_name"] if board and state(contest, now) == "Closed" else None,
            )
            result.append(item)
        return result

    def get(self, contest_id: int) -> Contest:
        contest = self.db.get(Contest, contest_id)
        if not contest:
            raise NotFoundError("Contest not found.")
        return contest

    def save(self, data: ContestInput, contest_id: int | None = None) -> None:
        values = data.model_dump()
        # Stored as local time without a zone, matching datetime.now().
        for key in ("starts_at", "ends_at"):
            values[key] = values[key].replace(tzinfo=None)
        if contest_id is None:
            self.db.add(Contest(**values))
        else:
            contest = self.get(contest_id)
            if contest.questions != values["questions"] and self._entry_count(contest_id):
                raise ConflictError("People have already entered, so questions cannot change.")
            for key, value in values.items():
                setattr(contest, key, value)
        self.db.commit()

    def delete(self, contest_id: int) -> None:
        contest = self.get(contest_id)
        self.db.execute(delete(ContestEntry).where(ContestEntry.contest_id == contest_id))
        self.db.delete(contest)
        self.db.commit()

    def start(self, contest_id: int, user: CurrentUser) -> list[dict]:
        """Starts the clock and returns the questions without their answers."""
        contest = self.get(contest_id)
        if state(contest, datetime.now()) != "Open":
            raise ConflictError("This contest is not open.")
        entry = self.db.get(ContestEntry, (contest_id, user.id))
        if entry and entry.submitted_at:
            raise ConflictError("You have already taken this quiz.")
        if not entry:
            self.db.add(ContestEntry(contest_id=contest_id, user_id=user.id, user_name=user.name))
            try:
                self.db.commit()
            except IntegrityError:
                self.db.rollback()
        return [{"text": q["text"], "options": q["options"]} for q in contest.questions]

    def submit(self, contest_id: int, user_id: str, answers: list[int]) -> int:
        contest = self.get(contest_id)
        entry = self.db.get(ContestEntry, (contest_id, user_id), with_for_update=True)
        if not entry or entry.submitted_at:
            raise ConflictError("Start the quiz first. Each person can submit once.")
        now = datetime.now()
        if state(contest, now) != "Open":
            raise ConflictError("The contest has closed.")
        entry.score = rules.quiz_score([q["answer"] for q in contest.questions], answers)
        entry.submitted_at = now
        entry.seconds = int((now - entry.started_at).total_seconds())
        self.db.commit()
        return entry.score

    def leaderboard(self, contest_id: int) -> list[dict]:
        """Highest score wins; a tie goes to the faster entry."""
        query = (
            select(ContestEntry)
            .where(ContestEntry.contest_id == contest_id, ContestEntry.submitted_at.is_not(None))
            .order_by(ContestEntry.score.desc(), ContestEntry.seconds, ContestEntry.submitted_at)
        )
        return [
            {"user_name": e.user_name, "user_id": e.user_id, "score": e.score, "seconds": e.seconds}
            for e in self.db.scalars(query)
        ]

    def _entry_count(self, contest_id: int) -> int:
        query = select(func.count()).where(ContestEntry.contest_id == contest_id)
        return self.db.scalar(query) or 0
