# domain/services/user_limits_service.py

from typing import Optional
from datetime import datetime

from utils.time import get_current_utc_time

from domain.value_objects.base import (
    UserId,
    VMId,
    LimitValue,
    OperationReason,
    UserLimitReservationsExceeded,
    TimeRange,
    TemporaryLimitId,
    AdminId,
)
from domain.exceptions.base import DomainException
from domain.aggregates.user_limit import UserLimitsAggregate

from domain.events.user_limit import ReservationCancellationFailed
from domain.events.rental import RentalCreationFailed

from service_layer.uow import AsyncAbstractBillingUoW


class UserLimitsDomainService:
    """Доменный сервис для управления слотами и лимитами"""

    def __init__(self, uow: AsyncAbstractBillingUoW):
        self.uow = uow

    async def create_user_limits(self, user_id: UserId, base_limit: LimitValue) -> None:
        user_limits = UserLimitsAggregate.create_user_limits(
            user_id=user_id, base_limit=base_limit
        )
        async with self.uow:
            await self.uow.user_limits.add(user_limits)
            await self.uow.commit()

    async def add_temporary_limit(
        self,
        user_id: UserId,
        additional_limit: LimitValue,
        time_range: TimeRange,
        granted_user_id: AdminId,
        reason: OperationReason,
    ) -> None:
        async with self.uow:
            user_limits = await self.uow.user_limits.get(user_id)
            if not user_limits:
                return
            user_limits.add_temporary_limit(
                additional_limit=additional_limit,
                time_range=time_range,
                granted_user_id=granted_user_id,
                reason=reason,
            )
            await self.uow.user_limits.update(user_limits)
            await self.uow.commit()

    async def reserve_slots(
        self, user_id: UserId, vm_id: VMId, slots: LimitValue
    ) -> None:
        """Резервирование слотов перед созданием VM"""
        try:
            async with self.uow:
                user_limits = await self.uow.user_limits.get(user_id)
                if not user_limits:
                    user_limits = UserLimitsAggregate(user_id)

                user_limits.reserve_for_vm(vm_id, slots)
                await self.uow.user_limits.update(user_limits)
                await self.uow.commit()
        except DomainException as exc:
            event = RentalCreationFailed(
                user_id=user_id,
                vm_id=vm_id,
                reason=OperationReason(f"Domain error: {exc}"),
            )
            self.uow.add_failed_event(event)
            # raise
            return  # noqa TODO
        except Exception as exc:
            event = RentalCreationFailed(
                user_id=user_id,
                vm_id=vm_id,
                reason=OperationReason(f"Infra error: {exc}"),
            )
            self.uow.add_failed_event(event)
            # raise
            return  # noqa TODO

    async def commit_reservation(self, user_id: UserId, vm_id: VMId) -> None:
        """Подтверждение резервации после успешного создания VM"""
        try:
            async with self.uow:
                user_limits = await self.uow.user_limits.get(user_id)
                if not user_limits:
                    raise ValueError("User limits not found")

                user_limits.commit_reservation(vm_id)
                await self.uow.user_limits.update(user_limits)
                await self.uow.commit()
        except DomainException as exc:
            event = RentalCreationFailed(
                user_id=user_id,
                vm_id=vm_id,
                reason=OperationReason(f"Domain error: {exc}"),
            )
            self.uow.add_failed_event(event)
            # raise
            return  # noqa TODO

    # TODO this logic exit in user_limits_aggregate, relase this logic to EDA, rental service publish event -> user_limits_service subscribe event
    async def release_slots(
        self, user_id: UserId, vm_id: VMId, reason: OperationReason
    ) -> None:
        """Освобождение слотов после удаления/завершения аренды"""
        async with self.uow:
            user_limits = await self.uow.user_limits.get(user_id)
            if not user_limits:
                return

            # освобождаем использование
            reservation = user_limits.get_reservation(vm_id)
            if reservation:
                user_limits.release_reservation(vm_id, reason)
            else:
                user_limits.release_usage(vm_id, LimitValue(1), reason)

            await self.uow.user_limits.update(user_limits)
            await self.uow.commit()

    async def release_usage(
        self, user_id: UserId, vm_id: VMId, slots: LimitValue, reason: OperationReason
    ) -> None:
        """Освобождение использования слотов после удаления/завершения аренды без резервации"""
        async with self.uow:
            user_limits = await self.uow.user_limits.get(user_id)
            if not user_limits:
                # TODO call exception?
                return

            user_limits.release_usage(vm_id, slots, reason)

            await self.uow.user_limits.update(user_limits)
            await self.uow.commit()

    # TODO N+1 problem
    async def cleanup_expired_reservations(self) -> None:
        """Освобождение просроченных резерваций на уровне БД"""
        async with self.uow:
            # Получаем ID пользователей с просроченными резервациями
            expired_records = await self.uow.user_limits.get_expired_reservations()

            for record in expired_records:
                user_id = UserId(record.UserId)
                vm_id = VMId(record.VMId)
                user_limits = await self.uow.user_limits.get(user_id)
                if user_limits:
                    # Освобождаем слоты и генерируем события
                    user_limits.release_reservation(
                        vm_id=vm_id, reason=OperationReason(value="expired")
                    )
                    await self.uow.user_limits.update(user_limits)

            await self.uow.commit()

    async def cancel_reservation(
        self, user_id: UserId, vm_id: VMId, reason: OperationReason
    ) -> None:
        """Отмена резервации при ошибке создания аренды (компенсирующее действие)"""
        try:
            async with self.uow:
                user_limits = await self.uow.user_limits.get(user_id)
                if not user_limits:
                    # Логируем, что не нашли лимитов пользователя для отмены
                    # Это может быть нормальной ситуацией, если лимиты были удалены
                    raise Exception

                user_limits.cancel_reservation(vm_id, reason)
                await self.uow.user_limits.update(
                    user_limits
                )  # Используем save вместо update
                await self.uow.commit()
        except DomainException as exc:
            event = ReservationCancellationFailed(
                user_id=user_id,
                vm_id=vm_id,
                reason=OperationReason(f"reservation canceled dommain error:{exc}"),
                timestamp=get_current_utc_time(),
            )
            self.uow.add_failed_event(event)
            return
        except Exception as exc:
            event = ReservationCancellationFailed(
                user_id=user_id,
                vm_id=vm_id,
                reason=OperationReason(f"reservation canceled  INFRA ERROR:{exc}"),
                timestamp=get_current_utc_time(),
            )
