from __future__ import annotations

import re

from app.schemas.guide import (
    GuideAnswerResponse,
    GuideReference,
    RouteNodePayload,
    RoutePayload,
    ServiceActionPayload,
    ServicePayload,
    ServiceRowPayload,
    SpotPayload,
)
from app.schemas.knowledge_import import GuideSectionExtraction, KnowledgeImportBundle, ScenicSpotExtraction
from app.service.guide_intent_service import GREETING_KEYWORDS, ROUTE_KEYWORDS, SERVICE_KEYWORDS
from app.service.rag_service import KnowledgeAnswer

ROUTE_HEADING_KEYWORD = "路线"
ROUTE_PLAN_PREFIX = "路线规划："
ROUTE_META_PREFIXES = {"讲解重点", "特色体验", "表演时间", "时间安排"}
ROUTE_THEME_KEYWORDS = ("亲子", "历史", "文化", "自然", "风光", "夜游", "第一次", "首次")


def build_guide_answer_response(
    query: str,
    result: KnowledgeAnswer,
    bundle: KnowledgeImportBundle,
) -> GuideAnswerResponse:
    state = _infer_state(query, result.retrieval)
    payload = _build_payload(query, state, result, bundle)

    return GuideAnswerResponse(
        answer=result.answer,
        state=state,
        payload=payload,
        references=[GuideReference(**reference) for reference in result.references],
        retrieval=result.retrieval,
        follow_up_questions=result.follow_up_questions,
    )


def _infer_state(query: str, retrieval: dict) -> str:
    intent = retrieval.get("intent")
    focus_spot_name = retrieval.get("focus_spot_name")
    if intent in {"opening", "ticket"}:
        return "SERVICE_CARD"

    if any(keyword in query for keyword in ROUTE_KEYWORDS):
        return "MAP_ROUTE"

    if any(keyword in query for keyword in SERVICE_KEYWORDS):
        return "SERVICE_CARD"

    if any(keyword in query for keyword in GREETING_KEYWORDS):
        return "AVATAR_FULL"

    if not isinstance(focus_spot_name, str) or not focus_spot_name:
        return "AVATAR_FULL"

    return "PIP_INFO"


def _build_payload(query: str, state: str, result: KnowledgeAnswer, bundle: KnowledgeImportBundle):
    if state == "PIP_INFO":
        return _build_spot_payload(result, bundle)
    if state == "MAP_ROUTE":
        return _build_route_payload(query, result, bundle)
    if state == "SERVICE_CARD":
        return _build_service_payload(query, result)
    return None


def _build_spot_payload(result: KnowledgeAnswer, bundle: KnowledgeImportBundle):
    focus_spot_name = result.retrieval.get("focus_spot_name")
    if not focus_spot_name:
        return None

    spot_record = next(
        (record for record in bundle.scenic_spot_records if record.spot_name == focus_spot_name),
        None,
    )
    if not spot_record:
        return None

    cultural_highlights = [item for item in _split_cn_list(spot_record.cultural_meaning) if item]
    play_highlights = [item for item in _split_cn_list(spot_record.highlights) if item]

    return SpotPayload(
        scenicAreaId=_map_scenic_area_id(spot_record.scenic_area_name),
        spotId=spot_record.matched_scenic_spot_id or spot_record.dataset_spot_id,
        spotName=spot_record.spot_name,
        tags=_build_spot_tags(spot_record),
        summary=spot_record.detailed_description or spot_record.core_function,
        culturalHighlights=cultural_highlights[:3],
        playHighlights=play_highlights[:3],
        recommendedDurationMinutes=_guess_duration_minutes(spot_record),
    )


def _build_route_payload(query: str, result: KnowledgeAnswer, bundle: KnowledgeImportBundle):
    route_section = _select_route_section(query, result, bundle)
    nodes = _build_route_nodes_from_section(route_section, bundle) if route_section is not None else []

    scenic_area_name = _infer_route_section_area_name(nodes, bundle)
    if scenic_area_name is None:
        focus_spot_name = result.retrieval.get("focus_spot_name")
        fallback_node = _build_focus_spot_route_node(focus_spot_name, bundle)
        if fallback_node is not None:
            nodes = [fallback_node]
        scenic_area_name = _infer_scenic_area_name(bundle, focus_spot_name)

    route_name = _derive_route_name(query, route_section)

    return RoutePayload(
        scenicAreaId=_map_scenic_area_id(scenic_area_name),
        routeId=_build_route_id(route_name, route_section),
        routeName=route_name,
        suitableFor=_guess_route_audience(query, route_section),
        estimatedDurationMinutes=_guess_route_duration_minutes(query, route_section),
        summary=_build_route_summary(result, route_section),
        nodes=nodes,
    )


