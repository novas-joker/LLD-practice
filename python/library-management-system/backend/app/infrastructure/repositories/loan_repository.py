from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.database.models import Loan


class LoanRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self) -> list[Loan]:
        return list(self.db.scalars(select(Loan).order_by(Loan.borrowed_at.desc())))

    def find_by_id(self, loan_id: UUID) -> Loan | None:
        return self.db.get(Loan, loan_id)

    def count_active_by_member(self, member_id: UUID) -> int:
        return len(list(self.db.scalars(
            select(Loan).where(Loan.member_id == member_id, Loan.status == "ACTIVE")
        )))

    def find_active_by_copy(self, copy_id: UUID) -> Loan | None:
        return self.db.scalar(
            select(Loan).where(Loan.copy_id == copy_id, Loan.status == "ACTIVE")
        )

    def add(self, loan: Loan) -> Loan:
        self.db.add(loan)
        self.db.commit()
        self.db.refresh(loan)
        return loan

    def close(self, loan: Loan, returned_at: datetime) -> Loan:
        loan.status = "RETURNED"
        loan.returned_at = returned_at
        self.db.commit()
        self.db.refresh(loan)
        return loan