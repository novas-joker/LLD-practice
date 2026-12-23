import asyncio
from datetime import UTC, datetime
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.infrastructure.database.connection import SessionLocal, engine, get_db
from app.infrastructure.database.models import Building, DestinationRequest, Elevator, HallRequest

app = FastAPI(title="Elevator Management System", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

elevator_queue: asyncio.Queue[str] = asyncio.Queue()
queued_elevator_ids: set[str] = set()
background_tasks: set[asyncio.Task] = set()


def enqueue_elevator(elevator_id: UUID) -> None:
    elevator_id_text = str(elevator_id)
    if elevator_id_text not in queued_elevator_ids:
        queued_elevator_ids.add(elevator_id_text)
        elevator_queue.put_nowait(elevator_id_text)


async def elevator_worker() -> None:
    while True:
        elevator_id_text = await elevator_queue.get()
        queued_elevator_ids.discard(elevator_id_text)
        db = SessionLocal()
        try:
            elevator = db.get(Elevator, UUID(elevator_id_text))
            if elevator and elevator.status == "ACTIVE":
                process_control_step(UUID(elevator_id_text), db)
        finally:
            db.close()
            elevator_queue.task_done()
        await asyncio.sleep(1)


async def elevator_queue_scheduler() -> None:
    while True:
        db = SessionLocal()
        try:
            elevators = db.scalars(select(Elevator).where(Elevator.status == "ACTIVE")).all()
            for elevator in elevators:
                elevator_id_text = str(elevator.id)
                if elevator_id_text not in queued_elevator_ids:
                    has_hall = db.scalar(
                        select(HallRequest.id).where(
                            HallRequest.assigned_elevator_id == elevator.id,
                            HallRequest.status.in_(["ASSIGNED", "IN_PROGRESS"]),
                        ).limit(1)
                    )
                    has_destination = db.scalar(
                        select(DestinationRequest.id).where(
                            DestinationRequest.elevator_id == elevator.id,
                            DestinationRequest.status.in_(["PENDING", "IN_PROGRESS"]),
                        ).limit(1)
                    )
                    if has_hall or has_destination:
                        enqueue_elevator(elevator.id)
        finally:
            db.close()
        await asyncio.sleep(1)


@app.on_event("startup")
async def start_elevator_workers() -> None:
    worker = asyncio.create_task(elevator_worker())
    scheduler = asyncio.create_task(elevator_queue_scheduler())
    background_tasks.update((worker, scheduler))


@app.on_event("shutdown")
async def stop_elevator_workers() -> None:
    for task in background_tasks:
        task.cancel()


class BuildingCreate(BaseModel):
    name: str
    min_floor: int
    max_floor: int


class ElevatorCreate(BaseModel):
    current_floor: int
    direction: str = "IDLE"
    door_state: str = "CLOSED"
    status: str = "ACTIVE"


class HallRequestCreate(BaseModel):
    source_floor: int
    direction: str


class DestinationRequestCreate(BaseModel):
    destination_floor: int


@app.get("/health")
@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/health/db")
def database_health() -> dict[str, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "connected"}
    except Exception as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, f"Database unavailable: {exc}") from exc


def elevator_response(elevator: Elevator) -> dict:
    return {
        "id": str(elevator.id),
        "buildingId": str(elevator.building_id),
        "currentFloor": elevator.current_floor,
        "direction": elevator.direction,
        "doorState": elevator.door_state,
        "status": elevator.status,
        "updatedAt": elevator.updated_at.isoformat(),
    }


def hall_response(request: HallRequest) -> dict:
    return {
        "id": str(request.id),
        "requestId": str(request.id),
        "buildingId": str(request.building_id),
        "sourceFloor": request.source_floor,
        "direction": request.direction,
        "status": request.status,
        "assignedElevatorId": str(request.assigned_elevator_id) if request.assigned_elevator_id else None,
        "createdAt": request.created_at.isoformat(),
        "completedAt": request.completed_at.isoformat() if request.completed_at else None,
    }


def destination_response(request: DestinationRequest) -> dict:
    return {
        "id": str(request.id),
        "requestId": str(request.id),
        "elevatorId": str(request.elevator_id),
        "destinationFloor": request.destination_floor,
        "status": request.status,
        "createdAt": request.created_at.isoformat(),
        "completedAt": request.completed_at.isoformat() if request.completed_at else None,
    }


@app.post("/buildings", status_code=status.HTTP_201_CREATED)
def create_building(payload: BuildingCreate, db: Session = Depends(get_db)):
    if payload.min_floor > payload.max_floor:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "min_floor must be less than or equal to max_floor")
    building = Building(name=payload.name, min_floor=payload.min_floor, max_floor=payload.max_floor, created_at=datetime.now(UTC))
    db.add(building)
    db.commit()
    db.refresh(building)
    return {
        "id": str(building.id),
        "name": building.name,
        "minFloor": building.min_floor,
        "maxFloor": building.max_floor,
        "createdAt": building.created_at.isoformat(),
    }


