from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
from typing import Any
import urllib.error
import urllib.request
import uuid

from app.schemas.layered_guide_knowledge import (
    GuideKnowledgeDocumentListResponse,
    GuideKnowledgeDocumentRecord,
    GuideKnowledgeDocumentUpsertPayload,
    KnowledgeCandidateRecord,
    KnowledgeDocumentParseResponse,
    StructuredSpotImportRow,
)
from app.service.db_import_executor import (
    execute_write,
    execute_write_fetch_one,
    fetch_all_rows,
    fetch_one_row,
)
from app.utils.docx_reader import extract_docx_blocks, extract_docx_paragraphs, extract_docx_tables


PROJECT_ROOT = Path(__file__).resolve().parents[3]
KNOWLEDGE_UPLOAD_DIR = PROJECT_ROOT / "data" / "uploads" / "knowledge"
MAX_GENERATED_CANDIDATES = 8
MAX_SECTION_CHARS = 900
GUIDE_SECTION_CHARS = 4200
GUIDE_LLM_CHUNK_CHARS = 6500
GUIDE_EXTRACTION_MAX_WORKERS = 3
ALLOWED_UPLOAD_SUFFIXES = {".docx", ".txt", ".md"}
CN_NUMERAL_CHARS = "一二三四五六七八九十"
DOCUMENT_SOURCE_TYPE_ALIASES = {
    "official-docx": "guide_narrative_document",
    "official_docx": "guide_narrative_document",
    "docx": "guide_narrative_document",
    "manual": "upload",
}
DOCUMENT_STATUS_ALIASES = {
    "ready": "parsed",
    "imported": "parsed",
    "active": "parsed",
    "draft": "uploaded",
    "parse_failed": "failed",
}
STRUCTURED_SPOT_HEADERS = [
    "景区名称",
    "景点ID",
    "景点名称",
    "具体位置",
    "建筑/景观参数",
    "核心功能",
    "文化内涵",
    "详细介绍",
    "游玩亮点",
    "演艺/开放信息",
    "备注",
]
SCENIC_AREA_CODE_BY_NAME = {
    "灵山胜境": "lingshan",
    "拈花湾禅意小镇": "nianhuawan",
}


@dataclass
class ParsedCandidateDraft:
    candidate_type: str
    category: str
    question: str
    answer: str
    summary: str
    source_excerpt: str
    confidence: float


@dataclass
class GuideDocumentSection:
    heading: str
    content: str
    index: int


@dataclass
class GuideExtractionLLMConfig:
    api_key: str
    base_url: str
    model: str
    timeout_seconds: float


