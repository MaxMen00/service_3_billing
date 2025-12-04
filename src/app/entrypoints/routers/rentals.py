from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.get("/my-rentals")
async def get_my_limits(user_id: str):
    try:
        return {"rentals": "test"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
