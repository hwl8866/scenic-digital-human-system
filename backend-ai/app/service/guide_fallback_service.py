from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.service.rag_service import KnowledgeAnswer, RetrievedContext


CATEGORY_LABELS = {
    "history_culture": "历史文化",
    "route_recommendation": "路线推荐",
    "performance_experience": "演艺体验",
    "travel_tips": "游览贴士",
    "service_info": "服务信息",
    "spot_commentary": "景点讲解",
}


def build_no_match_answer(bundle_generated_at: str) -> "KnowledgeAnswer":
    from app.service.rag_service import KnowledgeAnswer

    return KnowledgeAnswer(
        answer=(
            "我暂时还没在当前景区知识库里检索到直接对应的内容。"
            "你可以换一种问法，或者直接问景点看点、路线推荐、开放信息、演艺安排。"
        ),
        references=[],
        follow_up_questions=[
            "灵山胜境有哪些必看景点？",
            "第一次来灵山胜境怎么安排路线？",
            "景区里有哪些适合拍照打卡的地方？",
        ],
        retrieval={
            "mode": "no-match",
            "matched_faqs": 0,
            "matched_chunks": 0,
            "bundle_generated_at": bundle_generated_at,
            "focus_spot_name": None,
            "intent": None,
        },
    )


def build_extractive_answer(
    query: str,
    retrieved: "RetrievedContext",
    bundle_generated_at: str,
    references: list[dict[str, Any]],
) -> "KnowledgeAnswer":
    from app.service.rag_service import KnowledgeAnswer

    best_faq = retrieved.faq_hits[0] if retrieved.faq_hits else None
    answer_sections: list[str] = []
    lead = _build_lead_answer(query, best_faq, retrieved)

    if lead:
        answer_sections.append(lead)

    support = _build_supporting_summary(query, retrieved)
    if support:
        answer_sections.append(support)

    close = _build_close_line(retrieved)
    if close:
        answer_sections.append(close)

    return KnowledgeAnswer(
        answer="\n\n".join(answer_sections),
        references=references,
        follow_up_questions=build_follow_up_questions(query, retrieved),
        retrieval={
            "matched_faqs": len(retrieved.faq_hits),
            "matched_chunks": len(retrieved.chunk_hits),
            "bundle_generated_at": bundle_generated_at,
            "intent": retrieved.intent,
        },
    )


def build_follow_up_questions(query: str, retrieved: "RetrievedContext") -> list[str]:
    suggestions: list[str] = []

    if retrieved.focus_spot_name:
        suggestions.append(f"{retrieved.focus_spot_name}适合停留多久？")
        suggestions.append(f"{retrieved.focus_spot_name}附近还有哪些值得一起看的点？")

    if "route_recommendation" in retrieved.query_categories:
        suggestions.append("如果只有半天时间，推荐保留哪几个点？")
    if "history_culture" in retrieved.query_categories:
        suggestions.append("灵山胜境里还有哪些地方最能体现佛教文化？")
    if "performance_experience" in retrieved.query_categories:
        suggestions.append("哪些演艺项目更适合第一次来的游客？")
    if "travel_tips" in retrieved.query_categories:
        suggestions.append("第一次来灵山胜境，游玩顺序怎么安排更省力？")

    if "路线" not in query and "怎么游" not in query:
        suggestions.append("如果只有半天时间，推荐怎么安排路线？")
    if "开放" not in query and "时间" not in query:
        suggestions.append("景区里有哪些项目需要卡时间去看？")

    deduped: list[str] = []
    for item in suggestions:
        if item not in deduped:
            deduped.append(item)
    return deduped[:3]


def build_prompt_context(retrieved: "RetrievedContext") -> str:
    lines: list[str] = []

    for index, item in enumerate(retrieved.faq_hits[:3], start=1):
        scenic_prefix = f"（景点：{item.scenic_spot_name}）" if item.scenic_spot_name else ""
        lines.append(f"[FAQ {index}] 问题：{item.record.question}{scenic_prefix}\n答案：{item.record.answer}")

    for index, item in enumerate(retrieved.chunk_hits[:4], start=1):
        scenic_prefix = f"（景点：{item.scenic_spot_name}）" if item.scenic_spot_name else ""
        lines.append(f"[CHUNK {index}] 标题：{item.record.title}{scenic_prefix}\n内容：{item.record.content}")

    return "\n\n".join(lines)


def _build_lead_answer(query: str, best_faq: Any, retrieved: "RetrievedContext") -> str:
    raw_text = ""
    if best_faq is not None and getattr(best_faq.record, "answer", "").strip():
        raw_text = best_faq.record.answer
    elif retrieved.chunk_hits:
        first = _clean_text(retrieved.chunk_hits[0].record.content)
        if first:
            raw_text = first

    if raw_text:
        return _render_spoken_lead(query, _trim_answer_opening(raw_text), retrieved)

    return ""


