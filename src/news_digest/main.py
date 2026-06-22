# 수집→정규화→요약→렌더→발송 파이프라인을 실행하는 진입점
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from openai import OpenAI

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

    articles = normalize.filter_recent(collect(feeds), now=now, hours=settings["window_hours"])
    by_paper = normalize.group_by_source(articles)
    by_paper = normalize.cap_balanced(by_paper, settings["max_per_category"])

    client = OpenAI(max_retries=5)
    date_str = now.astimezone().strftime("%Y-%m-%d")

    # 신문별로 따로 요약하고 따로 메일을 보낸다.
    for paper, arts in by_paper.items():
        digest = summarize.summarize_paper(client, settings["model"], paper, arts)
        html = render.render_paper(paper, digest, arts, date_str)
        send.send_email(html, subject=f"[{date_str}] {paper} 주간 요약", settings=settings)
        print(f"발송: {paper} ({len(arts)}건, 이슈 {len(digest.issues)}개)")

    print(f"완료: {len(by_paper)}개 신문, {date_str}")


if __name__ == "__main__":
    run()
