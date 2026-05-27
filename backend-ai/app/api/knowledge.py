from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, StringConstraints

from app.schemas.guide import GuideAnswerResponse
from app.schemas.layered_guide_knowledge import (
    GuideKnowledgeDocumentListResponse,
    GuideKnowledgeDocumentRecord,
    GuideKnowledgeDocumentUpsertPayload,
    KnowledgeCandidateListResponse,
    KnowledgeCandidateBulkPublishPayload,
    KnowledgeCandidateBulkPublishResponse,
    KnowledgeCandidateRecord,
    KnowledgeCandidateReviewPayload,
    KnowledgeDocumentParseResponse,
    KnowledgeItemChunkListResponse,
    KnowledgeItemOfflinePayload,
    KnowledgeItemListResponse,
    KnowledgeItemPublishPayload,
    KnowledgeItemRecord,
    KnowledgeItemUpdatePayload,
    StructuredSpotImportPreview,
)
from app.service.guide_response_service import build_guide_answer_response
from app.service.knowledge_document_admin_service import (
    create_knowledge_document,
    delete_knowledge_document,
    get_knowledge_document_detail,
    list_knowledge_documents,
    parse_knowledge_document_by_type,
    save_uploaded_knowledge_document,
    update_knowledge_document,
)
from app.service.knowledge_import_service import (
    build_knowledge_bundle,
    write_bundle_artifacts,
)
from app.service.knowledge_workflow_service import (
    delete_knowledge_item,
    list_knowledge_candidates,
    list_knowledge_item_chunks,
    list_knowledge_items,
    offline_knowledge_item,
    publish_knowledge_candidate,
    review_knowledge_candidate,
    sync_knowledge_item_chunks,
    update_knowledge_item,
)
from app.service.rag_service import answer_scenic_question, load_knowledge_bundle
from app.service.db_import_executor import (
    DatabaseImportConfigurationError,
    DatabaseImportExecutionError,
)
from app.service.structured_spot_import_service import (
    build_structured_spot_import_artifacts,
    execute_structured_spot_import,
    preview_structured_spot_import,
)

router = APIRouter(prefix="/knowledge", tags=["knowledge"])

NormalizedMessage = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
]


class KnowledgeAnswerRequest(BaseModel):
    message: NormalizedMessage
    response_language: str | None = None