def _build_supporting_summary(query: str, retrieved: "RetrievedContext") -> str:
    snippets: list[str] = []
    seen: set[str] = set()

    for hit in retrieved.chunk_hits:
        title = _strip_category_prefix(hit.record.title)
        if title in seen:
            continue
        content = _summarize_text(hit.record.content, max_chars=34)
        if not content:
            continue
        snippets.append(_render_spoken_support(title, content, retrieved))
        seen.add(title)
        if len(snippets) >= 2:
            break

    if not snippets:
        return ""

    return " ".join(snippets[:2])


def _build_close_line(retrieved: "RetrievedContext") -> str:
    return ""


def _strip_category_prefix(title: str) -> str:
    return title.split("·", 1)[-1] if "·" in title else title


def _summarize_text(text: str, max_chars: int) -> str:
    clean = _clean_text(text)
    if len(clean) <= max_chars:
        return clean

    sentences = [part.strip() for part in clean.replace("；", "。").split("。") if part.strip()]
    if not sentences:
        return clean[:max_chars].rstrip("，、；") + "…"

    summary = sentences[0]
    if len(summary) > max_chars:
        return summary[:max_chars].rstrip("，、；") + "…"
    return summary + ("。" if not summary.endswith("。") else "")


def _clean_text(text: str) -> str:
    return " ".join(text.split()).strip()


def _trim_answer_opening(text: str) -> str:
    clean = _clean_text(text)
    prefixes = (
        "景区概况与",
        "景区概况：",
        "景区概况",
        "根据景区知识库，",
        "关于历史文化，",
        "关于景区信息，",
    )
    for prefix in prefixes:
        if clean.startswith(prefix):
            clean = clean[len(prefix):].lstrip("：:，, ")

    return clean


def _render_spoken_lead(query: str, text: str, retrieved: "RetrievedContext") -> str:
    core = _summarize_text(text, max_chars=64).rstrip("。")
    if not core:
        return ""

    opener = _pick_spoken_opener(query, retrieved)

    if retrieved.focus_spot_name:
        return f"{opener}{retrieved.focus_spot_name}最值得听的，先抓这一点，{core}。"

    if "history_culture" in retrieved.query_categories:
        return f"{opener}灵山胜境的历史文化，核心就在这里，{core}。"

    if "route_recommendation" in retrieved.query_categories:
        return f"{opener}这条路线怎么走更顺，重点就是，{core}。"

    if "performance_experience" in retrieved.query_categories:
        return f"{opener}如果你主要想看体验内容，先记住这句，{core}。"

    if "travel_tips" in retrieved.query_categories:
        return f"{opener}如果你边走边听，这句最有用，{core}。"

    return f"{opener}{core}。"


def _render_spoken_support(title: str, content: str, retrieved: "RetrievedContext") -> str:
    clean_content = content.rstrip("。")
    if "history_culture" in retrieved.query_categories:
        return f"再看一个点，{title}也很关键，{clean_content}。"

    if "route_recommendation" in retrieved.query_categories:
        return f"顺着往下走，{title}别错过，{clean_content}。"

    if "performance_experience" in retrieved.query_categories:
        return f"还有个值得留意的点，就是{title}，{clean_content}。"

    if retrieved.focus_spot_name:
        return f"另外，{title}也可以一起听，{clean_content}。"

    return f"再补一句，{title}的重点是，{clean_content}。"


def _pick_spoken_opener(query: str, retrieved: "RetrievedContext") -> str:
    if retrieved.focus_spot_name:
        choices = [
            "很高兴为你介绍，",
            "下面我给你讲讲，",
            "说到这个景点，",
        ]
    elif "history_culture" in retrieved.query_categories:
        choices = [
            "很高兴为你介绍，",
            "下面我带你从文化这条线看看，",
            "说到这座景区的文化底色，",
        ]
    elif "route_recommendation" in retrieved.query_categories:
        choices = [
            "下面我给你顺一顺，",
            "如果你现在准备开逛，",
            "这条线我给你简单讲，",
        ]
    elif "performance_experience" in retrieved.query_categories:
        choices = [
            "下面我给你挑重点说，",
            "如果你想听体验感更强的部分，",
            "说到现场体验，",
        ]
    elif "travel_tips" in retrieved.query_categories:
        choices = [
            "下面我直接说实用的，",
            "如果你是边走边听，",
            "这一段我尽量给你讲得好用一点，",
        ]
    else:
        choices = [
            "很高兴为你介绍，",
            "下面我给你简单讲讲，",
            "这个问题我直接说重点，",
        ]

    return choices[_stable_choice_index(query, len(choices))]


def _stable_choice_index(seed: str, size: int) -> int:
    if size <= 0:
        return 0
    return sum(ord(char) for char in seed) % size
