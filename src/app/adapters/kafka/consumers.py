from adapters.kafka.schemas import (
    CreateReservationMessage,
    CreateUserLimits,
    CancelRental,
    StopRental,
)

from domain.value_objects.base import UserId, VMId, LimitValue, CostPerHour
from domain.commands.base import (
    CreateReservationCommand,
    CreateUserLimitCommand,
    CancelRentalForVmIDCommand,
    StopRentalForVmIDCommand,
)

from utils.cost_per_hour import get_cost_per_hour

BASE_LIMIT = 5


async def reserve_stots(command: CreateReservationMessage, message_bus):
    try:
        user_id = UserId(value=command.user_id)
        vm_id = VMId(value=command.vm_id)
        slots = LimitValue(value=command.slots)
        # cost_per_hour_value = get_cost_per_hour()
        # cost_per_hour = CostPerHour(value=cost_per_hour_value)

        service_command = CreateReservationCommand(
            user_id=user_id, vm_id=vm_id, slots=slots
        )
        await message_bus.handle(service_command)
        print(
            f"Rental started for user {user_id.value} on VM {vm_id.value} with {slots.value} slots"
        )
    except Exception as e:
        print(f"Failed to handle ReserveSlots: {e}")
        raise


async def create_user_limit(command: CreateUserLimits, message_bus):
    try:
        user_id = UserId(value=command.user_id)
        service_command = CreateUserLimitCommand(
            user_id=user_id, base_limit=LimitValue(value=BASE_LIMIT)
        )
        await message_bus.handle(service_command)
        print(f"User limit {user_id.value} on slots {BASE_LIMIT} created")
    except Exception as e:
        print(f"Failed to handle CreateUserLimit: {e}")
        raise


async def cancel_rental(command: CancelRental, message_bus):
    try:
        vm_id = VMId(value=command.vm_id)
        service_command = CancelRentalForVmIDCommand(
            vm_id=vm_id, reason="Failed create VM"
        )
        await message_bus.handle(service_command)
        print(f"Rental for VMid: {vm_id} canceled")
    except Exception as e:
        print(f"Failed to handle CancelRental: {e}")
        raise


async def stop_rental(command: StopRental, message_bus):
    try:
        vm_id = VMId(value=command.vm_id)
        service_command = StopRentalForVmIDCommand(vm_id=vm_id, reason="Stop rental VM")
        await message_bus.handle(service_command)
        print(f"Rental for VMid: {vm_id} stop")
    except Exception as e:
        print(f"Failed to handle StopRental: {e}")
        raise


async def create_rental(command, message_bus):
    return 1


MESSAGE_HANDLERS = {
    "ReserveSlots": reserve_stots,
    "CreateUserLimit": create_user_limit,
    "CreateRental": create_rental,
    "CancelRental": cancel_rental,
    "StopRental": stop_rental,
    # "CreateVmOnHypervisor": handle_create_vm_on_hypervisor_command,
}
