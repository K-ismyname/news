# 카테고리별 요약을 HTML 이메일 본문으로 만든다
from __future__ import annotations

import html as html_lib

from .models import CategoryDigest


def render_html(
    digests: dict[str, CategoryDigest],
    links_by_category: dict[str, list[str]],
    date_str: str,
) -> str:
    """카테고리별 요약과 원문 링크를 받아 HTML 문자열을 반환한다."""
    parts: list[str] = [f"<h1>{html_lib.escape(date_str)} 뉴스 요약</h1>"]
    for category, digest in digests.items():
        parts.append(f"<h2>{html_lib.escape(category)}</h2>")
        links = links_by_category.get(category, [])
        for issue in digest.issues:
            parts.append(f"<h3>{html_lib.escape(issue.headline)}</h3>")
            parts.append(f"<p>{html_lib.escape(issue.summary)}</p>")
            srcs = [links[i] for i in issue.source_indices if 0 <= i < len(links)]
            if srcs:
                anchors = " · ".join(
                    f'<a href="{html_lib.escape(u)}">원문</a>' for u in srcs
                )
                parts.append(f"<p>{anchors}</p>")
    return "\n".join(parts)