@app.get("/buildings")
def list_buildings(db: Session = Depends(get_db)):
    buildings = db.scalars(select(Building).order_by(Building.created_at)).all()
    return [
        {
            "id": str(building.id),
            "name": building.name,
            "minFloor": building.min_floor,
            "maxFloor": building.max_floor,
            "createdAt": building.created_at.isoformat(),
        }
        for building in buildings
    ]


@app.get("/buildings/{building_id}")
def get_building(building_id: UUID, db: Session = Depends(get_db)):
    building = db.get(Building, building_id)
    if not building:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Building not found")
    return {
        "id": str(building.id),
        "name": building.name,
        "minFloor": building.min_floor,
        "maxFloor": building.max_floor,
        "createdAt": building.created_at.isoformat(),
    }


@app.post("/buildings/{building_id}/elevators", status_code=status.HTTP_201_CREATED)
def register_elevator(building_id: UUID, payload: ElevatorCreate, db: Session = Depends(get_db)):
    building = db.get(Building, building_id)
    if not building:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Building not found")
    if payload.current_floor < building.min_floor or payload.current_floor > building.max_floor:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Elevator floor is outside the building range")
    if payload.direction not in {"UP", "DOWN", "IDLE"}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid elevator direction")
    if payload.door_state not in {"OPEN", "CLOSED"}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid door state")
    if payload.status not in {"ACTIVE", "OUT_OF_SERVICE", "MAINTENANCE"}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid elevator status")
    elevator = Elevator(
        building_id=building_id,
        current_floor=payload.current_floor,
        direction=payload.direction,
        door_state="CLOSED" if payload.door_state == "CLOSED" else "OPEN",
        status=payload.status,
        updated_at=datetime.now(UTC),
    )
    db.add(elevator)
    db.commit()
    db.refresh(elevator)
    return elevator_response(elevator)


@app.get("/buildings/{building_id}/elevators")
def list_elevators(building_id: UUID, db: Session = Depends(get_db)):
    if not db.get(Building, building_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Building not found")
    elevators = db.scalars(select(Elevator).where(Elevator.building_id == building_id).order_by(Elevator.id)).all()
    return [elevator_response(elevator) for elevator in elevators]


@app.get("/elevators/{elevator_id}")
def get_elevator(elevator_id: UUID, db: Session = Depends(get_db)):
    elevator = db.get(Elevator, elevator_id)
    if not elevator:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Elevator not found")
    return elevator_response(elevator)


def find_nearest_eligible(request: HallRequest, elevators: list[Elevator]) -> Elevator | None:
    eligible: list[Elevator] = []
    for elevator in elevators:
        if elevator.status != "ACTIVE":
            continue
        if elevator.direction == "IDLE":
            eligible.append(elevator)
        elif elevator.direction == "UP" and request.direction == "UP" and request.source_floor >= elevator.current_floor:
            eligible.append(elevator)
        elif elevator.direction == "DOWN" and request.direction == "DOWN" and request.source_floor <= elevator.current_floor:
            eligible.append(elevator)
    if not eligible:
        return None
    return sorted(eligible, key=lambda elevator: (abs(elevator.current_floor - request.source_floor), str(elevator.id)))[0]


@app.post("/buildings/{building_id}/hall-requests", status_code=status.HTTP_201_CREATED)
def create_hall_request(building_id: UUID, payload: HallRequestCreate, db: Session = Depends(get_db)):
    building = db.get(Building, building_id)
    if not building:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Building not found")
    if payload.source_floor < building.min_floor or payload.source_floor > building.max_floor:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Hall request floor is outside the building range")
    if payload.direction not in {"UP", "DOWN"}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Direction must be UP or DOWN")
    if payload.direction == "UP" and payload.source_floor == building.max_floor:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "UP is invalid at the highest floor")
    if payload.direction == "DOWN" and payload.source_floor == building.min_floor:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "DOWN is invalid at the lowest floor")

    now = datetime.now(UTC)
    request = HallRequest(
        building_id=building_id,
        source_floor=payload.source_floor,
        direction=payload.direction,
        status="PENDING",
        created_at=now,
    )
    db.add(request)
    db.flush()
    elevators = db.scalars(select(Elevator).where(Elevator.building_id == building_id)).all()
    selected = find_nearest_eligible(request, list(elevators))
    if selected:
        request.status = "ASSIGNED"
        request.assigned_elevator_id = selected.id
    db.commit()
    if request.assigned_elevator_id:
        enqueue_elevator(request.assigned_elevator_id)
    db.refresh(request)
    return hall_response(request)


@app.post("/elevators/{elevator_id}/destinations", status_code=status.HTTP_201_CREATED)
def create_destination_request(elevator_id: UUID, payload: DestinationRequestCreate, db: Session = Depends(get_db)):
    elevator = db.get(Elevator, elevator_id)
    if not elevator:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Elevator not found")
    if elevator.status != "ACTIVE":
        raise HTTPException(status.HTTP_409_CONFLICT, "Elevator is unavailable")
    building = db.get(Building, elevator.building_id)
    if not building or payload.destination_floor < building.min_floor or payload.destination_floor > building.max_floor:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Destination floor is outside the building range")
    request = DestinationRequest(
        elevator_id=elevator_id,
        destination_floor=payload.destination_floor,
        status="PENDING",
        created_at=datetime.now(UTC),
    )
    db.add(request)
    db.commit()
    enqueue_elevator(elevator_id)
    db.refresh(request)
    return destination_response(request)


