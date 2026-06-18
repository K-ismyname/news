# 카테고리별 요약을 HTML 이메일 본문으로 만든다
from __future__ import annotations

import html as html_lib

from .models import Article, CategoryDigest

# 이메일 클라이언트(Gmail 등)는 <style> 태그를 떼는 경우가 있어 인라인 스타일을 쓴다.
_WRAP = "font-family:-apple-system,'Apple SD Gothic Neo',sans-serif;max-width:640px;margin:0 auto;color:#222;line-height:1.6;"
_H1 = "font-size:22px;margin:0 0 4px;"
_CAT = "background:#1a73e8;color:#fff;padding:10px 14px;border-radius:6px;font-size:18px;margin:0 0 14px;"
_ISSUE = "margin:0 0 16px;padding:0 0 14px 0;border-bottom:1px solid #eee;"
_HEAD = "font-size:16px;margin:0 0 6px;"
_BODY = "margin:0 0 6px;"
_SRC = "margin:0;font-size:13px;color:#888;"
_LINK = "color:#1a73e8;text-decoration:none;"
_FOOTER = "margin-top:28px;padding-top:14px;border-top:1px solid #eee;font-size:13px;color:#aaa;"


def _source_links(issue, arts: list[Article]) -> str:
    """이슈가 참조한 기사들의 출처를 신문사별로 중복 제거해 링크 문자열로 만든다.

    같은 신문사면 한 번만, 대표 링크는 그 신문사의 첫 기사.
    """
    by_source: dict[str, str] = {}
    for i in issue.source_indices:
        if 0 <= i < len(arts):
            by_source.setdefault(arts[i].source, arts[i].link)
    return " · ".join(
        f'<a href="{html_lib.escape(link)}" style="{_LINK}">{html_lib.escape(src)}</a>'
        for src, link in by_source.items()
    )


def render_html(
    digests: dict[str, CategoryDigest],
    articles_by_category: dict[str, list[Article]],
    date_str: str,
) -> str:
    """카테고리별 요약과 출처(신문사별 1개 링크)를 받아 HTML 문자열을 반환한다."""
    parts: list[str] = [f'<div style="{_WRAP}">']
    parts.append(f'<h1 style="{_H1}">{html_lib.escape(date_str)} 뉴스 요약</h1>')
    for category, digest in digests.items():
        parts.append('<div style="margin-top:28px;">')
        parts.append(f'<h2 style="{_CAT}">{html_lib.escape(category)}</h2>')
        arts = articles_by_category.get(category, [])
        for issue in digest.issues:
            parts.append(f'<div style="{_ISSUE}">')
            parts.append(f'<h3 style="{_HEAD}">{html_lib.escape(issue.headline)}</h3>')
            parts.append(f'<p style="{_BODY}">{html_lib.escape(issue.summary)}</p>')
            links = _source_links(issue, arts)
            if links:
                parts.append(f'<p style="{_SRC}">출처: {links}</p>')
            parts.append("</div>")
        parts.append("</div>")
    parts.append(f'<p style="{_FOOTER}">청년인턴 장영애</p>')
    parts.append("</div>")
    return "\n".join(parts)
