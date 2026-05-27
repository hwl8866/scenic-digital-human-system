from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from app.schemas.knowledge_import import (
    FaqRecord,
    KnowledgeChunkRecord,
    KnowledgeImportBundle,
    ScenicSpotExtraction,
)
from app.service.guide_fallback_service import (
    build_extractive_answer,
    build_follow_up_questions,
    build_no_match_answer,
    build_prompt_context,
)
from app.service.guide_intent_service import (
    OPERATIONAL_KEYWORDS,
    detect_query_intent,
    extract_matched_spot_names,
    has_explicit_spot,
    is_global_intent,
    normalize_text,
    query_ngrams,
    query_tokens,
)
from app.service.knowledge_import_service import DEFAULT_JSON_OUTPUT, build_knowledge_bundle

logger = logging.getLogger("uvicorn.error")

LLM_RESPONSE_SCHEMA = {
    "name": "guide_answer",
    "schema": {
        "type": "object",
        "properties": {
            "answer": {"type": "string"},
            "follow_up_questions": {
                "type": "array",
                "items": {"type": "string"},
                "maxItems": 3,
            },
        },
        "required": ["answer", "follow_up_questions"],
        "additionalProperties": False,
    },
    "strict": True,
}


@dataclass
class RetrievedFaq:
    record: FaqRecord
    scenic_spot_name: str | None
    score: float


@dataclass
class RetrievedChunk:
    record: KnowledgeChunkRecord
    scenic_spot_name: str | None
    score: float


@dataclass
class RetrievedContext:
    faq_hits: list[RetrievedFaq]
    chunk_hits: list[RetrievedChunk]
    focus_spot_name: str | None
    intent: str | None
    query_categories: list[str]


@dataclass
class KnowledgeAnswer:
    answer: str
    references: list[dict[str, Any]]
    follow_up_questions: list[str]
    retrieval: dict[str, Any]


@dataclass
class LLMConfig:
    api_key: str
    base_url: str
    model: str
    timeout_seconds: float
    api_style: str


_BUNDLE_CACHE: KnowledgeImportBundle | None = None
_BUNDLE_CACHE_MTIME: float | None = None

GUIDE_QUERY_CATEGORY_RULES = [
    ("history_culture", ("历史", "文化", "渊源", "缘起", "典故", "佛教", "艺术", "传承")),
    ("route_recommendation", ("路线", "怎么游", "怎么走", "顺序", "安排", "半天", "一日", "推荐路线")),
    ("performance_experience", ("演艺", "演出", "表演", "灌浴", "互动", "体验", "夜游", "值得体验")),
    ("travel_tips", ("第一次", "第一次来", "实用建议", "怎么玩", "怎么逛", "注意什么", "提醒", "适合")),
    ("service_info", ("开放", "时间", "门票", "购票", "交通", "停车", "服务", "客服")),
    ("spot_commentary", ("看点", "亮点", "特色", "介绍", "讲讲", "看看")),
]

STRUCTURED_FIELD_SPECS = [
    {
        "name": "location",
        "keywords": ("位置", "在哪里", "在哪", "哪儿", "什么位置", "具体位置"),
        "label": "具体位置",
        "getter": lambda record: record.location,
    },
    {
        "name": "structure_parameters",
        "keywords": ("多高", "多大", "规模", "参数", "建筑参数", "景观参数", "尺寸"),
        "label": "建筑/景观参数",
        "getter": lambda record: record.structure_parameters,
    },
    {
        "name": "core_function",
        "keywords": ("做什么", "功能", "用途", "核心功能", "干什么"),
        "label": "核心功能",
        "getter": lambda record: record.core_function,
    },
    {
        "name": "cultural_meaning",
        "keywords": ("文化", "寓意", "内涵", "象征", "意义", "为什么", "讲究"),
        "label": "文化内涵",
        "getter": lambda record: record.cultural_meaning,
    },
    {
        "name": "detailed_description",
        "keywords": ("介绍", "讲讲", "详细", "详情", "是什么", "看看", "简介"),
        "label": "详细介绍",
        "getter": lambda record: record.detailed_description,
    },
    {
        "name": "highlights",
        "keywords": ("亮点", "看点", "值得看", "特色", "好玩", "推荐"),
        "label": "游玩亮点",
        "getter": lambda record: record.highlights,
    },
    {
        "name": "opening_info",
        "keywords": ("开放", "开放时间", "演艺", "表演", "演出", "几点", "什么时候"),
        "label": "演艺/开放信息",
        "getter": lambda record: record.opening_info,
    },
]

