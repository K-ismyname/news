# 한 신문의 기사 목록을 OpenAI로 주제별로 묶어 요약한다
from __future__ import annotations

from openai import OpenAI

from .models import Article, CategoryDigest

SYSTEM = (
    "너는 한국어 뉴스 큐레이터다. 한 신문의 기사들을 주제(섹션)별로 묶어 정리한다. "
    "같은 사건을 다룬 기사는 하나의 이슈로 합치고, 비슷한 주제의 이슈에는 같은 topic "
    "라벨을 달아 묶는다. 각 이슈에 topic(주제 라벨), headline, summary, "
    "source_indices(입력 목록의 0-based 인덱스)를 정확히 채운다."
)


def _build_prompt(articles: list[Article], paper: str) -> str:
    lines = [f"신문: {paper}", "", "기사 목록:"]
    for i, a in enumerate(articles):
        lines.append(f"[{i}] {a.title} — {a.summary}")
    lines.append("")
    lines.append(
        "위 기사들을 주제(섹션)별로 묶어라. 같은 사건은 하나의 이슈로 합치고, "
        "각 이슈에 어울리는 topic 주제 라벨을 달아라. 중요도순으로 정리하라."
    )
    return "\n".join(lines)


def summarize_paper(
    client: OpenAI,
    model: str,
    paper: str,
    articles: list[Article],
) -> CategoryDigest:
    """한 신문의 기사 목록을 주제별로 묶어 요약한 CategoryDigest 를 반환한다."""
    completion = client.beta.chat.completions.parse(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": _build_prompt(articles, paper)},
        ],
        response_format=CategoryDigest,
    )
    return completion.choices[0].message.parsed


def summarize_papers(
    client: OpenAI,
    model: str,
    by_paper: dict[str, list[Article]],
) -> dict[str, CategoryDigest]:
    """신문별로 summarize_paper 를 호출해 결과 dict 를 만든다."""
    return {
        paper: summarize_paper(client, model, paper, articles)
        for paper, articles in by_paper.items()
    }
