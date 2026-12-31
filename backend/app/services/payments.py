"""Fine payments. UPI and bank transfers have no callback, so the desk verifies them."""

from __future__ import annotations

import segno
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import ConflictError, NotFoundError
from app.domain.constants import LoanStatus, PaymentStatus
from app.models.entities import Loan
from app.models.features import FinePayment
from app.repositories.library import newest_first
from app.services.upi import upi_link


class FineService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[FinePayment]:
        return list(self.db.scalars(select(FinePayment).order_by(FinePayment.id.desc())))

    def for_user(self, user_id: str) -> list[FinePayment]:
        return [p for p in self.list() if p.user_id == user_id]

    def unpaid(self) -> list[Loan]:
        query = (
            select(Loan)
            .where(
                Loan.status == LoanStatus.RETURNED, Loan.fine_amount > 0, Loan.fine_paid.is_(False)
            )
            .order_by(*newest_first(Loan))
        )
        return list(self.db.scalars(query))

    def options(self, loan_id: str, user_id: str, settings: Settings) -> dict:
        loan = self._payable(loan_id, user_id)
        result: dict = {"amount": float(loan.fine_amount), "upi_link": None, "qr": None}
        if settings.upi_id:
            link = upi_link(settings.upi_id, settings.upi_name, loan.fine_amount, loan.id)
            result["upi_link"] = link
            result["qr"] = segno.make(link).svg_data_uri(scale=5, border=2, light="white")
        result["bank"] = (
            {
                "Bank": settings.bank_name,
                "Account name": settings.bank_account_name,
                "Account number": settings.bank_account_number,
                "IFSC": settings.bank_ifsc,
            }
            if settings.bank_account_number
            else None
        )
        return result

    def submit(self, loan_id: str, user_id: str, method: str, reference: str) -> None:
        loan = self._payable(loan_id, user_id, lock=True)
        if any(p.loan_id == loan_id and p.status == PaymentStatus.SUBMITTED for p in self.list()):
            raise ConflictError("A payment for this fine is already waiting for verification.")
        if any(
            p.reference == reference and p.status != PaymentStatus.REJECTED for p in self.list()
        ):
            raise ConflictError("This reference number has already been used.")
        self._add(loan, method, reference, PaymentStatus.SUBMITTED)
        self.db.commit()

    def decide(self, payment_id: int, approve: bool) -> None:
        payment = self.db.get(FinePayment, payment_id, with_for_update=True)
        if not payment or payment.status != PaymentStatus.SUBMITTED:
            raise NotFoundError("No pending payment found.")
        loan = self.db.get(Loan, payment.loan_id, with_for_update=True)
        if approve:
            if not loan or loan.fine_paid:
                raise ConflictError("This fine is already settled. Reject this payment.")
            loan.fine_paid = True
        payment.status = (PaymentStatus.VERIFIED if approve else PaymentStatus.REJECTED).value
        self.db.commit()

    def collect_cash(self, loan_id: str) -> None:
        loan = self.db.get(Loan, loan_id, with_for_update=True)
        if not loan or loan.status != LoanStatus.RETURNED or not loan.fine_amount or loan.fine_paid:
            raise NotFoundError("No unpaid fine found.")
        loan.fine_paid = True
        self.record_cash(loan)
        self.db.commit()

    def record_cash(self, loan: Loan) -> None:
        self._add(loan, "Cash", "", PaymentStatus.VERIFIED)

    def _add(self, loan: Loan, method: str, reference: str, status: PaymentStatus) -> None:
        self.db.add(
            FinePayment(
                loan_id=loan.id,
                user_id=loan.user_id,
                user_name=loan.user_name or loan.user_id,
                amount=loan.fine_amount,
                method=method,
                reference=reference,
                status=status.value,
            )
        )

    def _payable(self, loan_id: str, user_id: str, *, lock: bool = False) -> Loan:
        loan = self.db.get(Loan, loan_id, with_for_update=lock or None)
        if not loan or loan.user_id != user_id:
            raise NotFoundError("Fine not found.")
        if loan.status != LoanStatus.RETURNED:
            raise ConflictError("Return the book first; the fine grows until it is returned.")
        if not loan.fine_amount or loan.fine_paid:
            raise ConflictError("There is nothing to pay.")
        return loan
