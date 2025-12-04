from fastapi import FastAPI
from contextlib import asynccontextmanager

from service_layer.container import get_service_container
from adapters.kafka.producers import get_event_publisher
from adapters.kafka.app import broker

from entrypoints.routers import rentals, reservations, user_limits


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---------- STARTUP ----------
    container = get_service_container()
    await container.init()

    publisher = await get_event_publisher()
    await publisher.initialize(broker.broker)

    # Если нужна база:
    # app.state.db_pool = await create_db_pool()

    yield

    # ---------- SHUTDOWN ----------
    # if app.state.db_pool:
    #     await app.state.db_pool.close()


app = FastAPI(title="User Service", version="1.0.0", lifespan=lifespan)

# Routers
app.include_router(rentals.router, prefix="/rentals", tags=["rentals"])
app.include_router(reservations.router, prefix="/reservations", tags=["reservations"])
app.include_router(user_limits.router, prefix="/user_limits", tags=["user_limits"])

# Kafka API endpoints (если они действительно нужны)
app.include_router(broker)
