# src/app/infrastructure/message_bus/publishers.py
from faststream import Context, ContextRepo
from faststream.kafka import KafkaBroker
from typing import Optional

from .schemas import SlotsReservedEvent, RentalSuccesEvent, RentalFailedEvent


class EventPublisher:
    """Класс для публикации событий в Kafka"""

    def __init__(self):
        self._publisher: Optional[KafkaBroker] = None

    async def initialize(self, publisher: KafkaBroker):
        """Инициализация publisher'а"""
        self._publisher = publisher

    async def _publish(self, event, topic: str, key: bytes):
        """Базовый метод публикации"""
        if not self._publisher:
            raise RuntimeError("EventPublisher not initialized")

        try:
            await self._publisher.publish(event, topic=topic, key=key)
            print(f"Event published to {topic}: {event.__class__.__name__}")
        except Exception as e:
            print(f"Failed to publish event to {topic}: {e}")
            raise

    # Создание VM
    async def publish_slots_reserved(self, event: SlotsReservedEvent):
        await self._publish(event, "billing.service.events", b"SlotsReserved")

    async def publish_rental_created(self, event: RentalSuccesEvent):
        await self._publish(event, "billing.service.events", b"RentalCreated")

    async def publish_rental_created_failed(self, event: RentalFailedEvent):
        await self._publish(event, "billing.service.events", b"RentalCreatedFailed")

    # async def publish_vm_ready_for_creation(self, event: VmReadyForCreationEvent):
    #     await self._publish(event, "vm.service.events")

    # async def publish_vm_created(self, event: VmCreatedEvent):
    #     await self._publish(event, "vm.service.events", b"VmCreated")

    # async def publish_vm_creation_failed(self, event: VmCreationFailedEvent):
    #     await self._publish(event, "vm.service.events", b"VMCreationFailed")

    # # Удаление VM
    # async def publish_vm_deleted(self, event: VmDeletedEvent):
    #     await self._publish(event, "vm.service.events", b"VMDeleted")

    # async def publish_vm_deletion_failed(self, event: VmDeletionFailedEvent):
    #     await self._publish(event, "vm.service.events", b"VMDeletionFailed")

    # # Перезагрузка VM
    # async def publish_vm_rebooted(self, event: VmRebootedEvent):
    #     await self._publish(event, "vm.service.events", b"VMRebooted")


# Глобальный экземпляр publisher'а
event_publisher = EventPublisher()


# FastStream dependency для получения publisher'а
async def get_event_publisher() -> EventPublisher:
    return event_publisher
