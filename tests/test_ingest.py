# 고정 RSS 피드를 파싱해 Article 목록으로 바꾸는지 검증
from pathlib import Path

from src.news_digest.ingest import parse_feed

FIXTURE = Path(__file__).parent / "fixtures" / "sample_feed.xml"


def test_parse_feed_returns_articles():
    articles = parse_feed(FIXTURE.read_text(encoding="utf-8"), source="연합뉴스", category="정치")

    assert len(articles) == 2
    first = articles[0]
    assert first.title == "첫 번째 기사"
    assert first.link == "https://example.com/1"
    assert first.source == "연합뉴스"
    assert first.category == "정치"
    assert first.summary == "첫 기사 요약"
    assert first.published.year == 2026
