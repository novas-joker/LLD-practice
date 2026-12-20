from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class ParkingLot(Base):
    __tablename__ = "parking_lots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    hourly_rate: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("20.00"),
    )
    floors: Mapped[list["ParkingFloor"]] = relationship(
        back_populates="parking_lot",
        cascade="all, delete-orphan",
    )


class ParkingFloor(Base):
    __tablename__ = "parking_floors"
    __table_args__ = (
        UniqueConstraint("parking_lot_id", "floor_number", name="uq_floor_lot_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parking_lot_id: Mapped[int] = mapped_column(
        ForeignKey("parking_lots.id"),
        nullable=False,
    )
    floor_number: Mapped[int] = mapped_column(Integer, nullable=False)

    parking_lot: Mapped["ParkingLot"] = relationship(back_populates="floors")
    spots: Mapped[list["ParkingSpot"]] = relationship(
        back_populates="floor",
        cascade="all, delete-orphan",
    )


class ParkingSpot(Base):
    __tablename__ = "parking_spots"
    __table_args__ = (
        UniqueConstraint("floor_id", "spot_number", name="uq_spot_floor_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    floor_id: Mapped[int] = mapped_column(
        ForeignKey("parking_floors.id"),
        nullable=False,
    )
    spot_number: Mapped[int] = mapped_column(Integer, nullable=False)
    is_occupied: Mapped[bool] = mapped_column(nullable=False, default=False)

    floor: Mapped["ParkingFloor"] = relationship(back_populates="spots")
    sessions: Mapped[list["ParkingSession"]] = relationship(
        back_populates="parking_spot"
    )


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    registration_number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )
    sessions: Mapped[list["ParkingSession"]] = relationship(back_populates="vehicle")


class ParkingSession(Base):
    __tablename__ = "parking_sessions"
    __table_args__ = (
        CheckConstraint(
            "exit_time IS NULL OR exit_time >= entry_time",
            name="ck_session_exit_after_entry",
        ),
        Index(
            "uq_active_session_vehicle",
            "vehicle_id",
            unique=True,
            postgresql_where=text("exit_time IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), nullable=False)
    parking_spot_id: Mapped[int] = mapped_column(
        ForeignKey("parking_spots.id"),
        nullable=False,
    )
    entry_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    exit_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    fee: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)

    vehicle: Mapped["Vehicle"] = relationship(back_populates="sessions")
    parking_spot: Mapped["ParkingSpot"] = relationship(back_populates="sessions")
    ticket: Mapped["ParkingTicket | None"] = relationship(
        back_populates="session",
        uselist=False,
    )


class ParkingTicket(Base):
    __tablename__ = "parking_tickets"

    ticket_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    session_id: Mapped[int] = mapped_column(
        ForeignKey("parking_sessions.id"),
        unique=True,
        nullable=False,
    )
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    session: Mapped["ParkingSession"] = relationship(back_populates="ticket")