def _build_service_payload(query: str, result: KnowledgeAnswer):
    service_type = "general"
    title = "服务信息"
    actions: list[ServiceActionPayload] = []

    if "门票" in query or "票价" in query:
        service_type = "ticket"
        title = "票务信息"
    elif "演出" in query or "演艺" in query:
        service_type = "performance"
        title = "演艺安排"
        actions.append(ServiceActionPayload(key="set-reminder", label="设为提醒"))
    elif "开放" in query or "时间" in query:
        service_type = "opening"
        title = "开放信息"
    elif "停车" in query or "交通" in query:
        service_type = "transport"
        title = "交通与停车"

    rows = [ServiceRowPayload(label=title, value=result.answer.split("\n", 1)[0])]

    return ServicePayload(
        serviceType=service_type,
        title=title,
        rows=rows,
        actions=actions,
    )


def _select_route_section(
    query: str,
    result: KnowledgeAnswer,
    bundle: KnowledgeImportBundle,
) -> GuideSectionExtraction | None:
    route_sections = [section for section in bundle.guide_sections if ROUTE_HEADING_KEYWORD in section.heading]
    if not route_sections:
        return None

    reference_titles = {
        reference.get("title")
        for reference in result.references
        if isinstance(reference.get("title"), str)
    }

    best_section: GuideSectionExtraction | None = None
    best_score = float("-inf")

    for index, section in enumerate(route_sections):
        section_text = f"{section.heading} {' '.join(section.paragraphs)}"
        score = float(_score_route_text_match(query, section_text))

        if section.heading in reference_titles:
            score += 40

        for keyword in ROUTE_THEME_KEYWORDS:
            if keyword in query and keyword in section.heading:
                score += 12

        if any(marker in query for marker in ("第一次", "首次")) and "历史文化" in section.heading:
            score += 8

        score -= index * 0.1

        if score > best_score:
            best_score = score
            best_section = section

    return best_section


def _build_route_nodes_from_section(
    route_section: GuideSectionExtraction,
    bundle: KnowledgeImportBundle,
) -> list[RouteNodePayload]:
    plan_text = next(
        (paragraph[len(ROUTE_PLAN_PREFIX):].strip() for paragraph in route_section.paragraphs if paragraph.startswith(ROUTE_PLAN_PREFIX)),
        "",
    )
    if not plan_text:
        return []

    detail_map = _build_route_detail_map(route_section)
    nodes: list[RouteNodePayload] = []

    for raw_node in [item.strip() for item in plan_text.split("→") if item.strip()]:
        title, inline_description = _parse_route_node_label(raw_node)
        spot_record = _find_spot_record_by_title(title, bundle)
        detail_text = detail_map.get(title) or inline_description

        tips: list[str] = []
        if spot_record is not None:
            tips = [item for item in _split_cn_list(spot_record.highlights) if item][:2]

        nodes.append(
            RouteNodePayload(
                spotId=spot_record.matched_scenic_spot_id or spot_record.dataset_spot_id if spot_record is not None else None,
                title=title,
                description=detail_text,
                durationMinutes=_guess_route_node_duration(spot_record, detail_text),
                tips=tips,
            )
        )

    return nodes


def _build_route_detail_map(route_section: GuideSectionExtraction) -> dict[str, str]:
    detail_map: dict[str, str] = {}

    for paragraph in route_section.paragraphs:
        if paragraph.startswith(ROUTE_PLAN_PREFIX):
            continue
        if paragraph.rstrip("：") in ROUTE_META_PREFIXES:
            continue
        if "：" not in paragraph:
            continue

        key, value = paragraph.split("：", 1)
        key = key.strip()
        value = value.strip()
        if key and value and key not in detail_map:
            detail_map[key] = value

    return detail_map


def _parse_route_node_label(value: str) -> tuple[str, str | None]:
    match = re.match(r"^(?P<title>[^（(]+?)(?:[（(](?P<detail>[^）)]+)[）)])?$", value.strip())
    if not match:
        return value.strip(), None

    title = match.group("title").strip()
    detail = match.group("detail")
    return title, detail.strip() if detail else None


def _find_spot_record_by_title(title: str, bundle: KnowledgeImportBundle) -> ScenicSpotExtraction | None:
    for record in bundle.scenic_spot_records:
        if record.spot_name == title:
            return record
    return None


def _guess_route_node_duration(
    spot_record: ScenicSpotExtraction | None,
    detail_text: str | None,
) -> int | None:
    if spot_record is not None:
        return _guess_duration_minutes(spot_record)

    if detail_text:
        minute_match = re.search(r"(\d{1,3})\s*分钟", detail_text)
        if minute_match:
            return int(minute_match.group(1))

    return None


def _infer_route_section_area_name(
    nodes: list[RouteNodePayload],
    bundle: KnowledgeImportBundle,
) -> str | None:
    for node in nodes:
        if not node.spotId:
            continue
        for record in bundle.scenic_spot_records:
            if node.spotId in {record.matched_scenic_spot_id, record.dataset_spot_id}:
                return record.scenic_area_name

    return None


