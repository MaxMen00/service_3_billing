# src/app/infrastructure/message_bus/schemas.py
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from enum import Enum
from datetime import datetime
from uuid import UUID
from utils.time import get_current_utc_time


class BaseMessage(BaseModel):
    # message_name: str  # или command_type
    timestamp: datetime = Field(default_factory=get_current_utc_time)


class BaseEvent(BaseMessage):
    message_name: str


class CreateReservationMessage(BaseMessage):
    user_id: str
    vm_id: str
    slots: int


class SlotsReservedEvent(BaseEvent):
    user_id: str
    vm_id: str
    slots: int
    reservation_id: str


class RentalSuccesEvent(BaseEvent):
    user_id: str
    vm_id: str
    rental_id: str


COMMAND_TYPES = {
    "ReserveSlots": CreateReservationMessage,
}
