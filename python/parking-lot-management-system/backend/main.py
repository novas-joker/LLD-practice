import os

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db import get_db
from schemas import (
    ExitVehicleRequest,
    ExitVehicleResponse,
    ParkingTicketResponse,
    ParkVehicleRequest,
)
from service import ParkingManagementService

app = FastAPI(title="Parking Lot Management System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def database_health_check() -> dict[str, str]:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        return {"status": "not_configured"}

    engine = create_engine(database_url, pool_pre_ping=True)
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    engine.dispose()
    return {"status": "connected"}


@app.get("/parking/spots")
def list_spots(db: Session = Depends(get_db)):  # noqa: B008
    from models import ParkingSpot

    spots = (
        db.query(ParkingSpot)
        .order_by(ParkingSpot.floor_id, ParkingSpot.spot_number)
        .all()
    )
    return [
        {
            "spotId": spot.id,
            "spotNumber": spot.spot_number,
            "floorId": spot.floor_id,
            "isOccupied": spot.is_occupied,
        }
        for spot in spots
    ]


@app.get("/parking/sessions")
def list_active_sessions(db: Session = Depends(get_db)):  # noqa: B008
    from models import ParkingSession

    sessions = (
        db.query(ParkingSession)
        .filter(ParkingSession.exit_time.is_(None))
        .order_by(ParkingSession.entry_time)
        .all()
    )
    return [
        {
            "sessionId": session.id,
            "registrationNumber": session.vehicle.registration_number,
            "spotId": session.parking_spot_id,
            "entryTime": session.entry_time,
        }
        for session in sessions
    ]


@app.post("/parking/enter", response_model=ParkingTicketResponse)
def park_vehicle(
    request: ParkVehicleRequest,
    db: Session = Depends(get_db),  # noqa: B008
) -> ParkingTicketResponse:
    service = ParkingManagementService(db)
    try:
        ticket = service.park_vehicle(request.registration_number)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Parking request could not be completed",
        ) from exc

    return ParkingTicketResponse(
        ticket_id=ticket.ticket_id,
        session_id=ticket.session_id,
        registration_number=ticket.session.vehicle.registration_number,
        spot_id=ticket.session.parking_spot_id,
        issued_at=ticket.issued_at,
    )


@app.post("/parking/exit", response_model=ExitVehicleResponse)
def exit_vehicle(
    request: ExitVehicleRequest,
    db: Session = Depends(get_db),  # noqa: B008
) -> ExitVehicleResponse:
    service = ParkingManagementService(db)
    try:
        session, fee = service.exit_vehicle(request.ticket_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return ExitVehicleResponse(
        ticket_id=request.ticket_id,
        session_id=session.id,
        registration_number=session.vehicle.registration_number,
        exit_time=session.exit_time,
        fee=fee,
    )