def list_knowledge_documents(
    *,
    scenic_area_id: str | None = None,
    source_type: str | None = None,
    status: str | None = None,
    review_status: str | None = None,
    keyword: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> GuideKnowledgeDocumentListResponse:
    filters: list[str] = []
    params: list[object] = []

    if scenic_area_id:
        filters.append("scenic_area_id = %s::uuid")
        params.append(scenic_area_id)
    if source_type:
        filters.append("source_type = %s")
        params.append(source_type)
    if status:
        filters.append("status = %s")
        params.append(status)
    if review_status:
        filters.append("review_status = %s")
        params.append(review_status)
    if keyword:
        filters.append("(title ilike %s or coalesce(file_name, '') ilike %s or file_path ilike %s)")
        like_value = f"%{keyword}%"
        params.extend([like_value, like_value, like_value])

    where_clause = ""
    if filters:
        where_clause = "where " + " and ".join(filters)

    count_row = fetch_one_row(
        f"""
        select count(*)::int as total
        from public.knowledge_documents
        {where_clause}
        """,
        params,
    )
    total = 0 if count_row is None else int(count_row["total"])

    rows = fetch_all_rows(
        f"""
        select
          id,
          scenic_area_id,
          title,
          file_name,
          file_path,
          document_type,
          source_type,
          content_type,
          summary,
          status,
          review_status,
          parse_error_message,
          uploaded_by,
          uploaded_by_name,
          created_at
        from public.knowledge_documents
        {where_clause}
        order by created_at desc, title asc
        limit %s
        offset %s
        """,
        [*params, limit, offset],
    )
    return GuideKnowledgeDocumentListResponse(
        items=[GuideKnowledgeDocumentRecord(**_normalize_document_row(row)) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_knowledge_document_detail(document_id: str) -> GuideKnowledgeDocumentRecord | None:
    row = fetch_one_row(
        """
        select
          id,
          scenic_area_id,
          title,
          file_name,
          file_path,
          document_type,
          source_type,
          content_type,
          summary,
          status,
          review_status,
          parse_error_message,
          uploaded_by,
          uploaded_by_name,
          created_at
        from public.knowledge_documents
        where id = %s::uuid
        """,
        [document_id],
    )
    if row is None:
        return None
    return GuideKnowledgeDocumentRecord(**_normalize_document_row(row))


def create_knowledge_document(payload: GuideKnowledgeDocumentUpsertPayload) -> GuideKnowledgeDocumentRecord:
    row = execute_write_fetch_one(
        """
        insert into public.knowledge_documents (
          id,
          scenic_area_id,
          title,
          file_name,
          file_path,
          document_type,
          source_type,
          content_type,
          summary,
          status,
          review_status,
          parse_error_message,
          uploaded_by,
          uploaded_by_name
        )
        values (%s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        returning
          id,
          scenic_area_id,
          title,
          file_name,
          file_path,
          document_type,
          source_type,
          content_type,
          summary,
          status,
          review_status,
          parse_error_message,
          uploaded_by,
          uploaded_by_name,
          created_at
        """,
        [
            str(uuid.uuid4()),
            payload.scenic_area_id,
            payload.title,
            payload.file_name,
            payload.file_path,
            payload.document_type,
            payload.source_type,
            payload.content_type,
            payload.summary,
            payload.status,
            payload.review_status,
            payload.parse_error_message,
            payload.uploaded_by,
            payload.uploaded_by_name,
        ],
    )
    if row is None:
        raise RuntimeError("Failed to create knowledge document.")
    return GuideKnowledgeDocumentRecord(**_normalize_document_row(row))


def save_uploaded_knowledge_document(
    *,
    filename: str,
    content: bytes,
    title: str | None = None,
    scenic_area_id: str | None = None,
    source_type: str = "upload",
    summary: str | None = None,
    uploaded_by: str | None = None,
    uploaded_by_name: str | None = None,
) -> GuideKnowledgeDocumentRecord:
    safe_name = _safe_upload_filename(filename)
    suffix = Path(safe_name).suffix.lower()
    if suffix not in ALLOWED_UPLOAD_SUFFIXES:
        allowed = ", ".join(sorted(ALLOWED_UPLOAD_SUFFIXES))
        raise ValueError(f"Unsupported knowledge document type. Allowed: {allowed}")

    KNOWLEDGE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4()}-{safe_name}"
    stored_path = KNOWLEDGE_UPLOAD_DIR / stored_name
    stored_path.write_bytes(content)

    relative_path = stored_path.relative_to(PROJECT_ROOT).as_posix()
    payload = GuideKnowledgeDocumentUpsertPayload(
        scenic_area_id=scenic_area_id,
        title=(title or Path(safe_name).stem).strip(),
        file_name=safe_name,
        file_path=relative_path,
        document_type=suffix.lstrip("."),
        source_type=source_type,  # type: ignore[arg-type]
        content_type=_content_type_for_suffix(suffix),
        summary=summary,
        status="uploaded",
        review_status="not_required",
        uploaded_by=uploaded_by,
        uploaded_by_name=uploaded_by_name,
    )
    return create_knowledge_document(payload)


def update_knowledge_document(
    document_id: str,
    payload: GuideKnowledgeDocumentUpsertPayload,
) -> GuideKnowledgeDocumentRecord | None:
    row = execute_write_fetch_one(
        """
        update public.knowledge_documents
        set
          scenic_area_id = %s::uuid,
          title = %s,
          file_name = %s,
          file_path = %s,
          document_type = %s,
          source_type = %s,
          content_type = %s,
          summary = %s,
          status = %s,
          review_status = %s,
          parse_error_message = %s,
          uploaded_by = %s,
          uploaded_by_name = %s,
          updated_at = now()
        where id = %s::uuid
        returning
          id,
          scenic_area_id,
          title,
          file_name,
          file_path,
          document_type,
          source_type,
          content_type,
          summary,
          status,
          review_status,
          parse_error_message,
          uploaded_by,
          uploaded_by_name,
          created_at
        """,
        [
            payload.scenic_area_id,
            payload.title,
            payload.file_name,
            payload.file_path,
            payload.document_type,
            payload.source_type,
            payload.content_type,
            payload.summary,
            payload.status,
            payload.review_status,
            payload.parse_error_message,
            payload.uploaded_by,
            payload.uploaded_by_name,
            document_id,
        ],
    )
    if row is None:
        return None
    return GuideKnowledgeDocumentRecord(**_normalize_document_row(row))


def delete_knowledge_document(document_id: str) -> bool:
    existing = fetch_one_row(
        "select id from public.knowledge_documents where id = %s::uuid",
        [document_id],
    )
    if existing is None:
        return False
    execute_write(
        "delete from public.knowledge_documents where id = %s::uuid",
        [document_id],
    )
    return True


def _normalize_document_row(row: dict) -> dict:
    normalized = dict(row)

    for key in ("id", "scenic_area_id", "uploaded_by"):
        if normalized.get(key) is not None:
            normalized[key] = str(normalized[key])

    if normalized.get("created_at") is not None:
        normalized["created_at"] = str(normalized["created_at"])

    source_type = str(normalized.get("source_type") or "upload")
    normalized["source_type"] = DOCUMENT_SOURCE_TYPE_ALIASES.get(source_type, source_type)

    status = str(normalized.get("status") or "uploaded")
    normalized["status"] = DOCUMENT_STATUS_ALIASES.get(status, status)

    return normalized


def parse_knowledge_document_by_type(document_id: str) -> KnowledgeDocumentParseResponse | None:
    document = _fetch_document_row(document_id)
    if document is None:
        return None

    source_type = str(document.get("source_type") or "upload")
    source_type = DOCUMENT_SOURCE_TYPE_ALIASES.get(source_type, source_type)

    try:
        execute_write(
            """
            update public.knowledge_documents
            set status = 'parsing', parse_error_message = null, updated_at = now()
            where id = %s::uuid
            """,
            [document_id],
        )

        if source_type == "structured_spot_dataset":
            return _parse_structured_spot_document(document)

        return _parse_guide_narrative_document(document)
    except Exception as exc:
        execute_write(
            """
            update public.knowledge_documents
            set status = 'failed', parse_error_message = %s, updated_at = now()
            where id = %s::uuid
            """,
            [str(exc), document_id],
        )
        raise


def generate_document_candidate(document_id: str) -> KnowledgeCandidateRecord | None:
    document = _fetch_document_row(document_id)
    if document is None:
        return None

    drafts = _build_candidate_drafts(document)
    row: dict | None = None

    for draft in drafts:
        candidate_row = _upsert_generated_candidate(
            document=document,
            document_id=document_id,
            draft=draft,
        )
        if row is None:
            row = candidate_row

    execute_write(
        """
        update public.knowledge_documents
        set
          status = 'parsed',
          parse_error_message = null,
          updated_at = now()
        where id = %s::uuid
        """,
        [document_id],
    )

    if row is None:
        raise RuntimeError("Failed to generate knowledge candidate.")
    return KnowledgeCandidateRecord(**_stringify_uuid_fields(row))


def _fetch_document_row(document_id: str) -> dict | None:
    return fetch_one_row(
        """
        select
          id,
          scenic_area_id,
          title,
          file_name,
          file_path,
          document_type,
          source_type,
          content_type,
          summary,
          status,
          review_status,
          parse_error_message,
          uploaded_by,
          uploaded_by_name,
          created_at
        from public.knowledge_documents
        where id = %s::uuid
        """,
        [document_id],
    )


def _parse_structured_spot_document(document: dict) -> KnowledgeDocumentParseResponse:
    document_id = str(document["id"])
    rows = _extract_structured_spot_rows(str(document.get("file_path") or ""))
    if not rows:
        raise ValueError("未在结构化数据文件中找到景点表格，请确认表头包含景区名称、景点ID、景点名称等字段。")

    first_scenic_area_id: str | None = None
    imported_rows = 0
    parsed_spots: list[dict] = []

    for index, row in enumerate(rows, start=1):
        scenic_area_id = _upsert_scenic_area(row.scenic_area_name)
        if first_scenic_area_id is None:
            first_scenic_area_id = scenic_area_id
        _upsert_scenic_spot_row(
            scenic_area_id=scenic_area_id,
            source_document_id=document_id,
            row=row,
            sort_order=index,
        )
        parsed_spots.append(
            _build_parsed_spot_payload(
                scenic_area_id=scenic_area_id,
                source_document_id=document_id,
                row=row,
                sort_order=index,
            )
        )
        imported_rows += 1

    execute_write(
        """
        update public.knowledge_documents
        set
          scenic_area_id = %s::uuid,
          status = 'parsed',
          review_status = 'pending',
          parse_error_message = null,
          updated_at = now()
        where id = %s::uuid
        """,
        [first_scenic_area_id, document_id],
    )

    return KnowledgeDocumentParseResponse(
        document_id=document_id,
        source_type="structured_spot_dataset",
        status="parsed",
        target_sections=["spots", "review"],
        scenic_area_id=first_scenic_area_id,
        scenic_spot_rows=imported_rows,
        candidate_rows=0,
        parsed_spots=parsed_spots,
        message=f"已解析 {imported_rows} 条景点结构化数据，进入景点资产表待审核发布。",
    )


def _parse_guide_narrative_document(document: dict) -> KnowledgeDocumentParseResponse:
    document_id = str(document["id"])
    _clear_pending_candidates_for_document(document_id)
    drafts = _build_candidate_drafts(document)
    candidate_rows = 0

    for draft in drafts:
        _upsert_generated_candidate(
            document=document,
            document_id=document_id,
            draft=draft,
        )
        candidate_rows += 1

    execute_write(
        """
        update public.knowledge_documents
        set
          status = 'parsed',
          review_status = 'pending',
          parse_error_message = null,
          updated_at = now()
        where id = %s::uuid
        """,
        [document_id],
    )

    return KnowledgeDocumentParseResponse(
        document_id=document_id,
        source_type="guide_narrative_document",
        status="parsed",
        target_sections=["faq", "routes", "base", "review"],
        scenic_area_id=_string_or_none(document.get("scenic_area_id")),
        scenic_spot_rows=0,
        candidate_rows=candidate_rows,
        message=f"已从游览指南生成 {candidate_rows} 条待审核内容，进入 FAQ、路线推荐和基础信息板块。",
    )


def _clear_pending_candidates_for_document(document_id: str) -> None:
    execute_write(
        """
        delete from public.knowledge_candidates
        where document_id = %s::uuid
        """,
        [document_id],
    )


def _extract_structured_spot_rows(file_path: str) -> list[StructuredSpotImportRow]:
    resolved = _resolve_project_file(file_path)
    if resolved is None or not resolved.exists() or not resolved.is_file():
        raise ValueError("结构化数据文件不存在，请重新上传。")
    if resolved.suffix.lower() != ".docx":
        raise ValueError("结构化景点数据暂只支持 DOCX 表格文件。")

    tables = extract_docx_tables(resolved)
    all_rows: list[StructuredSpotImportRow] = []

    for table in tables:
        if not table:
            continue

        header_index = _build_structured_spot_header_index(table[0])
        if header_index is None:
            continue

        for raw_row in table[1:]:
            values = {
                field: _table_cell_value(raw_row, index)
                for field, index in header_index.items()
            }
            spot_name = values["景点名称"].strip()
            if not spot_name:
                continue
            all_rows.append(
                StructuredSpotImportRow(
                    scenic_area_name=values["景区名称"].strip() or "未命名景区",
                    spot_code=values["景点ID"].strip() or spot_name,
                    spot_name=spot_name,
                    location=values["具体位置"].strip(),
                    structure_parameters=values["建筑/景观参数"].strip(),
                    core_function=values["核心功能"].strip(),
                    cultural_meaning=values["文化内涵"].strip(),
                    detailed_description=values["详细介绍"].strip(),
                    highlights=values["游玩亮点"].strip(),
                    performance_opening_info=values["演艺/开放信息"].strip(),
                    remarks=values["备注"].strip(),
                )
            )

    return all_rows


def _build_structured_spot_header_index(header_cells: list[str]) -> dict[str, int] | None:
    normalized_to_index = {
        _normalize_table_header(cell): index
        for index, cell in enumerate(header_cells)
        if _normalize_table_header(cell)
    }
    header_index: dict[str, int] = {}

    for field_name in STRUCTURED_SPOT_HEADERS:
        normalized = _normalize_table_header(field_name)
        if normalized not in normalized_to_index:
            return None
        header_index[field_name] = normalized_to_index[normalized]

    return header_index


def _table_cell_value(row: list[str], index: int) -> str:
    if index >= len(row):
        return ""
    return row[index] or ""


def _upsert_scenic_area(name: str) -> str:
    code = SCENIC_AREA_CODE_BY_NAME.get(name, f"area-{_stable_uuid(f'scenic-area-code:{name}')[:8]}")
    scenic_area_id = _stable_uuid(f"scenic-area:{code}")
    row = execute_write_fetch_one(
        """
        insert into public.scenic_areas (
          id,
          code,
          name,
          status
        )
        values (%s::uuid, %s, %s, 'active')
        on conflict (code) do update
        set name = excluded.name, status = 'active', updated_at = now()
        returning id
        """,
        [scenic_area_id, code, name],
    )
    if row is None:
        raise RuntimeError("景区记录写入失败。")
    return str(row["id"])


def _upsert_scenic_spot_row(
    *,
    scenic_area_id: str,
    source_document_id: str,
    row: StructuredSpotImportRow,
    sort_order: int,
) -> None:
    spot_id = _stable_uuid(f"scenic-spot:{scenic_area_id}:{row.spot_code}")
    execute_write(
        """
        with updated as (
          update public.scenic_spots
          set
            name = %s,
            location = %s,
            structure_parameters = %s,
            core_function = %s,
            cultural_meaning = %s,
            detailed_description = %s,
            highlights = %s,
            performance_opening_info = %s,
            remarks = %s,
            sort_order = %s,
            status = 'draft',
            source_document_id = %s::uuid,
            updated_at = now()
          where scenic_area_id = %s::uuid
            and spot_code = %s
          returning id
        )
        insert into public.scenic_spots (
          id,
          scenic_area_id,
          spot_code,
          name,
          location,
          structure_parameters,
          core_function,
          cultural_meaning,
          detailed_description,
          highlights,
          performance_opening_info,
          remarks,
          sort_order,
          status,
          source_document_id
        )
        select %s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'draft', %s::uuid
        where not exists (select 1 from updated)
        """,
        [
            row.spot_name,
            row.location,
            row.structure_parameters,
            row.core_function,
            row.cultural_meaning,
            row.detailed_description,
            row.highlights,
            row.performance_opening_info,
            row.remarks,
            sort_order,
            source_document_id,
            scenic_area_id,
            row.spot_code,
            spot_id,
            scenic_area_id,
            row.spot_code,
            row.spot_name,
            row.location,
            row.structure_parameters,
            row.core_function,
            row.cultural_meaning,
            row.detailed_description,
            row.highlights,
            row.performance_opening_info,
            row.remarks,
            sort_order,
            source_document_id,
        ],
    )


def _build_parsed_spot_payload(
    *,
    scenic_area_id: str,
    source_document_id: str,
    row: StructuredSpotImportRow,
    sort_order: int,
) -> dict:
    return {
        "id": _stable_uuid(f"scenic-spot:{scenic_area_id}:{row.spot_code}"),
        "scenic_area_id": scenic_area_id,
        "scenic_area_name": row.scenic_area_name,
        "spot_code": row.spot_code,
        "spot_name": row.spot_name,
        "name": row.spot_name,
        "location": row.location,
        "structure_parameters": row.structure_parameters,
        "core_function": row.core_function,
        "cultural_meaning": row.cultural_meaning,
        "detailed_description": row.detailed_description,
        "highlights": row.highlights,
        "performance_opening_info": row.performance_opening_info,
        "remarks": row.remarks,
        "sort_order": sort_order,
        "status": "draft",
        "source_document_id": source_document_id,
        "alias_names": [],
    }


def _normalize_table_header(value: str) -> str:
    return value.replace(" ", "").replace("\n", "").strip()


def _stable_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"scenic-digital-human-system:{name}"))


