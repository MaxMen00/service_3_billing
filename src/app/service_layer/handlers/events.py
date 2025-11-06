# service_layer/handlers/events.py
import logging
from domain.events.rental import RentalCreated, RentalEnded, RentalCreationFailed
from domain.events.user_limit import (
    SlotsReserved,
    UserLimitCreated,
    TemporaryLimitAdded,
)
from domain.value_objects.base import UserId, VMId, RentalId, CostPerHour, LimitValue
from domain.services.user_limits_service import UserLimitsDomainService
from domain.services.rental_service import RentalDomainService

from service_layer.uow import AsyncAbstractBillingUoW


logger = logging.getLogger(__name__)


async def log_user_limits_created(
    event: UserLimitCreated, uow: AsyncAbstractBillingUoW
) -> None:
    """Логирование создания пользовательского лимита"""
    logger.info(
        f"User limits created for user {event.user_id}, user limit {event.base_limit}"
    )


async def notify_user_limits_created(
    event: UserLimitCreated, uow: AsyncAbstractBillingUoW
) -> None:
    """Уведомление о создании пользовательского лимита"""
    # TODO добавить евент в кафку в сервис нотификации
    logger.info(
        f"User limits created for user {event.user_id}, user limit {event.base_limit}"
    )


async def log_rental_started(event: RentalCreated, uow) -> None:
    """Логирование начала аренды"""
    logger.info(
        f"Rental started: {event.rental_id} for user {event.user_id}, "
        f"VM {event.vm_id}, slots: {event.slots}"
    )


async def slots_reserved(event: SlotsReserved, uow) -> None:
    service = RentalDomainService(uow=uow)
    await service.start_rental(
        user_id=event.user_id,
        vm_id=event.vm_id,
        cost_per_hour=CostPerHour(1),  # Стоимость можно установить позже
        slots=event.slots,
    )


async def notify_rental_started(event: RentalCreated, uow) -> None:
    """Уведомление о начале аренды (можно интегрировать с внешней системой)"""
    # TODO добавить евент в кафку в сервис нотификации
    logger.info(f"Sending notification about rental start: {event.rental_id}")


async def rental_started(event: RentalCreated, uow) -> None:
    service = UserLimitsDomainService(uow)
    await service.commit_reservation(
        user_id=event.user_id,
        vm_id=event.vm_id,
    )


async def rental_creation_failed(event: RentalCreationFailed, uow) -> None:
    service = UserLimitsDomainService(uow)
    await service.cancel_reservation(
        user_id=event.user_id, vm_id=event.vm_id, reason=event.reason
    )


async def rental_ended(
    event: RentalEnded,
    uow: AsyncAbstractBillingUoW,
) -> None:
    service = UserLimitsDomainService(uow)
    await service.release_usage(
        user_id=event.user_id,
        vm_id=event.vm_id,
        slots=event.slots,
        reason=event.end_reason,
    )


async def temporary_limit_created(
    event: TemporaryLimitAdded,
    uow: AsyncAbstractBillingUoW,
) -> None:
    """Логирование создания временного пользовательского лимита"""
    logger.info(
        f"User temporary limit created for user {event.user_id}, user limit {event.additional_limit}, limit_id {event.temporary_limit_id}"
    )


# async def log_slots_reserved(event: events.SlotsReserved, uow) -> None:
#     """Логирование резервирования слотов"""
#     logger.info(
#         f"Slots reserved: user {event.user_id}, VM {event.vm_id}, "
#         f"slots: {event.slots}"
#     )


# async def handle_user_limit_exceeded(event: events.UserLimitExceeded, uow) -> None:
#     """Обработка превышения лимита пользователя"""
#     logger.warning(
#         f"User limit exceeded: {event.user_id}, "
#         f"requested: {event.requested_slots}, "
#         f"available: {event.available_slots}"
# )
# Здесь можно добавить логику уведомления администратора
# или автоматического запроса временного увеличения лимита
