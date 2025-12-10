from dataclasses import dataclass, field

from datetime import datetime

from domain.value_objects.base import (
    UserId,
    VMId,
    CostPerHour,
    LimitValue,
    RentalId,
    OperationReason,
    AdminId,
    TimeRange,
)

from utils.time import get_current_utc_time


@dataclass(frozen=True)
class Command:
    timestamp: datetime = field(default_factory=get_current_utc_time)


@dataclass(frozen=True, kw_only=True)
class StartRentalCommand(Command):
    user_id: UserId
    vm_id: VMId
    slots: LimitValue
    cost_per_hour: CostPerHour


@dataclass(frozen=True, kw_only=True)
class CompleteRentalCommand(Command):
    rental_id: RentalId
    end_time: datetime


@dataclass(frozen=True, kw_only=True)
class CreateReservationCommand(Command):
    user_id: UserId
    vm_id: VMId
    slots: LimitValue


@dataclass(frozen=True, kw_only=True)
class CreateUserLimitCommand(Command):
    user_id: UserId
    base_limit: LimitValue


@dataclass(kw_only=True, frozen=True)
class CancelRentalCommand(Command):
    rental_id: RentalId
    reason: OperationReason


@dataclass(kw_only=True, frozen=True)
class CancelRentalForVmIDCommand(Command):
    vm_id: VMId
    reason: OperationReason


@dataclass(kw_only=True, frozen=True)
class StopRentalForVmIDCommand(Command):
    vm_id: VMId
    reason: OperationReason


@dataclass(kw_only=True, frozen=True)
class FailedRentalCommand(Command):
    rental_id: RentalId
    reason: OperationReason


@dataclass(kw_only=True, frozen=True)
class CreateTemporaryLimitCommand(Command):
    user_id: UserId
    additional_limit: LimitValue
    time_range: TimeRange
    granted_user_id: AdminId
    reason: OperationReason


# @dataclass(kw_only=True, frozen=True)
# class TemporaryLimitRemove(Command):
#     user_id: UserId
#     temporary_limit_id: TemporaryLimitId
