from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_librarian
from app.core.database import get_db
from app.domain.display import display_date
from app.schemas.common import Message
from app.schemas.library import IssueRequest, LoanOut, ReturnRequest
from app.services.circulation import CirculationService

router = APIRouter(prefix="/loans", tags=["circulation"], dependencies=[Depends(require_librarian)])


@router.get("", response_model=list[LoanOut])
def list_loans(search: str = Query(default="", max_length=50), db: Session = Depends(get_db)):
    return CirculationService(db).list_loans(search.strip())


@router.post("/issue", response_model=Message)
def issue_book(data: IssueRequest, db: Session = Depends(get_db)):
    loan = CirculationService(db).issue(data.user_id, data.book_id)
    return Message(message=f"Issued '{loan.book_title}' to {loan.user_name}. Due {display_date(loan.due_date)}.")


@router.post("/return", response_model=Message)
def return_book(data: ReturnRequest, db: Session = Depends(get_db)):
    loan = CirculationService(db).return_book(data.loan_id, data.fine_collected)
    fine = ""
    if loan.fine_amount:
        fine = f" Fine ₹{loan.fine_amount} {'collected' if loan.fine_paid else 'pending'}."
    return Message(message=f"Returned '{loan.book_title}' for {loan.user_name}.{fine}")
