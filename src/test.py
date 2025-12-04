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


# import asyncio
# import asyncpg
# import pytest
# from uuid import uuid4
# from datetime import datetime, timedelta

# from adapters.repository.repository_pg import AsyncPgBillingRepository
# from domain.value_objects.base import (
#     UserId,
#     VMId,
#     LimitValue,
#     TimeRange,
#     OperationReason,
#     CostPerHour,
# )
# from domain.entities.user_limit import TemporaryLimit, Reservation
# from domain.aggregates.user_limit import UserLimitsAggregate
# from domain.aggregates.rental import RentalAggregate
# from domain.value_objects.base import VMSpecs, RentalId


# DB_USER = "user"
# DB_PASSWORD = "postgres"
# DB_NAME = "billing_service"
# DB_HOST = "127.0.0.1"
# DB_PORT = "5433"
# # test count per hour
# COUNT_PER_HOUR = 0.5


# # @pytest.mark.asyncio
# async def test_slots_workflow():
#     # --- Подключение к тестовой БД ---
#     conn = await asyncpg.connect(
#         user=DB_USER,
#         password=DB_PASSWORD,
#         database=DB_NAME,
#         host=DB_HOST,
#         port=DB_PORT,
#     )

#     repo = AsyncPgBillingRepository(conn)
#     user_id = UserId(str(uuid4()))
#     vm_id = VMId(str(uuid4()))
#     rental_id = RentalId(str(uuid4()))

#     # --- 1. Создание агрегата лимитов ---
#     agg = UserLimitsAggregate(user_id=user_id, base_limit=LimitValue(5))

#     # --- 2. Добавляем временный лимит ---
#     temp_limit = TemporaryLimit(
#         temporary_limit_id=str(uuid4()),
#         user_id=user_id,
#         additional_limit=LimitValue(5),
#         time_range=TimeRange(
#             start=datetime.utcnow(),
#             end=datetime.utcnow() + timedelta(hours=2),
#         ),
#         granted_by=str(user_id.value),
#         reason=OperationReason("bonus"),
#     )
#     agg._temporary_limits.append(temp_limit)

#     # --- 3. Добавляем резервирование ---
#     reservation = Reservation(
#         reservation_id=str(uuid4()),
#         vm_id=vm_id,
#         slots=LimitValue(3),
#         created_at=datetime.utcnow(),
#         expires_at=datetime.utcnow() + timedelta(hours=1),
#     )
#     agg._reservations[vm_id] = reservation

#     # --- 4. Сохраняем агрегат ---
#     await repo._add_user_limits(agg)

#     # --- 5. Проверяем восстановление состояния ---
#     loaded = await repo._get_user_limits(user_id)
#     assert loaded is not None
#     assert loaded.user_id == user_id
#     assert loaded._base_limit.value == 5
#     assert len(loaded._temporary_limits) == 1
#     assert len(loaded._reservations) == 1

#     # --- 6. Проверим оптимистичную блокировку ---
#     loaded.version = getattr(loaded, "version", 1)
#     loaded._current_usage = LimitValue(4)
#     await repo._update_user_limits(loaded)

#     # Повторная попытка с устаревшей версией должна упасть
#     loaded.version = 1
#     loaded._current_usage = LimitValue(8)
#     try:
#         await repo._update_user_limits(loaded)
#     except Exception as e:
#         print(f"Caught expected exception: {e}")
#         # assert "Optimistic lock" in str(e)

#     # --- 7. Создаём аренду ---
#     cost_per_hour = CostPerHour(value=COUNT_PER_HOUR)
#     rental = RentalAggregate(
#         rental_id=rental_id,
#         user_id=user_id,
#         vm_id=vm_id,
#         cost_per_hour=cost_per_hour,
#         start_time=datetime.utcnow(),
#         slots=LimitValue(3),
#     )

#     await repo._add_rental(rental)
#     loaded_rental = await repo._get_rental(rental_id)
#     assert loaded_rental is not None
#     assert loaded_rental.slots.value == 3

#     # --- 8. Проверяем статистику ---
#     # stats = await repo.get_user_usage_stats(user_id)
#     # assert isinstance(stats, dict)

#     # --- 9. Очистка просроченных резервов ---
#     loaded_new = await repo._get_user_limits(user_id)
#     deleted = loaded_new.cleanup_expired()
#     await repo._update_user_limits(deleted)
#     # deleted = await repo.cleanup_expired_reservations()
#     # assert isinstance(deleted, int)

#     await conn.close()


# asyncio.run(test_slots_workflow())
