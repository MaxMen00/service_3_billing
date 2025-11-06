from uuid import UUID

from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum


@dataclass(frozen=True)
class UserId:
    value: str


@dataclass(frozen=True)
class VMId:
    value: str


@dataclass(frozen=True)
class AdminId:
    value: str


@dataclass(frozen=True)
class RentalId:
    value: str


@dataclass(frozen=True)
class CostPerHour:
    value: float

    def __post_init__(self):
        if self.value < 0:
            raise ValueError("Cost per hour cannot be negative")


@dataclass(frozen=True)
class TemporaryLimitId:
    value: str


@dataclass(frozen=True)
class ReservationId:
    value: str


@dataclass(frozen=True)
class LimitValue:
    value: int

    def __post_init__(self):
        if self.value < 0:
            raise ValueError("Limit cannot be negative")


@dataclass(frozen=True)
class TimeRange:
    start: datetime
    end: datetime

    def contains(self, timestamp: datetime) -> bool:
        return self.start <= timestamp <= self.end

    def overlaps_with(self, other: "TimeRange") -> bool:
        return self.start <= other.end and self.end >= other.start


@dataclass(frozen=True)
class VMSpecs:
    cpu: int
    ram_gb: int
    disk_gb: int
    cost_per_hour: float


@dataclass(frozen=True)
class OperationReason:
    value: str


class RentalStatus(Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass(frozen=True)
class UserLimitReservationsExceeded:
    UserId: str
    VMId: str
