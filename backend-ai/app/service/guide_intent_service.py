from __future__ import annotations

import re

TOKEN_SPLIT_RE = re.compile(r"[\s,，。！？；：、（）()\[\]{}\"'“”‘’/+-]+")

OPERATIONAL_KEYWORDS = {
    "opening": ["开放", "开放时间", "几点", "时间", "营业", "全天", "入园"],
    "route": ["路线", "怎么走", "顺序", "沿着", "之后", "接下来", "经过", "步行"],
    "ticket": ["门票", "购票", "客服", "预约", "票价"],
}

ROUTE_KEYWORDS = ("路线", "怎么走", "推荐", "游览", "半天", "亲子", "夜游")
SERVICE_KEYWORDS = ("门票", "票价", "开放", "时间", "演出", "演艺", "停车", "交通")
GREETING_KEYWORDS = ("你好", "嗨", "在吗")


def detect_query_intent(query: str) -> str | None:
    for intent, keywords in OPERATIONAL_KEYWORDS.items():
        if any(keyword in query for keyword in keywords):
            return intent
    return None


def is_global_intent(intent: str | None) -> bool:
    return intent in {"opening", "ticket"}


def has_explicit_spot(query: str, scenic_names: list[str]) -> bool:
    return any(name and name in query for name in scenic_names)


def extract_matched_spot_names(query: str, scenic_names: list[str]) -> set[str]:
    return {name for name in scenic_names if name and name in query}


def query_tokens(query: str) -> list[str]:
    return [token for token in TOKEN_SPLIT_RE.split(query) if token]


def normalize_text(value: str) -> str:
    return "".join(query_tokens(value)).lower()


def query_ngrams(value: str) -> list[str]:
    ngrams: list[str] = []
    max_size = min(6, len(value))
    for size in range(2, max_size + 1):
        for index in range(0, len(value) - size + 1):
            token = value[index:index + size]
            if token not in ngrams:
                ngrams.append(token)
    return ngrams
