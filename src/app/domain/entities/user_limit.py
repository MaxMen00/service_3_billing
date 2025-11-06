from datetime import datetime, timedelta

from domain.value_objects.base import (
    # TemporaryLimit
    TemporaryLimitId,
    UserId,
    LimitValue,
    TimeRange,
    AdminId,
    OperationReason,
    # Reservation
    ReservationId,
    VMId,
)

# for semantic block
from enum import Enum

from utils.time import get_current_utc_time


class ReservationStatus(Enum):
    PENDING = "PENDING"
    COMMITTED = "COMMITTED"
    RELEASED = "RELEASED"
    EXPIRED = "EXPIRED"


class TemporaryLimit:
    """Entity внутри UserLimitsAggregate"""

    def __init__(
        self,
        temporary_limit_id: TemporaryLimitId,
        user_id: UserId,
        additional_limit: LimitValue,
        time_range: TimeRange,
        granted_by: AdminId,
        reason: OperationReason,
        is_active: bool = True,  # <-- добавили параметр с дефолтом
    ):
        self.temporary_limit_id = temporary_limit_id
        self.user_id = user_id
        self.additional_limit = additional_limit
        self.time_range = time_range
        self.granted_by = granted_by
        self.reason = reason
        self._is_active = is_active  # <-- теперь можно задавать из БД

    def is_active(self, timestamp: datetime = None) -> bool:
        timestamp = timestamp or get_current_utc_time()
        return self._is_active and self.time_range.contains(timestamp)

    def deactivate(self) -> None:
        self._is_active = False

    def overlaps_with(self, other: "TemporaryLimit") -> bool:
        return self.time_range.overlaps_with(other.time_range)


class Reservation:
    def __init__(
        self,
        reservation_id: ReservationId,
        vm_id: VMId,
        slots: LimitValue,
        created_at: datetime,
        reserved_at: datetime = None,
        expires_at: datetime = None,
    ):
        """Entity внутри UserLimitsAggregate"""
        self.reservation_id = reservation_id
        self.vm_id = vm_id
        self.slots = slots
        self.created_at = created_at
        self.reserved_at = reserved_at or created_at
        self.updated_at = created_at
        self.status = ReservationStatus.PENDING
        self.expires_at = expires_at or (created_at + timedelta(minutes=15))

    def mark_committed(self):
        self.status = ReservationStatus.COMMITTED
        self.updated_at = get_current_utc_time()

    def mark_released(self):
        self.status = ReservationStatus.RELEASED
        self.updated_at = get_current_utc_time()

    def mark_expired(self):
        self.status = ReservationStatus.EXPIRED
        self.updated_at = get_current_utc_time()

    def is_active(self) -> bool:
        return self.status == ReservationStatus.PENDING

    def is_expired(self, timestamp: datetime = None) -> bool:
        ttl = timedelta(minutes=15)
        return (
            self.status == ReservationStatus.PENDING
            and (self.created_at + ttl) < get_current_utc_time()
        )
