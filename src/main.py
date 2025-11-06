import asyncio
import asyncpg
import pytest
from uuid import uuid4
from datetime import datetime, timedelta

from adapters.repository.repository_pg import AsyncPgBillingRepository
from domain.value_objects.base import (
    UserId,
    VMId,
    LimitValue,
    TimeRange,
    OperationReason,
    CostPerHour,
)
from domain.entities.user_limit import TemporaryLimit, Reservation
from domain.aggregates.user_limit import UserLimitsAggregate
from domain.aggregates.rental import RentalAggregate
from domain.value_objects.base import VMSpecs, RentalId


DB_USER = "user"
DB_PASSWORD = "postgres"
DB_NAME = "billing_service"
DB_HOST = "127.0.0.1"
DB_PORT = "5433"
# test count per hour
COUNT_PER_HOUR = 0.5


# @pytest.mark.asyncio
async def test_slots_workflow():
    # --- Подключение к тестовой БД ---
    conn = await asyncpg.connect(
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        host=DB_HOST,
        port=DB_PORT,
    )

    repo = AsyncPgBillingRepository(conn)
    user_id = UserId(str(uuid4()))
    vm_id = VMId(str(uuid4()))
    rental_id = RentalId(str(uuid4()))

    # --- 1. Создание агрегата лимитов ---
    agg = UserLimitsAggregate(user_id=user_id, base_limit=LimitValue(5))

    # --- 2. Добавляем временный лимит ---
    temp_limit = TemporaryLimit(
        temporary_limit_id=str(uuid4()),
        user_id=user_id,
        additional_limit=LimitValue(5),
        time_range=TimeRange(
            start=datetime.utcnow(),
            end=datetime.utcnow() + timedelta(hours=2),
        ),
        granted_by=str(user_id.value),
        reason=OperationReason("bonus"),
    )
    agg._temporary_limits.append(temp_limit)

    # --- 3. Добавляем резервирование ---
    reservation = Reservation(
        reservation_id=str(uuid4()),
        vm_id=vm_id,
        slots=LimitValue(3),
        created_at=datetime.utcnow(),
        expires_at=datetime.utcnow() + timedelta(hours=1),
    )
    agg._reservations[vm_id] = reservation

    # --- 4. Сохраняем агрегат ---
    await repo._add_user_limits(agg)

    # --- 5. Проверяем восстановление состояния ---
    loaded = await repo._get_user_limits(user_id)
    assert loaded is not None
    assert loaded.user_id == user_id
    assert loaded._base_limit.value == 5
    assert len(loaded._temporary_limits) == 1
    assert len(loaded._reservations) == 1

    # --- 6. Проверим оптимистичную блокировку ---
    loaded.version = getattr(loaded, "version", 1)
    loaded._current_usage = LimitValue(4)
    await repo._update_user_limits(loaded)

    # Повторная попытка с устаревшей версией должна упасть
    loaded.version = 1
    loaded._current_usage = LimitValue(8)
    try:
        await repo._update_user_limits(loaded)
    except Exception as e:
        print(f"Caught expected exception: {e}")
        # assert "Optimistic lock" in str(e)

    # --- 7. Создаём аренду ---
    cost_per_hour = CostPerHour(value=COUNT_PER_HOUR)
    rental = RentalAggregate(
        rental_id=rental_id,
        user_id=user_id,
        vm_id=vm_id,
        cost_per_hour=cost_per_hour,
        start_time=datetime.utcnow(),
        slots=LimitValue(3),
    )

    await repo._add_rental(rental)
    loaded_rental = await repo._get_rental(rental_id)
    assert loaded_rental is not None
    assert loaded_rental.slots.value == 3

    # --- 8. Проверяем статистику ---
    # stats = await repo.get_user_usage_stats(user_id)
    # assert isinstance(stats, dict)

    # --- 9. Очистка просроченных резервов ---
    loaded_new = await repo._get_user_limits(user_id)
    deleted = loaded_new.cleanup_expired()
    await repo._update_user_limits(deleted)
    # deleted = await repo.cleanup_expired_reservations()
    # assert isinstance(deleted, int)

    await conn.close()


asyncio.run(test_slots_workflow())

# from datetime import datetime, timedelta
# from uuid import uuid4


# from typing import List, Dict, Optional


# from domain.value_objects.base import (
#     # TemporaryLimit
#     UserId,
#     LimitValue,
#     AdminId,
#     OperationReason,
#     # Reservation
#     ReservationId,
#     VMId,
#     VMSpecs,
# )
# from domain.model.entities import Reservation

# from domain.exceptions.base import (
#     TemporaryLimitOverlapException,
#     InsufficientLimitsException,
#     DomainException,
# )

