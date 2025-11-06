# service/uow.py
from abc import ABC, abstractmethod
from typing import Iterator, List, Optional
import asyncpg
from domain.events.base import DomainEvent
from adapters.repository.repository import (
    AsyncUserLimitsRepository,
    AsyncRentalRepository,
)
from adapters.repository.repository_pg import (
    AsyncPgUserLimitsRepository,
    AsyncPgRentalRepository,
)

# from service_layer.messagebus import MessageBus


class AsyncAbstractBillingUoW(ABC):
    user_limits: AsyncUserLimitsRepository
    rentals: AsyncRentalRepository

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.rollback()
        await self.close()

    @abstractmethod
    async def commit(self):
        raise NotImplementedError

    @abstractmethod
    async def rollback(self):
        raise NotImplementedError

    @abstractmethod
    async def close(self):
        raise NotImplementedError

    def collect_new_events(self) -> Iterator[DomainEvent]:
        """Собирает события из всех агрегатов"""
        # не надо пихать два репозитория, в collect_events message_bus вызываем два метода от uow
        repositories = [self.user_limits, self.rentals]

        for repo in repositories:
            # TODO временный костыль, походу пизда архитектуре
            if repo is None:
                continue  # Пропускаем None репозитории
            aggregates_to_process = list(repo.seen)

            for aggregate in aggregates_to_process:
                events = (
                    aggregate.collect_events()
                )  # Теперь это возвращает список и очищает
                for event in events:
                    yield event

    @abstractmethod
    def add_failed_event(self, event: DomainEvent) -> None:
        """Добавляет компенсирующее событие для последующей публикации."""
        raise NotImplementedError

    @abstractmethod
    def collect_failed_events(self) -> List[DomainEvent]:
        """Собирает и очищает ошибочные/компенсирующие события"""
        raise NotImplementedError


class AsyncPgBillingUoW(AsyncAbstractBillingUoW):
    """UoW для работы с биллингом (объединяет оба репозитория)"""

    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool
        self.connection: asyncpg.Connection | None = None
        self.transaction: asyncpg.transaction.Transaction | None = None
        self._committed = False
        self.user_limits: AsyncUserLimitsRepository | None = None
        self.rentals: AsyncRentalRepository | None = None
        self._events_to_publish: List[DomainEvent] = []
        self._failed_events: List[DomainEvent] = []

    async def __aenter__(self):
        self.connection = await self.pool.acquire()
        self.transaction = self.connection.transaction()
        await self.transaction.start()
        # Инициализируем оба репозитория с одним соединением
        self.user_limits = AsyncPgUserLimitsRepository(self.connection)
        self.rentals = AsyncPgRentalRepository(self.connection)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        try:
            if not self._committed:
                await self.rollback()
        finally:
            if self.connection:
                await self.pool.release(self.connection)

    async def commit(self):
        if self.transaction and not self._committed:
            await self.transaction.commit()
            self._committed = True

            # Собираем события для публикации после успешного коммита
            # self._collect_events_for_publication()

            # Публикуем события, если event_bus доступен
            # if self.event_bus and self._events_to_publish:
            #     for event in self._events_to_publish:
            #         try:
            #             await self.event_bus.handle(event)
            #         except Exception as e:
            #             # Логируем ошибку публикации, но не прерываем выполнение
            #             print(f"Failed to publish event {event}: {e}")
            #     self._events_to_publish.clear()

    async def rollback(self):
        if self.transaction and not self._committed:
            await self.transaction.rollback()
            # Очищаем события при откате
            self._events_to_publish.clear()

    async def close(self):
        if self.connection:
            await self.pool.release(self.connection)
            self.connection = None
            self.user_limits = None
            self.rentals = None

    def add_failed_event(self, event: DomainEvent) -> None:
        """Добавляет компенсирующее событие в очередь для публикации"""
        if not isinstance(event, DomainEvent):
            raise TypeError(f"Expected DomainEvent, got {type(event)}")
        self._failed_events.append(event)

    def collect_failed_events(self) -> List[DomainEvent]:
        """Собирает и очищает ошибочные/компенсирующие события"""
        events = self._failed_events.copy()
        self._failed_events.clear()
        return events

    def _collect_events_for_publication(self):
        """Собирает события из агрегатов для последующей публикации"""
        events = list(self.collect_new_events())
        self._events_to_publish.extend(events)
