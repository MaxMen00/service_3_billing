from typing import List, Dict, Optional

from datetime import datetime

from uuid import uuid4

from domain.value_objects.base import (
    # TemporaryLimit
    TemporaryLimitId,
    UserId,
    LimitValue,
    OperationReason,
    # Reservation
    ReservationId,
    VMId,
    TimeRange,
    AdminId,
)
from domain.entities.user_limit import TemporaryLimit, Reservation

from domain.events.user_limit import (
    DomainEvent,
    UserLimitCreated,
    SlotsReserved,
    SlotsCommitted,
    SlotsReleased,
    TemporaryLimitAdded,
    TemporaryLimitRemoved,
    ReservationExpired,
    UsageReleased,
    # compensations
    ReservationCancellationFailed,
    ReservationCancelled,
)

from domain.exceptions.base import (
    DomainException,
)

from domain.exceptions.user_limit import (
    InsufficientLimitsException,
    ReservationExpiredException,
    TemporaryLimitOverlapException,
)

from utils.time import get_current_utc_time


class UserLimitsAggregate:
    """Агрегат управления лимитами пользователя"""

    def __init__(
        self, user_id: UserId, base_limit: LimitValue = LimitValue(10), version: int = 0
    ):
        self.user_id = user_id  # Корень агрегата

        self.version = version  # new: optimistic version

        # Value Objects
        self._base_limit = base_limit
        self._current_usage = LimitValue(0)
        self._total_reserved = LimitValue(0)

        # Entities
        # active reservations keyed by vm_id
        self._temporary_limits: List[TemporaryLimit] = []
        self._reservations: Dict[VMId, Reservation] = {}

        # history kept for visibility / auditing
        self._reservation_history: List[Reservation] = []

        # Events
        self._events: List[DomainEvent] = []

    @classmethod
    def create_user_limits(
        cls, user_id: UserId, base_limit: LimitValue
    ) -> "UserLimitsAggregate":
        user_limits = cls(user_id=user_id, base_limit=base_limit)
        user_limits._events.append(
            UserLimitCreated(
                user_id=user_id,
                base_limit=base_limit,
                reason=OperationReason(f"user limit {user_id} created"),
            )
        )
        return user_limits

    # Public API
    def reserve_for_vm(
        self, vm_id: VMId, slots: LimitValue, expected_version: Optional[int] = None
    ) -> None:
        """Резервирование слотов для VM перед созданием аренды"""
        # optimistic check: expected_version if provided
        if expected_version is not None and expected_version != self.version:
            raise DomainException("Version conflict on reserve_for_vm")

        # logic
        # TODO remove raise and add events for insufficient limits
        if not self._can_reserve(slots):
            raise InsufficientLimitsException("Not enough available slots")

        if vm_id in self._reservations:
            raise DomainException("Reservation for this VM already exists")

        reservation = Reservation(
            ReservationId(str(uuid4())), vm_id, slots, get_current_utc_time()
        )

        self._reservations[vm_id] = reservation
        self._total_reserved = LimitValue(self._total_reserved.value + slots.value)

        # bump version
        # self.version += 1

        self._events.append(
            SlotsReserved(
                user_id=self.user_id,
                vm_id=vm_id,
                slots=slots,
                reservation_id=reservation.reservation_id,
            )
        )

    def commit_reservation(
        self, vm_id: VMId, expected_version: Optional[int] = None
    ) -> None:
        if expected_version is not None and expected_version != self.version:
            raise DomainException("Version conflict on commit")

        reservation = self._reservations.get(vm_id)
        if not reservation:
            raise DomainException("Reservation not found")

        if reservation.is_expired():
            # mark expired instead of immediate delete
            reservation.mark_expired()
            self._reservation_history.append(reservation)
            del self._reservations[vm_id]
            # self.version += 1
            self._events.append(
                ReservationExpired(
                    user_id=self.user_id, vm_id=vm_id, slots=reservation.slots
                )
            )
            raise ReservationExpiredException("Reservation expired")

        # mark as committed (do not immediately delete from history; keep for auditing)
        reservation.mark_committed()
        self._total_reserved = LimitValue(
            self._total_reserved.value - reservation.slots.value
        )
        self._current_usage = LimitValue(
            self._current_usage.value + reservation.slots.value
        )
        # move to history
        self._reservation_history.append(reservation)
        del self._reservations[vm_id]

        # self.version += 1

        self._events.append(
            SlotsCommitted(user_id=self.user_id, vm_id=vm_id, slots=reservation.slots)
        )

    def release_reservation(
        self,
        vm_id: VMId,
        reason: OperationReason,
        expected_version: Optional[int] = None,
    ) -> None:
        if expected_version is not None and expected_version != self.version:
            raise DomainException("Version conflict on release_reservation")

        reservation = self._reservations.get(vm_id)
        if reservation and reservation.is_active():
            reservation.mark_released()
            self._current_usage = LimitValue(
                self._current_usage.value - reservation.slots.value
            )
            # move to history
            self._reservation_history.append(reservation)
            del self._reservations[vm_id]

            self._events.append(
                SlotsReleased(
                    user_id=self.user_id,
                    vm_id=vm_id,
                    slots=reservation.slots,
                    reason=reason,
                    from_reservation=True,
                )
            )
            # self.version += 1

    def add_temporary_limit(
        self,
        additional_limit: LimitValue,
        time_range: TimeRange,
        granted_user_id: AdminId,
        reason: OperationReason,
    ) -> None:
        """Добавить временный лимит пользователю, если нет пересечений с активными."""

        temporary_limit_id = TemporaryLimitId(str(uuid4()))
        temporary_limit = TemporaryLimit(
            temporary_limit_id=temporary_limit_id,
            user_id=self.user_id,
            additional_limit=additional_limit,
            time_range=time_range,
            granted_by=granted_user_id,
            reason=reason,
        )

        # фильтруем только активные лимиты (и по флагу, и по времени)
        active_limits = [limit for limit in self._temporary_limits if limit.is_active()]

        # проверяем пересечения
        for existing in active_limits:
            if existing.overlaps_with(temporary_limit):
                raise TemporaryLimitOverlapException("Temporary limits cannot overlap")

        # добавляем новый лимит
        self._temporary_limits.append(temporary_limit)

        # генерируем доменное событие
        self._events.append(
            TemporaryLimitAdded(
                user_id=self.user_id,
                temporary_limit_id=temporary_limit.temporary_limit_id,
                additional_limit=temporary_limit.additional_limit,
                expires_at=temporary_limit.time_range.end,
                granted_by=temporary_limit.granted_by,
                reason=temporary_limit.reason,
            )
        )

    def remove_temporary_limit(self, limit_id: TemporaryLimitId) -> None:
        for i, limit in enumerate(self._temporary_limits):
            if limit.temporary_limit_id == limit_id:
                limit.deactivate()
                self._events.append(
                    TemporaryLimitRemoved(
                        user_id=self.user_id, temporary_limit_id=limit_id
                    )
                )
                return
        raise DomainException("Temporary limit not found")

    def cleanup_expired(self) -> None:
        # Очистка просроченных резервирований
        expired_vms = [
            vm_id
            for vm_id, reservation in self._reservations.items()
            if reservation.is_expired()
        ]
        for vm_id in expired_vms:
            self._release_expired_reservation(vm_id)

        # Деактивация истекших временных лимитов
        for limit in self._temporary_limits:
            if not limit.is_active():
                limit.deactivate()

    def release_usage(
        self,
        vm_id: VMId,
        slots: LimitValue,
        reason: OperationReason,
        expected_version: Optional[int] = None,
    ) -> None:
        """Освобождение используемых слотов (после завершения аренды)"""
        if expected_version is not None and expected_version != self.version:
            raise DomainException("Version conflict on release_usage")

        if self._current_usage.value < slots.value:
            actual_released = min(self._current_usage.value, slots.value)
            self._current_usage = LimitValue(
                self._current_usage.value - actual_released
            )

            self._events.append(
                UsageReleased(
                    user_id=self.user_id,
                    vm_id=vm_id,
                    released_slots=LimitValue(actual_released),
                    reason=OperationReason(f"adjusted_{reason}"),
                )
            )
        else:
            self._current_usage = LimitValue(self._current_usage.value - slots.value)

            self._events.append(
                UsageReleased(
                    user_id=self.user_id,
                    vm_id=vm_id,
                    released_slots=slots,
                    reason=reason,
                )
            )

        # self.version += 1

        # compensations

    def cancel_reservation(
        self,
        vm_id: VMId,
        reason: OperationReason,
        expected_version: Optional[int] = None,
    ) -> None:
        if expected_version is not None and expected_version != self.version:
            raise DomainException("Version conflict on cancel_reservation")

        reservation = self._reservations.get(vm_id)
        if not reservation:
            # Если резервации нет, возможно она уже была использована или отменена
            raise DomainException

        if not reservation.is_active():
            # Резервация уже не активна (просрочена, использована и т.д.)
            raise DomainException

        self._total_reserved = LimitValue(
            self._total_reserved.value - reservation.slots.value
        )

        # Помечаем резервацию как отмененную и перемещаем в историю
        # reservation.mark_cancelled()
        # self._reservation_history.append(reservation)
        del self._reservations[vm_id]

        self._events.append(
            ReservationCancelled(
                user_id=self.user_id,
                vm_id=vm_id,
                slots=reservation.slots,
                reason=reason,
                reservation_id=reservation.reservation_id,
                timestamp=get_current_utc_time(),
            )
        )

    # Query methods
    @property
    def effective_limit(self) -> LimitValue:
        temp_total = sum(
            tl.additional_limit.value for tl in self.active_temporary_limits
        )
        return LimitValue(self._base_limit.value + temp_total)

    @property
    def available_slots(self) -> LimitValue:
        return LimitValue(
            self.effective_limit.value
            - self._current_usage.value
            - self._total_reserved.value
        )

    @property
    def active_temporary_limits(self) -> List[TemporaryLimit]:
        return [tl for tl in self._temporary_limits if tl.is_active()]

    def get_reservation(self, vm_id: VMId) -> Optional[Reservation]:
        return self._reservations.get(vm_id)

    # Internal methods
    def _can_reserve(self, slots: LimitValue) -> bool:
        return self.available_slots.value >= slots.value

    def _release_expired_reservation(self, vm_id: VMId) -> None:
        reservation = self._reservations[vm_id]
        reservation.mark_expired()
        self._total_reserved = LimitValue(
            self._total_reserved.value - reservation.slots.value
        )
        self._reservation_history.append(reservation)
        del self._reservations[vm_id]

        self.version += 1

        self._events.append(
            ReservationExpired(
                user_id=self.user_id, vm_id=vm_id, slots=reservation.slots
            )
        )

    # Events
    @property
    def events(self) -> List[DomainEvent]:
        return self._events.copy()

    def collect_events(self) -> List[DomainEvent]:
        """Собирает и очищает события агрегата"""
        events = self._events.copy()
        self._events.clear()
        return events

    def clear_events(self) -> None:
        self._events.clear()
