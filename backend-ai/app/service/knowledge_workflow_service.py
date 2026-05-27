from __future__ import annotations

from datetime import date, datetime
import uuid

from app.schemas.layered_guide_knowledge import (
    KnowledgeCandidateListItem,
    KnowledgeCandidateListResponse,
    KnowledgeCandidateRecord,
    KnowledgeCandidateReviewPayload,
    KnowledgeItemChunkListResponse,
    KnowledgeItemChunkRecord,
    KnowledgeItemListItem,
    KnowledgeItemListResponse,
    KnowledgeItemOfflinePayload,
    KnowledgeItemPublishPayload,
    KnowledgeItemRecord,
    KnowledgeItemUpdatePayload,
)
from app.service.db_import_executor import (
    execute_write,
    execute_write_fetch_one,
    fetch_all_rows,
    fetch_one_row,
)


def list_knowledge_candidates(
    *,
    review_status: str | None = None,
    candidate_type: str | None = None,
    document_id: str | None = None,
    scenic_area_id: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> KnowledgeCandidateListResponse:
    filters: list[str] = []
    params: list[object] = []

    if review_status:
        filters.append("review_status = %s")
        params.append(review_status)
    if candidate_type:
        filters.append("candidate_type = %s")
        params.append(candidate_type)
    if document_id:
        filters.append("document_id = %s::uuid")
        params.append(document_id)
    if scenic_area_id:
        filters.append("scenic_area_id = %s::uuid")
        params.append(scenic_area_id)

    where_clause = ""
    if filters:
        where_clause = "where " + " and ".join(filters)

    count_row = fetch_one_row(
        f"""
        select count(*)::int as total
        from public.knowledge_candidates
        {where_clause}
        """,
        params,
    )
    total = 0 if count_row is None else int(count_row["total"])

    rows = fetch_all_rows(
        f"""
        select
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
        from public.knowledge_candidates
        {where_clause}
        order by reviewed_at desc nulls last, created_at desc
        limit %s
        offset %s
        """,
        [*params, limit, offset],
    )
    return KnowledgeCandidateListResponse(
        items=[KnowledgeCandidateListItem(**_normalize_db_row(row)) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def review_knowledge_candidate(
    candidate_id: str,
    payload: KnowledgeCandidateReviewPayload,
) -> KnowledgeCandidateRecord | None:
    row = execute_write_fetch_one(
        """
        update public.knowledge_candidates
        set
          review_status = %s,
          question = coalesce(%s, question),
          answer = coalesce(%s, answer),
          category = coalesce(%s, category),
          scenic_spot_id = coalesce(%s::uuid, scenic_spot_id),
          review_comment = %s,
          reviewed_by = %s,
          reviewed_by_name = %s,
          reviewed_at = now()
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
            payload.review_status,
            payload.question,
            payload.answer,
            payload.category,
            payload.scenic_spot_id,
            payload.review_comment,
            payload.reviewed_by,
            payload.reviewed_by_name,
            candidate_id,
        ],
    )
    if row is None:
        return None
    return KnowledgeCandidateRecord(**_normalize_db_row(row))


def list_knowledge_items(
    *,
    status: str | None = None,
    item_type: str | None = None,
    scenic_area_id: str | None = None,
    scenic_spot_id: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> KnowledgeItemListResponse:
    filters: list[str] = []
    params: list[object] = []

    if status:
        filters.append("status = %s")
        params.append(status)
    if item_type:
        filters.append("item_type = %s")
        params.append(item_type)
    if scenic_area_id:
        filters.append("scenic_area_id = %s::uuid")
        params.append(scenic_area_id)
    if scenic_spot_id:
        filters.append("scenic_spot_id = %s::uuid")
        params.append(scenic_spot_id)

    where_clause = ""
    if filters:
        where_clause = "where " + " and ".join(filters)

    count_row = fetch_one_row(
        f"""
        select count(*)::int as total
        from public.knowledge_items
        {where_clause}
        """,
        params,
    )
    total = 0 if count_row is None else int(count_row["total"])

    rows = fetch_all_rows(
        f"""
        select
          id,
          source_document_id,
          source_candidate_id,
          scenic_area_id,
          scenic_spot_id,
          item_type,
          category,
          question,
          answer,
          keywords,
          priority,
          status,
          published_at,
          published_by
        from public.knowledge_items
        {where_clause}
        order by priority desc, published_at desc nulls last, created_at desc
        limit %s
        offset %s
        """,
        [*params, limit, offset],
    )
    return KnowledgeItemListResponse(
        items=[KnowledgeItemListItem(**_normalize_db_row(row)) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def publish_knowledge_candidate(
    candidate_id: str,
    payload: KnowledgeItemPublishPayload,
) -> KnowledgeItemRecord | None:
    candidate = fetch_one_row(
        """
        select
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
        from public.knowledge_candidates
        where id = %s::uuid
        """,
        [candidate_id],
    )
    if candidate is None:
        return None

    existing_items = fetch_all_rows(
        """
        select id
        from public.knowledge_items
        where source_candidate_id = %s::uuid
        order by updated_at desc nulls last, published_at desc nulls last
        """,
        [candidate_id],
    )
    existing_item = existing_items[0] if existing_items else None

    if existing_item is not None and not payload.overwrite_existing:
        raise ValueError("Knowledge candidate has already been published.")

    answer = payload.answer or candidate.get("answer")
    if not answer:
        raise ValueError("Knowledge item answer is required for publish.")

    question = payload.question if payload.question is not None else candidate.get("question")
    category = payload.category if payload.category is not None else candidate.get("category")
    scenic_area_id = payload.scenic_area_id or candidate.get("scenic_area_id")
    scenic_spot_id = payload.scenic_spot_id or candidate.get("scenic_spot_id")
    item_type = payload.item_type or _map_candidate_type_to_item_type(str(candidate["candidate_type"]))
    keywords = payload.keywords

    if existing_item is None:
        row = execute_write_fetch_one(
            """
            insert into public.knowledge_items (
              id,
              source_document_id,
              source_candidate_id,
              scenic_area_id,
              scenic_spot_id,
              item_type,
              category,
              question,
              answer,
              keywords,
              priority,
              status,
              published_at,
              published_by
            )
            values (%s::uuid, %s::uuid, %s::uuid, %s::uuid, %s::uuid, %s, %s, %s, %s, %s::text[], %s, %s, now(), %s)
            returning
              id,
              source_document_id,
              source_candidate_id,
              scenic_area_id,
              scenic_spot_id,
              item_type,
              category,
              question,
              answer,
              keywords,
              priority,
              status,
              published_at,
              published_by
            """,
            [
                str(uuid.uuid4()),
                candidate["document_id"],
                candidate_id,
                scenic_area_id,
                scenic_spot_id,
                item_type,
                category,
                question,
                answer,
                keywords,
                payload.priority,
                payload.status,
                payload.published_by,
            ],
        )
    else:
        duplicate_item_ids = [str(item["id"]) for item in existing_items[1:]]
        if duplicate_item_ids:
            execute_write(
                """
                delete from public.knowledge_item_chunks
                where knowledge_item_id = any(%s::uuid[])
                """,
                [duplicate_item_ids],
            )
            execute_write(
                """
                delete from public.knowledge_items
                where id = any(%s::uuid[])
                """,
                [duplicate_item_ids],
            )
        row = execute_write_fetch_one(
            """
            update public.knowledge_items
            set
              source_document_id = %s::uuid,
              scenic_area_id = %s::uuid,
              scenic_spot_id = %s::uuid,
              item_type = %s,
              category = %s,
              question = %s,
              answer = %s,
              keywords = %s::text[],
              priority = %s,
              status = %s,
              published_at = now(),
              published_by = %s,
              updated_at = now()
            where id = %s::uuid
            returning
              id,
              source_document_id,
              source_candidate_id,
              scenic_area_id,
              scenic_spot_id,
              item_type,
              category,
              question,
              answer,
              keywords,
              priority,
              status,
              published_at,
              published_by
            """,
            [
                candidate["document_id"],
                scenic_area_id,
                scenic_spot_id,
                item_type,
                category,
                question,
                answer,
                keywords,
                payload.priority,
                payload.status,
                payload.published_by,
                existing_item["id"],
            ],
        )

    if row is None:
        raise RuntimeError("Failed to publish knowledge item.")

    execute_write(
        """
        update public.knowledge_candidates
        set
          review_status = 'approved',
          reviewed_at = coalesce(reviewed_at, now()),
          reviewed_by = coalesce(reviewed_by, %s),
          reviewed_by_name = coalesce(reviewed_by_name, %s)
        where id = %s::uuid
        """,
        [payload.published_by, payload.published_by, candidate_id],
    )
    item = KnowledgeItemRecord(**_normalize_db_row(row))
    sync_knowledge_item_chunks(item.id)
    return item


def update_knowledge_item(
    item_id: str,
    payload: KnowledgeItemUpdatePayload,
) -> KnowledgeItemRecord | None:
    row = execute_write_fetch_one(
        """
        update public.knowledge_items
        set
          scenic_area_id = %s::uuid,
          scenic_spot_id = %s::uuid,
          item_type = %s,
          category = %s,
          question = %s,
          answer = %s,
          keywords = %s::text[],
          priority = %s,
          status = %s,
          published_at = case when %s = 'published' then now() else published_at end,
          published_by = %s,
          updated_at = now()
        where id = %s::uuid
        returning
          id,
          source_document_id,
          source_candidate_id,
          scenic_area_id,
          scenic_spot_id,
          item_type,
          category,
          question,
          answer,
          keywords,
          priority,
          status,
          published_at,
          published_by
        """,
        [
            payload.scenic_area_id,
            payload.scenic_spot_id,
            payload.item_type,
            payload.category,
            payload.question,
            payload.answer,
            payload.keywords,
            payload.priority,
            payload.status,
            payload.status,
            payload.published_by,
            item_id,
        ],
    )
    if row is None:
        return None
    item = KnowledgeItemRecord(**_normalize_db_row(row))
    sync_knowledge_item_chunks(item.id)
    return item


def offline_knowledge_item(
    item_id: str,
    payload: KnowledgeItemOfflinePayload,
) -> KnowledgeItemRecord | None:
    row = execute_write_fetch_one(
        """
        update public.knowledge_items
        set
          status = %s,
          published_by = coalesce(%s, published_by),
          updated_at = now()
        where id = %s::uuid
        returning
          id,
          source_document_id,
          source_candidate_id,
          scenic_area_id,
          scenic_spot_id,
          item_type,
          category,
          question,
          answer,
          keywords,
          priority,
          status,
          published_at,
          published_by
        """,
        [
            payload.status,
            payload.published_by,
            item_id,
        ],
    )
    if row is None:
        return None
    item = KnowledgeItemRecord(**_normalize_db_row(row))
    sync_knowledge_item_chunks(item.id)
    return item


def delete_knowledge_item(item_id: str) -> bool:
    row = execute_write_fetch_one(
        """
        with target_item as (
          select id
          from public.knowledge_items
          where id = %s::uuid
        ),
        deleted_chunks as (
          delete from public.knowledge_item_chunks
          where knowledge_item_id in (select id from target_item)
        ),
        deleted_item as (
          delete from public.knowledge_items
          where id in (select id from target_item)
          returning id
        )
        select id from deleted_item
        """,
        [item_id],
    )
    return row is not None


def list_knowledge_item_chunks(item_id: str) -> KnowledgeItemChunkListResponse:
    rows = fetch_all_rows(
        """
        select
          id,
          knowledge_item_id,
          scenic_area_id,
          scenic_spot_id,
          chunk_text,
          chunk_order,
          embedding_provider,
          embedding_model,
          embedding_ref
        from public.knowledge_item_chunks
        where knowledge_item_id = %s::uuid
        order by chunk_order asc, created_at asc
        """,
        [item_id],
    )
    items = [KnowledgeItemChunkRecord(**_normalize_db_row(row)) for row in rows]
    return KnowledgeItemChunkListResponse(items=items, total=len(items))


def sync_knowledge_item_chunks(item_id: str) -> KnowledgeItemChunkListResponse:
    item = fetch_one_row(
        """
        select
          id,
          scenic_area_id,
          scenic_spot_id,
          question,
          answer,
          category,
          item_type,
          status
        from public.knowledge_items
        where id = %s::uuid
        """,
        [item_id],
    )
    if item is None:
        return KnowledgeItemChunkListResponse(items=[], total=0)

    execute_write(
        "delete from public.knowledge_item_chunks where knowledge_item_id = %s::uuid",
        [item_id],
    )

    if item["status"] == "offline":
        return KnowledgeItemChunkListResponse(items=[], total=0)

    chunk_texts = _build_item_chunks(
        question=item.get("question"),
        answer=item.get("answer"),
        category=item.get("category"),
        item_type=item.get("item_type"),
    )

    items: list[KnowledgeItemChunkRecord] = []
    for index, chunk_text in enumerate(chunk_texts):
        row = execute_write_fetch_one(
            """
            insert into public.knowledge_item_chunks (
              id,
              knowledge_item_id,
              scenic_area_id,
              scenic_spot_id,
              chunk_text,
              chunk_order,
              embedding_provider,
              embedding_model,
              embedding_ref
            )
            values (%s::uuid, %s::uuid, %s::uuid, %s::uuid, %s, %s, null, null, null)
            returning
              id,
              knowledge_item_id,
              scenic_area_id,
              scenic_spot_id,
              chunk_text,
              chunk_order,
              embedding_provider,
              embedding_model,
              embedding_ref
            """,
            [
                str(uuid.uuid4()),
                item_id,
                item.get("scenic_area_id"),
                item.get("scenic_spot_id"),
                chunk_text,
                index,
            ],
        )
        if row is not None:
            items.append(KnowledgeItemChunkRecord(**_normalize_db_row(row)))

    return KnowledgeItemChunkListResponse(items=items, total=len(items))


def _map_candidate_type_to_item_type(candidate_type: str) -> str:
    mapping = {
        "faq": "faq",
        "narrative": "narrative",
        "route": "route",
        "service": "service",
    }
    return mapping.get(candidate_type, "faq")


def _normalize_db_row(row: dict) -> dict:
    normalized = dict(row)
    for key, value in normalized.items():
      if isinstance(value, uuid.UUID):
          normalized[key] = str(value)
      elif isinstance(value, datetime):
          normalized[key] = value.isoformat()
      elif isinstance(value, date):
          normalized[key] = value.isoformat()
      elif isinstance(value, list):
          normalized[key] = [str(item) if isinstance(item, uuid.UUID) else item for item in value]
    return normalized


def _build_item_chunks(
    *,
    question: str | None,
    answer: str | None,
    category: str | None,
    item_type: str | None,
) -> list[str]:
    if not answer:
        return []

    header_parts = [part for part in [item_type, category, question] if part]
    full_text = " | ".join(header_parts + [answer]) if header_parts else answer

    normalized = full_text.strip()
    if len(normalized) <= 500:
        return [normalized]

    chunks: list[str] = []
    start = 0
    step = 450
    overlap = 50
    while start < len(normalized):
        end = min(len(normalized), start + step)
        chunks.append(normalized[start:end])
        if end >= len(normalized):
            break
        start = max(end - overlap, start + 1)
    return chunks
