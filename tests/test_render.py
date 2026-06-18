# CategoryDigest 목록을 HTML 이메일 본문으로 렌더하는지 검증
from src.news_digest.models import CategoryDigest, Issue
from src.news_digest.render import render_html


def test_render_html_contains_category_and_issue():
    digests = {
        "정치": CategoryDigest(
            issues=[
                Issue(
                    headline="국회 예산안 통과",
                    summary="여야가 합의해 예산안을 통과시켰다.",
                    source_indices=[0],
                )
            ]
        )
    }
    links = {"정치": ["https://example.com/1"]}

    html = render_html(digests, links, date_str="2026-06-18")

    assert "2026-06-18" in html
    assert "정치" in html
    assert "국회 예산안 통과" in html
    assert "https://example.com/1" in html
    assert html.strip().startswith("<")
