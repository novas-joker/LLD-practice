from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ParkVehicleRequest(BaseModel):
    registration_number: str = Field(min_length=1, max_length=30)


class ParkingTicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticket_id: str
    session_id: int
    registration_number: str
    spot_id: int
    issued_at: datetime


class ExitVehicleRequest(BaseModel):
    ticket_id: str = Field(min_length=1, max_length=36)


class ExitVehicleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticket_id: str
    session_id: int
    registration_number: str
    exit_time: datetime
    fee: Decimal
