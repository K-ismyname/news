# 파이프라인 단계 간 주고받는 데이터 타입 정의
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class Article(BaseModel):
    """수집된 기사 한 건."""

    title: str
    link: str
    source: str  # 신문사 이름
    published: datetime
    summary: str = ""  # RSS description (없으면 빈 문자열)
    category: str | None = None  # 공통 카테고리 (정규화 후 채워짐)


class Issue(BaseModel):
    """핵심 이슈 하나 (LLM 출력). 같은 신문 안에서 topic(주제 섹션)으로 묶인다."""

    topic: str  # 주제(섹션) 라벨 — 예: 구정·행정, 인사, 지방선거
    headline: str
    summary: str
    source_indices: list[int]  # 입력 기사 목록에서의 인덱스


class CategoryDigest(BaseModel):
    """한 신문의 요약 결과 (LLM 출력). 주제별로 묶인 이슈 목록."""

    issues: list[Issue]
