# 카테고리별 기사 목록을 Claude 로 요약하고 중복 사건을 묶는다
from __future__ import annotations

import anthropic

from .models import Article, CategoryDigest

SYSTEM = (
    "너는 한국어 뉴스 큐레이터다. 같은 사건을 여러 신문사가 보도한 경우 하나로 묶고, "
    "중요도가 높은 순서로 핵심 이슈를 정리한다. 각 이슈에는 사용한 기사들의 "
    "source_indices(입력 목록의 0-based 인덱스)를 정확히 채운다."
)


def _build_prompt(articles: list[Article], category: str) -> str:
    lines = [f"카테고리: {category}", "", "기사 목록:"]
    for i, a in enumerate(articles):
        lines.append(f"[{i}] ({a.source}) {a.title} — {a.summary}")
    lines.append("")
    lines.append("위 기사들을 같은 사건끼리 묶어 중요도순으로 핵심 이슈를 요약하라.")
    return "\n".join(lines)


def summarize_category(
    client: anthropic.Anthropic,
    model: str,
    category: str,
    articles: list[Article],
) -> CategoryDigest:
    """한 카테고리의 기사 목록을 요약해 CategoryDigest 를 반환한다."""
    response = client.messages.parse(
        model=model,
        max_tokens=16000,
        thinking={"type": "adaptive"},
        system=SYSTEM,
        messages=[{"role": "user", "content": _build_prompt(articles, category)}],
        output_format=CategoryDigest,
    )
    return response.parsed_output


def summarize_all(
    client: anthropic.Anthropic,
    model: str,
    grouped: dict[str, list[Article]],
) -> dict[str, CategoryDigest]:
    """카테고리별로 summarize_category 를 호출해 결과 dict 를 만든다."""
    return {
        category: summarize_category(client, model, category, articles)
        for category, articles in grouped.items()
    }
