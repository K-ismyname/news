# 한 신문의 주제별 요약을 HTML 이메일 본문으로 만든다
from __future__ import annotations

import html as html_lib

from .models import Article, CategoryDigest

# 이메일 클라이언트(Gmail 등)는 <style> 태그를 떼는 경우가 있어 인라인 스타일을 쓴다.
_WRAP = "font-family:-apple-system,'Apple SD Gothic Neo',sans-serif;max-width:640px;margin:0 auto;color:#222;line-height:1.6;"
_H1 = "font-size:22px;margin:0 0 4px;"
_TOPIC = "background:#1a73e8;color:#fff;padding:10px 14px;border-radius:6px;font-size:18px;margin:24px 0 14px;"
_ISSUE = "margin:0 0 16px;padding:0 0 14px 0;border-bottom:1px solid #eee;"
_HEAD = "font-size:16px;margin:0 0 6px;"
_BODY = "margin:0 0 6px;"
_SRC = "margin:0;font-size:13px;color:#888;"
_LINK = "color:#1a73e8;text-decoration:none;"
_FOOTER = "margin-top:28px;padding-top:14px;border-top:1px solid #eee;font-size:13px;color:#aaa;"


def _article_links(issue, arts: list[Article]) -> str:
    """이슈가 참조한 기사들의 원문 링크를 만든다(같은 링크 중복 제거)."""
    links: list[str] = []
    for i in issue.source_indices:
        if 0 <= i < len(arts) and arts[i].link not in links:
            links.append(arts[i].link)
    return " · ".join(
        f'<a href="{html_lib.escape(u)}" style="{_LINK}">원문</a>' for u in links
    )


def _group_by_topic(digest: CategoryDigest) -> dict[str, list]:
    """이슈를 topic 라벨로 묶는다(처음 나온 순서 유지)."""
    groups: dict[str, list] = {}
    for issue in digest.issues:
        groups.setdefault(issue.topic or "기타", []).append(issue)
    return groups


def render_paper(
    paper: str,
    digest: CategoryDigest,
    articles: list[Article],
    date_str: str,
) -> str:
    """한 신문의 주제별 요약을 HTML 문자열로 만든다."""
    parts: list[str] = [f'<div style="{_WRAP}">']
    parts.append(
        f'<h1 style="{_H1}">{html_lib.escape(date_str)} {html_lib.escape(paper)} 주간 요약</h1>'
    )
    for topic, issues in _group_by_topic(digest).items():
        parts.append(f'<h2 style="{_TOPIC}">{html_lib.escape(topic)}</h2>')
        for issue in issues:
            parts.append(f'<div style="{_ISSUE}">')
            parts.append(f'<h3 style="{_HEAD}">{html_lib.escape(issue.headline)}</h3>')
            parts.append(f'<p style="{_BODY}">{html_lib.escape(issue.summary)}</p>')
            links = _article_links(issue, articles)
            if links:
                parts.append(f'<p style="{_SRC}">{links}</p>')
            parts.append("</div>")
    parts.append(f'<p style="{_FOOTER}">청년인턴 장영애</p>')
    parts.append("</div>")
    return "\n".join(parts)
