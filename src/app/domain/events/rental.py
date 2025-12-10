from dataclasses import dataclass
from datetime import datetime

from domain.events.base import DomainEvent

from domain.value_objects.base import (
    UserId,
    VMId,
    RentalId,
    CostPerHour,
    LimitValue,
    OperationReason,
    ReservationId,
)


@dataclass(kw_only=True, frozen=True)
class RentalCreated(DomainEvent):
    rental_id: RentalId
    user_id: UserId
    vm_id: VMId
    cost_per_hour: CostPerHour
    start_time: datetime
    slots: LimitValue


@dataclass(kw_only=True, frozen=True)
class RentalCompleted(DomainEvent):
    rental_id: RentalId
    user_id: UserId
    vm_id: VMId
    total_cost: float
    duration_hours: float
    # new attribute for method release_usage in UserLimitsAggregate
    slots: LimitValue


@dataclass(kw_only=True, frozen=True)
class RentalCancelled(DomainEvent):
    rental_id: RentalId
    user_id: UserId
    vm_id: VMId
    reason: OperationReason
    # new attribute for method release_usage in UserLimitsAggregate
    slots: LimitValue


@dataclass(kw_only=True, frozen=True)
class RentalFailed(DomainEvent):
    rental_id: RentalId
    user_id: UserId
    vm_id: VMId
    reason: OperationReason
    # new attribute for method release_usage in UserLimitsAggregate
    slots: LimitValue


@dataclass(kw_only=True, frozen=True)
class RentalEnded(DomainEvent):
    """Событие завершения аренды (любого типа)"""

    rental_id: RentalId
    user_id: UserId
    vm_id: VMId
    slots: LimitValue
    end_reason: OperationReason  # "completed", "cancelled", "failed"
    end_time: datetime


@dataclass(kw_only=True, frozen=True)
class RentalCreationFailed(DomainEvent):
    user_id: UserId
    vm_id: VMId
    reason: OperationReason


@dataclass(kw_only=True, frozen=True)
class RentalCloseFailed(DomainEvent):
    rental_id: RentalId
    reason: OperationReason


@dataclass(kw_only=True, frozen=True)
class RentalCloseForVmIdFailed(DomainEvent):
    vm_id: VMId
    reason: OperationReason