SUPPORTED_RESPONSE_LANGUAGES = {
    "zh": "Simplified Chinese",
    "zh-cn": "Simplified Chinese",
    "en": "English",
    "en-us": "English",
    "ja": "Japanese",
    "ja-jp": "Japanese",
    "ko": "Korean",
    "ko-kr": "Korean",
}


def answer_scenic_question(query: str, response_language: str | None = None) -> KnowledgeAnswer:
    normalized_query = query.strip()
    bundle = load_knowledge_bundle()
    retrieved = retrieve_context(normalized_query, bundle)
    normalized_response_language = normalize_response_language(response_language)
    llm_config = load_llm_config()

    if normalized_response_language == "zh-CN":
        structured_answer = _build_structured_spot_answer(
            normalized_query,
            retrieved,
            bundle,
            normalized_response_language,
        )
        if structured_answer is not None:
            return _finalize_answer(normalized_query, structured_answer)

    if not retrieved.faq_hits and not retrieved.chunk_hits:
        no_match = build_no_match_answer(bundle.generated_at)
        no_match.retrieval["response_language"] = normalized_response_language
        return _finalize_answer(
            normalized_query,
            _localize_non_chinese_answer(no_match, normalized_query, normalized_response_language, llm_config),
        )

    if normalized_response_language == "zh-CN" and _should_bypass_llm_for_structured_query(normalized_query, retrieved, bundle):
        fallback = build_extractive_answer(
            normalized_query,
            retrieved,
            bundle.generated_at,
            build_references(retrieved),
        )
        fallback.retrieval["mode"] = "extractive-fallback"
        fallback.retrieval["focus_spot_name"] = retrieved.focus_spot_name
        fallback.retrieval["intent"] = retrieved.intent
        fallback.retrieval["response_language"] = normalized_response_language
        return _finalize_answer(normalized_query, fallback)

    if llm_config is not None:
        llm_answer = generate_answer_with_llm(
            normalized_query,
            retrieved,
            bundle,
            llm_config,
            normalized_response_language,
        )
        if llm_answer is not None:
            llm_answer.retrieval.update(
                {
                    "mode": "retrieval-augmented-generation",
                    "matched_faqs": len(retrieved.faq_hits),
                    "matched_chunks": len(retrieved.chunk_hits),
                    "bundle_generated_at": bundle.generated_at,
                    "focus_spot_name": retrieved.focus_spot_name,
                    "intent": retrieved.intent,
                    "response_language": normalized_response_language,
                }
            )
            return _finalize_answer(normalized_query, llm_answer)

    fallback = build_extractive_answer(
        normalized_query,
        retrieved,
        bundle.generated_at,
        build_references(retrieved),
    )
    fallback.retrieval["mode"] = "extractive-fallback"
    fallback.retrieval["focus_spot_name"] = retrieved.focus_spot_name
    fallback.retrieval["intent"] = retrieved.intent
    fallback.retrieval["response_language"] = normalized_response_language
    return _finalize_answer(
        normalized_query,
        _localize_non_chinese_answer(fallback, normalized_query, normalized_response_language, llm_config),
    )


def _finalize_answer(query: str, answer: KnowledgeAnswer) -> KnowledgeAnswer:
    _log_guide_answer(query, answer)
    return answer


