from datetime import UTC, datetime

from sqlalchemy import select

from app.infrastructure.database.connection import SessionLocal
from app.infrastructure.database.models import Building, DestinationRequest, Elevator, HallRequest


def seed_database() -> None:
    db = SessionLocal()
    try:
        if db.scalar(select(Building).limit(1)) is not None:
            return
        now = datetime.now(UTC)
        building = Building(name="Nova Tower", min_floor=0, max_floor=12, created_at=now)
        db.add(building)
        db.flush()
        elevator_1 = Elevator(building_id=building.id, current_floor=0, direction="IDLE", door_state="CLOSED", status="ACTIVE", updated_at=now)
        elevator_2 = Elevator(building_id=building.id, current_floor=3, direction="IDLE", door_state="CLOSED", status="ACTIVE", updated_at=now)
        elevator_3 = Elevator(building_id=building.id, current_floor=7, direction="UP", door_state="CLOSED", status="ACTIVE", updated_at=now)
        elevator_4 = Elevator(building_id=building.id, current_floor=11, direction="DOWN", door_state="CLOSED", status="MAINTENANCE", updated_at=now)
        db.add_all([elevator_1, elevator_2, elevator_3, elevator_4])
        db.flush()
        db.add(
            HallRequest(
                building_id=building.id,
                source_floor=6,
                direction="UP",
                status="ASSIGNED",
                assigned_elevator_id=elevator_2.id,
                created_at=now,
            )
        )
        db.add(
            DestinationRequest(
                elevator_id=elevator_3.id,
                destination_floor=10,
                status="PENDING",
                created_at=now,
            )
        )
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
