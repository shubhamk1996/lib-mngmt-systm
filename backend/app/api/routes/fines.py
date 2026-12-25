from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_librarian
from app.core.database import get_db
from app.schemas.common import Message
from app.schemas.features import PaymentDecision, PaymentOut
from app.schemas.library import LoanOut
from app.services.circulation import to_loan_out
from app.services.payments import FineService

router = APIRouter(prefix="/fines", tags=["fines"], dependencies=[Depends(require_librarian)])


@router.get("/payments", response_model=list[PaymentOut])
def payments(db: Session = Depends(get_db)):
    return FineService(db).list()


@router.get("/unpaid", response_model=list[LoanOut])
def unpaid(db: Session = Depends(get_db)):
    return [to_loan_out(loan) for loan in FineService(db).unpaid()]


@router.post("/payments/{payment_id}", response_model=Message)
def decide(payment_id: int, data: PaymentDecision, db: Session = Depends(get_db)):
    FineService(db).decide(payment_id, data.approve)
    return Message(message="Payment verified." if data.approve else "Payment rejected.")


@router.post("/{loan_id}/cash", response_model=Message)
def collect_cash(loan_id: str, db: Session = Depends(get_db)):
    FineService(db).collect_cash(loan_id)
    return Message(message="Cash payment recorded.")