def _log_guide_answer(query: str, answer: KnowledgeAnswer) -> None:
    retrieval = answer.retrieval
    logger.info(
        "guide_answer query=%r response_language=%s mode=%s intent=%s focus_spot=%s matched_faqs=%s matched_chunks=%s translated=%s answer_preview=%r",
        _preview_text(query, 80),
        retrieval.get("response_language", "zh-CN"),
        retrieval.get("mode", "unknown"),
        retrieval.get("intent") or "-",
        retrieval.get("focus_spot_name") or "-",
        retrieval.get("matched_faqs", 0),
        retrieval.get("matched_chunks", 0),
        "translation_provider" in retrieval,
        _preview_text(answer.answer, 120),
    )


def _preview_text(text: str, limit: int) -> str:
    normalized = " ".join(text.split())
    if len(normalized) <= limit:
        return normalized
    return f"{normalized[:limit].rstrip()}..."


def _should_bypass_llm_for_structured_query(
    query: str,
    retrieved: RetrievedContext,
    bundle: KnowledgeImportBundle,
) -> bool:
    if retrieved.intent in {"opening", "ticket", "route"}:
        return True

    scenic_names = [record.spot_name for record in bundle.scenic_spot_records]
    if has_explicit_spot(query, scenic_names) and retrieved.focus_spot_name:
        return True

    return False


def load_knowledge_bundle() -> KnowledgeImportBundle:
    global _BUNDLE_CACHE, _BUNDLE_CACHE_MTIME

    bundle_path = DEFAULT_JSON_OUTPUT
    current_mtime = bundle_path.stat().st_mtime if bundle_path.exists() else None

    if _BUNDLE_CACHE is not None and _BUNDLE_CACHE_MTIME == current_mtime:
        return _BUNDLE_CACHE

    if bundle_path.exists():
        payload = json.loads(bundle_path.read_text(encoding="utf-8"))
        if _bundle_payload_needs_refresh(payload):
            bundle = build_knowledge_bundle()
        else:
            bundle = KnowledgeImportBundle.model_validate(payload)
    else:
        bundle = build_knowledge_bundle()

    _BUNDLE_CACHE = bundle
    _BUNDLE_CACHE_MTIME = current_mtime
    return bundle


def _bundle_payload_needs_refresh(payload: dict[str, Any]) -> bool:
    guide_sections = payload.get("guide_sections")
    if not isinstance(guide_sections, list) or not guide_sections:
        return False

    return any("category" not in item for item in guide_sections if isinstance(item, dict))


def retrieve_context(query: str, bundle: KnowledgeImportBundle) -> RetrievedContext:
    scenic_name_by_id = {
        record.matched_scenic_spot_id: record.spot_name
        for record in bundle.scenic_spot_records
        if record.matched_scenic_spot_id
    }
    scenic_names = [record.spot_name for record in bundle.scenic_spot_records]

    intent = detect_query_intent(query)
    query_categories = _detect_query_categories(query)
    faq_hits = _rank_faqs(
        query,
        bundle.faq_items,
        scenic_name_by_id,
        scenic_names,
        intent,
        query_categories,
    )
    chunk_hits = _rank_chunks(
        query,
        bundle.knowledge_chunks,
        scenic_name_by_id,
        scenic_names,
        intent,
        query_categories,
    )
    focus_spot_name = _detect_focus_spot_name(query, faq_hits, chunk_hits, scenic_names)
    if is_global_intent(intent) and not has_explicit_spot(query, scenic_names):
        focus_spot_name = None

    filtered_faq_hits = _filter_faq_hits(query, faq_hits, focus_spot_name, intent, limit=3)
    filtered_chunk_hits = _filter_hits_by_focus_spot(
        _select_supporting_chunks(filtered_faq_hits[0] if filtered_faq_hits else None, chunk_hits, limit=5),
        None if is_global_intent(intent) and not has_explicit_spot(query, scenic_names) else focus_spot_name,
        limit=3 if is_global_intent(intent) else 4,
    )

    return RetrievedContext(
        faq_hits=filtered_faq_hits,
        chunk_hits=filtered_chunk_hits,
        focus_spot_name=focus_spot_name,
        intent=intent,
        query_categories=query_categories,
    )


