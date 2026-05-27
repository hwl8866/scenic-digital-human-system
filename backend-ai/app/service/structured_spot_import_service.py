from __future__ import annotations

import json
import uuid
from pathlib import Path

from app.schemas.layered_guide_knowledge import (
    GuideKnowledgeDocumentRecord,
    ScenicAreaRecord,
    ScenicSpotRecord,
    StructuredSpotImportPreview,
    StructuredSpotImportRow,
)
from app.service.db_import_executor import DatabaseImportResult, execute_sql_import
from app.utils.docx_reader import extract_docx_tables

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data" / "示范景区公开资料包"
DEFAULT_PREVIEW_OUTPUT = PROJECT_ROOT / "data" / "processed" / "knowledge" / "structured_spot_import_preview.json"
DEFAULT_SQL_OUTPUT = PROJECT_ROOT / "supabase" / "seeds" / "generated_structured_spot_import.sql"

STRUCTURED_DATASET_KEYWORD = "景点结构化数据集"
EXPECTED_HEADERS = [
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
}


def preview_structured_spot_import(data_dir: Path = DEFAULT_DATA_DIR) -> StructuredSpotImportPreview:
    dataset_path = _find_structured_dataset_docx(data_dir)
    rows = _parse_structured_dataset_rows(dataset_path)
    if not rows:
        raise ValueError(f"No structured scenic spot rows found in {dataset_path}")

    scenic_area_name = rows[0].scenic_area_name
    scenic_area = build_scenic_area_record(scenic_area_name)
    document = build_structured_document_record(dataset_path, scenic_area.id)

    return StructuredSpotImportPreview(
        document_id=document.id,
        scenic_area_id=scenic_area.id,
        rows=rows,
        total=len(rows),
    )