def _string_or_none(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


def _upsert_generated_candidate(
    *,
    document: dict,
    document_id: str,
    draft: ParsedCandidateDraft,
) -> dict | None:
    existing = fetch_one_row(
        """
        select id
        from public.knowledge_candidates
        where document_id = %s::uuid
          and question = %s
        limit 1
        """,
        [document_id, draft.question],
    )

    if existing is None:
        return execute_write_fetch_one(
            """
            insert into public.knowledge_candidates (
              id,
              document_id,
              scenic_area_id,
              scenic_spot_id,
              candidate_type,
              category,
              question,
              answer,
              summary,
              source_excerpt,
              llm_confidence,
              review_status,
              review_comment,
              reviewed_by,
              reviewed_by_name,
              reviewed_at
            )
            values (%s::uuid, %s::uuid, %s::uuid, null, %s, %s, %s, %s, %s, %s, %s, 'pending', null, null, null, null)
            returning
              id,
              document_id,
              scenic_area_id,
              scenic_spot_id,
              candidate_type,
              category,
              question,
              answer,
              summary,
              source_excerpt,
              llm_confidence,
              review_status,
              review_comment,
              reviewed_by,
              reviewed_by_name,
              reviewed_at
            """,
            [
                str(uuid.uuid4()),
                document_id,
                document.get("scenic_area_id"),
                draft.candidate_type,
                draft.category,
                draft.question,
                draft.answer,
                draft.summary,
                draft.source_excerpt,
                draft.confidence,
            ],
        )

    return execute_write_fetch_one(
        """
        update public.knowledge_candidates
        set
          scenic_area_id = %s::uuid,
          candidate_type = %s,
          category = %s,
          question = %s,
          answer = %s,
          summary = %s,
          source_excerpt = %s,
          llm_confidence = %s,
          review_status = case when review_status = 'rejected' then 'pending' else review_status end,
          updated_at = now()
        where id = %s::uuid
        returning
          id,
          document_id,
          scenic_area_id,
          scenic_spot_id,
          candidate_type,
          category,
          question,
          answer,
          summary,
          source_excerpt,
          llm_confidence,
          review_status,
          review_comment,
          reviewed_by,
          reviewed_by_name,
          reviewed_at
        """,
        [
            document.get("scenic_area_id"),
            draft.candidate_type,
            draft.category,
            draft.question,
            draft.answer,
            draft.summary,
            draft.source_excerpt,
            draft.confidence,
            existing["id"],
        ],
    )


def _stringify_uuid_fields(row: dict) -> dict:
    normalized = dict(row)

    for key in (
        "id",
        "document_id",
        "scenic_area_id",
        "scenic_spot_id",
        "reviewed_by",
        "source_document_id",
        "source_candidate_id",
        "published_by",
        "knowledge_item_id",
    ):
        if normalized.get(key) is not None:
            normalized[key] = str(normalized[key])

    return normalized


def _build_candidate_drafts(document: dict) -> list[ParsedCandidateDraft]:
    organized_drafts = _build_organized_guide_candidate_drafts(document)
    if organized_drafts:
        return organized_drafts

    paragraphs = _extract_document_paragraphs(str(document.get("file_path") or ""))
    if paragraphs:
        sections = _structure_guide_document_sections(paragraphs)
        llm_drafts = _build_llm_guide_candidate_drafts(document, sections)
        rule_drafts = _build_rule_based_guide_candidate_drafts(document, sections)
        return _dedupe_candidate_drafts([*llm_drafts, *rule_drafts])

    return [_build_metadata_candidate_draft(document)]


def _build_organized_guide_candidate_drafts(document: dict) -> list[ParsedCandidateDraft]:
    resolved = _resolve_project_file(str(document.get("file_path") or ""))
    if resolved is None or not resolved.exists() or resolved.suffix.lower() != ".docx":
        return []

    blocks = extract_docx_blocks(resolved)
    sections = _parse_organized_guide_blocks(blocks)
    if not _looks_like_organized_guide(sections):
        return []

    drafts: list[ParsedCandidateDraft] = []
    for section in sections:
        section_title = section["title"]
        candidate_type = _organized_guide_candidate_type(section_title)
        category = _organized_guide_category(section_title)
        for item in section["items"]:
            title = _clean_text(item["title"]).strip()
            content = str(item.get("full_content") or "").strip()
            if not title or not content:
                continue
            question = _organized_guide_question(title, candidate_type)
            drafts.append(
                ParsedCandidateDraft(
                    candidate_type=candidate_type,
                    category=category,
                    question=question,
                    answer=content,
                    summary=_truncate_text(content, 180),
                    source_excerpt=_truncate_text(content, 600),
                    confidence=0.98,
                )
            )

    return _dedupe_candidate_drafts(drafts)


def _parse_organized_guide_blocks(blocks: list[dict]) -> list[dict]:
    sections: list[dict] = []
    current_section: dict | None = None
    current_item: dict | None = None

    def close_item() -> None:
        nonlocal current_item
        if current_section is None or current_item is None:
            current_item = None
            return
        paragraphs = current_item.get("paragraphs", [])
        tables = current_item.get("tables", [])
        section_title = str(current_section.get("title") or "")
        table_texts = [
            _table_to_natural_language(table, current_item.get("title") or "")
            for table in tables
        ]
        full_content = _format_organized_item_content(
            section_title=section_title,
            item_title=str(current_item.get("title") or ""),
            paragraphs=paragraphs,
            table_texts=table_texts,
        )
        current_item["full_content"] = full_content
        current_item["table_texts"] = table_texts
        current_section["items"].append(current_item)
        current_item = None

    def close_section() -> None:
        nonlocal current_section
        close_item()
        if current_section is not None:
            sections.append(current_section)
        current_section = None

    for block in blocks:
        block_type = block.get("type")
        if block_type == "paragraph":
            text = _clean_text(str(block.get("text") or ""))
            if not text:
                continue

            section_title = _organized_section_title(text)
            if section_title:
                close_section()
                current_section = {"title": section_title, "items": []}
                continue

            if current_section is None:
                continue

            if _is_organized_item_start(current_section["title"], text):
                close_item()
                current_item = {
                    "title": _strip_organized_item_prefix(current_section["title"], text),
                    "paragraphs": [],
                    "tables": [],
                    "tables_markdown": [],
                    "full_content": "",
                }
                continue

            if current_item is None:
                current_item = {
                    "title": text,
                    "paragraphs": [],
                    "tables": [],
                    "tables_markdown": [],
                    "full_content": "",
                }
            else:
                current_item["paragraphs"].append(text)

        elif block_type == "table" and current_section is not None:
            if current_item is None:
                current_item = {
                    "title": "表格信息",
                    "paragraphs": [],
                    "tables": [],
                    "tables_markdown": [],
                    "full_content": "",
                }
            current_item["tables"].append(block.get("rows") or [])

    close_section()
    return sections


def _looks_like_organized_guide(sections: list[dict]) -> bool:
    titles = [str(section.get("title") or "") for section in sections]
    return (
        any("常见问答" in title for title in titles)
        and any("路线" in title for title in titles)
        and any("基础信息" in title for title in titles)
    )


def _organized_section_title(text: str) -> str | None:
    normalized = text.strip()
    if len(normalized) >= 3 and normalized[0] in CN_NUMERAL_CHARS and normalized[1] == "、":
        return normalized[2:].rstrip(":：").strip()
    return None


def _is_organized_item_start(section_title: str, text: str) -> bool:
    if "路线" in section_title:
        return _starts_route_item(text)
    return _starts_digit_item(text)


def _starts_digit_item(text: str) -> bool:
    normalized = text.strip()
    if not normalized or not normalized[0].isdigit():
        return False
    index = 0
    while index < len(normalized) and normalized[index].isdigit():
        index += 1
    return index < len(normalized) and normalized[index] in ".、"


def _starts_route_item(text: str) -> bool:
    normalized = text.strip()
    if _starts_digit_item(normalized):
        index = 0
        while index < len(normalized) and normalized[index].isdigit():
            index += 1
        return "路线" in normalized[index + 1 :]
    return _starts_parenthesized_item_with_keyword(normalized, "路线")


def _strip_organized_item_prefix(section_title: str, text: str) -> str:
    normalized = text.strip()
    if normalized and normalized[0].isdigit():
        index = 0
        while index < len(normalized) and normalized[index].isdigit():
            index += 1
        if index < len(normalized) and normalized[index] in ".、":
            return normalized[index + 1 :].strip()
    if "路线" in section_title and normalized.startswith("（"):
        end_index = normalized.find("）")
        if end_index > 0:
            return normalized[end_index + 1 :].strip()
    return normalized


def _organized_guide_candidate_type(section_title: str) -> str:
    if "路线" in section_title:
        return "route"
    if "基础信息" in section_title:
        return "service"
    return "faq"


def _organized_guide_category(section_title: str) -> str:
    if "路线" in section_title:
        return "guide_route"
    if "基础信息" in section_title:
        return "base_info"
    return "faq"


def _organized_guide_question(title: str, candidate_type: str) -> str:
    cleaned = title.strip()
    if candidate_type == "route":
        return cleaned
    if candidate_type == "service":
        return cleaned
    return cleaned[2:].strip() if cleaned.startswith("问：") else cleaned


def _format_organized_item_content(
    *,
    section_title: str,
    item_title: str,
    paragraphs: list[str],
    table_texts: list[str],
) -> str:
    if "路线" in section_title:
        return _format_route_content(paragraphs)

    formatted_paragraphs = _format_paragraphs_as_readable_text(paragraphs)
    parts = [part for part in [formatted_paragraphs, *table_texts] if part.strip()]
    return "\n\n".join(parts).strip()


def _format_route_content(paragraphs: list[str]) -> str:
    sections: dict[str, list[str]] = {
        "路线规划": [],
        "讲解重点": [],
        "特色体验": [],
    }
    current_key: str | None = None
    for paragraph in paragraphs:
        text = _clean_text(paragraph).strip()
        if not text:
            continue
        heading = text.rstrip(":：")
        if heading in sections:
            current_key = heading
            continue
        if current_key is None:
            current_key = "路线规划"
        sections[current_key].append(_strip_list_marker(text))

    chunks: list[str] = []
    for key in ("路线规划", "讲解重点", "特色体验"):
        values = [value for value in sections[key] if value]
        if not values:
            continue
        if key == "路线规划":
            body = "\n".join(values)
        else:
            body = "\n".join(values)
        chunks.append(f"{key}：\n{body}")
    return "\n\n".join(chunks).strip()


def _format_paragraphs_as_readable_text(paragraphs: list[str]) -> str:
    lines: list[str] = []
    pending_heading: str | None = None

    for paragraph in paragraphs:
        text = _clean_text(paragraph).strip()
        if not text or text in {"答：", "答:"}:
            continue
        if text.startswith("答：") or text.startswith("答:"):
            text = text[2:].strip()
            if not text:
                continue
        stripped = _strip_list_marker(text)
        if _looks_like_inline_heading(text):
            if pending_heading:
                lines.append(f"{pending_heading}：")
            pending_heading = stripped.rstrip(":：")
            continue
        if pending_heading:
            lines.append(f"{pending_heading}：{stripped}")
            pending_heading = None
        else:
            lines.append(stripped)

    if pending_heading:
        lines.append(f"{pending_heading}：")

    return "\n".join(lines).strip()


def _looks_like_inline_heading(text: str) -> bool:
    stripped = _strip_list_marker(text).rstrip(":：")
    if not stripped:
        return False
    if len(stripped) > 28:
        return False
    if any(mark in stripped for mark in "，。；,;"):
        return False
    return True


def _strip_list_marker(text: str) -> str:
    normalized = text.strip()
    if not normalized:
        return ""
    parenthesized = _strip_parenthesized_prefix(normalized)
    if parenthesized != normalized:
        return parenthesized
    circled = "①②③④⑤⑥⑦⑧⑨⑩"
    if normalized[0] in circled:
        return normalized[1:].strip()
    if normalized[0] in "-•·":
        return normalized[1:].strip()
    if normalized[0].isdigit():
        index = 0
        while index < len(normalized) and normalized[index].isdigit():
            index += 1
        if index < len(normalized) and normalized[index] in ".、":
            return normalized[index + 1 :].strip()
    return normalized


def _strip_parenthesized_prefix(text: str) -> str:
    normalized = text.strip()
    if not normalized.startswith("（"):
        return normalized
    end_index = normalized.find("）")
    if not 1 <= end_index <= 4:
        return normalized
    inner = normalized[1:end_index]
    if inner.isdigit() or all(char in CN_NUMERAL_CHARS for char in inner):
        return normalized[end_index + 1 :].strip()
    return normalized


def _starts_parenthesized_item_with_keyword(text: str, keyword: str) -> bool:
    normalized = text.strip()
    if not normalized.startswith("（"):
        return False
    end_index = normalized.find("）")
    if not 1 <= end_index <= 4:
        return False
    inner = normalized[1:end_index]
    if not (inner.isdigit() or all(char in CN_NUMERAL_CHARS for char in inner)):
        return False
    return keyword in normalized[end_index + 1 :]


def _table_to_natural_language(rows: list[list[str]], item_title: str) -> str:
    if not rows:
        return ""
    subject = _extract_subject_from_title(item_title)
    lines: list[str] = []
    header = rows[0]
    if len(header) >= 2 and any(keyword in header[0] for keyword in ("项目", "票种")):
        for row in rows[1:]:
            if len(row) < 2:
                continue
            field = _clean_text(row[0]).strip()
            value = _clean_text(row[1]).strip()
            if not field or not value:
                continue
            if "票种" in header[0] and len(row) >= 3:
                price = value
                audience = _clean_text(row[2]).strip()
                lines.append(f"{field}：{price}，适用人群为{audience}。")
            else:
                lines.append(f"{subject}的{field}是：{value}")
        return "\n".join(lines).strip()

    for row in rows:
        values = [_clean_text(cell).strip() for cell in row if _clean_text(cell).strip()]
        if values:
            lines.append("：".join(values))
    return "\n".join(lines)


def _extract_subject_from_title(title: str) -> str:
    cleaned = _strip_list_marker(title).strip()
    for prefix in ("请介绍一下核心景点：", "请介绍一下景点：", "问："):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix) :]
    if "：" in cleaned:
        cleaned = cleaned.split("：", 1)[0]
    if ":" in cleaned:
        cleaned = cleaned.split(":", 1)[0]
    return cleaned.strip() or "该内容"