def load_llm_config() -> LLMConfig | None:
    llm_enabled = os.getenv("GUIDE_LLM_ENABLED", "").strip().lower()
    if llm_enabled not in {"1", "true", "yes", "on"}:
        return None

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None

    return LLMConfig(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/"),
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini",
        timeout_seconds=float(os.getenv("OPENAI_TIMEOUT_SECONDS", "30")),
        api_style=os.getenv("OPENAI_API_STYLE", "auto").strip().lower() or "auto",
    )


def generate_answer_with_llm(
    query: str,
    retrieved: RetrievedContext,
    bundle: KnowledgeImportBundle,
    config: LLMConfig,
    response_language: str,
) -> KnowledgeAnswer | None:
    prompt_context = build_prompt_context(retrieved)
    if not prompt_context:
        return None

    references = build_references(retrieved)

    if config.api_style in {"auto", "responses"}:
        try:
            answer = _generate_with_responses_api(
                query,
                prompt_context,
                bundle,
                references,
                retrieved,
                config,
                response_language,
            )
            if answer is not None:
                return answer
        except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError):
            if config.api_style == "responses":
                return None

    if config.api_style in {"auto", "chat_completions", "chat-completions"}:
        try:
            return _generate_with_chat_completions(
                query,
                prompt_context,
                bundle,
                references,
                retrieved,
                config,
                response_language,
            )
        except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError):
            return None

    return None


def _generate_with_responses_api(
    query: str,
    prompt_context: str,
    bundle: KnowledgeImportBundle,
    references: list[dict[str, Any]],
    retrieved: RetrievedContext,
    config: LLMConfig,
    response_language: str,
) -> KnowledgeAnswer | None:
    payload = {
        "model": config.model,
        "input": [
            {
                "role": "developer",
                "content": [{"type": "input_text", "text": _system_prompt(response_language)}],
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": _user_prompt(query, bundle.generated_at, prompt_context, response_language),
                    }
                ],
            },
        ],
        "text": {
            "format": {
                "type": "json_schema",
                "name": LLM_RESPONSE_SCHEMA["name"],
                "schema": LLM_RESPONSE_SCHEMA["schema"],
                "strict": LLM_RESPONSE_SCHEMA["strict"],
            }
        },
    }

    response_payload = _post_json(f"{config.base_url}/responses", payload, config)
    output_text = response_payload.get("output_text")
    if not isinstance(output_text, str) or not output_text.strip():
        return None

    parsed = json.loads(output_text)
    return _build_llm_answer(parsed, references, retrieved, config, "responses")


def _generate_with_chat_completions(
    query: str,
    prompt_context: str,
    bundle: KnowledgeImportBundle,
    references: list[dict[str, Any]],
    retrieved: RetrievedContext,
    config: LLMConfig,
    response_language: str,
) -> KnowledgeAnswer | None:
    payload = {
        "model": config.model,
        "messages": [
            {"role": "system", "content": _system_prompt(response_language)},
            {"role": "user", "content": _user_prompt(query, bundle.generated_at, prompt_context, response_language)},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": LLM_RESPONSE_SCHEMA,
        },
        "temperature": 0.2,
    }

    response_payload = _post_json(f"{config.base_url}/chat/completions", payload, config)
    choices = response_payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return None

    message = choices[0].get("message", {})
    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        return None

    parsed = json.loads(content)
    return _build_llm_answer(parsed, references, retrieved, config, "chat_completions")


def _build_llm_answer(
    parsed: dict[str, Any],
    references: list[dict[str, Any]],
    retrieved: RetrievedContext,
    config: LLMConfig,
    api_style: str,
) -> KnowledgeAnswer | None:
    answer = str(parsed.get("answer", "")).strip()
    follow_up_questions = [
        str(item).strip()
        for item in parsed.get("follow_up_questions", [])
        if str(item).strip()
    ][:3]

    if not answer:
        return None

    return KnowledgeAnswer(
        answer=answer,
        references=references,
        follow_up_questions=follow_up_questions or build_follow_up_questions("", retrieved),
        retrieval={
            "provider": "openai-compatible",
            "model": config.model,
            "api_style": api_style,
        },
    )


