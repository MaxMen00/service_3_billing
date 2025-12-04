# adapters/repository_pg.py
import asyncpg
from typing import Optional, Dict, List
from uuid import UUID
from datetime import timezone
import json

from domain.aggregates.user_limit import UserLimitsAggregate
from domain.aggregates.rental import RentalAggregate
from domain.entities.user_limit import TemporaryLimit, Reservation
from domain.value_objects.base import (
    UserId,
    RentalId,
    VMId,
    LimitValue,
    TimeRange,
    OperationReason,
    CostPerHour,
    UserLimitReservationsExceeded,
    ReservationId,
    AdminId,
    TemporaryLimitId,
)
from adapters.repository.repository import (
    AsyncUserLimitsRepository,
    AsyncRentalRepository,
)
from domain.exceptions.base import OptimisticLockError


from utils.time import get_current_utc_time


def _to_naive_utc(dt):
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


class AsyncPgUserLimitsRepository(AsyncUserLimitsRepository):
    """PostgreSQL-репозиторий биллинга с полной поддержкой слотов"""

    def __init__(self, connection: asyncpg.Connection):
        super().__init__()
        self.connection = connection

    # --- UserLimitsAggregate ---
    async def _get(self, user_id: UserId) -> Optional[UserLimitsAggregate]:
        limits_record = await self.connection.fetchrow(
            "SELECT * FROM user_limits WHERE user_id = $1", str(user_id.value)
        )
        if not limits_record:
            return None

        temp_limits_records = await self.connection.fetch(
            "SELECT * FROM temporary_limits WHERE user_id = $1", str(user_id.value)
        )
        reservations_records = await self.connection.fetch(
            "SELECT * FROM reservations WHERE user_id = $1", str(user_id.value)
        )

        agg = UserLimitsAggregate(
            user_id=UserId(str(limits_record["user_id"])),
            base_limit=LimitValue(limits_record["base_limit"]),
        )
        agg._current_usage = LimitValue(limits_record["current_usage"])
        agg._total_reserved = LimitValue(limits_record["total_reserved"])
        agg.version = limits_record["version"]

        agg._temporary_limits = [
            TemporaryLimit(
                temporary_limit_id=TemporaryLimitId(r["id"]),
                user_id=UserId(r["user_id"]),
                additional_limit=LimitValue(r["additional_limit"]),
                time_range=TimeRange(
                    start=r["created_at"],
                    end=r["expires_at"],
                ),
                granted_by=AdminId(r["granted_by"]),
                reason=OperationReason(r["reason"] or ""),
                is_active=r["is_active"],
            )
            for r in temp_limits_records
        ]

        agg._reservations = {
            VMId(str(r["vm_id"])): Reservation(
                reservation_id=ReservationId(str(r["id"])),
                vm_id=VMId(str(r["vm_id"])),
                slots=LimitValue(r["slots"]),
                # created_at=_to_naive_utc(r["reserved_at"]),
                created_at=r["reserved_at"],
            )
            for r in reservations_records
        }

        return agg

    async def _get_expired_reservations(
        self,
    ) -> Optional[List[UserLimitReservationsExceeded]]:
        """Получить пользователей с просроченными резервациями"""
        records = await self.connection.fetch(
            """
             SELECT user_id, vm_id
             FROM reservations
             WHERE expires_at < $1
            """,
            get_current_utc_time(),
        )
        result = []
        for record in records:
            agg = UserLimitReservationsExceeded(
                UserId=str(record["user_id"]),
                VMId=str(record["vm_id"]),
            )
            result.append(agg)
        return result

    async def _add(self, agg: UserLimitsAggregate) -> None:
        await self.connection.execute(
            """
            INSERT INTO user_limits (user_id, base_limit, current_usage, total_reserved, version, updated_at)
            VALUES ($1, $2, $3, $4, 1, $5)
            """,
            str(agg.user_id.value),
            agg._base_limit.value,
            agg._current_usage.value,
            agg._total_reserved.value,
            get_current_utc_time(),
        )

        for temp in agg._temporary_limits:
            await self.connection.execute(
                """
                INSERT INTO temporary_limits (
                    id, user_id, additional_limit, expires_at,
                    granted_by, reason, is_active, created_at
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """,
                str(temp.temporary_limit_id.value),
                str(agg.user_id.value),
                temp.additional_limit.value,
                temp.time_range.end,
                str(temp.granted_by.value),
                temp.reason.value,
                temp.is_active(),  # <-- сохраняем актуальное значение из объекта
                temp.time_range.start,
            )

        for res in agg._reservations.values():
            await self.connection.execute(
                """
                INSERT INTO reservations (id, user_id, vm_id, slots, reserved_at, expires_at)
                VALUES ($1, $2, $3, $4, $5, $6)
                """,
                str(res.reservation_id),
                str(agg.user_id.value),
                str(res.vm_id.value),
                res.slots.value,
                res.created_at,
                res.expires_at,
            )

    async def _update(self, agg: UserLimitsAggregate) -> None:
        """Обновить существующий агрегат с правильным управлением версиями"""

        # Сохраняем текущую версию агрегата ДО обновления
        current_version = agg.version

        # Выполняем обновление с проверкой версии
        result = await self.connection.execute(
            """
            UPDATE user_limits
            SET base_limit = $2, current_usage = $3, total_reserved = $4, 
                version = version + 1, updated_at = $6
            WHERE user_id = $1 AND version = $5
            RETURNING version
            """,
            str(agg.user_id.value),
            agg._base_limit.value,
            agg._current_usage.value,
            agg._total_reserved.value,
            current_version,  # Используем версию, которая была при загрузке
            get_current_utc_time(),
        )

        if not result:
            raise OptimisticLockError("UserLimitsAggregate version mismatch")

        # Получаем новую версию из БД
        new_version = int(result.split()[-1]) if isinstance(result, str) else result

        # Обновляем версию в агрегате
        agg.version += 1

        # Удаляем старые временные лимиты и резервации
        await self.connection.execute(
            "DELETE FROM temporary_limits WHERE user_id = $1", str(agg.user_id.value)
        )
        await self.connection.execute(
            "DELETE FROM reservations WHERE user_id = $1", str(agg.user_id.value)
        )

        # Сохраняем новые временные лимиты
        for temp in agg._temporary_limits:
            await self.connection.execute(
                """
                INSERT INTO temporary_limits (id, user_id, additional_limit, expires_at, granted_by, reason, is_active, created_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """,
                str(temp.temporary_limit_id.value),
                str(agg.user_id.value),
                temp.additional_limit.value,
                temp.time_range.end,
                str(temp.granted_by.value),
                temp.reason.value,
                temp.is_active(),  # <-- возвращает bool, но не учитывает текущее состояние _is_active
                temp.time_range.start,
            )

        # Сохраняем новые резервации
        for res in agg._reservations.values():
            await self.connection.execute(
                """
                INSERT INTO reservations (id, user_id, vm_id, slots, reserved_at, expires_at)
                VALUES ($1, $2, $3, $4, $5, $6)
                """,
                str(res.reservation_id.value),
                str(agg.user_id.value),
                str(res.vm_id.value),
                res.slots.value,
                res.created_at,
                res.expires_at,
            )


