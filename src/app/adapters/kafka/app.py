# src/app/adapters/kafka/app.py
import asyncio
from faststream import FastStream
from faststream.kafka.fastapi import KafkaMessage, KafkaRouter

from adapters.kafka.schemas import COMMAND_TYPES
from adapters.kafka.consumers import MESSAGE_HANDLERS
from adapters.kafka.producers import get_event_publisher

from service_layer.container import get_service_container

broker = KafkaRouter("localhost:19092")
container = get_service_container()
group_id_name = "billing_service_group"


@broker.subscriber("billing.service.commands", group_id=group_id_name)
async def handle_command_message(msg: dict, msg_obj: KafkaMessage):
    """Главный consumer для vm.service.commands"""

    key_bytes = msg_obj.raw_message.key
    key = key_bytes.decode("utf-8") if key_bytes else None

    # Определяем тип события по ключу или полю event_name
    event_name = key
    if not event_name:
        print("⚠️ Message without event_name or key — skipped.")
        return

    # Маппим тип команды в Pydantic-модель
    command_class = COMMAND_TYPES.get(event_name)
    if not command_class:
        print(f"⚠️ Unknown command type: {event_name}")
        return

    data = msg.get("data")
    if not data:
        print(f"⚠️ Invalid data: {event_name}")
        return

    try:
        command = command_class(**data)
    except Exception as e:
        print(f"❌ Failed to parse message ({event_name}): {e}")
        return

    # Получаем обработчик
    handler = MESSAGE_HANDLERS.get(event_name)
    if not handler:
        print(f"⚠️ No handler registered for: {event_name}")
        return

    print(f"📥 Received {event_name} (key={key})")

    # Получаем message bus и publisher
    message_bus = container.message_bus

    # Вызываем обработчик
    await handler(command, message_bus=message_bus)
    print(f"✅ Processed {event_name}")


async def main():
    await container.init()

    publisher = await get_event_publisher()
    await publisher.initialize(broker)

    # await app.run()  # blocking method


if __name__ == "__main__":
    asyncio.run(main())
