from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.schemas.knowledge_import import (
    FaqRecord,
    GuideSectionExtraction,
    KnowledgeChunkRecord,
    KnowledgeDocumentRecord,
    KnowledgeImportBundle,
    ScenicSpotExtraction,
)
from app.utils.docx_reader import extract_docx_paragraphs

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data" / "示范景区公开资料包"
DEFAULT_JSON_OUTPUT = PROJECT_ROOT / "data" / "processed" / "knowledge" / "knowledge_bundle.json"
DEFAULT_SQL_OUTPUT = PROJECT_ROOT / "supabase" / "seeds" / "generated_knowledge_import.sql"

STRUCTURED_FIELDS = [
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

SCENIC_SPOT_ID_BY_NAME = {
    "灵山大照壁": "11111111-1111-1111-1111-111111111111",
    "五明桥": "22222222-2222-2222-2222-222222222222",
    "佛足坛": "33333333-3333-3333-3333-333333333333",
    "五智门": "44444444-4444-4444-4444-444444444444",
    "灵山大佛": "55555555-5555-5555-5555-555555555555",
}

ROUTE_FAQ_CONFIG = [
    ("历史文化爱好者路线（6小时深度游）", "历史文化爱好者适合怎么游灵山胜境？", 9, ["路线推荐", "历史文化"]),
    ("自然风光爱好者路线（5小时全景游）", "自然风光爱好者适合怎么游灵山胜境？", 8, ["路线推荐", "自然风光"]),
    ("亲子家庭路线（4小时轻松游）", "亲子家庭适合怎么游灵山胜境？", 8, ["路线推荐", "亲子家庭"]),
]

GUIDE_SECTION_CATEGORY_RULES = [
    ("history_culture", "历史文化", ("历史", "文化", "缘起", "渊源", "佛教", "传承", "典故", "思想", "艺术")),
    ("spot_commentary", "景点讲解", ("景点", "景观", "大佛", "照壁", "佛足", "五智门", "五明桥", "看点", "特色")),
    ("route_recommendation", "路线推荐", ("路线", "游览", "顺序", "深度游", "全景游", "轻松游", "半日", "一日")),
    ("performance_experience", "演艺体验", ("演艺", "演出", "表演", "灌浴", "体验", "祈福", "互动", "夜游")),
    ("travel_tips", "游览贴士", ("贴士", "建议", "注意", "提醒", "适合", "准备", "节奏", "避开")),
    ("service_info", "服务信息", ("开放", "时间", "门票", "购票", "停车", "交通", "服务", "客服")),
]


def build_knowledge_bundle(data_dir: Path = DEFAULT_DATA_DIR) -> KnowledgeImportBundle:
    structured_path = _find_docx(data_dir, "景点结构化数据集")
    guide_path = _find_docx(data_dir, "个性化游览指南")

    structured_paragraphs = extract_docx_paragraphs(structured_path)
    guide_paragraphs = extract_docx_paragraphs(guide_path)

    documents = [
        KnowledgeDocumentRecord(
            id=_stable_uuid(f"document:{structured_path.name}"),
            title="灵山胜境 景点结构化数据集",
            file_path=_relative_project_path(structured_path),
            summary="基于官方结构化资料提取景点位置、功能、文化内涵、详细介绍与开放信息。",
        ),
        KnowledgeDocumentRecord(
            id=_stable_uuid(f"document:{guide_path.name}"),
            title="灵山胜境：历史、文化、景点特色与个性化游览指南",
            file_path=_relative_project_path(guide_path),
            summary="基于官方游览指南提取历史文化、核心景点解读、路线推荐与游览贴士。",
        ),
    ]

    scenic_spot_records = _parse_structured_spot_records(structured_paragraphs)
    guide_sections = _parse_guide_sections(guide_paragraphs)

    knowledge_chunks = _build_chunks(documents, scenic_spot_records, guide_sections)
    faq_items = _build_faqs(scenic_spot_records, guide_sections)

    unmatched_spot_names = sorted(
        {
            record.spot_name
            for record in scenic_spot_records
            if record.matched_scenic_spot_id is None
        }
    )

    return KnowledgeImportBundle(
        generated_at=datetime.now(timezone.utc).isoformat(),
        source_files=[
            _relative_project_path(structured_path),
            _relative_project_path(guide_path),
        ],
        documents=documents,
        scenic_spot_records=scenic_spot_records,
        guide_sections=guide_sections,
        knowledge_chunks=knowledge_chunks,
        faq_items=faq_items,
        unmatched_spot_names=unmatched_spot_names,
    )


def write_bundle_artifacts(
    bundle: KnowledgeImportBundle,
    json_output: Path = DEFAULT_JSON_OUTPUT,
    sql_output: Path = DEFAULT_SQL_OUTPUT,
) -> tuple[Path, Path]:
    json_output.parent.mkdir(parents=True, exist_ok=True)
    sql_output.parent.mkdir(parents=True, exist_ok=True)

    json_output.write_text(
        json.dumps(_model_to_json_dict(bundle), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    sql_output.write_text(render_supabase_sql(bundle), encoding="utf-8")

    return json_output, sql_output


def render_supabase_sql(bundle: KnowledgeImportBundle) -> str:
    document_values = ",\n".join(
        _render_row(
            [
                doc.id,
                doc.title,
                doc.source_type,
                doc.file_path,
                doc.content_type,
                doc.summary,
                doc.status,
            ]
        )
        for doc in bundle.documents
    )

    chunk_values = ",\n".join(
        _render_row(
            [
                chunk.id,
                chunk.document_id,
                chunk.scenic_spot_id,
                chunk.chunk_index,
                chunk.title,
                chunk.content,
                chunk.keywords,
                chunk.source_page,
            ]
        )
        for chunk in bundle.knowledge_chunks
    )

    faq_values = ",\n".join(
        _render_row(
            [
                faq.id,
                faq.question,
                faq.answer,
                faq.scenic_spot_id,
                faq.tags,
                faq.priority,
                faq.is_active,
            ]
        )
        for faq in bundle.faq_items
    )

    document_ids = ", ".join(_sql_literal(doc.id) for doc in bundle.documents)
    chunk_ids = ", ".join(_sql_literal(chunk.id) for chunk in bundle.knowledge_chunks)
    faq_ids = ", ".join(_sql_literal(faq.id) for faq in bundle.faq_items)

    return f"""-- Generated by backend-ai/scripts/build_knowledge_bundle.py
-- Source files:
--   {bundle.source_files[0]}
--   {bundle.source_files[1]}

begin;

delete from public.knowledge_chunks
where id in ({chunk_ids});

delete from public.knowledge_documents
where id in ({document_ids});

delete from public.faq_items
where id in ({faq_ids});

insert into public.knowledge_documents (
  id,
  title,
  source_type,
  file_path,
  content_type,
  summary,
  status
)
values
{document_values}
on conflict (id) do update
set
  title = excluded.title,
  source_type = excluded.source_type,
  file_path = excluded.file_path,
  content_type = excluded.content_type,
  summary = excluded.summary,
  status = excluded.status,
  updated_at = now();

insert into public.knowledge_chunks (
  id,
  document_id,
  scenic_spot_id,
  chunk_index,
  title,
  content,
  keywords,
  source_page
)
values
{chunk_values}
on conflict (id) do update
set
  document_id = excluded.document_id,
  scenic_spot_id = excluded.scenic_spot_id,
  chunk_index = excluded.chunk_index,
  title = excluded.title,
  content = excluded.content,
  keywords = excluded.keywords,
  source_page = excluded.source_page;

insert into public.faq_items (
  id,
  question,
  answer,
  scenic_spot_id,
  tags,
  priority,
  is_active
)
values
{faq_values}
on conflict (id) do update
set
  question = excluded.question,
  answer = excluded.answer,
  scenic_spot_id = excluded.scenic_spot_id,
  tags = excluded.tags,
  priority = excluded.priority,
  is_active = excluded.is_active,
  updated_at = now();

commit;
"""


def _find_docx(data_dir: Path, keyword: str) -> Path:
    for path in sorted(data_dir.rglob("*.docx")):
        if keyword in path.name:
            return path
    raise FileNotFoundError(f"Cannot find docx file containing {keyword!r} under {data_dir}")


def _parse_structured_spot_records(paragraphs: list[str]) -> list[ScenicSpotExtraction]:
    start_index = paragraphs.index("子表1：灵山胜境 景点数据集") + 1
    rows: list[ScenicSpotExtraction] = []
    buffer: list[str] = []

    for paragraph in paragraphs[start_index:]:
        if paragraph.startswith("子表") and "灵山胜境" not in paragraph and not buffer:
            break
        if paragraph in STRUCTURED_FIELDS:
            continue

        buffer.append(paragraph)
        if len(buffer) < len(STRUCTURED_FIELDS):
            continue

        record = dict(zip(STRUCTURED_FIELDS, buffer))
        buffer = []

        if record["景区名称"] != "灵山胜境":
            continue

        spot_name = record["景点名称"]
        rows.append(
            ScenicSpotExtraction(
                dataset_spot_id=record["景点ID"],
                scenic_area_name=record["景区名称"],
                spot_name=spot_name,
                location=record["具体位置"],
                structure_parameters=record["建筑/景观参数"],
                core_function=record["核心功能"],
                cultural_meaning=record["文化内涵"],
                detailed_description=record["详细介绍"],
                highlights=record["游玩亮点"],
                opening_info=record["演艺/开放信息"],
                notes=record["备注"],
                matched_scenic_spot_id=SCENIC_SPOT_ID_BY_NAME.get(spot_name),
            )
        )

    return rows


def _parse_guide_sections(paragraphs: list[str]) -> list[GuideSectionExtraction]:
    sections: list[GuideSectionExtraction] = []
    current_heading: str | None = None
    current_paragraphs: list[str] = []

    for paragraph in paragraphs[1:]:
        if _looks_like_heading(paragraph):
            if current_heading and current_paragraphs:
                category, category_label, category_keywords = _classify_guide_section(
                    current_heading,
                    current_paragraphs,
                )
                sections.append(
                    GuideSectionExtraction(
                        heading=current_heading,
                        category=category,
                        category_label=category_label,
                        category_keywords=category_keywords,
                        paragraphs=current_paragraphs.copy(),
                    )
                )
            current_heading = paragraph
            current_paragraphs = []
            continue

        if current_heading is None:
            current_heading = "文档概览"
        current_paragraphs.append(paragraph)

    if current_heading and current_paragraphs:
        category, category_label, category_keywords = _classify_guide_section(
            current_heading,
            current_paragraphs,
        )
        sections.append(
            GuideSectionExtraction(
                heading=current_heading,
                category=category,
                category_label=category_label,
                category_keywords=category_keywords,
                paragraphs=current_paragraphs.copy(),
            )
        )

    return sections


def _build_chunks(
    documents: list[KnowledgeDocumentRecord],
    scenic_spot_records: list[ScenicSpotExtraction],
    guide_sections: list[GuideSectionExtraction],
) -> list[KnowledgeChunkRecord]:
    structured_doc_id = documents[0].id
    guide_doc_id = documents[1].id
    chunks: list[KnowledgeChunkRecord] = []
    chunk_index = 1

    for record in scenic_spot_records:
        chunk_specs = [
            (
                f"{record.spot_name}概览",
                f"{record.spot_name}位于{record.location}。{record.detailed_description}",
                [record.spot_name, record.dataset_spot_id, "景点概览"],
            ),
            (
                f"{record.spot_name}文化内涵",
                f"{record.core_function}。{record.cultural_meaning}",
                [record.spot_name, "文化内涵", "佛教文化"],
            ),
            (
                f"{record.spot_name}游玩建议",
                f"{record.highlights}。{record.opening_info}。补充说明：{record.notes}",
                [record.spot_name, "游玩亮点", "开放信息"],
            ),
        ]

        for title, content, keywords in chunk_specs:
            chunks.append(
                KnowledgeChunkRecord(
                    id=_stable_uuid(f"chunk:{structured_doc_id}:{chunk_index}:{title}"),
                    document_id=structured_doc_id,
                    scenic_spot_id=record.matched_scenic_spot_id,
                    chunk_index=chunk_index,
                    title=title,
                    content=content,
                    keywords=_normalize_keywords(keywords),
                )
            )
            chunk_index += 1

    guide_chunk_index = 1
    for section in guide_sections:
        text = " ".join(section.paragraphs)
        if len(text) < 40:
            continue

        for part_index, chunk_text in enumerate(_split_text(text, 260), start=1):
            title = (
                f"{section.category_label}·{section.heading}"
                if part_index == 1
                else f"{section.category_label}·{section.heading}（续）"
            )
            chunks.append(
                KnowledgeChunkRecord(
                    id=_stable_uuid(f"chunk:{guide_doc_id}:{guide_chunk_index}:{title}"),
                    document_id=guide_doc_id,
                    scenic_spot_id=_infer_spot_id_from_text(section.heading + chunk_text),
                    chunk_index=guide_chunk_index,
                    title=title,
                    content=chunk_text,
                    keywords=_extract_keywords(section.heading, chunk_text, section),
                )
            )
            guide_chunk_index += 1

    return chunks


def _build_faqs(
    scenic_spot_records: list[ScenicSpotExtraction],
    guide_sections: list[GuideSectionExtraction],
) -> list[FaqRecord]:
    faqs: list[FaqRecord] = []

    generic_opening_answer = next(
        (record.opening_info for record in scenic_spot_records if record.opening_info),
        "建议以景区官方公告与当日广播通知为准。",
    )
    faqs.append(
        FaqRecord(
            id=_stable_uuid("faq:opening-hours"),
            question="灵山胜境主要景点通常在什么时间开放？",
            answer=generic_opening_answer,
            tags=["开放时间", "基础服务"],
            priority=10,
        )
    )

    for record in scenic_spot_records[:6]:
        faqs.append(
            FaqRecord(
                id=_stable_uuid(f"faq:spot:{record.spot_name}"),
                question=f"{record.spot_name}有什么看点？",
                answer=f"{record.highlights}。{record.cultural_meaning}",
                scenic_spot_id=record.matched_scenic_spot_id,
                tags=[record.spot_name, "景点讲解"],
                priority=8,
            )
        )

    for heading, question, priority, tags in ROUTE_FAQ_CONFIG:
        section = next((item for item in guide_sections if item.heading == heading), None)
        if not section:
            continue

        route_plan = next((p for p in section.paragraphs if p.startswith("路线规划：")), "")
        features = next((p for p in section.paragraphs if p.startswith("特色体验：")), "")
        answer = " ".join(filter(None, [route_plan, features])) or "建议根据游览时长与兴趣选择合适路线。"

        faqs.append(
            FaqRecord(
                id=_stable_uuid(f"faq:route:{heading}"),
                question=question,
                answer=answer,
                tags=tags,
                priority=priority,
            )
        )

    category_faq_specs = [
        ("history_culture", "灵山胜境有哪些值得了解的历史文化特色？", 7),
        ("travel_tips", "第一次去灵山胜境游玩，有什么实用建议？", 7),
        ("performance_experience", "灵山胜境有哪些值得体验的演艺或互动项目？", 8),
    ]
    for category, question, priority in category_faq_specs:
        answer = _build_category_faq_answer(guide_sections, category)
        if not answer:
            continue

        section = next((item for item in guide_sections if item.category == category), None)
        tags = [section.category_label] if section is not None else []
        tags.append("官方游览指南")
        faqs.append(
            FaqRecord(
                id=_stable_uuid(f"faq:guide-category:{category}"),
                question=question,
                answer=answer,
                tags=_normalize_keywords(tags),
                priority=priority,
            )
        )

    jiulong = next((section for section in guide_sections if section.heading.startswith("九龙灌浴")), None)
    if jiulong:
        performance = next((p for p in jiulong.paragraphs if p.startswith("表演内容")), "")
        experience = next((p for p in jiulong.paragraphs if p.startswith("特色体验")), "")
        faqs.append(
            FaqRecord(
                id=_stable_uuid("faq:jiulong-performance"),
                question="九龙灌浴值得看吗？什么时候看比较合适？",
                answer=" ".join(filter(None, [performance, experience])) or "建议提前关注景区当天的演出安排。",
                tags=["九龙灌浴", "演艺开放信息"],
                priority=9,
            )
        )

    return faqs


def _looks_like_heading(text: str) -> bool:
    if len(text) > 28:
        return False
    if "：" in text and not text.endswith("）"):
        return False
    return not any(mark in text for mark in ("。", "；", "！", "？"))


def _split_text(text: str, max_length: int) -> list[str]:
    if len(text) <= max_length:
        return [text]

    parts: list[str] = []
    current = ""
    for sentence in text.replace("；", "。").split("。"):
        sentence = sentence.strip()
        if not sentence:
            continue
        candidate = sentence if not current else f"{current}。{sentence}"
        if len(candidate) <= max_length:
            current = candidate
            continue
        if current:
            parts.append(current + "。")
        current = sentence

    if current:
        parts.append(current + ("。" if not current.endswith("。") else ""))

    return parts or [text]


def _extract_keywords(heading: str, content: str, section: GuideSectionExtraction | None = None) -> list[str]:
    candidates = [heading, "灵山胜境"]
    if section is not None:
        candidates.extend([section.category_label, section.category, *section.category_keywords])
    for name in SCENIC_SPOT_ID_BY_NAME:
        if name in heading or name in content:
            candidates.append(name)
    for token in ("历史文化", "路线推荐", "亲子家庭", "自然风光", "佛教艺术", "祈福体验", "实用贴士", "演艺体验"):
        if token in heading or token in content:
            candidates.append(token)
    return _normalize_keywords(candidates)


def _classify_guide_section(heading: str, paragraphs: list[str]) -> tuple[str, str, list[str]]:
    text = " ".join([heading, *paragraphs])
    best_rule = ("general", "综合讲解", [])
    best_score = 0

    for category, label, keywords in GUIDE_SECTION_CATEGORY_RULES:
        score = sum(2 if keyword in heading else 1 for keyword in keywords if keyword in text)
        if score > best_score:
            best_score = score
            best_rule = (category, label, [keyword for keyword in keywords if keyword in text])

    return best_rule


def _build_category_faq_answer(guide_sections: list[GuideSectionExtraction], category: str) -> str:
    matched_sections = [section for section in guide_sections if section.category == category]
    if not matched_sections:
        return ""

    snippets: list[str] = []
    for section in matched_sections[:3]:
        content = " ".join(section.paragraphs[:3]).strip()
        if not content:
            continue
        snippets.append(f"{section.heading}：{content}")

    return " ".join(snippets)


def _infer_spot_id_from_text(text: str) -> str | None:
    for name, scenic_spot_id in SCENIC_SPOT_ID_BY_NAME.items():
        if name in text:
            return scenic_spot_id
    return None


def _normalize_keywords(values: list[str]) -> list[str]:
    result: list[str] = []
    for value in values:
        clean = value.strip()
        if clean and clean not in result:
            result.append(clean)
    return result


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


def _model_to_json_dict(model: object) -> dict:
    if hasattr(model, "model_dump"):
        return model.model_dump(mode="json")  # type: ignore[return-value, attr-defined]
    if hasattr(model, "dict"):
        return model.dict()  # type: ignore[return-value, attr-defined]
    raise TypeError(f"Unsupported model type for JSON export: {type(model)!r}")