@router.get("/documents", response_model=GuideKnowledgeDocumentListResponse)
async def get_knowledge_documents(
    scenic_area_id: str | None = None,
    source_type: str | None = None,
    status: str | None = None,
    review_status: str | None = None,
    keyword: str | None = None,
    limit: int = Query(default=20, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    try:
        return list_knowledge_documents(
            scenic_area_id=scenic_area_id,
            source_type=source_type,
            status=status,
            review_status=review_status,
            keyword=keyword,
            limit=limit,
            offset=offset,
        )
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/documents", response_model=GuideKnowledgeDocumentRecord)
async def create_knowledge_document_record(payload: GuideKnowledgeDocumentUpsertPayload):
    try:
        return create_knowledge_document(payload)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/documents/upload", response_model=GuideKnowledgeDocumentRecord)
async def upload_knowledge_document_record(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    scenic_area_id: str | None = Form(default=None),
    source_type: str = Form(default="upload"),
    summary: str | None = Form(default=None),
    uploaded_by: str | None = Form(default=None),
    uploaded_by_name: str | None = Form(default=None),
):
    try:
        content = await file.read()
        return save_uploaded_knowledge_document(
            filename=file.filename or "knowledge-document",
            content=content,
            title=title,
            scenic_area_id=scenic_area_id,
            source_type=source_type,
            summary=summary,
            uploaded_by=uploaded_by,
            uploaded_by_name=uploaded_by_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/documents/{document_id}", response_model=GuideKnowledgeDocumentRecord)
async def get_knowledge_document(document_id: str):
    try:
        detail = get_knowledge_document_detail(document_id)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if detail is None:
        raise HTTPException(status_code=404, detail=f"Knowledge document {document_id} was not found.")
    return detail


@router.put("/documents/{document_id}", response_model=GuideKnowledgeDocumentRecord)
async def update_knowledge_document_record(document_id: str, payload: GuideKnowledgeDocumentUpsertPayload):
    try:
        detail = update_knowledge_document(document_id, payload)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if detail is None:
        raise HTTPException(status_code=404, detail=f"Knowledge document {document_id} was not found.")
    return detail


@router.delete("/documents/{document_id}")
async def delete_knowledge_document_record(document_id: str):
    try:
        deleted = delete_knowledge_document(document_id)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if not deleted:
        raise HTTPException(status_code=404, detail=f"Knowledge document {document_id} was not found.")
    return {"success": True, "document_id": document_id}


@router.post("/documents/{document_id}/parse", response_model=KnowledgeDocumentParseResponse)
async def parse_knowledge_document(document_id: str):
    try:
        result = parse_knowledge_document_by_type(document_id)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if result is None:
        raise HTTPException(status_code=404, detail=f"Knowledge document {document_id} was not found.")
    return result


@router.get("/candidates", response_model=KnowledgeCandidateListResponse)
async def get_knowledge_candidates(
    review_status: str | None = None,
    candidate_type: str | None = None,
    document_id: str | None = None,
    scenic_area_id: str | None = None,
    limit: int = Query(default=20, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    try:
        return list_knowledge_candidates(
            review_status=review_status,
            candidate_type=candidate_type,
            document_id=document_id,
            scenic_area_id=scenic_area_id,
            limit=limit,
            offset=offset,
        )
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.put("/candidates/{candidate_id}/review", response_model=KnowledgeCandidateRecord)
async def review_candidate(candidate_id: str, payload: KnowledgeCandidateReviewPayload):
    try:
        candidate = review_knowledge_candidate(candidate_id, payload)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if candidate is None:
        raise HTTPException(status_code=404, detail=f"Knowledge candidate {candidate_id} was not found.")
    return candidate


@router.get("/items", response_model=KnowledgeItemListResponse)
async def get_knowledge_items(
    status: str | None = None,
    item_type: str | None = None,
    scenic_area_id: str | None = None,
    scenic_spot_id: str | None = None,
    limit: int = Query(default=20, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    try:
        return list_knowledge_items(
            status=status,
            item_type=item_type,
            scenic_area_id=scenic_area_id,
            scenic_spot_id=scenic_spot_id,
            limit=limit,
            offset=offset,
        )
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/candidates/{candidate_id}/publish", response_model=KnowledgeItemRecord)
async def publish_candidate(candidate_id: str, payload: KnowledgeItemPublishPayload):
    try:
        item = publish_knowledge_candidate(candidate_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if item is None:
        raise HTTPException(status_code=404, detail=f"Knowledge candidate {candidate_id} was not found.")
    return item


@router.post("/candidates/bulk-publish", response_model=KnowledgeCandidateBulkPublishResponse)
async def bulk_publish_candidates(payload: KnowledgeCandidateBulkPublishPayload):
    published_items: list[KnowledgeItemRecord] = []
    errors: list[str] = []

    for item_payload in payload.items:
        candidate_id = item_payload.candidate_id
        try:
            item = publish_knowledge_candidate(
                candidate_id,
                KnowledgeItemPublishPayload(**item_payload.model_dump(exclude={"candidate_id"})),
            )
            if item is None:
                errors.append(f"Knowledge candidate {candidate_id} was not found.")
                continue
            published_items.append(item)
        except ValueError as exc:
            errors.append(f"{candidate_id}: {exc}")
        except DatabaseImportConfigurationError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except DatabaseImportExecutionError as exc:
            errors.append(f"{candidate_id}: {exc}")

    return KnowledgeCandidateBulkPublishResponse(
        success=len(errors) == 0,
        published_count=len(published_items),
        failed_count=len(errors),
        items=published_items,
        errors=errors,
    )


@router.put("/items/{item_id}", response_model=KnowledgeItemRecord)
async def update_item(item_id: str, payload: KnowledgeItemUpdatePayload):
    try:
        item = update_knowledge_item(item_id, payload)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if item is None:
        raise HTTPException(status_code=404, detail=f"Knowledge item {item_id} was not found.")
    return item


@router.post("/items/{item_id}/offline", response_model=KnowledgeItemRecord)
async def offline_item(item_id: str, payload: KnowledgeItemOfflinePayload):
    try:
        item = offline_knowledge_item(item_id, payload)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if item is None:
        raise HTTPException(status_code=404, detail=f"Knowledge item {item_id} was not found.")
    return item


@router.delete("/items/{item_id}")
async def delete_item(item_id: str):
    try:
        deleted = delete_knowledge_item(item_id)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if not deleted:
        raise HTTPException(status_code=404, detail=f"Knowledge item {item_id} was not found.")
    return {"success": True, "item_id": item_id}


@router.get("/items/{item_id}/chunks", response_model=KnowledgeItemChunkListResponse)
async def get_item_chunks(item_id: str):
    try:
        return list_knowledge_item_chunks(item_id)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/items/{item_id}/chunks/sync", response_model=KnowledgeItemChunkListResponse)
async def sync_item_chunks(item_id: str):
    try:
        return sync_knowledge_item_chunks(item_id)
    except DatabaseImportConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except DatabaseImportExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/structured-spots/preview", response_model=StructuredSpotImportPreview)
async def preview_structured_spot_dataset():
    return preview_structured_spot_import()


@router.post("/structured-spots/import/build")
async def build_structured_spot_import():
    preview, preview_output, sql_output = build_structured_spot_import_artifacts()
    return {
        "document_id": preview.document_id,
        "scenic_area_id": preview.scenic_area_id,
        "rows": preview.total,
        "preview_output": str(preview_output),
        "sql_output": str(sql_output),
    }


@router.post("/structured-spots/import/execute")
async def execute_structured_spot_dataset_import():
    try:
        preview, preview_output, sql_output, result = execute_structured_spot_import()
    except DatabaseImportConfigurationError as exc:
        return {
            "success": False,
            "error": "database_not_configured",
            "message": str(exc),
        }
    except DatabaseImportExecutionError as exc:
        return {
            "success": False,
            "error": "import_execution_failed",
            "message": str(exc),
        }

    return {
        "success": result.executed,
        "document_id": preview.document_id,
        "scenic_area_id": preview.scenic_area_id,
        "rows": result.rows,
        "preview_output": str(preview_output),
        "sql_output": str(sql_output),
    }


@router.get("/import/preview")
async def preview_knowledge_import():
    bundle = build_knowledge_bundle()
    return {
        "generated_at": bundle.generated_at,
        "source_files": bundle.source_files,
        "documents": len(bundle.documents),
        "scenic_spot_records": len(bundle.scenic_spot_records),
        "guide_sections": len(bundle.guide_sections),
        "knowledge_chunks": len(bundle.knowledge_chunks),
        "faq_items": len(bundle.faq_items),
        "unmatched_spot_names": bundle.unmatched_spot_names,
    }


@router.post("/import/build")
async def build_knowledge_import_bundle():
    bundle = build_knowledge_bundle()
    json_output, sql_output = write_bundle_artifacts(bundle)
    return {
        "generated_at": bundle.generated_at,
        "json_output": str(json_output),
        "sql_output": str(sql_output),
        "documents": len(bundle.documents),
        "knowledge_chunks": len(bundle.knowledge_chunks),
        "faq_items": len(bundle.faq_items),
    }


@router.post("/answer", response_model=GuideAnswerResponse)
async def answer_knowledge_question(payload: KnowledgeAnswerRequest):
    result = answer_scenic_question(payload.message, response_language=payload.response_language)
    bundle = load_knowledge_bundle()
    return build_guide_answer_response(payload.message, result, bundle)
