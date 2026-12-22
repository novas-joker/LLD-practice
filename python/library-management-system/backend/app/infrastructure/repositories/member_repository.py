from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.database.models import Member


class MemberRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self) -> list[Member]:
        return list(self.db.scalars(select(Member).order_by(Member.name)))

    def find_by_id(self, member_id: UUID) -> Member | None:
        return self.db.get(Member, member_id)

    def find_by_email(self, email: str) -> Member | None:
        return self.db.scalar(select(Member).where(Member.email == email))

    def add(self, member: Member) -> Member:
        self.db.add(member)
        self.db.commit()
        self.db.refresh(member)
        return member