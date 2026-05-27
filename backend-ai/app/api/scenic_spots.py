from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.schemas.layered_guide_knowledge import (
    ScenicSpotDeletePayload,
    ScenicSpotDetailResponse,
    ScenicSpotListResponse,
    ScenicSpotUpsertPayload,
    StructuredSpotImportVerificationResponse,
)
from app.service.db_import_executor import (
    DatabaseImportConfigurationError,
    DatabaseImportExecutionError,
)
from app.service.scenic_spot_admin_service import (
    create_scenic_spot,
    delete_scenic_spot,
    get_scenic_spot_detail,
    list_scenic_spots,
    update_scenic_spot,
    verify_structured_spot_import,
)

router = APIRouter(prefix="/scenic-spots", tags=["scenic-spots"])


@router.get("", response_model=ScenicSpotListResponse)
async def get_scenic_spots(
    scenic_area_id: str | None = None,
    status: str | None = None,
    keyword: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    try:
        return list_scenic_spots(
            scenic_area_id=scenic_area_id,
            status=status,
            keyword=keyword,
            limit=limit,
            offset=offset,
        )
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("", response_model=ScenicSpotDetailResponse)
async def create_scenic_spot_record(payload: ScenicSpotUpsertPayload):
    try:
        return create_scenic_spot(payload)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/import/verify", response_model=StructuredSpotImportVerificationResponse)
async def verify_scenic_spot_import(
    scenic_area_id: str | None = None,
    document_id: str | None = None,
):
    try:
        return verify_structured_spot_import(
            scenic_area_id=scenic_area_id,
            document_id=document_id,
        )
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/{spot_id}", response_model=ScenicSpotDetailResponse)
async def get_scenic_spot(spot_id: str):
    try:
        detail = get_scenic_spot_detail(spot_id)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if detail is None:
        raise HTTPException(status_code=404, detail=f"Scenic spot {spot_id} was not found.")
    return detail


@router.put("/{spot_id}", response_model=ScenicSpotDetailResponse)
async def update_scenic_spot_record(spot_id: str, payload: ScenicSpotUpsertPayload):
    try:
        detail = update_scenic_spot(spot_id, payload)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if detail is None:
        raise HTTPException(status_code=404, detail=f"Scenic spot {spot_id} was not found.")
    return detail


@router.delete("/{spot_id}")
async def delete_scenic_spot_record(spot_id: str, payload: ScenicSpotDeletePayload):
    try:
        deleted = delete_scenic_spot(spot_id, payload)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if not deleted:
        raise HTTPException(status_code=404, detail=f"Scenic spot {spot_id} was not found.")
    return {"success": True, "spot_id": spot_id}
