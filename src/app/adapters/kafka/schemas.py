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


class RentalSuccesEventData(BaseEvent):
    user_id: str
    vm_id: str
    rental_id: str


class RentalSuccesEvent(BaseMessage):
    event_name: str = "RentalCreated"
    data: RentalSuccesEventData


class RentalFailedEventData(BaseMessage):
    user_id: str
    vm_id: str


class RentalFailedEvent(BaseMessage):
    event_name: str = "RentalCreatedFailed"
    data: RentalFailedEventData


class CreateUserLimits(BaseEvent):
    user_id: str


class CancelRental(BaseMessage):
    vm_id: str


class StopRental(BaseMessage):
    vm_id: str


COMMAND_TYPES = {
    "ReserveSlots": CreateReservationMessage,
    "CreateUserLimit": CreateUserLimits,
    "CancelRental": CancelRental,
    "StopRental": StopRental,
}
