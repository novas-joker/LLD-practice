from datetime import UTC, datetime
from decimal import Decimal
from math import ceil
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import (
    ParkingFloor,
    ParkingLot,
    ParkingSession,
    ParkingSpot,
    ParkingTicket,
    Vehicle,
)


class FeeCalculator:
    def __init__(self, hourly_rate: Decimal) -> None:
        self.hourly_rate = hourly_rate

    def calculate_fee(self, session: ParkingSession) -> Decimal:
        if session.exit_time is None:
            raise ValueError("Cannot calculate fee for an active parking session")

        duration_seconds = (session.exit_time - session.entry_time).total_seconds()
        billed_hours = ceil(max(0, duration_seconds) / 3600)
        return (Decimal(billed_hours) * self.hourly_rate).quantize(Decimal("0.01"))


class ParkingManagementService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def park_vehicle(self, registration_number: str) -> ParkingTicket:
        normalized_registration = registration_number.strip().upper()
        if not normalized_registration:
            raise ValueError("Registration number is required")

        vehicle = self.db.scalar(
            select(Vehicle).where(
                Vehicle.registration_number == normalized_registration
            )
        )
        if vehicle is None:
            vehicle = Vehicle(registration_number=normalized_registration)
            self.db.add(vehicle)
            self.db.flush()

        active_session = self.db.scalar(
            select(ParkingSession).where(
                ParkingSession.vehicle_id == vehicle.id,
                ParkingSession.exit_time.is_(None),
            )
        )
        if active_session is not None:
            raise ValueError("Vehicle already has an active parking session")

        spot = self.db.scalar(
            select(ParkingSpot)
            .join(ParkingFloor)
            .join(ParkingLot)
            .where(ParkingSpot.is_occupied.is_(False))
            .order_by(ParkingFloor.floor_number, ParkingSpot.spot_number)
            .with_for_update()
        )
        if spot is None:
            raise ValueError("Parking lot is full")

        spot.is_occupied = True
        session = ParkingSession(
            vehicle_id=vehicle.id,
            parking_spot_id=spot.id,
            entry_time=datetime.now(UTC),
        )
        self.db.add(session)
        self.db.flush()

        ticket = ParkingTicket(
            ticket_id=str(uuid4()),
            session_id=session.id,
            issued_at=session.entry_time,
        )
        self.db.add(ticket)
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def exit_vehicle(
        self,
        ticket_id: str,
    ) -> tuple[ParkingSession, Decimal]:
        ticket = self.db.get(ParkingTicket, ticket_id)
        if ticket is None:
            raise ValueError("Ticket not found")

        session = ticket.session
        if session.exit_time is not None:
            raise ValueError("Parking session is already closed")

        lot = self.db.scalar(
            select(ParkingLot)
            .join(ParkingFloor)
            .join(ParkingSpot)
            .where(ParkingSpot.id == session.parking_spot_id)
        )
        if lot is None:
            raise ValueError("Parking lot not found")

        session.exit_time = datetime.now(UTC)
        fee = FeeCalculator(lot.hourly_rate).calculate_fee(session)
        session.fee = fee
        session.parking_spot.is_occupied = False

        self.db.commit()
        self.db.refresh(session)
        return session, fee