# from domain.model.factories import (
#     UserLimitsFactory,
#     TemporaryLimitFactory,
#     RentalFactory,
# )


# def test_user_registration_and_limits():
#     """Тест 1: Создание лимитов для нового пользователя после регистрации"""
#     print("=== Тест 1: Регистрация пользователя ===")

#     # Пользователь регистрируется в системе
#     user_id = UserId(str(uuid4()))

#     # Система создает для него лимиты
#     user_limits = UserLimitsFactory.create_new_user(user_id, base_limit=5)

#     print(f"Создан пользователь: {user_id.value}")
#     print(f"Базовый лимит: {user_limits._base_limit.value}")
#     print(f"Текущее использование: {user_limits._current_usage.value}")
#     print(f"Доступно слотов: {user_limits.available_slots.value}")
#     print(f"События: {[type(e).__name__ for e in user_limits.events]}")

#     return user_limits


# def test_temporary_limit_creation():
#     """Тест 2: Администратор добавляет временный лимит"""
#     print("\n=== Тест 2: Добавление временного лимита ===")

#     user_limits = test_user_registration_and_limits()
#     admin_id = AdminId(str(uuid4()))

#     # Администратор добавляет временный лимит
#     temporary_limit = TemporaryLimitFactory.create(
#         user_id=user_limits.user_id,
#         additional_limit=3,
#         duration_hours=24,
#         granted_by=admin_id,
#         reason="Промо акция",
#     )

#     user_limits.add_temporary_limit(temporary_limit)

#     print(f"Добавлен временный лимит: +{temporary_limit.additional_limit.value} слотов")
#     print(f"Эффективный лимит: {user_limits.effective_limit.value}")
#     print(f"Доступно слотов: {user_limits.available_slots.value}")
#     print(f"Активные временные лимиты: {len(user_limits.active_temporary_limits)}")
#     print(f"События: {[type(e).__name__ for e in user_limits.events]}")

#     return user_limits


# def test_vm_rental_workflow():
#     """Тест 3: Полный цикл аренды VM"""
#     print("\n=== Тест 3: Полный цикл аренды VM ===")

#     # Подготовка
#     user_limits = test_temporary_limit_creation()
#     user_limits.clear_events()

#     vm_id = VMId(str(uuid4()))
#     slots = LimitValue(1)

#     print(f"Начало аренды VM: {vm_id.value}")

#     # Шаг 1: Резервирование слотов
#     try:
#         user_limits.reserve_for_vm(vm_id, slots)
#         print("✓ Слоты успешно зарезервированы")
#         print(f"Зарезервировано слотов: {user_limits._total_reserved.value}")
#         print(
#             f"Доступно слотов после резервирования: {user_limits.available_slots.value}"
#         )
#     except InsufficientLimitsException as e:
#         print(f"✗ Ошибка резервирования: {e}")
#         return

#     # Шаг 2: Подтверждение резервирования (после успешного создания VM)
#     try:
#         user_limits.commit_reservation(vm_id)
#         print("✓ Резервирование подтверждено")
#         print(f"Текущее использование: {user_limits._current_usage.value}")
#         print(f"Зарезервировано слотов: {user_limits._total_reserved.value}")
#     except DomainException as e:
#         print(f"✗ Ошибка подтверждения: {e}")
#         return

#     # Шаг 3: Завершение аренды
#     try:
#         user_limits.release_reservation(vm_id, OperationReason("Аренда завершена"))
#         print("✓ Слоты освобождены")
#         print(f"Текущее использование: {user_limits._current_usage.value}")
#         print(f"Доступно слотов: {user_limits.available_slots.value}")
#     except DomainException as e:
#         print(f"✗ Ошибка освобождения: {e}")

#     print(f"События за весь цикл: {[type(e).__name__ for e in user_limits.events]}")


# def test_rental_aggregate_workflow():
#     """Тест 4: Работа с агрегатом аренды"""
#     print("\n=== Тест 4: Управление арендой ===")

#     user_id = UserId(str(uuid4()))
#     vm_id = VMId(str(uuid4()))

#     # Создаем спецификации VM
#     vm_specs = VMSpecs(cpu=2, ram_gb=4, disk_gb=50, cost_per_hour=0.05)

#     # Создаем аренду
#     rental = RentalFactory.create_rental(user_id, vm_id, vm_specs)
#     print(f"Создана аренда: {rental.rental_id.value}")
#     print(f"Статус: {rental.status.value}")
#     print(f"Стоимость в час: ${vm_specs.cost_per_hour}")

#     # Завершаем аренду через 2 часа
#     end_time = rental.start_time + timedelta(hours=2, minutes=5)
#     rental.complete(end_time)

#     print(f"Аренда завершена")
#     print(f"Статус: {rental.status.value}")
#     print(f"Длительность: 2 часа")
#     print(f"События: {[type(e).__name__ for e in rental.events]}")

