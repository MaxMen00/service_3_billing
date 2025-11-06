import asyncpg

from contextlib import asynccontextmanager
from typing import AsyncGenerator


from service_layer.uow import AsyncPgBillingUoW


# service/uow_factory.py
class UoWFactory:
    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool

    def get_uow(self):
        return AsyncPgBillingUoW(self.pool)