def _truncate_text(text: str, max_length: int) -> str:
    normalized = _clean_text(text)
    if len(normalized) <= max_length:
        return normalized
    return normalized[: max_length - 1].rstrip() + "…"


def _structure_guide_document_sections(paragraphs: list[str]) -> list[GuideDocumentSection]:
    sections: list[GuideDocumentSection] = []
    current_heading = "文档概览"
    current_body: list[str] = []

    for paragraph in paragraphs:
        if _looks_like_guide_heading(paragraph) and current_body:
            _append_guide_section(sections, current_heading, current_body)
            current_heading = paragraph.strip()
            current_body = []
        elif _looks_like_guide_heading(paragraph) and not current_body:
            current_heading = paragraph.strip()
        else:
            current_body.append(paragraph.strip())

    _append_guide_section(sections, current_heading, current_body)
    return sections


def _append_guide_section(sections: list[GuideDocumentSection], heading: str, body: list[str]) -> None:
    content = "\n".join(item for item in body if item.strip()).strip()
    if not content:
        return

    while len(content) > GUIDE_SECTION_CHARS:
        split_at = content.rfind("\n", 0, GUIDE_SECTION_CHARS)
        if split_at < GUIDE_SECTION_CHARS // 2:
            split_at = GUIDE_SECTION_CHARS
        chunk = content[:split_at].strip()
        if chunk:
            sections.append(GuideDocumentSection(heading=heading, content=chunk, index=len(sections) + 1))
        content = content[split_at:].strip()

    if content:
        sections.append(GuideDocumentSection(heading=heading, content=content, index=len(sections) + 1))


