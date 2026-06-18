# CategoryDigest 목록을 HTML 이메일 본문으로 렌더하는지 검증
from datetime import datetime, timezone

from src.news_digest.models import Article, CategoryDigest, Issue
from src.news_digest.render import render_html


def _article(title: str, source: str, link: str) -> Article:
    return Article(
        title=title,
        link=link,
        source=source,
        published=datetime(2026, 6, 18, tzinfo=timezone.utc),
        category="정치",
    )


def test_render_html_shows_category_issue_and_sources():
    digests = {
        "정치": CategoryDigest(
            issues=[
                Issue(
                    headline="국회 예산안 통과",
                    summary="여야가 합의해 예산안을 통과시켰다.",
                    source_indices=[0, 1],
                )
            ]
        )
    }
    articles = {
        "정치": [
            _article("a", "연합뉴스", "https://example.com/1"),
            _article("b", "경향신문", "https://example.com/2"),
        ]
    }

    html = render_html(digests, articles, date_str="2026-06-18")

    assert "2026-06-18" in html
    assert "정치" in html
    assert "국회 예산안 통과" in html
    assert "https://example.com/1" in html
    # 각 이슈에 출처 신문사 이름이 표시되어야 한다
    assert "연합뉴스" in html
    assert "경향신문" in html
    assert html.strip().startswith("<")