def _build_focus_spot_route_node(
    focus_spot_name: str | None,
    bundle: KnowledgeImportBundle,
) -> RouteNodePayload | None:
    if not isinstance(focus_spot_name, str) or not focus_spot_name:
        return None

    spot_record = next((record for record in bundle.scenic_spot_records if record.spot_name == focus_spot_name), None)
    if spot_record is None:
        return None

    return RouteNodePayload(
        spotId=spot_record.matched_scenic_spot_id or spot_record.dataset_spot_id,
        title=spot_record.spot_name,
        description=spot_record.highlights or spot_record.detailed_description,
        durationMinutes=_guess_duration_minutes(spot_record),
        tips=[item for item in _split_cn_list(spot_record.highlights) if item][:2],
    )


def _derive_route_name(query: str, route_section: GuideSectionExtraction | None) -> str:
    if route_section is not None:
        return route_section.heading

    if "亲子" in query:
        return "亲子友好路线"
    if "历史" in query or "文化" in query:
        return "历史文化路线"
    if "夜" in query:
        return "夜游路线"
    return "推荐游览路线"


def _guess_route_audience(query: str, route_section: GuideSectionExtraction | None) -> list[str]:
    section_heading = route_section.heading if route_section is not None else ""

    if "亲子" in query or "亲子" in section_heading:
        return ["亲子家庭"]
    if "历史" in query or "文化" in query or "历史" in section_heading or "文化" in section_heading:
        return ["历史文化爱好者"]
    if "自然" in query or "风光" in query or "自然" in section_heading or "风光" in section_heading:
        return ["自然风光爱好者"]
    if "夜" in query or "夜游" in section_heading:
        return ["夜游游客"]
    return ["首次到访游客"]


def _guess_route_duration_minutes(query: str, route_section: GuideSectionExtraction | None) -> int | None:
    if route_section is not None:
        hour_match = re.search(r"(\d+(?:\.\d+)?)\s*小时", route_section.heading)
        if hour_match:
            return int(float(hour_match.group(1)) * 60)

        minute_match = re.search(r"(\d{1,3})\s*分钟", route_section.heading)
        if minute_match:
            return int(minute_match.group(1))

    return 180 if "半天" in query else 240


def _build_route_summary(result: KnowledgeAnswer, route_section: GuideSectionExtraction | None) -> str | None:
    answer_summary = result.answer.split("\n", 1)[0].strip()
    if answer_summary:
        return answer_summary

    if route_section is None:
        return None

    for paragraph in route_section.paragraphs:
        if paragraph.startswith(ROUTE_PLAN_PREFIX):
            continue
        if paragraph.rstrip("：") in ROUTE_META_PREFIXES:
            continue
        if paragraph:
            return paragraph

    return None


def _build_route_id(route_name: str, route_section: GuideSectionExtraction | None) -> str:
    slug = _slugify(route_name)
    if slug != "guide":
        return f"route-{slug}"

    if route_section is not None:
        heading = route_section.heading
        if "亲子" in heading:
            return "route-family"
        if "历史" in heading or "文化" in heading:
            return "route-history-culture"
        if "自然" in heading or "风光" in heading:
            return "route-nature"
        if "夜" in heading:
            return "route-night"

    return "route-guide"


def _build_spot_tags(spot_record: ScenicSpotExtraction) -> list[str]:
    raw_values = [
        spot_record.structure_parameters,
        spot_record.core_function,
        spot_record.location,
    ]
    tags: list[str] = []
    for value in raw_values:
        for item in _split_cn_list(value):
            if item and item not in tags:
                tags.append(item)
    return tags[:4]


def _split_cn_list(value: str) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in re.split(r"[、，；。！？\n]", value) if item.strip()]


def _guess_duration_minutes(spot_record: ScenicSpotExtraction) -> int | None:
    text = f"{spot_record.highlights} {spot_record.notes}"
    match = re.search(r"(\d{1,3})\s*分钟", text)
    if match:
        return int(match.group(1))
    return 30


def _map_scenic_area_id(name: str | None) -> str | None:
    if not name:
        return None
    if "拈花湾" in name:
        return "nianhuawan"
    if "灵山" in name:
        return "lingshan"
    return None


def _infer_scenic_area_name(bundle: KnowledgeImportBundle, focus_spot_name: str | None) -> str | None:
    if focus_spot_name:
        spot_record = next((record for record in bundle.scenic_spot_records if record.spot_name == focus_spot_name), None)
        if spot_record:
            return spot_record.scenic_area_name

    if bundle.scenic_spot_records:
        return bundle.scenic_spot_records[0].scenic_area_name

    return None


def _score_route_text_match(query: str, corpus: str) -> int:
    score = 0
    for token in re.split(r"[\s，。！？：；（）()、]+", query):
        token = token.strip()
        if len(token) < 2:
            continue
        if token in corpus:
            score += len(token)
    return score


def _slugify(value: str) -> str:
    ascii_slug = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return ascii_slug or "guide"
