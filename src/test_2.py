# application/use_cases.py
import asyncio
import asyncpg
from datetime import datetime, timedelta


from domain import commands
from service_layer.bootstrap import create_message_bus
from service_layer.uow import AsyncPgBillingUoW

from domain.commands.base import (
    CreateReservationCommand,
    CompleteRentalCommand,
    CreateUserLimitCommand,
    CancelRentalCommand,
    FailedRentalCommand,
    CreateTemporaryLimitCommand,
)
from domain.events.rental import RentalCreated, RentalEnded, RentalCreationFailed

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

from service_layer.uow_factory import UoWFactory

from utils.time import get_current_utc_time

DB_USER = "user"
DB_PASSWORD = "postgres"
DB_NAME = "billing_service"
DB_HOST = "127.0.0.1"
DB_PORT = "5433"
# test count per hour
COUNT_PER_HOUR = 0.5


async def create_db_pool():
    return await asyncpg.create_pool(
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        host=DB_HOST,
        port=DB_PORT,
        max_inactive_connection_lifetime=60,
        ssl=False,
    )


async def start_rental_use_case(
    user_id: str,
    vm_id: str,
    cost_per_hour: float,
    slots: int,
    uow_user_limits: AsyncPgBillingUoW,
    uow_rental: AsyncPgBillingUoW,
):
    """Use case для начала аренды"""
    message_bus = create_message_bus(
        uow_user_limits=uow_user_limits, uow_rental=uow_rental
    )

    command = StartRentalCommand(
        user_id=user_id,
        vm_id=vm_id,
        cost_per_hour=cost_per_hour,
        slots=slots,
    )

    await message_bus.handle(command)


async def complete_rental_use_case(
    rental_id: str,
    end_time: datetime,
    uow_user_limits: AsyncPgBillingUoW,
    uow_rental: AsyncPgBillingUoW,
):
    """Use case для завершения аренды"""
    message_bus = create_message_bus(
        uow_user_limits=uow_user_limits, uow_rental=uow_rental
    )

    command = CompleteRentalCommand(rental_id=RentalId(rental_id), end_time=end_time)

    await message_bus.handle(command)


def _to_naive_utc(dt):
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


async def test():
    pool = await create_db_pool()
    UoW = UoWFactory(pool)
    # uow_rental = UoW.get_uow()
    uow = UoW.get_uow()
    # uow_user_limits = UoW.get_uow()

    # test case 1 for starting rental
    # ===================================================
    # user_id = UserId("71307454-5d4e-4dc2-b432-df5f3c85ae3b")
    # vm_id = VMId("a251dbba-5149-4837-ab7c-43ae67cedff4")
    # slots = LimitValue(1)
    # message_bus = create_message_bus(uow_factory=UoW)
    # command = CreateReservationCommand(user_id=user_id, vm_id=vm_id, slots=slots)
    # await message_bus.handle(command)
    # ===================================================
    # test case 2 for completing rental
    # ===================================================
    # rental_id = RentalId("25dcbb3e-d2d7-49c3-a947-9217ace07075")
    # end_time = get_current_utc_time()
    # message_bus = create_message_bus(uow_factory=UoW)
    # command = CompleteRentalCommand(rental_id=rental_id, end_time=end_time)
    # await message_bus.handle(command)
    # ==================================================
    # test case 3 for event rental ended
    # ===================================================
    # rental_id = RentalId("b22512ef-0730-4917-a2e1-c333eca5fb66")
    # user_id = UserId("565ee052-20fb-43ba-b4ec-0f69b59f6689")
    # vm_id = VMId("a251dbba-5149-4837-ab7c-43ae67cedea6")
    # slots = LimitValue(1)
    # reason = OperationReason("test release slots")
    # message_bus = create_message_bus(
    #     uow_user_limits=uow_user_limits, uow_rental=uow_rental
    # )
    # event = RentalEnded(
    #     rental_id=rental_id,
    #     user_id=user_id,
    #     vm_id=vm_id,
    #     slots=slots,
    #     end_reason=reason,
    #     end_time=datetime.utcnow(),
    # )
    # await message_bus.handle(event)
    # user_id = UserId("8dccb4e0-3348-4fdb-b04f-53e9a4cdcfe3")
    # vm_id = VMId("a251dbba-5149-4837-ab7c-43ae67cedee6")
    # RentalId_value = RentalId("815d9aab-5ec8-4066-bb2d-54b2b3f75488")
    # slots = LimitValue(1)
    # message_bus = create_message_bus(uow_factory=UoW)
    # event = RentalCreated(
    #     rental_id=RentalId_value,
    #     user_id=user_id,
    #     vm_id=vm_id,
    #     cost_per_hour=CostPerHour(0.5),
    #     start_time=datetime.utcnow(),
    #     slots=slots,
    # )
    # await message_bus.handle(event)
    # ==================================
    # test case 4 create user limits
    # ==================================
    # user_id = UserId("81307454-5d4e-4dc2-b432-df5f3c85ae3b")
    # base_limit = LimitValue(5)
    # message_bus = create_message_bus(uow_factory=UoW)
    # command = CreateUserLimitCommand(user_id=user_id, base_limit=base_limit)
    # await message_bus.handle(command)
    # test
    # ===================================
    # test case 5 cancel rental
    # ===================================
    # rental_id = RentalId("76af6b89-ce76-4296-b0f3-cb1e0f14c2ef")
    # reason = OperationReason("Ошибка логики создания VM")
    # message_bus = create_message_bus(uow_factory=UoW)
    # command = FailedRentalCommand(rental_id=rental_id, reason=reason)
    # await message_bus.handle(command)
    # ====================================
    # test case 9 add temporary limits
    # ====================================
    # user_id = UserId("565ee052-20fb-43ba-b4ec-0f69b59f6689")
    # granted_by = AdminId("81307454-5d4e-4dc2-b432-df5f3c85ae3b")
    # time_range = TimeRange(
    #     start=get_current_utc_time(),
    #     end=get_current_utc_time() + timedelta(hours=3),
    # )
    # additional_limit = LimitValue(5)
    # reason = OperationReason("test delete")
    # command = CreateTemporaryLimitCommand(
    #     user_id=user_id,
    #     additional_limit=additional_limit,
    #     time_range=time_range,
    #     granted_user_id=granted_by,
    #     reason=reason,
    # )
    # message_bus = create_message_bus(uow_factory=UoW)
    # await message_bus.handle(command)
    # ==============================
    # test case 10
    # ==============================
    # ===============================
    # test case 11 rental creation fail
    user_id = UserId("71307454-5d4e-4dc2-b432-df5f3c85ae3b")
    vm_id = VMId("a251dbba-5149-4837-ab7c-43ae67cedff4")
    message_bus = create_message_bus(uow_factory=UoW)
    event = RentalCreationFailed(
        user_id=user_id, vm_id=vm_id, reason=OperationReason(f"Failed to {1+1}")
    )
    await message_bus.handle(event)
    # ===============================


asyncio.run(test())
