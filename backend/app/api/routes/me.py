"""The signed-in student or staff member's own data."""

from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_user
from app.core import security
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.schemas.auth import CurrentUser
from app.schemas.common import Message
from app.schemas.features import Dashboard, PaymentInput
from app.schemas.library import OwnPasswordChange
from app.services import resources
from app.services.catalog import UserService
from app.services.circulation import CirculationService
from app.services.payments import FineService

router = APIRouter(prefix="/me", tags=["my account"])


@router.get("/dashboard", response_model=Dashboard)
def dashboard(user: CurrentUser = Depends(require_user), db: Session = Depends(get_db)):
    profile = CirculationService(db).user_profile(user.id)
    loans = profile.transactions
    return Dashboard(
        user=profile.user,
        loans=loans,
        pending_fine=sum(int(x.fine_amount or 0) for x in loans if not x.fine_paid),
        accruing_fine=sum(x.fine_estimate for x in loans),
        payments=FineService(db).for_user(user.id),
    )


@router.put("/password", response_model=Message)
def change_password(
    data: OwnPasswordChange,
    user: CurrentUser = Depends(require_user),
    db: Session = Depends(get_db),
):
    account = UserService(db).require(user.id)
    if not security.verify_password(data.current, account.password or ""):
        raise AppError("The current password is wrong.")
    UserService(db).set_password(user.id, data.password)
    return Message(message="Password changed.")


@router.get("/fines/{loan_id}/payment-options")
def payment_options(
    loan_id: str,
    user: CurrentUser = Depends(require_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    return FineService(db).options(loan_id, user.id, settings)


@router.post("/payments", response_model=Message)
def submit_payment(
    data: PaymentInput,
    user: CurrentUser = Depends(require_user),
    db: Session = Depends(get_db),
):
    FineService(db).submit(data.loan_id, user.id, data.method, data.reference)
    return Message(message="Payment submitted. The librarian will verify it.")


@router.get("/resources")
def library_resources(
    kind: Literal["ebooks", "papers", "knowledge"],
    user: CurrentUser = Depends(require_user),
    db: Session = Depends(get_db),
) -> dict:
    topic = UserService(db).require(user.id).subcourse or "engineering"
    return {"topic": topic, "items": resources.search(kind, topic)}
