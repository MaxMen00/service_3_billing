# service_layer/bootstrap.py
from service_layer.messagebus import MessageBus
from service_layer.uow_factory import UoWFactory
from service_layer.handlers import commands, events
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
from domain.commands.base import (
    CompleteRentalCommand,
    CancelRentalCommand,
    FailedRentalCommand,
    CreateReservationCommand,
    CreateUserLimitCommand,
    CreateTemporaryLimitCommand,
    CancelRentalForVmIDCommand,
    StopRentalForVmIDCommand,
)


def create_message_bus(
    uow_factory: UoWFactory,
) -> MessageBus:
    """Создание и настройка message bus"""

    command_handlers = {
        CreateUserLimitCommand: commands.create_user_limit,
        CreateReservationCommand: commands.reserve_slots,
        # StartRentalCommand: commands.start_rental,
        # rental
        CompleteRentalCommand: commands.complete_rental,
        CancelRentalCommand: commands.cancel_rental,
        FailedRentalCommand: commands.fail_rental,
        # saga compensation step 2
        CancelRentalForVmIDCommand: commands.cancel_rental_for_vm_id,
        # temporary limit
        CreateTemporaryLimitCommand: commands.create_temporary_limit,
        # SAGA destroy vm
        StopRentalForVmIDCommand: commands.stop_rental_for_vm_id,
        # cmd.CancelRentalCommand: commands.cancel_rental,
        # cmd.ReserveSlotsCommand: commands.reserve_slots,
        # cmd.ReleaseSlotsCommand: commands.release_slots,
    }

    event_handlers = {
        UserLimitCreated: [
            events.log_user_limits_created,
            events.notify_user_limits_created,
        ],
        # for rental
        RentalCreated: [
            events.log_rental_started,
            events.notify_rental_started,
            events.rental_started,
            events.publish_rental_sucscess,
        ],
        RentalEnded: [events.rental_ended],
        RentalCreationFailed: [
            events.rental_creation_failed,
            events.notify_rental_creation_failed,
        ],
        # any
        SlotsReserved: [events.slots_reserved],
        TemporaryLimitAdded: [events.temporary_limit_created],
        RentalCompleted: [events.log_rental_completed, events.notify_rental_completed],
        # evt.SlotsReserved: [
        #     events.log_slots_reserved,
        # ],
        # evt.UserLimitExceeded: [
        #     events.handle_user_limit_exceeded,
        # ],
    }

    return MessageBus(
        uow_factory=uow_factory,
        command_handlers=command_handlers,
        event_handlers=event_handlers,
    )
