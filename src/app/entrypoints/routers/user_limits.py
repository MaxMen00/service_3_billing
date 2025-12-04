from fastapi import APIRouter, HTTPException

from domain.value_objects.base import UserId, LimitValue

from service_layer.container import get_service_container

from service_layer.handlers.commands import CreateUserLimitCommand

router = APIRouter()


@router.get("/my-limits")
async def get_my_limits(user_id: str):
    try:
        return {"limits": "test"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/create-limit")
async def create_new_limit(user_id: str, limit: int):
    try:
        base_limit = LimitValue(limit)
        user_id_vo = UserId(user_id)
        container = get_service_container()
        command = CreateUserLimitCommand(user_id=user_id_vo, base_limit=base_limit)
        await container.message_bus.handle(command)
        return {"User limit is being created"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # user_id = UserId("81307454-5d4e-4dc2-b432-df5f3c85ae3b")
    # base_limit = LimitValue(5)
    # message_bus = create_message_bus(uow_factory=UoW)
    # command = CreateUserLimitCommand(user_id=user_id, base_limit=base_limit)
    # await message_bus.handle(command)
