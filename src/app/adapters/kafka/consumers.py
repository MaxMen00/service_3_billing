from adapters.kafka.schemas import CreateReservationMessage

from domain.value_objects.base import UserId, VMId, LimitValue, CostPerHour
from domain.commands.base import CreateReservationCommand

from utils.cost_per_hour import get_cost_per_hour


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


async def create_rental(command, message_bus):
    return 1


MESSAGE_HANDLERS = {
    "ReserveSlots": reserve_stots,
    "CreateRental": create_rental,
    # "CreateVmOnHypervisor": handle_create_vm_on_hypervisor_command,
}
