from decimal import Decimal

from sqlalchemy import select

from db import SessionLocal
from models import ParkingFloor, ParkingLot, ParkingSpot, Vehicle


def seed_database() -> None:
    db = SessionLocal()
    try:
        lot = db.scalar(select(ParkingLot).where(ParkingLot.name == "Central Parking"))
        if lot is None:
            lot = ParkingLot(name="Central Parking", hourly_rate=Decimal("20.00"))
            db.add(lot)
            db.flush()

            for floor_number in (1, 2):
                floor = ParkingFloor(
                    parking_lot_id=lot.id,
                    floor_number=floor_number,
                )
                db.add(floor)
                db.flush()

                for spot_number in range(1, 6):
                    db.add(
                        ParkingSpot(
                            floor_id=floor.id,
                            spot_number=spot_number,
                            is_occupied=False,
                        )
                    )

        for registration_number in ("ABC-101", "XYZ-202", "LMN-303"):
            existing = db.scalar(
                select(Vehicle).where(
                    Vehicle.registration_number == registration_number
                )
            )
            if existing is None:
                db.add(Vehicle(registration_number=registration_number))

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
