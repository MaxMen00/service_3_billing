from dataclasses import dataclass
from datetime import datetime

from domain.events.base import DomainEvent
from domain.value_objects.base import (
    UserId,
    AdminId,
    VMId,
    LimitValue,
    OperationReason,
    ReservationId,
    TemporaryLimitId,
)


@dataclass(kw_only=True, frozen=True)
class UserLimitCreated(DomainEvent):
    user_id: UserId
    base_limit: LimitValue
    reason: OperationReason


@dataclass(kw_only=True, frozen=True)
class SlotsReserved(DomainEvent):
    user_id: UserId
    vm_id: VMId
    slots: LimitValue
    reservation_id: ReservationId


@dataclass(kw_only=True, frozen=True)
class SlotsCommitted(DomainEvent):
    user_id: UserId
    vm_id: VMId
    slots: LimitValue


@dataclass(kw_only=True, frozen=True)
class SlotsReleased(DomainEvent):
    user_id: UserId
    vm_id: VMId
    slots: LimitValue
    reason: OperationReason
    from_reservation: bool  # True - из резервирования, False - из активной аренды


@dataclass(kw_only=True, frozen=True)
class ReservationExpired(DomainEvent):
    user_id: UserId
    vm_id: VMId
    slots: LimitValue


@dataclass(kw_only=True, frozen=True)
class TemporaryLimitAdded(DomainEvent):
    user_id: UserId
    temporary_limit_id: TemporaryLimitId
    additional_limit: LimitValue
    expires_at: datetime
    granted_by: AdminId
    reason: OperationReason


@dataclass(kw_only=True, frozen=True)
class TemporaryLimitRemoved(DomainEvent):
    user_id: UserId
    temporary_limit_id: TemporaryLimitId


@dataclass(kw_only=True, frozen=True)
class UsageReleased(DomainEvent):
    """Событие освобождения слотов в UserLimitsAggregate"""

    user_id: UserId
    vm_id: VMId
    released_slots: LimitValue
    reason: OperationReason


@dataclass(kw_only=True, frozen=True)
class ReservationCancelled(DomainEvent):
    """Событие отмены резервации"""

    user_id: UserId
    vm_id: VMId
    slots: LimitValue
    reason: OperationReason
    reservation_id: ReservationId


@dataclass(kw_only=True, frozen=True)
class ReservationCancellationFailed(DomainEvent):
    """Событие неудачной попытки отмены резервации"""

    user_id: UserId
    vm_id: VMId
    reason: OperationReason
