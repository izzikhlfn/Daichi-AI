from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.provider_manager import (
    get_provider_status,
    get_provider_fallback_order,
    get_active_provider_id,
    set_active_provider,
)

router = APIRouter(
    prefix="/api/providers",
    tags=["Providers"]
)


@router.get("/status")
async def provider_status():
    providers = get_provider_status()
    fallback_order = get_provider_fallback_order()

    return {
        "success": True,
        "providers": providers,
        "active_provider": get_active_provider_id(),
        "fallback_order": [
            provider["id"]
            for provider in fallback_order
        ],
        "active_count": len(fallback_order)
    }


@router.get("/stats")
async def provider_stats():
    from app.database import get_provider_stats

    return {
        "success": True,
        "stats": get_provider_stats()
    }



class ActiveProviderRequest(BaseModel):
    provider_id: str


@router.post("/active")
async def change_active_provider(request: ActiveProviderRequest):
    try:
        selected = set_active_provider(request.provider_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return {
        "success": True,
        "active_provider": selected
    }