def _localize_non_chinese_answer(
    answer: KnowledgeAnswer,
    query: str,
    response_language: str,
    config: LLMConfig | None,
) -> KnowledgeAnswer:
    normalized_language = normalize_response_language(response_language)
    if normalized_language == "zh-CN" or config is None:
        return answer

    translated = _translate_answer_with_llm(answer, query, normalized_language, config)
    if translated is None:
        return answer

    translated.retrieval.update(answer.retrieval)
    translated.retrieval["translation_provider"] = "openai-compatible"
    translated.retrieval["translation_model"] = config.model
    translated.retrieval["response_language"] = normalized_language
    return translated


def _translate_answer_with_llm(
    answer: KnowledgeAnswer,
    query: str,
    response_language: str,
    config: LLMConfig,
) -> KnowledgeAnswer | None:
    payload = {
        "model": config.model,
        "messages": [
            {
                "role": "system",
                "content": _translation_system_prompt(response_language),
            },
            {
                "role": "user",
                "content": _translation_user_prompt(query, answer, response_language),
            },
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": LLM_RESPONSE_SCHEMA,
        },
        "temperature": 0.1,
    }

    try:
        response_payload = _post_json(f"{config.base_url}/chat/completions", payload, config)
    except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError):
        return None

    choices = response_payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return None

    message = choices[0].get("message", {})
    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        return None

    parsed = json.loads(content)
    translated_answer = str(parsed.get("answer", "")).strip()
    translated_follow_ups = [
        str(item).strip()
        for item in parsed.get("follow_up_questions", [])
        if str(item).strip()
    ][:3]

    if not translated_answer:
        return None

    return KnowledgeAnswer(
        answer=translated_answer,
        references=answer.references,
        follow_up_questions=translated_follow_ups or answer.follow_up_questions,
        retrieval={},
    )


