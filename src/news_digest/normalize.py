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


def group_by_source(articles: list[Article]) -> dict[str, list[Article]]:
    """기사를 신문사(source)별로 묶는다 (신문별 분리 발송용)."""
    grouped: dict[str, list[Article]] = defaultdict(list)
    for a in articles:
        grouped[a.source].append(a)
    return dict(grouped)


def cap_balanced(
    grouped: dict[str, list[Article]], limit: int
) -> dict[str, list[Article]]:
    """카테고리별 기사 수를 limit 으로 제한하되, 신문사를 번갈아 골라 다양성을 유지한다.

    각 신문사 안에서는 최신순으로 고르고, 신문사 간에는 라운드로빈으로 한 건씩
    돌아가며 채운다. 한 신문사가 상한을 독점하지 않게 하고 LLM 프롬프트 크기도
    제한한다(토큰 한도 초과 방지).
    """
    out: dict[str, list[Article]] = {}
    for category, arts in grouped.items():
        by_source: dict[str, list[Article]] = {}
        for a in sorted(arts, key=lambda x: x.published, reverse=True):
            by_source.setdefault(a.source, []).append(a)

        picked: list[Article] = []
        round_i = 0
        while len(picked) < limit:
            progressed = False
            for queue in by_source.values():
                if round_i < len(queue):
                    picked.append(queue[round_i])
                    progressed = True
                    if len(picked) >= limit:
                        break
            if not progressed:
                break
            round_i += 1
        out[category] = picked
    return out
