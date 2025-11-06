from typing import List, Dict, Optional

from datetime import datetime

from uuid import uuid4

from domain.value_objects.base import (
    UserId,
    LimitValue,
    OperationReason,
    VMId,
    RentalId,
    CostPerHour,
    RentalStatus,
    ReservationId,
)

from domain.events.base import DomainEvent

from domain.events.rental import (
    RentalCreated,
    RentalCompleted,
    RentalCancelled,
    RentalFailed,
    # new events
    RentalEnded,
)

from domain.exceptions.base import (
    DomainException,
)

from utils.time import get_current_utc_time


class RentalAggregate:
    """Агрегат управления арендой VM"""

    def __init__(
        self,
        rental_id: RentalId,
        user_id: UserId,
        vm_id: VMId,
        cost_per_hour: CostPerHour,
        start_time: datetime,
        slots: LimitValue,
    ):
        self.rental_id = rental_id  # Корень агрегата
        self.user_id = user_id  # Ссылка на другой агрегат
        self.vm_id = vm_id  # Ссылка на другой агрегат
        self.cost_per_hour = cost_per_hour
        self.start_time = start_time
        self.end_time: Optional[datetime] = None
        self.status = RentalStatus.ACTIVE
        self._events: List[DomainEvent] = []
        # New attribute for method release_usage in UserLimitsAggregate
        self.slots = slots

    @classmethod
    def start_rental(
        cls,
        user_id: UserId,
        vm_id: VMId,
        cost_per_hour: CostPerHour,
        slots: LimitValue,
    ) -> "RentalAggregate":
        """Фабричный метод для начала аренды с генерацией события"""
        rental_id = RentalId(value=str(uuid4()))
        start_time = get_current_utc_time()

        rental = cls(
            rental_id=rental_id,
            user_id=user_id,
            vm_id=vm_id,
            cost_per_hour=cost_per_hour,
            start_time=start_time,
            slots=slots,
        )

        # Генерируем событие начала аренды
        rental._events.append(
            RentalCreated(
                rental_id=rental_id,
                user_id=user_id,
                vm_id=vm_id,
                cost_per_hour=cost_per_hour,
                start_time=start_time,
                slots=slots,
            )
        )

        return rental

    def complete(self, end_time: datetime) -> None:
        if end_time <= self.start_time:
            raise DomainException("End time must be after start time")

        self.end_time = end_time
        self.status = RentalStatus.COMPLETED
        total_cost = self._calculate_cost()

        self._events.append(
            RentalEnded(
                rental_id=self.rental_id,
                user_id=self.user_id,
                vm_id=self.vm_id,
                slots=self.slots,
                end_reason=OperationReason("completed"),
                end_time=end_time,
            )
        )

        self._events.append(
            RentalCompleted(
                rental_id=self.rental_id,
                user_id=self.user_id,
                vm_id=self.vm_id,
                total_cost=total_cost,
                duration_hours=(end_time - self.start_time).total_seconds() / 3600,
                # new attribute for method release_usage in UserLimitsAggregate
                slots=self.slots,
            )
        )

    def cancel(self, reason: OperationReason) -> None:
        self.end_time = get_current_utc_time()
        self.status = RentalStatus.CANCELLED

        self._events.append(
            RentalEnded(
                rental_id=self.rental_id,
                user_id=self.user_id,
                vm_id=self.vm_id,
                slots=self.slots,
                end_reason=OperationReason("completed"),
                end_time=self.end_time,
            )
        )

        self._events.append(
            RentalCancelled(
                rental_id=self.rental_id,
                user_id=self.user_id,
                vm_id=self.vm_id,
                reason=reason,
                # new attribute for method release_usage in UserLimitsAggregate
                slots=self.slots,
            )
        )

    def fail(self, reason: OperationReason) -> None:
        self.end_time = get_current_utc_time()
        self.status = RentalStatus.FAILED

        self._events.append(
            RentalEnded(
                rental_id=self.rental_id,
                user_id=self.user_id,
                vm_id=self.vm_id,
                slots=self.slots,
                end_reason=OperationReason("failed"),
                end_time=self.end_time,
            )
        )

        self._events.append(
            RentalFailed(
                rental_id=self.rental_id,
                user_id=self.user_id,
                vm_id=self.vm_id,
                reason=reason,
                # new attribute for method release_usage in UserLimitsAggregate
                slots=self.slots,
            )
        )

    def _calculate_cost(self) -> float:
        if not self.end_time:
            return 0.0

        duration_hours = (self.end_time - self.start_time).total_seconds() / 3600
        return duration_hours * self.cost_per_hour.value  # TODO MB * self.slots.value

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
