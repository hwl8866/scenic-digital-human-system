from __future__ import annotations

from pydantic import BaseModel, Field

from app.service.db_import_executor import (
    DatabaseImportConfigurationError,
    DatabaseImportExecutionError,
    fetch_all_rows,
)


class PublishedKnowledgeHit(BaseModel):
    source_type: str
    source_id: str
    scenic_area_id: str | None = None
    scenic_spot_id: str | None = None
    title: str | None = None
    question: str | None = None
    answer: str
    score: int = 0
    matched_text: str | None = None


class PublishedKnowledgeQueryResult(BaseModel):
    query: str
    knowledge_hits: list[PublishedKnowledgeHit] = Field(default_factory=list)
    scenic_spot_hits: list[PublishedKnowledgeHit] = Field(default_factory=list)


def query_published_knowledge(
    query: str,
    *,
    scenic_area_id: str | None = None,
    limit: int = 5,
) -> PublishedKnowledgeQueryResult:
    normalized = query.strip()
    if not normalized:
        return PublishedKnowledgeQueryResult(query=query)

    knowledge_hits = _search_knowledge_item_chunks(
        normalized,
        scenic_area_id=scenic_area_id,
        limit=limit,
    )
    scenic_spot_hits = _search_scenic_spots(
        normalized,
        scenic_area_id=scenic_area_id,
        limit=limit,
    )
    return PublishedKnowledgeQueryResult(
        query=query,
        knowledge_hits=knowledge_hits,
        scenic_spot_hits=scenic_spot_hits,
    )


def _search_knowledge_item_chunks(
    query: str,
    *,
    scenic_area_id: str | None,
    limit: int,
) -> list[PublishedKnowledgeHit]:
    rows = fetch_all_rows(
        """
        select
          ki.id as source_id,
          ki.scenic_area_id,
          ki.scenic_spot_id,
          ki.category as title,
          ki.question,
          ki.answer,
          kic.chunk_text as matched_text,
          (
            case when ki.question is not null and ki.question ilike %s then 40 else 0 end +
            case when ki.answer ilike %s then 25 else 0 end +
            case when kic.chunk_text ilike %s then 20 else 0 end +
            case when ki.category is not null and ki.category ilike %s then 10 else 0 end +
            greatest(0, 10 - kic.chunk_order)
          )::int as score
        from public.knowledge_item_chunks kic
        join public.knowledge_items ki on ki.id = kic.knowledge_item_id
        where ki.status = 'published'
          and (%s::uuid is null or ki.scenic_area_id = %s::uuid)
          and (
            ki.question ilike %s
            or ki.answer ilike %s
            or kic.chunk_text ilike %s
            or coalesce(ki.category, '') ilike %s
          )
        order by score desc, ki.priority desc, kic.chunk_order asc
        limit %s
        """,
        [
            _like(query),
            _like(query),
            _like(query),
            _like(query),
            scenic_area_id,
            scenic_area_id,
            _like(query),
            _like(query),
            _like(query),
            _like(query),
            limit,
        ],
    )
    return [
        PublishedKnowledgeHit(
            source_type="knowledge_item",
            source_id=str(row["source_id"]),
            scenic_area_id=_string_or_none(row.get("scenic_area_id")),
            scenic_spot_id=_string_or_none(row.get("scenic_spot_id")),
            title=row.get("title"),
            question=row.get("question"),
            answer=row["answer"],
            score=int(row.get("score") or 0),
            matched_text=row.get("matched_text"),
        )
        for row in rows
    ]


def _search_scenic_spots(
    query: str,
    *,
    scenic_area_id: str | None,
    limit: int,
) -> list[PublishedKnowledgeHit]:
    rows = fetch_all_rows(
        """
        select
          ss.id as source_id,
          ss.scenic_area_id,
          ss.id as scenic_spot_id,
          ss.name as title,
          ss.name as question,
          concat_ws(
            E'\n',
            nullif(ss.location, ''),
            nullif(ss.structure_parameters, ''),
            nullif(ss.core_function, ''),
            nullif(ss.cultural_meaning, ''),
            nullif(ss.detailed_description, ''),
            nullif(ss.highlights, ''),
            nullif(ss.performance_opening_info, ''),
            nullif(ss.remarks, '')
          ) as answer,
          concat_ws(
            ' | ',
            nullif(ss.location, ''),
            nullif(ss.highlights, ''),
            nullif(ss.core_function, '')
          ) as matched_text,
          (
            case when ss.name ilike %s then 45 else 0 end +
            case when coalesce(ss.location, '') ilike %s then 15 else 0 end +
            case when coalesce(ss.highlights, '') ilike %s then 20 else 0 end +
            case when coalesce(ss.detailed_description, '') ilike %s then 20 else 0 end
          )::int as score
        from public.scenic_spots ss
        where ss.status = 'active'
          and (%s::uuid is null or ss.scenic_area_id = %s::uuid)
          and (
            ss.name ilike %s
            or coalesce(ss.location, '') ilike %s
            or coalesce(ss.highlights, '') ilike %s
            or coalesce(ss.detailed_description, '') ilike %s
            or coalesce(ss.core_function, '') ilike %s
            or coalesce(ss.cultural_meaning, '') ilike %s
          )
        order by score desc, ss.sort_order asc, ss.name asc
        limit %s
        """,
        [
            _like(query),
            _like(query),
            _like(query),
            _like(query),
            scenic_area_id,
            scenic_area_id,
            _like(query),
            _like(query),
            _like(query),
            _like(query),
            _like(query),
            _like(query),
            limit,
        ],
    )
    return [
        PublishedKnowledgeHit(
            source_type="scenic_spot",
            source_id=str(row["source_id"]),
            scenic_area_id=_string_or_none(row.get("scenic_area_id")),
            scenic_spot_id=_string_or_none(row.get("scenic_spot_id")),
            title=row.get("title"),
            question=row.get("question"),
            answer=row["answer"] or "",
            score=int(row.get("score") or 0),
            matched_text=row.get("matched_text"),
        )
        for row in rows
    ]


def try_query_published_knowledge(
    query: str,
    *,
    scenic_area_id: str | None = None,
    limit: int = 5,
) -> PublishedKnowledgeQueryResult | None:
    try:
        return query_published_knowledge(query, scenic_area_id=scenic_area_id, limit=limit)
    except (DatabaseImportConfigurationError, DatabaseImportExecutionError):
        return None


def _like(query: str) -> str:
    return f"%{query}%"


def _string_or_none(value: object) -> str | None:
    if value is None:
        return None
    return str(value)
