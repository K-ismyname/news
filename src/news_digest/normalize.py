# 수집된 기사를 24시간 이내로 거르고 카테고리별로 묶는다
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta

from .models import Article


def filter_recent(articles: list[Article], now: datetime, hours: int = 24) -> list[Article]:
    """now 기준 hours 시간 이내에 발행된 기사만 남긴다."""
    cutoff = now - timedelta(hours=hours)
    return [a for a in articles if a.published >= cutoff]


def group_by_category(articles: list[Article]) -> dict[str, list[Article]]:
    """기사를 category 값으로 묶는다 (category None 은 '기타')."""
    grouped: dict[str, list[Article]] = defaultdict(list)
    for a in articles:
        grouped[a.category or "기타"].append(a)
    return dict(grouped)
