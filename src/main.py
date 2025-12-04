import uvicorn

if __name__ == "__main__":
    uvicorn.run("entrypoints.fastapi_app:app", host="127.0.0.1", port=8030, reload=True)


# import uvicorn

# from service_layer.container import ServiceContainer
# from adapters.kafka.producers import get_event_publisher
# from adapters.kafka.app import broker

# from entrypoints.fastapi_app import app as fastapi_app

# container = ServiceContainer()


# async def main():
#     await container.init()
#     publisher = await get_event_publisher()
#     await publisher.initialize(broker)


# if __name__ == "__main__":
#     uvicorn.run(fastapi_app, host="127.0.0.1", port=8030)
