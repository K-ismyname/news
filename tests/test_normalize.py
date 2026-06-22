# 24시간 필터 + 카테고리별 그룹화 + 상한/다양화 검증
from datetime import datetime, timedelta, timezone

from src.news_digest.models import Article
from src.news_digest.normalize import (
    cap_balanced,
    filter_recent,
    group_by_category,
    group_by_source,
)


def _article(title: str, category: str, hours_ago: float, source: str = "테스트") -> Article:
    now = datetime(2026, 6, 18, 9, 0, 0, tzinfo=timezone.utc)
    return Article(
        title=title,
        link="https://example.com/" + title,
        source=source,
        published=now - timedelta(hours=hours_ago),
        category=category,
    )


def test_filter_recent_drops_old_articles():
    now = datetime(2026, 6, 18, 9, 0, 0, tzinfo=timezone.utc)
    articles = [_article("새 기사", "정치", 2), _article("오래된 기사", "정치", 30)]

    recent = filter_recent(articles, now=now, hours=24)

    assert [a.title for a in recent] == ["새 기사"]


def test_group_by_category():
    now = datetime(2026, 6, 18, 9, 0, 0, tzinfo=timezone.utc)
    articles = [
        _article("정치1", "정치", 1),
        _article("경제1", "경제", 1),
        _article("정치2", "정치", 1),
    ]

    grouped = group_by_category(articles)

    assert set(grouped.keys()) == {"정치", "경제"}
    assert len(grouped["정치"]) == 2
    assert len(grouped["경제"]) == 1


def test_cap_balanced_limits_and_diversifies():
    # A 신문사 3건 + B 신문사 2건을 상한 4로 자르면, 출처를 번갈아 골라 4건이 된다
    grouped = {
        "정치": [
            _article("A1", "정치", 1, source="A"),
            _article("A2", "정치", 2, source="A"),
            _article("A3", "정치", 3, source="A"),
            _article("B1", "정치", 1, source="B"),
            _article("B2", "정치", 2, source="B"),
        ]
    }

    capped = cap_balanced(grouped, limit=4)

    sources = [a.source for a in capped["정치"]]
    assert len(sources) == 4
    # 라운드로빈: 출처 깊이보다 다양성 우선 → A,B,A,B
    assert sources == ["A", "B", "A", "B"]


def test_group_by_source():
    articles = [
        _article("a", "정치", 1, source="중구신문"),
        _article("b", "정치", 1, source="세무신문"),
        _article("c", "정치", 1, source="중구신문"),
    ]

    grouped = group_by_source(articles)

    assert set(grouped.keys()) == {"중구신문", "세무신문"}
    assert len(grouped["중구신문"]) == 2
    assert len(grouped["세무신문"]) == 1


def test_cap_balanced_keeps_all_when_under_limit():
    grouped = {"경제": [_article("x", "경제", 1, source="A")]}
    capped = cap_balanced(grouped, limit=10)
    assert len(capped["경제"]) == 1