def build_structured_spot_import_artifacts(
    data_dir: Path = DEFAULT_DATA_DIR,
    preview_output: Path = DEFAULT_PREVIEW_OUTPUT,
    sql_output: Path = DEFAULT_SQL_OUTPUT,
) -> tuple[StructuredSpotImportPreview, Path, Path]:
    preview = preview_structured_spot_import(data_dir)
    dataset_path = _find_structured_dataset_docx(data_dir)
    rows = preview.rows
    scenic_area_name = rows[0].scenic_area_name
    scenic_area = build_scenic_area_record(scenic_area_name)
    document = build_structured_document_record(dataset_path, scenic_area.id)
    scenic_spot_records = build_scenic_spot_records(rows, scenic_area.id, document.id)

    preview_output.parent.mkdir(parents=True, exist_ok=True)
    sql_output.parent.mkdir(parents=True, exist_ok=True)

    preview_output.write_text(
        json.dumps(preview.model_dump(mode="json"), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    sql_output.write_text(
        render_structured_spot_import_sql(
            scenic_area=scenic_area,
            document=document,
            rows=rows,
            scenic_spot_records=scenic_spot_records,
        ),
        encoding="utf-8",
    )

    return preview, preview_output, sql_output


def execute_structured_spot_import(
    data_dir: Path = DEFAULT_DATA_DIR,
    preview_output: Path = DEFAULT_PREVIEW_OUTPUT,
    sql_output: Path = DEFAULT_SQL_OUTPUT,
) -> tuple[StructuredSpotImportPreview, Path, Path, DatabaseImportResult]:
    preview, preview_path, generated_sql_path = build_structured_spot_import_artifacts(
        data_dir=data_dir,
        preview_output=preview_output,
        sql_output=sql_output,
    )
    rows = preview.rows
    scenic_area = build_scenic_area_record(rows[0].scenic_area_name)
    dataset_path = _find_structured_dataset_docx(data_dir)
    document = build_structured_document_record(dataset_path, scenic_area.id)
    scenic_spot_records = build_scenic_spot_records(rows, scenic_area.id, document.id)
    sql = render_structured_spot_import_sql(
        scenic_area=scenic_area,
        document=document,
        rows=rows,
        scenic_spot_records=scenic_spot_records,
    )
    result = execute_sql_import(
        sql,
        rows=preview.total,
        scenic_area_id=preview.scenic_area_id,
        document_id=preview.document_id,
    )
    return preview, preview_path, generated_sql_path, result


def build_scenic_area_record(name: str) -> ScenicAreaRecord:
    code = _scenic_area_code(name)
    return ScenicAreaRecord(
        id=_stable_uuid(f"scenic-area:{code}"),
        code=code,
        name=name,
        status="active",
    )


def build_structured_document_record(dataset_path: Path, scenic_area_id: str) -> GuideKnowledgeDocumentRecord:
    return GuideKnowledgeDocumentRecord(
        id=_stable_uuid(f"knowledge-document:{dataset_path.name}"),
        scenic_area_id=scenic_area_id,
        title=dataset_path.stem,
        file_name=dataset_path.name,
        file_path=_relative_project_path(dataset_path),
        document_type="docx-table",
        source_type="structured_spot_dataset",
        summary="结构化景点主数据导入文件，包含景点位置、功能、文化内涵、详细介绍、亮点与开放信息。",
        status="uploaded",
        review_status="not_required",
    )


def build_scenic_spot_records(
    rows: list[StructuredSpotImportRow],
    scenic_area_id: str,
    source_document_id: str,
) -> list[ScenicSpotRecord]:
    records: list[ScenicSpotRecord] = []
    for index, row in enumerate(rows, start=1):
        records.append(
            ScenicSpotRecord(
                id=_stable_uuid(f"scenic-spot:{scenic_area_id}:{row.spot_code}"),
                scenic_area_id=scenic_area_id,
                spot_code=row.spot_code,
                name=row.spot_name,
                location=row.location,
                structure_parameters=row.structure_parameters,
                core_function=row.core_function,
                cultural_meaning=row.cultural_meaning,
                detailed_description=row.detailed_description,
                highlights=row.highlights,
                performance_opening_info=row.performance_opening_info,
                remarks=row.remarks,
                sort_order=index,
                status="active",
                source_document_id=source_document_id,
            )
        )
    return records


def render_structured_spot_import_sql(
    scenic_area: ScenicAreaRecord,
    document: GuideKnowledgeDocumentRecord,
    rows: list[StructuredSpotImportRow],
    scenic_spot_records: list[ScenicSpotRecord],
) -> str:
    scenic_area_values = _render_row(
        [
            scenic_area.id,
            scenic_area.code,
            scenic_area.name,
            scenic_area.theme,
            scenic_area.description,
            scenic_area.cover_image_url,
            scenic_area.status,
        ]
    )
    document_values = _render_row(
        [
            document.id,
            document.scenic_area_id,
            document.title,
            document.file_name,
            document.file_path,
            document.document_type,
            document.source_type,
            document.content_type,
            document.summary,
            document.status,
            document.review_status,
            document.parse_error_message,
            document.uploaded_by,
            document.uploaded_by_name,
        ]
    )
    spot_values = ",\n".join(
        _render_row(
            [
                record.id,
                record.scenic_area_id,
                record.spot_code,
                record.spot_name,
                record.location,
                record.structure_parameters,
                record.core_function,
                record.cultural_meaning,
                record.detailed_description,
                record.highlights,
                record.performance_opening_info,
                record.remarks,
                record.sort_order,
                record.status,
                record.source_document_id,
            ]
        )
        for record in scenic_spot_records
    )
    spot_merge_values = ",\n".join(
        _render_row(
            [
                scenic_area.id,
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
                index,
                document.id,
            ]
        )
        for index, row in enumerate(rows, start=1)
    )

    return f"""-- Generated by structured_spot_import_service
-- Source file:
--   {document.file_path}

begin;

insert into public.scenic_areas (
  id,
  code,
  name,
  theme,
  description,
  cover_image_url,
  status
)
values
{scenic_area_values}
on conflict (code) do update
set
  name = excluded.name,
  theme = excluded.theme,
  description = excluded.description,
  cover_image_url = excluded.cover_image_url,
  status = excluded.status,
  updated_at = now();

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
values
{document_values}
on conflict (id) do update
set
  scenic_area_id = excluded.scenic_area_id,
  title = excluded.title,
  file_name = excluded.file_name,
  file_path = excluded.file_path,
  document_type = excluded.document_type,
  source_type = excluded.source_type,
  content_type = excluded.content_type,
  summary = excluded.summary,
  status = excluded.status,
  review_status = excluded.review_status,
  parse_error_message = excluded.parse_error_message,
  uploaded_by = excluded.uploaded_by,
  uploaded_by_name = excluded.uploaded_by_name,
  updated_at = now();

update public.scenic_spots as ss
set
  scenic_area_id = incoming.scenic_area_id,
  spot_code = incoming.spot_code,
  location = incoming.location,
  structure_parameters = incoming.structure_parameters,
  core_function = incoming.core_function,
  cultural_meaning = incoming.cultural_meaning,
  detailed_description = incoming.detailed_description,
  highlights = incoming.highlights,
  performance_opening_info = incoming.performance_opening_info,
  remarks = incoming.remarks,
  sort_order = incoming.sort_order,
  status = 'active',
  source_document_id = incoming.source_document_id,
  updated_at = now()
from (
values
{spot_merge_values}
) as incoming(
  scenic_area_id,
  spot_code,
  spot_name,
  location,
  structure_parameters,
  core_function,
  cultural_meaning,
  detailed_description,
  highlights,
  performance_opening_info,
  remarks,
  sort_order,
  source_document_id
)
where ss.name = incoming.spot_name
  and (ss.scenic_area_id is null or ss.scenic_area_id = incoming.scenic_area_id);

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
values
{spot_values}
on conflict (scenic_area_id, spot_code) do update
set
  name = excluded.name,
  location = excluded.location,
  structure_parameters = excluded.structure_parameters,
  core_function = excluded.core_function,
  cultural_meaning = excluded.cultural_meaning,
  detailed_description = excluded.detailed_description,
  highlights = excluded.highlights,
  performance_opening_info = excluded.performance_opening_info,
  remarks = excluded.remarks,
  sort_order = excluded.sort_order,
  status = excluded.status,
  source_document_id = excluded.source_document_id,
  updated_at = now();

commit;
"""


def _find_structured_dataset_docx(data_dir: Path) -> Path:
    for path in sorted(data_dir.rglob("*.docx")):
        if STRUCTURED_DATASET_KEYWORD in path.name:
            return path
    raise FileNotFoundError(
        f"Cannot find structured scenic spot dataset docx containing {STRUCTURED_DATASET_KEYWORD!r} under {data_dir}"
    )


def _parse_structured_dataset_rows(dataset_path: Path) -> list[StructuredSpotImportRow]:
    tables = extract_docx_tables(dataset_path)
    for table in tables:
        if not table:
            continue

        header = [_normalize_header(cell) for cell in table[0]]
        if not _header_matches(header):
            continue

        rows: list[StructuredSpotImportRow] = []
        for raw_row in table[1:]:
            padded = raw_row + [""] * (len(EXPECTED_HEADERS) - len(raw_row))
            values = dict(zip(EXPECTED_HEADERS, padded[: len(EXPECTED_HEADERS)]))
            if not values["景点名称"].strip():
                continue
            rows.append(
                StructuredSpotImportRow(
                    scenic_area_name=values["景区名称"].strip(),
                    spot_code=values["景点ID"].strip(),
                    spot_name=values["景点名称"].strip(),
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
        if rows:
            return rows

    raise ValueError(f"No table with expected headers found in {dataset_path}")


def _header_matches(header: list[str]) -> bool:
    if len(header) < len(EXPECTED_HEADERS):
        return False
    return header[: len(EXPECTED_HEADERS)] == [_normalize_header(item) for item in EXPECTED_HEADERS]


def _normalize_header(value: str) -> str:
    return value.replace(" ", "").replace("\n", "").strip()


def _scenic_area_code(name: str) -> str:
    return SCENIC_AREA_CODE_BY_NAME.get(name, f"area-{_stable_uuid(f'scenic-area-code:{name}')[:8]}")


def _relative_project_path(path: Path) -> str:
    return path.relative_to(PROJECT_ROOT).as_posix()


def _stable_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"scenic-digital-human-system:{name}"))


def _render_row(values: list[object]) -> str:
    return "  (" + ", ".join(_sql_literal(value) for value in values) + ")"


def _sql_literal(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return "array[" + ", ".join(_sql_literal(item) for item in value) + "]"

    escaped = str(value).replace("'", "''")
    return f"'{escaped}'"