def _looks_like_guide_heading(text: str) -> bool:
    normalized = text.strip()
    if not normalized or len(normalized) > 60:
        return False
    heading_markers = (
        "一、", "二、", "三、", "四、", "五、", "六、", "七、", "八、", "九、", "十、",
        "（一）", "（二）", "（三）", "（四）", "（五）", "（六）",
        "(一)", "(二)", "(三)", "(四)", "1.", "2.", "3.", "4.", "5.", "1、", "2、", "3、",
    )
    if normalized.startswith(heading_markers):
        return True
    if normalized.endswith(("：", ":")) and len(normalized) <= 40:
        return True
    return any(keyword in normalized for keyword in ("路线", "游览指南", "景点特色", "历史文化", "基础信息")) and len(normalized) <= 36


def _build_llm_guide_candidate_drafts(
    document: dict,
    sections: list[GuideDocumentSection],
) -> list[ParsedCandidateDraft]:
    config = _load_guide_extraction_llm_config()
    if config is None or not sections:
        return []

    drafts: list[ParsedCandidateDraft] = []
    chunks = _chunk_guide_sections(sections)
    max_workers = _guide_extraction_max_workers(len(chunks))
    if max_workers <= 1:
        for chunk in chunks:
            try:
                payload = _request_guide_extraction(config, document, chunk)
            except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError):
                continue
            drafts.extend(_drafts_from_llm_payload(payload, chunk))
        return drafts

    chunk_drafts: list[tuple[int, list[ParsedCandidateDraft]]] = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_chunks = {
            executor.submit(_request_guide_extraction, config, document, chunk): (index, chunk)
            for index, chunk in enumerate(chunks)
        }
        for future in as_completed(future_chunks):
            index, chunk = future_chunks[future]
            try:
                payload = future.result()
            except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError):
                continue
            chunk_drafts.append((index, _drafts_from_llm_payload(payload, chunk)))
    for _, parsed_drafts in sorted(chunk_drafts, key=lambda item: item[0]):
        drafts.extend(parsed_drafts)

    return drafts


