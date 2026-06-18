# 수집→정규화→요약→렌더→발송 파이프라인을 실행하는 진입점
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import anthropic

from . import ingest, normalize, render, send, summarize
from .config import load_feeds, load_settings
from .models import Article

SOURCES_PATH = Path(__file__).resolve().parents[2] / "sources.yaml"


def collect(feeds: list[dict]) -> list[Article]:
    """모든 피드를 수집해 하나의 Article 목록으로 합친다."""
    articles: list[Article] = []
    for feed in feeds:
        articles.extend(ingest.fetch_feed(feed["url"], feed["source"], feed["category"]))
    return articles


def run() -> None:
    settings = load_settings()
    feeds = load_feeds(SOURCES_PATH)
    now = datetime.now(timezone.utc)

    articles = normalize.filter_recent(collect(feeds), now=now, hours=24)
    grouped = normalize.group_by_category(articles)

    client = anthropic.Anthropic()
    digests = summarize.summarize_all(client, settings["model"], grouped)

    links_by_category = {
        category: [a.link for a in arts] for category, arts in grouped.items()
    }
    date_str = now.astimezone().strftime("%Y-%m-%d")
    html = render.render_html(digests, links_by_category, date_str)

    send.send_email(html, subject=f"[{date_str}] 오늘의 뉴스 요약", settings=settings)
    print(f"발송 완료: {date_str}, 카테고리 {len(digests)}개")


if __name__ == "__main__":
    run()
