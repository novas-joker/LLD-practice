from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Building(Base):
    __tablename__ = "buildings"
    __table_args__ = (
        CheckConstraint("min_floor <= max_floor", name="ck_building_floor_range"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    min_floor: Mapped[int] = mapped_column(Integer, nullable=False)
    max_floor: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    elevators: Mapped[list["Elevator"]] = relationship(back_populates="building")
    hall_requests: Mapped[list["HallRequest"]] = relationship(back_populates="building")


class Elevator(Base):
    __tablename__ = "elevators"
    __table_args__ = (
        CheckConstraint("direction IN ('UP', 'DOWN', 'IDLE')", name="ck_elevator_direction"),
        CheckConstraint("door_state IN ('OPEN', 'CLOSED')", name="ck_elevator_door_state"),
        CheckConstraint("status IN ('ACTIVE', 'OUT_OF_SERVICE', 'MAINTENANCE')", name="ck_elevator_status"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    building_id: Mapped[UUID] = mapped_column(ForeignKey("buildings.id"), nullable=False)
    current_floor: Mapped[int] = mapped_column(Integer, nullable=False)
    direction: Mapped[str] = mapped_column(String(10), nullable=False, default="IDLE")
    door_state: Mapped[str] = mapped_column(String(10), nullable=False, default="CLOSED")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    building: Mapped["Building"] = relationship(back_populates="elevators")
    hall_requests: Mapped[list["HallRequest"]] = relationship(back_populates="assigned_elevator")
    destination_requests: Mapped[list["DestinationRequest"]] = relationship(back_populates="elevator")


class HallRequest(Base):
    __tablename__ = "hall_requests"
    __table_args__ = (
        CheckConstraint("direction IN ('UP', 'DOWN')", name="ck_hall_request_direction"),
        CheckConstraint("status IN ('PENDING', 'ASSIGNED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')", name="ck_hall_request_status"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    building_id: Mapped[UUID] = mapped_column(ForeignKey("buildings.id"), nullable=False)
    source_floor: Mapped[int] = mapped_column(Integer, nullable=False)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    assigned_elevator_id: Mapped[UUID | None] = mapped_column(ForeignKey("elevators.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    building: Mapped["Building"] = relationship(back_populates="hall_requests")
    assigned_elevator: Mapped["Elevator | None"] = relationship(back_populates="hall_requests")


class DestinationRequest(Base):
    __tablename__ = "destination_requests"
    __table_args__ = (
        CheckConstraint("status IN ('PENDING', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')", name="ck_destination_request_status"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    elevator_id: Mapped[UUID] = mapped_column(ForeignKey("elevators.id"), nullable=False)
    destination_floor: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    elevator: Mapped["Elevator"] = relationship(back_populates="destination_requests")
