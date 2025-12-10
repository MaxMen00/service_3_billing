# adapters/repository.py
from abc import ABC, abstractmethod
from typing import Optional, Set, List
from uuid import UUID
import asyncpg

from domain.aggregates.user_limit import UserLimitsAggregate
from domain.aggregates.rental import RentalAggregate
from domain.value_objects.base import (
    UserId,
    VMId,
    RentalId,
    UserLimitReservationsExceeded,
)


class AsyncUserLimitsRepository(ABC):
    """Абстрактный репозиторий биллинга (агрегаты лимитов и аренды)"""

    def __init__(self):
        self.seen: Set[object] = set()

    async def add(self, agg: UserLimitsAggregate) -> None:
        await self._add(agg)
        self.seen.add(agg)

    async def get(self, user_id: UserId) -> Optional[UserLimitsAggregate]:
        agg = await self._get(user_id)
        if agg:
            self.seen.add(agg)
        return agg

    async def update(self, agg: UserLimitsAggregate) -> None:
        await self._update(agg)
        self.seen.add(agg)

    # async def list_all(self, agg: UserLimitsAggregate) -> None:
    #     await self._list_all(agg)
    #     self.seen.add(agg)

    async def get_expired_reservations(
        self,
    ) -> Optional[List[UserLimitReservationsExceeded]]:
        """Получить пользователей с просроченными резервациями"""
        records = await self._get_expired_reservations()
        return records

    @abstractmethod
    async def _add(self, agg: UserLimitsAggregate) -> None:
        raise NotImplementedError

    @abstractmethod
    async def _get(self, user_id: UserId) -> Optional[UserLimitsAggregate]:
        raise NotImplementedError

    @abstractmethod
    async def _update(self, agg: UserLimitsAggregate) -> None:
        raise NotImplementedError

    # @abstractmethod
    # async def _list_all(self, agg: UserLimitsAggregate) -> None:
    #     raise NotImplementedError

    @abstractmethod
    async def _get_expired_reservations(
        self,
    ) -> Optional[List[UserLimitReservationsExceeded]]:
        raise NotImplementedError


class AsyncRentalRepository(ABC):
    """Абстрактный репозиторий биллинга (агрегаты лимитов и аренды)"""

    def __init__(self):
        self.seen: Set[object] = set()

    async def add(self, agg: RentalAggregate) -> None:
        await self._add(agg)
        self.seen.add(agg)

    async def get(self, rental_id: RentalId) -> Optional[RentalAggregate]:
        agg = await self._get(rental_id)
        if agg:
            self.seen.add(agg)
        return agg

    async def get_for_vm_id(self, vm_id: VMId) -> Optional[RentalAggregate]:
        agg = await self._get_for_vm_id(vm_id)
        if agg:
            self.seen.add(agg)
        return agg

    async def update(self, agg: RentalAggregate) -> None:
        await self._update(agg)
        self.seen.add(agg)

    # async def list_all(self, agg: RentalAggregate) -> None:
    #     await self._list_all(agg)
    #     self.seen.add(agg)

    @abstractmethod
    async def _add(self, agg: RentalAggregate) -> None:
        raise NotImplementedError

    @abstractmethod
    async def _get(self, rental_id: RentalId) -> Optional[RentalAggregate]:
        raise NotImplementedError

    @abstractmethod
    async def _update(self, agg: RentalAggregate) -> None:
        raise NotImplementedError

    @abstractmethod
    async def _get_for_vm_id(self, vm_id: VMId) -> Optional[RentalAggregate]:
        raise NotImplementedError
