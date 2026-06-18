# RSS 피드를 읽어 Article 목록으로 변환한다
from __future__ import annotations

from datetime import datetime, timezone

import feedparser

from .models import Article


def _entry_datetime(entry) -> datetime | None:
    """기사 발행시각을 UTC datetime 으로 반환한다.

    신문사마다 RSS 날짜 필드가 달라(연합=pubDate, 한겨레·경향=dc:date 등)
    feedparser 가 published_parsed 또는 updated_parsed 중 하나만 채운다.
    둘 다 없으면 None.
    """
    t = entry.get("published_parsed") or entry.get("updated_parsed")
    if t is None:
        return None
    return datetime(*t[:6], tzinfo=timezone.utc)


def _from_parsed(parsed, source: str, category: str) -> list[Article]:
    """feedparser 파싱 결과를 Article 목록으로 변환한다."""
    articles: list[Article] = []
    for entry in parsed.entries:
        published = _entry_datetime(entry)
        if published is None:
            continue
        articles.append(
            Article(
                title=entry.get("title", "").strip(),
                link=entry.get("link", ""),
                source=source,
                published=published,
                summary=entry.get("summary", "").strip(),
                category=category,
            )
        )
    return articles


def parse_feed(feed_text: str, source: str, category: str) -> list[Article]:
    """RSS 텍스트를 파싱해 Article 목록을 만든다 (테스트용)."""
    return _from_parsed(feedparser.parse(feed_text), source, category)


def fetch_feed(url: str, source: str, category: str) -> list[Article]:
    """URL 에서 피드를 가져와 Article 목록으로 변환한다 (네트워크)."""
    return _from_parsed(feedparser.parse(url), source, category)