def _post_json(url: str, payload: dict[str, Any], config: LLMConfig) -> dict[str, Any]:
    request = urllib.request.Request(
        url=url,
        data=json.dumps(payload).encode("utf-8"),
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


def _system_prompt(response_language: str) -> str:
    language_instruction = _language_instruction(response_language)
    return (
        "你是灵山胜境景区的数字导游。"
        "请严格依据提供的知识库片段作答，不要编造未出现的事实。"
        "回答要像现场导游一样自然、亲切、可信。"
        "优先回答用户真正关心的核心问题，再补充少量有用信息。"
        "如果知识库没有明确给出事实、顺序、距离、时长、位置关系，就不要自行补全。"
        "尤其不要补写景点路线链条、朝圣顺序、空间关系，除非上下文中已经明确写出。"
        "不确定时必须明确说“根据当前知识库，暂时只能确认……”。"
        "只允许使用当前提供的上下文，不要引用未出现在上下文里的景点。"
        "如果问题是开放时间、门票客服、路线顺序这类运营信息，优先回答这些信息本身，不要转而讲景点看点。"
        f"{language_instruction}"
        "输出必须是 JSON，并包含 answer 和 follow_up_questions。"
    )


def _user_prompt(query: str, bundle_generated_at: str, prompt_context: str, response_language: str) -> str:
    return (
        f"用户问题：{query}\n\n"
        f"目标回答语言：{response_language}\n\n"
        f"知识库生成时间：{bundle_generated_at}\n\n"
        f"可用上下文：\n{prompt_context}"
    )


def _translation_system_prompt(response_language: str) -> str:
    language_instruction = _language_instruction(response_language)
    return (
        "You are a translation and rewriting assistant for a scenic guide. "
        "Translate the provided answer and follow-up questions into the target language. "
        "Preserve facts exactly, keep the guide tone natural, and do not add or remove information. "
        "Keep scenic spot names and proper nouns accurate and recognizable. "
        "Do not answer in Chinese unless the target language is zh-CN. "
        f"{language_instruction}"
        ' Return JSON with keys "answer" and "follow_up_questions" only.'
    )


def _translation_user_prompt(query: str, answer: KnowledgeAnswer, response_language: str) -> str:
    follow_ups = "\n".join(f"- {item}" for item in answer.follow_up_questions) or "- "
    return (
        f"Original user question:\n{query}\n\n"
        f"Target response language: {response_language}\n\n"
        f"Answer to translate:\n{answer.answer}\n\n"
        f"Follow-up questions to translate:\n{follow_ups}"
    )


def normalize_response_language(value: str | None) -> str:
    normalized = (value or "").strip().lower().replace("_", "-")
    if not normalized:
        return "zh-CN"

    if normalized in SUPPORTED_RESPONSE_LANGUAGES:
        canonical_map = {
            "zh": "zh-CN",
            "zh-cn": "zh-CN",
            "en": "en-US",
            "en-us": "en-US",
            "ja": "ja-JP",
            "ja-jp": "ja-JP",
            "ko": "ko-KR",
            "ko-kr": "ko-KR",
        }
        return canonical_map[normalized]

    return "zh-CN"


def _language_instruction(response_language: str) -> str:
    normalized = normalize_response_language(response_language).lower()
    if normalized == "en-us":
        return "请使用自然、简洁的英文回答，并保持导游讲解口吻。"
    if normalized == "ja-jp":
        return "请使用自然、礼貌的日语回答，并保持导游讲解口吻。"
    if normalized == "ko-kr":
        return "请使用自然、清晰的韩语回答，并保持导游讲解口吻。"
    return "请使用自然、清晰的简体中文回答，并保持导游讲解口吻。"


def build_references(retrieved: RetrievedContext) -> list[dict[str, Any]]:
    references: list[dict[str, Any]] = []

    for item in retrieved.faq_hits[:3]:
        references.append(
            {
                "type": "faq",
                "title": item.record.question,
                "scenic_spot_name": item.scenic_spot_name,
                "score": round(item.score, 2),
            }
        )

    for item in retrieved.chunk_hits[:4]:
        references.append(
            {
                "type": "chunk",
                "title": item.record.title,
                "scenic_spot_name": item.scenic_spot_name,
                "score": round(item.score, 2),
            }
        )

    return references


def _build_structured_spot_answer(
    query: str,
    retrieved: RetrievedContext,
    bundle: KnowledgeImportBundle,
    response_language: str,
) -> KnowledgeAnswer | None:
    scenic_names = [record.spot_name for record in bundle.scenic_spot_records]
    if not has_explicit_spot(query, scenic_names):
        return None

    if not retrieved.focus_spot_name:
        return None

    spot_record = next(
        (record for record in bundle.scenic_spot_records if record.spot_name == retrieved.focus_spot_name),
        None,
    )
    if spot_record is None:
        return None

    matched_fields = _match_structured_fields(query)
    if not matched_fields:
        if not _looks_like_structured_spot_query(query, retrieved.focus_spot_name):
            return None
        matched_fields = ["detailed_description", "highlights"]

    sections: list[str] = []
    for field_name in matched_fields:
        field_spec = next((item for item in STRUCTURED_FIELD_SPECS if item["name"] == field_name), None)
        if field_spec is None:
            continue
        content = str(field_spec["getter"](spot_record)).strip()
        if not content:
            continue
        sections.append(f"{field_spec['label']}：{content}")

    if not sections:
        return None

    references = [
        {
            "type": "structured-spot-record",
            "title": f"{spot_record.spot_name}景点结构化数据",
            "scenic_spot_name": spot_record.spot_name,
            "score": 100.0,
        }
    ]

    answer = f"根据《灵山胜境 景点结构化数据集》中的官方内容，{spot_record.spot_name}的相关信息如下：\n" + "\n".join(sections)

    return KnowledgeAnswer(
        answer=answer,
        references=references,
        follow_up_questions=_build_structured_follow_ups(spot_record, matched_fields),
        retrieval={
            "mode": "structured-spot-record",
            "matched_faqs": len(retrieved.faq_hits),
            "matched_chunks": len(retrieved.chunk_hits),
            "bundle_generated_at": bundle.generated_at,
            "focus_spot_name": retrieved.focus_spot_name,
            "intent": retrieved.intent,
            "response_language": response_language,
            "structured_fields": matched_fields,
            "query_categories": retrieved.query_categories,
        },
    )


def _match_structured_fields(query: str) -> list[str]:
    matched: list[str] = []
    for field_spec in STRUCTURED_FIELD_SPECS:
        if any(keyword in query for keyword in field_spec["keywords"]):
            matched.append(field_spec["name"])
    return matched


def _looks_like_structured_spot_query(query: str, focus_spot_name: str) -> bool:
    generic_keywords = ("介绍", "讲讲", "是什么", "看点", "亮点", "特色", "位置", "在哪", "文化", "寓意")
    if focus_spot_name in query and any(keyword in query for keyword in generic_keywords):
        return True
    return False


def _build_structured_follow_ups(record: ScenicSpotExtraction, matched_fields: list[str]) -> list[str]:
    suggestions = [
        f"{record.spot_name}还有哪些游玩亮点？",
        f"{record.spot_name}的文化内涵是什么？",
        f"{record.spot_name}的演艺或开放信息有哪些要注意？",
    ]

    if "highlights" in matched_fields:
        suggestions.insert(0, f"{record.spot_name}具体在景区什么位置？")
    if "location" in matched_fields:
        suggestions.insert(0, f"{record.spot_name}最值得看的亮点是什么？")

    deduped: list[str] = []
    for item in suggestions:
        if item not in deduped:
            deduped.append(item)
    return deduped[:3]


def _detect_focus_spot_name(
    query: str,
    faq_hits: list[RetrievedFaq],
    chunk_hits: list[RetrievedChunk],
    scenic_names: list[str],
) -> str | None:
    explicit_match = next((name for name in scenic_names if name and name in query), None)
    if explicit_match:
        return explicit_match

    return None


def _filter_faq_hits(
    query: str,
    faq_hits: list[RetrievedFaq],
    focus_spot_name: str | None,
    intent: str | None,
    limit: int,
) -> list[RetrievedFaq]:
    if not faq_hits:
        return []

    if intent == "opening":
        opening_hits = [
            item
            for item in faq_hits
            if any(keyword in item.record.question or keyword in item.record.answer for keyword in OPERATIONAL_KEYWORDS["opening"])
        ]
        if opening_hits:
            no_spot_hits = [item for item in opening_hits if not item.scenic_spot_name]
            spot_hits = [item for item in opening_hits if item.scenic_spot_name]
            return (no_spot_hits + spot_hits)[:limit]

    if is_global_intent(intent) and not focus_spot_name:
        return faq_hits[:limit]

    return _filter_hits_by_focus_spot(faq_hits, focus_spot_name, limit=limit)


def _filter_hits_by_focus_spot(hits: list[Any], focus_spot_name: str | None, limit: int) -> list[Any]:
    if not hits:
        return []

    if not focus_spot_name:
        return hits[:limit]

    focused_hits = [item for item in hits if getattr(item, "scenic_spot_name", None) == focus_spot_name]
    if focused_hits:
        return focused_hits[:limit]

    return hits[:limit]


def _rank_faqs(
    query: str,
    faq_items: list[FaqRecord],
    scenic_name_by_id: dict[str, str],
    scenic_names: list[str],
    intent: str | None,
    query_categories: list[str],
) -> list[RetrievedFaq]:
    ranked: list[RetrievedFaq] = []
    matched_spot_names = extract_matched_spot_names(query, scenic_names)

    for item in faq_items:
        corpus = " ".join([item.question, item.answer, *item.tags])
        lexical_score = _score_text_match(query, corpus)
        score = lexical_score + (item.priority * 0.8)

        scenic_spot_name = scenic_name_by_id.get(item.scenic_spot_id) if item.scenic_spot_id else None
        if scenic_spot_name and scenic_spot_name in matched_spot_names:
            score += 18

        if intent and any(keyword in item.question or keyword in item.answer for keyword in OPERATIONAL_KEYWORDS[intent]):
            score += 22
            if intent in {"opening", "ticket"} and not scenic_spot_name:
                score += 10

        score += _score_category_alignment(
            query_categories,
            [item.question, item.answer, *item.tags],
        )

        if lexical_score <= 0 and not (scenic_spot_name and scenic_spot_name in matched_spot_names):
            continue
        if score <= 0:
            continue

        ranked.append(RetrievedFaq(record=item, scenic_spot_name=scenic_spot_name, score=score))

    ranked.sort(key=lambda item: item.score, reverse=True)
    return ranked[:6]


def _rank_chunks(
    query: str,
    chunks: list[KnowledgeChunkRecord],
    scenic_name_by_id: dict[str, str],
    scenic_names: list[str],
    intent: str | None,
    query_categories: list[str],
) -> list[RetrievedChunk]:
    ranked: list[RetrievedChunk] = []
    matched_spot_names = extract_matched_spot_names(query, scenic_names)

    for chunk in chunks:
        scenic_spot_name = scenic_name_by_id.get(chunk.scenic_spot_id) if chunk.scenic_spot_id else None
        corpus = " ".join([chunk.title, chunk.content, *chunk.keywords])
        score = _score_text_match(query, corpus)

        if scenic_spot_name and scenic_spot_name in matched_spot_names:
            score += 16
        if chunk.title and any(token in chunk.title for token in query_tokens(query)):
            score += 6
        if intent and any(keyword in chunk.title or keyword in chunk.content for keyword in OPERATIONAL_KEYWORDS[intent]):
            score += 14
        score += _score_category_alignment(
            query_categories,
            [chunk.title, chunk.content, *chunk.keywords],
        )
        if score <= 0:
            continue

        ranked.append(RetrievedChunk(record=chunk, scenic_spot_name=scenic_spot_name, score=score))

    ranked.sort(key=lambda item: item.score, reverse=True)
    return ranked[:10]


def _select_supporting_chunks(
    best_faq: RetrievedFaq | None,
    chunk_hits: list[RetrievedChunk],
    limit: int,
) -> list[RetrievedChunk]:
    if not chunk_hits:
        return []

    top_score = chunk_hits[0].score
    scenic_spot_name = best_faq.scenic_spot_name if best_faq else None
    seen_titles: set[str] = set()
    selected: list[RetrievedChunk] = []

    for chunk in chunk_hits:
        if chunk.record.title in seen_titles:
            continue
        if chunk.score < max(8.0, top_score * 0.6) and not (
            scenic_spot_name and chunk.scenic_spot_name == scenic_spot_name
        ):
            continue
        seen_titles.add(chunk.record.title)
        selected.append(chunk)
        if len(selected) >= limit:
            break

    return selected


def _score_text_match(query: str, corpus: str) -> float:
    normalized_query = normalize_text(query)
    normalized_corpus = normalize_text(corpus)
    if not normalized_query or not normalized_corpus:
        return 0

    score = 0.0
    if normalized_query in normalized_corpus:
        score += len(normalized_query) * 2 + 16

    for token in query_tokens(query):
        normalized_token = normalize_text(token)
        if normalized_token and normalized_token in normalized_corpus:
            score += len(normalized_token) + 2

    for ngram in query_ngrams(normalized_query):
        if ngram in normalized_corpus:
            score += 0.8

    return score


def _detect_query_categories(query: str) -> list[str]:
    matched: list[str] = []
    for category, keywords in GUIDE_QUERY_CATEGORY_RULES:
        if any(keyword in query for keyword in keywords):
            matched.append(category)
    return matched


def _score_category_alignment(query_categories: list[str], values: list[str]) -> float:
    if not query_categories:
        return 0.0

    corpus = " ".join(value for value in values if value).lower()
    score = 0.0
    for category in query_categories:
        if category.lower() in corpus:
            score += 10.0
        rule_keywords = next((keywords for name, keywords in GUIDE_QUERY_CATEGORY_RULES if name == category), ())
        if any(keyword.lower() in corpus for keyword in rule_keywords):
            score += 12.0

    return score
