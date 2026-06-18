# 24시간 필터 + 카테고리별 그룹화 검증
from datetime import datetime, timedelta, timezone

from src.news_digest.models import Article
from src.news_digest.normalize import filter_recent, group_by_category


def _article(title: str, category: str, hours_ago: float) -> Article:
    now = datetime(2026, 6, 18, 9, 0, 0, tzinfo=timezone.utc)
    return Article(
        title=title,
        link="https://example.com/" + title,
        source="테스트",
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