def process_control_step(elevator_id: UUID, db: Session):
    elevator = db.get(Elevator, elevator_id)
    if not elevator:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Elevator not found")
    if elevator.status != "ACTIVE":
        raise HTTPException(status.HTTP_409_CONFLICT, "Elevator is unavailable")
    building = db.get(Building, elevator.building_id)
    if not building:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Building not found")
    now = datetime.now(UTC)

    if elevator.door_state == "OPEN":
        elevator.door_state = "CLOSED"
        elevator.updated_at = now
        db.commit()
        db.refresh(elevator)
        return {"action": "CLOSED_DOOR", "elevator": elevator_response(elevator)}

    destination_requests = db.scalars(
        select(DestinationRequest).where(
            DestinationRequest.elevator_id == elevator_id,
            DestinationRequest.status.in_(["PENDING", "IN_PROGRESS"]),
        )
    ).all()
    hall_requests = db.scalars(
        select(HallRequest).where(
            HallRequest.assigned_elevator_id == elevator_id,
            HallRequest.status.in_(["ASSIGNED", "IN_PROGRESS"]),
        )
    ).all()

    stops = {request.destination_floor for request in destination_requests}
    stops.update(request.source_floor for request in hall_requests)

    if elevator.current_floor in stops:
        elevator.direction = "IDLE"
        elevator.door_state = "OPEN"
        elevator.updated_at = now
        for request in hall_requests:
            if request.source_floor == elevator.current_floor:
                request.status = "COMPLETED"
                request.completed_at = now
        for request in destination_requests:
            if request.destination_floor == elevator.current_floor:
                request.status = "COMPLETED"
                request.completed_at = now
        db.commit()
        db.refresh(elevator)
        return {"action": "STOPPED_AND_OPENED", "elevator": elevator_response(elevator)}

    if not stops:
        elevator.direction = "IDLE"
        elevator.updated_at = now
        db.commit()
        db.refresh(elevator)
        return {"action": "IDLE", "elevator": elevator_response(elevator)}

    if elevator.direction == "UP":
        above = [floor for floor in stops if floor >= elevator.current_floor]
        target = min(above) if above else max(stops)
    elif elevator.direction == "DOWN":
        below = [floor for floor in stops if floor <= elevator.current_floor]
        target = max(below) if below else min(stops)
    else:
        target = min(stops, key=lambda floor: (abs(floor - elevator.current_floor), floor))

    if target > elevator.current_floor:
        elevator.current_floor += 1
        elevator.direction = "UP"
    elif target < elevator.current_floor:
        elevator.current_floor -= 1
        elevator.direction = "DOWN"

    elevator.updated_at = now
    db.commit()
    db.refresh(elevator)
    return {"action": "MOVED", "elevator": elevator_response(elevator)}


@app.post("/elevators/{elevator_id}/control-step")
def control_step(elevator_id: UUID, db: Session = Depends(get_db)):
    return process_control_step(elevator_id, db)


@app.post("/elevators/{elevator_id}/out-of-service")
def set_out_of_service(elevator_id: UUID, db: Session = Depends(get_db)):
    elevator = db.get(Elevator, elevator_id)
    if not elevator:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Elevator not found")
    elevator.status = "OUT_OF_SERVICE"
    elevator.direction = "IDLE"
    elevator.updated_at = datetime.now(UTC)
    requests = db.scalars(
        select(HallRequest).where(
            HallRequest.assigned_elevator_id == elevator_id,
            HallRequest.status.in_(["ASSIGNED", "IN_PROGRESS"]),
        )
    ).all()
    for request in requests:
        request.status = "PENDING"
        request.assigned_elevator_id = None
    db.commit()
    elevators = db.scalars(select(Elevator).where(Elevator.building_id == elevator.building_id)).all()
    pending = db.scalars(
        select(HallRequest).where(
            HallRequest.building_id == elevator.building_id,
            HallRequest.status == "PENDING",
        )
    ).all()
    for request in pending:
        selected = find_nearest_eligible(request, list(elevators))
        if selected:
            request.status = "ASSIGNED"
            request.assigned_elevator_id = selected.id
    db.commit()
    db.refresh(elevator)
    return elevator_response(elevator)


@app.get("/buildings/{building_id}/requests")
def list_building_requests(building_id: UUID, db: Session = Depends(get_db)):
    if not db.get(Building, building_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Building not found")
    hall = db.scalars(
        select(HallRequest).where(HallRequest.building_id == building_id).order_by(HallRequest.created_at.desc())
    ).all()
    destination = db.scalars(
        select(DestinationRequest)
        .join(Elevator, DestinationRequest.elevator_id == Elevator.id)
        .where(Elevator.building_id == building_id)
        .order_by(DestinationRequest.created_at.desc())
    ).all()
    return {
        "hallRequests": [hall_response(request) for request in hall],
        "destinationRequests": [destination_response(request) for request in destination],
    }