#     return rental


# def test_error_scenarios():
#     """Тест 5: Ошибочные сценарии"""
#     print("\n=== Тест 5: Ошибочные сценарии ===")

#     # Сценарий 1: Попытка превысить лимиты
#     user_limits = UserLimitsFactory.create_new_user(UserId(str(uuid4())), base_limit=2)
#     vm_id1 = VMId(str(uuid4()))
#     vm_id2 = VMId(str(uuid4()))
#     vm_id3 = VMId(str(uuid4()))

#     print("Сценарий 1: Превышение лимитов")
#     user_limits.reserve_for_vm(vm_id1, LimitValue(1))
#     user_limits.reserve_for_vm(vm_id2, LimitValue(1))

#     try:
#         user_limits.reserve_for_vm(vm_id3, LimitValue(1))
#         print("✗ Ожидалась ошибка превышения лимитов!")
#     except InsufficientLimitsException:
#         print("✓ Корректно обработано превышение лимитов")

#     # Сценарий 2: Двойное резервирование для одной VM
#     print("\nСценарий 2: Двойное резервирование")
#     try:
#         user_limits.reserve_for_vm(vm_id1, LimitValue(1))
#         print("✗ Ожидалась ошибка двойного резервирования!")
#     except DomainException:
#         print("✓ Корректно обработано двойное резервирование")

#     # Сценарий 3: Пересекающиеся временные лимиты
#     print("\nСценарий 3: Пересекающиеся временные лимиты")
#     admin_id = AdminId(str(uuid4()))

#     temp_limit1 = TemporaryLimitFactory.create(
#         user_limits.user_id, 2, 24, admin_id, "Первая акция"
#     )
#     user_limits.add_temporary_limit(temp_limit1)

#     # Пытаемся добавить пересекающийся лимит
#     temp_limit2 = TemporaryLimitFactory.create(
#         user_limits.user_id, 1, 12, admin_id, "Вторая акция"  # Пересекается по времени
#     )

#     try:
#         user_limits.add_temporary_limit(temp_limit2)
#         print("✗ Ожидалась ошибка пересечения лимитов!")
#     except TemporaryLimitOverlapException:
#         print("✓ Корректно обработано пересечение временных лимитов")


# def test_expiration_scenarios():
#     """Тест 6: Сценарии с истечением времени"""
#     print("\n=== Тест 6: Просроченные резервирования ===")

#     user_limits = UserLimitsFactory.create_new_user(UserId(str(uuid4())), base_limit=3)
#     vm_id = VMId(str(uuid4()))

#     # Резервируем слот
#     user_limits.reserve_for_vm(vm_id, LimitValue(1))
#     print(f"Зарезервировано: {user_limits._total_reserved.value}")
#     print(f"Доступно: {user_limits.available_slots.value}")

#     # Симулируем просрочку (в реальности это делает фоновая задача)
#     # Для теста мы можем создать резервирование с прошедшим временем
#     expired_reservation = Reservation(
#         ReservationId(str(uuid4())),
#         VMId(str(uuid4())),
#         LimitValue(1),
#         datetime.now() - timedelta(minutes=20),  # 20 минут назад
#     )
#     user_limits._reservations[expired_reservation.vm_id] = expired_reservation
#     user_limits._total_reserved = LimitValue(user_limits._total_reserved.value + 1)

#     print(f"Добавлено просроченное резервирование")
#     print(f"Зарезервировано (с просроченным): {user_limits._total_reserved.value}")
#     print(f"Доступно (с просроченным): {user_limits.available_slots.value}")

#     # Очищаем просроченные
#     user_limits.cleanup_expired()
#     print(f"После очистки просроченных:")
#     print(f"Зарезервировано: {user_limits._total_reserved.value}")
#     print(f"Доступно: {user_limits.available_slots.value}")
#     print(f"События очистки: {[type(e).__name__ for e in user_limits.events]}")


# def run_all_tests():
#     """Запуск всех тестов"""
#     print("🚀 ЗАПУСК ТЕСТОВ ДОМЕННОЙ МОДЕЛИ BILLING SERVICE\n")

#     try:
#         test_user_registration_and_limits()
#         test_temporary_limit_creation()
#         test_vm_rental_workflow()
#         test_rental_aggregate_workflow()
#         test_error_scenarios()
#         test_expiration_scenarios()

#         print("\n🎉 ВСЕ ТЕСТЫ УСПЕШНО ЗАВЕРШЕНЫ!")

#     except Exception as e:
#         print(f"\n💥 ОШИБКА В ТЕСТАХ: {e}")
#         import traceback

#         traceback.print_exc()


# # Запуск тестов
# if __name__ == "__main__":
#     run_all_tests()
