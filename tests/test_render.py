# 신문 1통을 주제 섹션으로 렌더하는지 검증
from datetime import datetime, timezone

from src.news_digest.models import Article, CategoryDigest, Issue
from src.news_digest.render import render_paper


def _article(title: str, link: str) -> Article:
    return Article(
        title=title,
        link=link,
        source="중구신문",
        published=datetime(2026, 6, 18, tzinfo=timezone.utc),
        category="중구",
    )


def test_render_paper_groups_issues_by_topic():
    digest = CategoryDigest(
        issues=[
            Issue(topic="구정·행정", headline="남산자락숲길 프로그램", summary="중구가 운영한다.", source_indices=[0]),
            Issue(topic="구정·행정", headline="중구 예산 편성", summary="예산을 늘렸다.", source_indices=[1]),
            Issue(topic="인사", headline="원내수석 재임명", summary="다시 임명됐다.", source_indices=[2]),
        ]
    )
    articles = [
        _article("a", "https://example.com/1"),
        _article("b", "https://example.com/2"),
        _article("c", "https://example.com/3"),
    ]

    html = render_paper("중구신문", digest, articles, date_str="2026-06-18")

    assert "2026-06-18" in html
    assert "중구신문" in html
    # 주제 섹션이 표시된다 (한 번씩)
    assert html.count("구정·행정") == 1
    assert html.count("인사") == 1
    # 이슈 헤드라인과 원문 링크
    assert "남산자락숲길 프로그램" in html
    assert "https://example.com/3" in html
    # 하단 푸터
    assert "청년인턴 장영애" in html
    assert html.strip().startswith("<")