class AsyncPgRentalRepository(AsyncRentalRepository):
    """PostgreSQL-репозиторий биллинга с полной поддержкой слотов"""

    def __init__(self, connection: asyncpg.Connection):
        super().__init__()
        self.connection = connection

    # --- RentalAggregate ---
    async def _get(self, rental_id: RentalId) -> Optional[RentalAggregate]:
        record = await self.connection.fetchrow(
            "SELECT * FROM rentals WHERE id = $1", str(rental_id.value)
        )
        if not record:
            return None

        return RentalAggregate(
            rental_id=RentalId(record["id"]),
            user_id=UserId(record["user_id"]),
            vm_id=VMId(record["vm_id"]),
            cost_per_hour=CostPerHour(record["cost_per_hour"]),
            # start_time=_to_naive_utc(record["start_time"]),
            start_time=record["start_time"],
            slots=LimitValue(record["slots"]),
        )

    async def _get_for_vm_id(self, vm_id: VMId) -> Optional[RentalAggregate]:
        record = await self.connection.fetchrow(
            "SELECT * FROM rentals WHERE vm_id = $1", str(vm_id.value)
        )
        if not record:
            return None

        return RentalAggregate(
            rental_id=RentalId(record["id"]),
            user_id=UserId(record["user_id"]),
            vm_id=VMId(record["vm_id"]),
            cost_per_hour=CostPerHour(record["cost_per_hour"]),
            # start_time=_to_naive_utc(record["start_time"]),
            start_time=record["start_time"],
            slots=LimitValue(record["slots"]),
        )

    async def _add(self, agg: RentalAggregate) -> None:
        await self.connection.execute(
            """
            INSERT INTO rentals (id, user_id, vm_id, slots, cost_per_hour, status, start_time, end_time)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """,
            str(agg.rental_id.value),
            str(agg.user_id.value),
            str(agg.vm_id.value),
            agg.slots.value,
            agg.cost_per_hour.value,
            agg.status.value,
            agg.start_time,
            agg.end_time,
        )

    async def _update(self, agg: RentalAggregate) -> None:
        await self.connection.execute(
            """
            UPDATE rentals
            SET status = $2, end_time = $3
            WHERE id = $1
            """,
            str(agg.rental_id.value),
            agg.status.value,
            agg.end_time,
        )
