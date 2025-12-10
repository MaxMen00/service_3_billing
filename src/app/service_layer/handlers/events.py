# service_layer/handlers/events.py
import logging
from domain.events.rental import (
    RentalCreated,
    RentalEnded,
    RentalCreationFailed,
    RentalCompleted,
)
from domain.events.user_limit import (
    SlotsReserved,
    UserLimitCreated,
    TemporaryLimitAdded,
)
from domain.value_objects.base import UserId, VMId, RentalId, CostPerHour, LimitValue
from domain.services.user_limits_service import UserLimitsDomainService
from domain.services.rental_service import RentalDomainService

from service_layer.uow import AsyncAbstractBillingUoW

from adapters.kafka.producers import get_event_publisher

from adapters.kafka.schemas import (
    SlotsReservedEvent,
    RentalSuccesEvent,
    RentalSuccesEventData,
    RentalFailedEventData,
    RentalFailedEvent,
)


logger = logging.getLogger(__name__)


# reservation
async def slots_reserved(event: SlotsReserved, uow) -> None:
    service = RentalDomainService(uow=uow)
    await service.start_rental(
        user_id=event.user_id,
        vm_id=event.vm_id,
        cost_per_hour=CostPerHour(1),  # Стоимость можно установить позже
        slots=event.slots,
    )


# async def publish_rental_sucscess(event: SlotsReserved, uow) -> None:
#     logger.info(
#         f"Slot: {event.slots} for user {event.user_id} on VM {event.vm_id} reserved"
#     )
#     publisher = await get_event_publisher()
#     pub_event = SlotsReservedEvent(
#         user_id=str(event.user_id.value),
#         vm_id=event.vm_id.value,
#         slots=event.slots.value,
#         reservation_id=str(event.reservation_id.value),
#         message_name="SlotsReserved",
#     )
#     await publisher.publish_slots_reserved(pub_event)


async def publish_rental_sucscess(event: RentalCreated, uow) -> None:
    logger.info(
        f"Rental: {event.rental_id} for user {event.user_id} on VM {event.vm_id} created"
    )
    publisher = await get_event_publisher()
    pub_event = RentalSuccesEvent(
        data=RentalSuccesEventData(
            user_id=str(event.user_id.value),
            vm_id=str(event.vm_id.value),
            rental_id=str(event.rental_id.value),
            message_name="RentalCreated",
        ),
    )
    await publisher.publish_rental_created(pub_event)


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


async def notify_rental_creation_failed(event: RentalCreationFailed, uow) -> None:
    publisher = await get_event_publisher()
    pub_event = RentalFailedEvent(
        data=RentalFailedEventData(
            user_id=str(event.user_id.value),
            vm_id=str(event.vm_id.value),
            message_name="RentalCreatedFailed",
        )
    )
    await publisher.publish_rental_created_failed(pub_event)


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


async def log_rental_completed(
    event: RentalCompleted, uow: AsyncAbstractBillingUoW
) -> None:
    """Логирование завершения аренды"""
    logger.info(
        f"Rental :{event.rental_id} for user {event.user_id} for vm {event.vm_id} completed"
    )


async def notify_rental_completed(
    event: RentalCompleted, uow: AsyncAbstractBillingUoW
) -> None:
    """Уведомление о завершения аренды"""
    # TODO добавить евент в кафку в сервис нотификации
    logger.info(
        f"Rental :{event.rental_id} for user {event.user_id} for vm {event.vm_id} completed"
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
