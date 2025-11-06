# service_layer/messagebus.py
import logging
from typing import List, Dict, Callable, Type, Union, Any
from domain.events.base import DomainEvent
from domain.commands.base import Command
from service_layer.uow_factory import UoWFactory

# from service_layer.uow import AsyncAbstractBillingUoW

logger = logging.getLogger(__name__)

Message = Union[Command, DomainEvent]


class MessageBus:
    def __init__(
        self,
        # uow_user_limits,
        # uow_rental,
        uow_factory: UoWFactory,
        command_handlers: Dict[Type[Command], Callable],
        event_handlers: Dict[Type[DomainEvent], List[Callable]],
    ):
        # self.uow_user_limits = uow_user_limits
        # self.uow_rental = uow_rental
        self.uow_factory = uow_factory
        self.command_handlers = command_handlers
        self.event_handlers = event_handlers
        self.queue: List[Message] = []

    async def handle(self, message: Message) -> Any:
        """Основной метод для обработки сообщений"""
        self.queue = [message]
        # results = []

        while self.queue:
            uow = self.uow_factory.get_uow()
            message = self.queue.pop(0)
            if isinstance(message, DomainEvent):
                await self._handle_event(message, uow)
            elif isinstance(message, Command):
                await self._handle_command(message, uow)
            else:
                raise Exception(f"{message} was not an Event or Command")

        #     if result is not None:
        #         results.append(result)

        # return results[0] if len(results) == 1 else results

    async def _handle_event(self, event: DomainEvent, uow) -> None:
        """Обработка событий"""
        event_type = type(event)
        if event_type not in self.event_handlers.keys():
            logger.debug("No handlers registered for event %s", event_type)
            return

        for handler in self.event_handlers[event_type]:
            try:
                logger.debug("Handling event %s with handler %s", event, handler)
                await handler(
                    event,
                    uow=uow,
                )
                # Добавляем новые события в очередь
                self._collect_new_events(uow)
            except Exception:
                logger.exception("Exception handling event %s", event)
                continue

    async def _handle_command(self, command: Command, uow) -> Any:
        """Обработка команд"""
        command_type = type(command)
        if command_type not in self.command_handlers:
            raise Exception(f"No handler registered for command {command_type}")

        logger.debug("Handling command %s", command)
        try:
            handler = self.command_handlers[command_type]
            await handler(
                command,
                uow=uow,
                # uow_rental=self.uow_rental,
            )
            # Добавляем новые события в очередь
            self._collect_new_events(uow)
        except Exception as e:
            logger.exception("Exception %s handling command %s", e, command)
            raise

    def _collect_new_events(self, uow):
        """Собирает новые события из UoW и добавляет их в очередь"""
        # rental_events = list(self.uow_rental.collect_new_events())
        # user_limits_events = list(self.uow_user_limits.collect_new_events())
        # new_events = rental_events + user_limits_events
        new_events = list(uow.collect_new_events())
        exception_events = uow.collect_failed_events()
        self.queue.extend(new_events)
        if exception_events:
            self.queue.extend(exception_events)
        return new_events


# # service_layer/messagebus.py
# import logging
# from typing import List, Dict, Callable, Type, Union, Awaitable, Any
# from app.service_layer import unit_of_work
# from domain.commands import

# logger = logging.getLogger(__name__)

# Message = Union[commands.Command, events.Event]


# class AsyncMessageBus:
#     """Асинхронная шина сообщений (команды + события)."""

#     def __init__(
#         self,
#         uow_factory: Callable[[], unit_of_work.AsyncAbstractUnitOfWork],
#         command_handlers: Dict[Type[commands.Command], Callable[..., Awaitable[Any]]],
#         event_handlers: Dict[Type[events.Event], List[Callable[..., Awaitable[Any]]]],
#     ):
#         self.uow_factory = uow_factory
#         self.command_handlers = command_handlers
#         self.event_handlers = event_handlers

#     async def handle(self, message: Message):
#         """Главный входной метод для обработки команд/событий."""
#         queue = [message]
#         results = []

#         while queue:
#             msg = queue.pop(0)
#             if isinstance(msg, commands.Command):
#                 result = await self._handle_command(msg, queue)
#                 results.append(result)
#             elif isinstance(msg, events.Event):
#                 await self._handle_event(msg, queue)
#             else:
#                 raise TypeError(f"Unknown message type: {msg!r}")

#         return results

#     async def _handle_command(self, command: commands.Command, queue: List[Message]):
#         logger.debug("Handling command %s", command)
#         handler = self.command_handlers.get(type(command))
#         if not handler:
#             logger.warning("No handler found for command %s", type(command).__name__)
#             return None

#         async with self.uow_factory() as uow:
#             try:
#                 result = await handler(command, uow=uow)
#                 await uow.commit()
#                 for event in uow.collect_new_events():
#                     queue.append(event)
#                 return result
#             except Exception:
#                 logger.exception("Error handling command %s", command)
#                 await uow.rollback()
#                 raise

#     async def _handle_event(self, event: events.Event, queue: List[Message]):
#         logger.debug("Handling event %s", event)
#         handlers = self.event_handlers.get(type(event), [])
#         for handler in handlers:
#             try:
#                 # Event handler может быть асинхронным
#                 async with self.uow_factory() as uow:
#                     await handler(event, uow=uow)
#                     await uow.commit()
#                     for e in uow.collect_new_events():
#                         queue.append(e)
#             except Exception:
#                 logger.exception("Error handling event %s with %s", event, handler)