def _guide_extraction_max_workers(chunk_count: int) -> int:
    configured = os.getenv("GUIDE_EXTRACTION_MAX_WORKERS", "").strip()
    try:
        max_workers = int(configured) if configured else GUIDE_EXTRACTION_MAX_WORKERS
    except ValueError:
        max_workers = GUIDE_EXTRACTION_MAX_WORKERS
    return max(1, min(chunk_count, max_workers))


def _load_guide_extraction_llm_config() -> GuideExtractionLLMConfig | None:
    enabled = os.getenv("GUIDE_EXTRACTION_LLM_ENABLED", "").strip().lower()
    fallback_enabled = os.getenv("GUIDE_LLM_ENABLED", "").strip().lower()
    if enabled not in {"1", "true", "yes", "on"} and fallback_enabled not in {"1", "true", "yes", "on"}:
        return None

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None

    return GuideExtractionLLMConfig(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/"),
        model=os.getenv("GUIDE_EXTRACTION_MODEL", "").strip() or os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini",
        timeout_seconds=float(os.getenv("GUIDE_EXTRACTION_TIMEOUT_SECONDS", "").strip() or os.getenv("OPENAI_TIMEOUT_SECONDS", "60")),
    )


def _chunk_guide_sections(sections: list[GuideDocumentSection]) -> list[list[GuideDocumentSection]]:
    chunks: list[list[GuideDocumentSection]] = []
    current: list[GuideDocumentSection] = []
    current_size = 0

    for section in sections:
        size = len(section.heading) + len(section.content)
        if current and current_size + size > GUIDE_LLM_CHUNK_CHARS:
            chunks.append(current)
            current = []
            current_size = 0
        current.append(section)
        current_size += size

    if current:
        chunks.append(current)
    return chunks


