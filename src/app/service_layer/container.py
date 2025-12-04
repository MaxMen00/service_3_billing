# service_layer/container.py
import asyncpg
from service_layer.bootstrap import create_message_bus
from service_layer.uow_factory import UoWFactory
from service_layer.messagebus import MessageBus


DB_USER = "user"
DB_PASSWORD = "postgres"
DB_NAME = "billing_service"
DB_HOST = "127.0.0.1"
DB_PORT = "5433"


class ServiceContainer:
    def __init__(self):
        self.pool = None
        self.uow_factory = None
        self.message_bus = None

    async def init(self):
        self.pool = await asyncpg.create_pool(
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            host=DB_HOST,
            port=DB_PORT,
            max_inactive_connection_lifetime=60,
            ssl=False,
        )
        self.uow_factory = UoWFactory(self.pool)
        self.message_bus = create_message_bus(self.uow_factory)
        return self


service_container = ServiceContainer()


def get_service_container() -> ServiceContainer:
    return service_container
