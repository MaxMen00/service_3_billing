import asyncio
import asyncpg

import datetime

from domain.services.rental_service import RentalDomainService
from domain.services.user_limits_service import UserLimitsDomainService

from domain.value_objects.base import (
    UserId,
    VMId,
    CostPerHour,
    LimitValue,
    OperationReason,
)

from service_layer.uow_factory import UoWFactory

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


async def test_complete_rental_releases_slots():
    pool = await create_db_pool()
    UoW = UoWFactory(pool)
    uow_rental = UoW.get_uow()
    uow_user_limits = UoW.get_uow()
    service = RentalDomainService(uow_rental, uow_user_limits)

    user_id = UserId("26801720-ae54-4b77-a224-493c1b3f3957")
    vm_id = VMId("a251dbba-5149-4837-ab7c-43ae67ceded7")
    slots = LimitValue(1)
    # user_limits = UserLimitsDomainService(uow_user_limits)
    # # await user_limits.reserve_slots(user_id, vm_id, slots.value)
    # await user_limits.cleanup_expired_reservations()
    # reason = OperationReason("test release slots")
    # await user_limits.release_slots(user_id, vm_id, reason)
    # старт аренды
    rental = await service.start_rental(user_id, vm_id, CostPerHour(10.0), slots)

    # завершаем аренду
    await service.complete_rental(rental.rental_id, datetime.utcnow())

    limits = await uow.user_limits.get(user_id)
    assert limits.available_slots.value == limits.effective_limit.value


asyncio.run(test_complete_rental_releases_slots())