def _request_guide_extraction(
    config: GuideExtractionLLMConfig,
    document: dict,
    sections: list[GuideDocumentSection],
) -> dict[str, Any]:
    payload = {
        "model": config.model,
        "messages": [
            {"role": "system", "content": _guide_extraction_system_prompt_v2()},
            {"role": "user", "content": _guide_extraction_user_prompt_v2(document, sections)},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.1,
    }
    response_payload = _post_guide_extraction_json(f"{config.base_url}/chat/completions", payload, config)
    choices = response_payload.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ValueError("Guide extraction LLM returned no choices.")
    message = choices[0].get("message", {})
    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Guide extraction LLM returned empty content.")
    return json.loads(content)


def _post_guide_extraction_json(
    url: str,
    payload: dict[str, Any],
    config: GuideExtractionLLMConfig,
) -> dict[str, Any]:
    request = urllib.request.Request(
        url=url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {config.api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=config.timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise ValueError(detail or str(exc)) from exc


def _guide_extraction_system_prompt_v2() -> str:
    return "\n".join([
        "你是景区知识库抽取助手。你的任务是从原文中提取可审核、可发布的候选知识。",
        "只能依据原文，不得编造，不得补充原文没有的信息。",
        "不要为了凑数量生成内容，但原文中每个独立有效信息点都要尽量拆成独立条目。",
        "标题/问题必须短，控制在 8 到 24 个汉字左右，不要把路线全程、长句或正文放进 question。",
        "路线全程、说明、注意事项等长文本必须放在 answer、description 或 content 字段里。",
        "输出必须是 JSON 对象，包含 faq、routes、base_info 三个数组。",
    ])


def _guide_extraction_user_prompt_v2(document: dict, sections: list[GuideDocumentSection]) -> str:
    section_text = "\n\n".join(
        f"【章节 {section.index}】{section.heading}\n{section.content}"
        for section in sections
    )
    return f"""
文档标题：{document.get("title") or "未命名文档"}

请从下面章节中抽取三类候选知识：
1. faq：游客可能会问的问题与答案。字段：question、answer、category、source_section、keywords。
2. routes：路线推荐。字段：route_name、suitable_for、spots、description、source_section、keywords。
3. base_info：基础信息，包括开放时间、门票、交通、停车、服务设施、注意事项等。字段：title、content、info_type、source_section、keywords。

要求：
- 只基于原文抽取，不要改写事实，不要编造。
- 不要设置固定数量上限，文本有多少有效信息就提取多少。
- 同一事实不要重复。
- question、route_name、title 必须是短标题，不超过 24 个汉字。
- 路线规划、长段介绍、多个景点串联内容必须放进 description/content/answer，不要放进 question。
- answer/content/description 要完整，能直接给管理员审核。
- 如果某一类没有信息，返回空数组。

原文：
{section_text}
""".strip()


def _guide_extraction_system_prompt() -> str:
    return (
        "你是景区知识库抽取助手。你的任务是从原文中提取可审核、可发布的候选知识。"
        "只能依据原文，不得编造，不得补充原文没有的信息。"
        "不要为了凑数量生成内容，但原文中每个独立有效信息点都要尽量拆成独立条目。"
        "输出必须是 JSON 对象，包含 faq、routes、base_info 三个数组。"
    )


def _guide_extraction_user_prompt(document: dict, sections: list[GuideDocumentSection]) -> str:
    section_text = "\n\n".join(
        f"【章节 {section.index}】{section.heading}\n{section.content}"
        for section in sections
    )
    return f"""
文档标题：{document.get("title") or "未命名文档"}

请从下面章节中抽取三类候选知识：
1. faq：游客可能会问的问题与答案。字段：question、answer、category、source_section、keywords。
2. routes：路线推荐。字段：route_name、suitable_for、spots、description、source_section、keywords。
3. base_info：基础信息，包括开放时间、门票、交通、停车、服务设施、注意事项等。字段：title、content、info_type、source_section、keywords。

要求：
- 只基于原文抽取，不要改写事实，不要编造。
- 不要设置固定数量上限，文本有多少有效信息就提取多少。
- 同一事实不要重复。
- answer/content/description 要完整，能直接给管理员审核。
- 如果某一类没有信息，返回空数组。

原文：
{section_text}
""".strip()


def _drafts_from_llm_payload(
    payload: dict[str, Any],
    sections: list[GuideDocumentSection],
) -> list[ParsedCandidateDraft]:
    drafts: list[ParsedCandidateDraft] = []
    source_lookup = {section.heading: section.content for section in sections}

    for item in _as_list(payload.get("faq")):
        question = _clean_text(item.get("question"))
        answer = _clean_text(item.get("answer"))
        if question and answer:
            source_section = _clean_text(item.get("source_section")) or _infer_source_heading(sections, answer)
            drafts.append(_make_candidate_draft(
                candidate_type="faq",
                category=_category_with_source("faq", source_section),
                question=question,
                answer=answer,
                source_excerpt=_source_excerpt(source_lookup, source_section, answer),
                confidence=0.9,
            ))

    for item in _as_list(payload.get("routes")):
        route_name = _clean_text(item.get("route_name"))
        description = _clean_text(item.get("description"))
        suitable_for = _clean_text(item.get("suitable_for"))
        spots = "、".join(_clean_text(spot) for spot in _as_list(item.get("spots")) if _clean_text(spot))
        if route_name and description:
            source_section = _clean_text(item.get("source_section")) or _infer_source_heading(sections, description)
            answer_parts = [description]
            if suitable_for:
                answer_parts.append(f"适合人群：{suitable_for}")
            if spots:
                answer_parts.append(f"涉及景点：{spots}")
            drafts.append(_make_candidate_draft(
                candidate_type="route",
                category=_category_with_source("route_recommendation", source_section),
                question=f"{route_name}适合怎样游览？",
                answer="\n".join(answer_parts),
                source_excerpt=_source_excerpt(source_lookup, source_section, description),
                confidence=0.9,
            ))

    for item in _as_list(payload.get("base_info")):
        title = _clean_text(item.get("title"))
        content = _clean_text(item.get("content"))
        info_type = _clean_text(item.get("info_type")) or "基础信息"
        if title and content:
            source_section = _clean_text(item.get("source_section")) or _infer_source_heading(sections, content)
            drafts.append(_make_candidate_draft(
                candidate_type="service",
                category=_category_with_source(f"basic_info_{_slugify(info_type)}", source_section),
                question=f"{title}有哪些信息？",
                answer=content,
                source_excerpt=_source_excerpt(source_lookup, source_section, content),
                confidence=0.9,
            ))

    return drafts


def _build_rule_based_guide_candidate_drafts(
    document: dict,
    sections: list[GuideDocumentSection],
) -> list[ParsedCandidateDraft]:
    title = str(document.get("title") or "未命名文档").strip()
    drafts: list[ParsedCandidateDraft] = []

    for section in sections:
        units = _split_content_units(section.content)
        if not units:
            units = [section.content]
        for unit_index, unit in enumerate(units, start=1):
            answer = _truncate(unit, MAX_SECTION_CHARS)
            if len(answer) < 12:
                continue
            candidate_type, category_prefix = _classify_guide_unit(section.heading, answer, section.index)
            question = _build_unit_question(title, section.heading, answer, section.index, unit_index, candidate_type)
            drafts.append(_make_candidate_draft(
                candidate_type=candidate_type,
                category=_category_with_source(category_prefix, f"{section.index}-{unit_index}-{section.heading}"),
                question=question,
                answer=answer,
                source_excerpt=_truncate(f"{section.heading}\n{answer}", 500),
                confidence=0.76,
            ))

    return drafts or _build_parsed_section_drafts(document, [section.heading + "\n" + section.content for section in sections])


def _classify_guide_unit(heading: str, body: str, index: int) -> tuple[str, str]:
    text = f"{heading} {body}"
    if any(keyword in text for keyword in ("路线", "游线", "行程", "推荐", "半日", "一日", "游览顺序", "适合人群")):
        return "route", "route_recommendation"
    if any(keyword in text for keyword in ("开放", "门票", "停车", "交通", "服务", "时间", "预约", "卫生间", "游客中心", "注意事项")):
        return "service", "basic_info"
    if any(keyword in text for keyword in ("常见问题", "问答", "FAQ", "怎么", "哪里", "多少", "是否", "可以")):
        return "faq", "faq"
    return ("narrative", "guide_section") if index % 3 else ("faq", "faq")


def _split_content_units(content: str) -> list[str]:
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    raw_units: list[str] = []
    for paragraph in normalized.split("\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        parts = re.split(r"(?<=[。！？；])\s*", paragraph)
        buffer = ""
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if len(buffer) + len(part) < 180:
                buffer = f"{buffer}{part}"
            else:
                if buffer:
                    raw_units.append(buffer)
                buffer = part
        if buffer:
            raw_units.append(buffer)

    units: list[str] = []
    buffer = ""
    for unit in raw_units:
        if len(unit) < 45 and len(buffer) + len(unit) < 220:
            buffer = f"{buffer}{unit}"
            continue
        if buffer:
            units.append(buffer)
            buffer = ""
        units.append(unit)
    if buffer:
        units.append(buffer)
    return units


def _make_candidate_draft(
    *,
    candidate_type: str,
    category: str,
    question: str,
    answer: str,
    source_excerpt: str,
    confidence: float,
) -> ParsedCandidateDraft:
    answer = _clean_text(answer)
    normalized_question = _normalize_candidate_question(question, answer, candidate_type)
    return ParsedCandidateDraft(
        candidate_type=candidate_type,
        category=category,
        question=normalized_question,
        answer=answer,
        summary=_truncate(answer, 200),
        source_excerpt=_truncate(_clean_text(source_excerpt), 500),
        confidence=confidence,
    )


def _normalize_candidate_question(question: str, answer: str, candidate_type: str) -> str:
    cleaned = _clean_text(question).strip("：:；;，,。 ")
    if len(cleaned) <= 42 and not _looks_like_content_sentence(cleaned):
        return _ensure_question_mark(cleaned)

    keyword = _extract_question_keyword(answer) or _extract_question_keyword(cleaned)
    if candidate_type == "route":
        if keyword and "路线" in keyword:
            return _ensure_question_mark(f"{keyword}适合怎样游览")
        return _ensure_question_mark(f"{keyword or '这条路线'}适合怎样游览")
    if candidate_type == "service":
        return _ensure_question_mark(f"{keyword or '相关服务'}有哪些信息")
    return _ensure_question_mark(f"{keyword or '这部分内容'}有哪些重点")


def _looks_like_content_sentence(text: str) -> bool:
    return len(text) > 32 and any(marker in text for marker in ("，", "；", "、", "->", "→", "：", "。"))


def _ensure_question_mark(text: str) -> str:
    text = text.strip("？?。；;：: ")
    if not text:
        return "这部分内容有哪些重点？"
    return f"{text}？"


def _build_unit_question(
    title: str,
    heading: str,
    answer: str,
    section_index: int,
    unit_index: int,
    candidate_type: str,
) -> str:
    clean_heading = heading.strip("：: ")
    if candidate_type == "route":
        return f"{clean_heading or title}中第{unit_index}条路线信息适合怎样游览？"
    if candidate_type == "service":
        return f"{clean_heading or title}中第{unit_index}条基础服务信息是什么？"
    keyword = _extract_question_keyword(answer) or clean_heading or title
    return f"{keyword}有哪些重点内容？"


def _extract_question_keyword(text: str) -> str | None:
    match = re.search(r"([\u4e00-\u9fffA-Za-z0-9]{2,18})(?:是|为|位于|包含|包括|体现|代表)", text)
    if match:
        return match.group(1)
    chunks = re.findall(r"[\u4e00-\u9fffA-Za-z0-9]{3,12}", text)
    return chunks[0] if chunks else None


def _dedupe_candidate_drafts(drafts: list[ParsedCandidateDraft]) -> list[ParsedCandidateDraft]:
    deduped: list[ParsedCandidateDraft] = []
    seen: set[str] = set()
    for draft in drafts:
        key = re.sub(r"\s+", "", f"{draft.candidate_type}:{draft.question}:{draft.answer[:80]}").lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(draft)
    return deduped


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return "、".join(_clean_text(item) for item in value if _clean_text(item))
    return " ".join(str(value).replace("\u3000", " ").split()).strip()


def _category_with_source(prefix: str, source_section: str) -> str:
    return _truncate(f"{prefix}_{_slugify(source_section or 'section')}", 80).rstrip("_")


def _slugify(value: str) -> str:
    cleaned = re.sub(r"\s+", "-", value.strip().lower())
    cleaned = re.sub(r"[^0-9a-zA-Z\u4e00-\u9fff_-]+", "-", cleaned).strip("-")
    return cleaned or "section"


def _infer_source_heading(sections: list[GuideDocumentSection], content: str) -> str:
    for section in sections:
        if content and content[:24] in section.content:
            return section.heading
    return sections[0].heading if sections else "文档"


def _source_excerpt(source_lookup: dict[str, str], source_section: str, fallback: str) -> str:
    source = source_lookup.get(source_section) or fallback
    return _truncate(source, 500)


def _extract_document_paragraphs(file_path: str) -> list[str]:
    resolved = _resolve_project_file(file_path)
    if resolved is None or not resolved.exists() or not resolved.is_file():
        return []

    suffix = resolved.suffix.lower()
    try:
        if suffix == ".docx":
            return extract_docx_paragraphs(resolved)
        if suffix in {".txt", ".md"}:
            return [
                line.strip()
                for line in resolved.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
    except (OSError, UnicodeDecodeError, KeyError):
        return []

    return []


def _resolve_project_file(file_path: str) -> Path | None:
    if not file_path.strip():
        return None

    candidate = Path(file_path)
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate

    try:
        resolved = candidate.resolve()
        resolved.relative_to(PROJECT_ROOT.resolve())
    except (OSError, ValueError):
        return None

    return resolved


def _build_parsed_section_drafts(document: dict, paragraphs: list[str]) -> list[ParsedCandidateDraft]:
    title = str(document.get("title") or "未命名文档").strip()
    sections = _split_paragraphs_into_sections(paragraphs)
    drafts: list[ParsedCandidateDraft] = []

    for index, section in enumerate(sections[:MAX_GENERATED_CANDIDATES], start=1):
        heading = section[0]
        body = " ".join(section[1:]).strip() if len(section) > 1 else section[0]
        answer = _truncate(body, MAX_SECTION_CHARS)
        candidate_type, category = _classify_section(heading, body, index)
        question = _build_section_question(title, heading, index, candidate_type)
        drafts.append(
            ParsedCandidateDraft(
                candidate_type=candidate_type,
                category=category,
                question=question,
                answer=answer,
                summary=_truncate(answer, 200),
                source_excerpt=_truncate(" ".join(section), 500),
                confidence=0.82,
            )
        )

    return drafts or [_build_metadata_candidate_draft(document)]


def _split_paragraphs_into_sections(paragraphs: list[str]) -> list[list[str]]:
    sections: list[list[str]] = []
    current: list[str] = []

    for paragraph in paragraphs:
        if _looks_like_heading(paragraph) and current:
            sections.append(current)
            current = [paragraph]
        else:
            current.append(paragraph)

        if len(" ".join(current)) >= MAX_SECTION_CHARS:
            sections.append(current)
            current = []

    if current:
        sections.append(current)

    return [section for section in sections if any(len(item) >= 8 for item in section)]


def _looks_like_heading(text: str) -> bool:
    normalized = text.strip()
    if len(normalized) > 42:
        return False
    heading_markers = ("一、", "二、", "三、", "四、", "五、", "六、", "（一）", "（二）", "（三）", "1.", "2.", "3.")
    if normalized.startswith(heading_markers):
        return True
    return normalized.endswith(("：", ":")) or ("路线" in normalized and len(normalized) <= 30)


def _classify_section(heading: str, body: str, index: int) -> tuple[str, str]:
    text = f"{heading} {body}"
    if any(keyword in text for keyword in ("路线", "游线", "行程", "推荐", "半日", "一日")):
        return "route", "route_recommendation"
    if any(keyword in text for keyword in ("开放", "门票", "停车", "交通", "服务", "时间", "预约")):
        return "service", "basic_info"
    if any(keyword in text for keyword in ("问", "答", "FAQ", "常见")):
        return "faq", "faq"
    return ("narrative", "guide_section") if index % 3 else ("faq", "faq")


def _build_section_question(title: str, heading: str, index: int, candidate_type: str) -> str:
    normalized_heading = heading.rstrip("：:").strip()
    if candidate_type == "route":
        return f"{normalized_heading or title}适合怎样游览？"
    if candidate_type == "service":
        return f"{normalized_heading or title}有哪些基础服务信息？"
    if normalized_heading and normalized_heading != title:
        return f"{normalized_heading}有哪些重点内容？"
    return f"{title}第{index}部分主要讲什么？"


def _build_metadata_candidate_draft(document: dict) -> ParsedCandidateDraft:
    summary = str(document.get("summary") or "").strip()
    title = str(document.get("title") or "未命名文档").strip()
    file_name = str(document.get("file_name") or document.get("file_path") or "").strip()
    source_excerpt = summary or f"{title}（{file_name}）"
    answer = summary or f"这份资料《{title}》已完成登记，可作为后续知识抽取和人工审核的来源。"

    return ParsedCandidateDraft(
        candidate_type="narrative",
        category="document_summary",
        question=f"{title}主要包含什么内容？",
        answer=answer,
        summary=_truncate(answer, 200),
        source_excerpt=source_excerpt,
        confidence=0.72 if summary else 0.45,
    )


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return f"{text[:limit].strip()}..."


def _safe_upload_filename(filename: str) -> str:
    raw_name = Path(filename or "knowledge-document").name.strip()
    sanitized = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff._-]+", "-", raw_name).strip(".-")
    return sanitized or "knowledge-document.txt"


def _content_type_for_suffix(suffix: str) -> str:
    mapping = {
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".txt": "text/plain",
        ".md": "text/markdown",
    }
    return mapping.get(suffix.lower(), "application/octet-stream")
