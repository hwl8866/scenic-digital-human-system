from __future__ import annotations

import json
import uuid

from app.schemas.layered_guide_knowledge import (
    ScenicAreaRecord,
    ScenicSpotDetailResponse,
    ScenicSpotListItem,
    ScenicSpotListResponse,
    ScenicSpotDeletePayload,
    ScenicSpotRecord,
    ScenicSpotUpsertPayload,
    StructuredSpotImportVerificationResponse,
)
from app.service.db_import_executor import (
    execute_write,
    execute_write_fetch_one,
    fetch_all_rows,
    fetch_one_row,
)
from app.service.structured_spot_import_service import preview_structured_spot_import


def list_scenic_spots(
    *,
    scenic_area_id: str | None = None,
    status: str | None = None,
    keyword: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> ScenicSpotListResponse:
    filters: list[str] = []
    params: list[object] = []

    if scenic_area_id:
        filters.append("ss.scenic_area_id = %s")
        params.append(scenic_area_id)
    if status:
        filters.append("ss.status = %s")
        params.append(status)
    if keyword:
        filters.append(
            "(ss.name ilike %s or coalesce(ss.spot_code, '') ilike %s or exists ("
            "select 1 from public.scenic_spot_aliases spa "
            "where spa.scenic_spot_id = ss.id and spa.alias_name ilike %s"
            "))"
        )
        like_value = f"%{keyword}%"
        params.extend([like_value, like_value, like_value])

    where_clause = ""
    if filters:
        where_clause = "where " + " and ".join(filters)

    count_row = fetch_one_row(
        f"""
        select count(*)::int as total
        from public.scenic_spots ss
        {where_clause}
        """,
        params,
    )
    total = 0 if count_row is None else int(count_row["total"])

    rows = fetch_all_rows(
        f"""
        select
          ss.id,
          ss.scenic_area_id,
          sa.name as scenic_area_name,
          ss.spot_code,
          ss.name as spot_name,
          ss.location,
          ss.status,
          ss.sort_order,
          ss.source_document_id,
          coalesce(
            array_remove(array_agg(distinct spa.alias_name), null),
            '{{}}'
          ) as alias_names
        from public.scenic_spots ss
        left join public.scenic_areas sa on sa.id = ss.scenic_area_id
        left join public.scenic_spot_aliases spa on spa.scenic_spot_id = ss.id and spa.status = 'active'
        {where_clause}
        group by
          ss.id,
          ss.scenic_area_id,
          sa.name,
          ss.spot_code,
          ss.name,
          ss.location,
          ss.status,
          ss.sort_order,
          ss.source_document_id
        order by ss.sort_order asc, ss.created_at asc, ss.name asc
        limit %s
        offset %s
        """,
        [*params, limit, offset],
    )

    items = [ScenicSpotListItem(**row) for row in rows]
    return ScenicSpotListResponse(items=items, total=total, limit=limit, offset=offset)


def get_scenic_spot_detail(spot_id: str) -> ScenicSpotDetailResponse | None:
    row = fetch_one_row(
        """
        select
          ss.id,
          ss.scenic_area_id,
          ss.spot_code,
          ss.name as spot_name,
          ss.location,
          ss.structure_parameters,
          ss.core_function,
          ss.cultural_meaning,
          ss.detailed_description,
          ss.highlights,
          ss.performance_opening_info,
          ss.remarks,
          ss.sort_order,
          ss.status,
          ss.source_document_id,
          sa.id as area_id,
          sa.code as area_code,
          sa.name as area_name,
          sa.theme as area_theme,
          sa.description as area_description,
          sa.cover_image_url as area_cover_image_url,
          sa.status as area_status,
          coalesce(
            array_remove(array_agg(distinct spa.alias_name), null),
            '{}'
          ) as alias_names
        from public.scenic_spots ss
        left join public.scenic_areas sa on sa.id = ss.scenic_area_id
        left join public.scenic_spot_aliases spa on spa.scenic_spot_id = ss.id and spa.status = 'active'
        where ss.id = %s
        group by
          ss.id,
          ss.scenic_area_id,
          ss.spot_code,
          ss.name,
          ss.location,
          ss.structure_parameters,
          ss.core_function,
          ss.cultural_meaning,
          ss.detailed_description,
          ss.highlights,
          ss.performance_opening_info,
          ss.remarks,
          ss.sort_order,
          ss.status,
          ss.source_document_id,
          sa.id,
          sa.code,
          sa.name,
          sa.theme,
          sa.description,
          sa.cover_image_url,
          sa.status
        """,
        [spot_id],
    )
    if row is None:
        return None

    spot = ScenicSpotRecord(
        id=row["id"],
        scenic_area_id=row["scenic_area_id"],
        spot_code=row["spot_code"],
        name=row["spot_name"],
        location=row["location"],
        structure_parameters=row["structure_parameters"],
        core_function=row["core_function"],
        cultural_meaning=row["cultural_meaning"],
        detailed_description=row["detailed_description"],
        highlights=row["highlights"],
        performance_opening_info=row["performance_opening_info"],
        remarks=row["remarks"],
        sort_order=row["sort_order"],
        status=row["status"],
        source_document_id=row["source_document_id"],
    )

    scenic_area = None
    if row["area_id"] is not None:
        scenic_area = ScenicAreaRecord(
            id=row["area_id"],
            code=row["area_code"],
            name=row["area_name"],
            theme=row["area_theme"],
            description=row["area_description"],
            cover_image_url=row["area_cover_image_url"],
            status=row["area_status"],
        )

    return ScenicSpotDetailResponse(
        spot=spot,
        scenic_area=scenic_area,
        alias_names=row["alias_names"] or [],
    )


def verify_structured_spot_import(
    *,
    scenic_area_id: str | None = None,
    document_id: str | None = None,
) -> StructuredSpotImportVerificationResponse:
    preview = preview_structured_spot_import()
    expected_codes = [row.spot_code for row in preview.rows]
    effective_scenic_area_id = scenic_area_id or preview.scenic_area_id
    effective_document_id = document_id or preview.document_id

    rows = fetch_all_rows(
        """
        select spot_code
        from public.scenic_spots
        where scenic_area_id = %s
          and (%s::uuid is null or source_document_id = %s::uuid)
        order by sort_order asc, name asc
        """,
        [effective_scenic_area_id, effective_document_id, effective_document_id],
    )
    imported_codes = [str(row["spot_code"]) for row in rows if row["spot_code"]]
    missing_codes = [code for code in expected_codes if code not in imported_codes]

    return StructuredSpotImportVerificationResponse(
        success=len(missing_codes) == 0 and len(imported_codes) >= len(expected_codes),
        scenic_area_id=effective_scenic_area_id,
        document_id=effective_document_id,
        expected_rows=len(expected_codes),
        imported_rows=len(imported_codes),
        missing_spot_codes=missing_codes,
        imported_spot_codes=imported_codes,
    )


def create_scenic_spot(payload: ScenicSpotUpsertPayload) -> ScenicSpotDetailResponse:
    spot_id = _stable_uuid(f"scenic-spot:manual:{payload.scenic_area_id}:{payload.spot_code or payload.spot_name}")
    row = execute_write_fetch_one(
        """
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
        values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::uuid)
        returning id
        """,
        [
            spot_id,
            payload.scenic_area_id,
            payload.spot_code,
            payload.spot_name,
            payload.location,
            payload.structure_parameters,
            payload.core_function,
            payload.cultural_meaning,
            payload.detailed_description,
            payload.highlights,
            payload.performance_opening_info,
            payload.remarks,
            payload.sort_order,
            payload.status,
            payload.source_document_id,
        ],
    )
    if row is None:
        raise RuntimeError("Failed to create scenic spot.")

    _replace_aliases(row["id"], payload.alias_names)
    detail = get_scenic_spot_detail(str(row["id"]))
    if detail is None:
        raise RuntimeError("Created scenic spot could not be reloaded.")
    _write_edit_log(
        scenic_spot_id=detail.spot.id,
        operation_type="create",
        before_data={},
        after_data=_detail_to_log_json(detail),
        operator_id=payload.operator_id,
        operator_name=payload.operator_name,
    )
    return detail


def update_scenic_spot(spot_id: str, payload: ScenicSpotUpsertPayload) -> ScenicSpotDetailResponse | None:
    before = get_scenic_spot_detail(spot_id)
    if before is None:
        return None

    execute_write(
        """
        update public.scenic_spots
        set
          scenic_area_id = %s,
          spot_code = %s,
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
          status = %s,
          source_document_id = %s::uuid,
          updated_at = now()
        where id = %s
        """,
        [
            payload.scenic_area_id,
            payload.spot_code,
            payload.spot_name,
            payload.location,
            payload.structure_parameters,
            payload.core_function,
            payload.cultural_meaning,
            payload.detailed_description,
            payload.highlights,
            payload.performance_opening_info,
            payload.remarks,
            payload.sort_order,
            payload.status,
            payload.source_document_id,
            spot_id,
        ],
    )
    _replace_aliases(spot_id, payload.alias_names)
    after = get_scenic_spot_detail(spot_id)
    if after is None:
        raise RuntimeError("Updated scenic spot could not be reloaded.")
    _write_edit_log(
        scenic_spot_id=spot_id,
        operation_type="update",
        before_data=_detail_to_log_json(before),
        after_data=_detail_to_log_json(after),
        operator_id=payload.operator_id,
        operator_name=payload.operator_name,
    )
    return after


def delete_scenic_spot(spot_id: str, payload: ScenicSpotDeletePayload) -> bool:
    before = get_scenic_spot_detail(spot_id)
    if before is None:
        return False

    execute_write(
        """
        update public.scenic_spots
        set
          status = 'inactive',
          updated_at = now()
        where id = %s
        """,
        [spot_id],
    )
    _write_edit_log(
        scenic_spot_id=spot_id,
        operation_type="delete",
        before_data=_detail_to_log_json(before),
        after_data={"status": "inactive"},
        operator_id=payload.operator_id,
        operator_name=payload.operator_name,
    )
    return True


def _replace_aliases(scenic_spot_id: str, alias_names: list[str]) -> None:
    execute_write(
        "delete from public.scenic_spot_aliases where scenic_spot_id = %s",
        [scenic_spot_id],
    )

    seen: set[str] = set()
    for alias_name in alias_names:
        clean = alias_name.strip()
        if not clean or clean in seen:
            continue
        seen.add(clean)
        execute_write(
            """
            insert into public.scenic_spot_aliases (
              id,
              scenic_spot_id,
              alias_name,
              alias_type,
              status
            )
            values (%s, %s, %s, 'short_name', 'active')
            """,
            [
                _stable_uuid(f"scenic-spot-alias:{scenic_spot_id}:{clean}"),
                scenic_spot_id,
                clean,
            ],
        )


def _write_edit_log(
    *,
    scenic_spot_id: str,
    operation_type: str,
    before_data: dict,
    after_data: dict,
    operator_id: str | None,
    operator_name: str | None,
) -> None:
    execute_write(
        """
        insert into public.scenic_spot_edit_logs (
          id,
          scenic_spot_id,
          operation_type,
          before_json,
          after_json,
          operator_id,
          operator_name
        )
        values (%s, %s, %s, %s::jsonb, %s::jsonb, %s, %s)
        """,
        [
            str(uuid.uuid4()),
            scenic_spot_id,
            operation_type,
            json.dumps(before_data, ensure_ascii=False),
            json.dumps(after_data, ensure_ascii=False),
            operator_id,
            operator_name,
        ],
    )


def _detail_to_log_json(detail: ScenicSpotDetailResponse) -> dict:
    return detail.model_dump(mode="json")


def _stable_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"scenic-digital-human-system:{name}"))
