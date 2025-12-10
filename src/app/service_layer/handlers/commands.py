# service_layer/handlers/commands.py
from domain import commands
from domain.services.rental_service import RentalDomainService
from domain.services.user_limits_service import UserLimitsDomainService

from domain.commands.base import (
    StartRentalCommand,
    CompleteRentalCommand,
    CancelRentalCommand,
    CancelRentalForVmIDCommand,
    FailedRentalCommand,
    CreateReservationCommand,
    CreateUserLimitCommand,
    CreateTemporaryLimitCommand,
    StopRentalForVmIDCommand,
)

from domain.value_objects.base import UserId, VMId, CostPerHour, LimitValue

from service_layer.uow import AsyncAbstractBillingUoW

from utils.time import get_current_utc_time

# user_limits handlers


async def create_user_limit(
    command: CreateUserLimitCommand,
    uow: AsyncAbstractBillingUoW,
) -> None:
    service = UserLimitsDomainService(uow=uow)
    await service.create_user_limits(
        user_id=command.user_id, base_limit=command.base_limit
    )


async def reserve_slots(
    command: CreateReservationCommand, uow: AsyncAbstractBillingUoW
) -> None:
    """Обработчик команды резервирования слотов"""
    service = UserLimitsDomainService(uow)
    await service.reserve_slots(
        user_id=command.user_id, vm_id=command.vm_id, slots=command.slots
    )


async def complete_rental(
    command: CompleteRentalCommand,
    uow: AsyncAbstractBillingUoW,
) -> None:
    """Обработчик команды завершения аренды"""
    service = RentalDomainService(uow=uow)
    await service.complete_rental(
        rental_id=command.rental_id, end_time=command.end_time
    )


async def cancel_rental(
    command: CancelRentalCommand, uow: AsyncAbstractBillingUoW
) -> None:
    service = RentalDomainService(uow=uow)
    await service.cancel_rental(rental_id=command.rental_id, reason=command.reason)


async def cancel_rental_for_vm_id(
    command: CancelRentalForVmIDCommand, uow: AsyncAbstractBillingUoW
) -> None:
    service = RentalDomainService(uow=uow)
    await service.cancel_rental_for_vm_id(vm_id=command.vm_id, reason=command.reason)


async def stop_rental_for_vm_id(
    command: StopRentalForVmIDCommand, uow: AsyncAbstractBillingUoW
) -> None:
    service = RentalDomainService(uow=uow)
    await service.complete_rental_for_vm_id(
        vm_id=command.vm_id, end_time=get_current_utc_time()
    )


async def fail_rental(
    command: FailedRentalCommand, uow: AsyncAbstractBillingUoW
) -> None:
    service = RentalDomainService(uow=uow)
    await service.fail_rental(rental_id=command.rental_id, reason=command.reason)


async def create_temporary_limit(
    command: CreateTemporaryLimitCommand, uow: AsyncAbstractBillingUoW
) -> None:
    service = UserLimitsDomainService(uow=uow)
    await service.add_temporary_limit(
        user_id=command.user_id,
        additional_limit=command.additional_limit,
        time_range=command.time_range,
        granted_user_id=command.granted_user_id,
        reason=command.reason,
    )


# async def cancel_rental(
#     command: commands.CancelRentalCommand,
#     uow_rental: AsyncAbstractBillingUoW,
#     uow_user_limits: AsyncAbstractBillingUoW,
# ) -> None:
#     """Обработчик команды отмены аренды"""
#     service = RentalDomainService(uow_rental, uow_user_limits)
#     await service.cancel_rental(rental_id=command.rental_id, reason=command.reason)


# async def reserve_slots(command: commands.ReserveSlotsCommand, uow) -> None:
#     """Обработчик команды резервирования слотов"""
#     service = UserLimitsDomainService(uow)
#     await service.reserve_slots(
#         user_id=command.user_id, vm_id=command.vm_id, slots=command.slots
#     )


# async def release_slots(command: commands.ReleaseSlotsCommand, uow) -> None:
#     """Обработчик команды освобождения слотов"""
#     service = UserLimitsDomainService(uow)
#     await service.release_slots(
#         user_id=command.user_id, vm_id=command.vm_id, reason=command.reason
#     )
