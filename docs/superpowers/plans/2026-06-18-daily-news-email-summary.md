# 일일 뉴스 요약 이메일 에이전트 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 매일 아침 한국 신문사 RSS를 수집해 카테고리별로 요약한 HTML 이메일을 발송하는 파이프라인을 만든다.

**Architecture:** 단일 진입점(`main.py`)이 ingest → normalize → summarize → render → send 단계를 순서대로 호출하는 파이프라인. 각 단계는 독립 모듈이며 순수 함수 위주로 작성해 테스트한다. RSS 수집은 `feedparser`, 요약은 Anthropic SDK(`messages.parse` 구조화 출력, 모델 `claude-opus-4-8`), 발송은 표준 라이브러리 `smtplib`.

**Tech Stack:** Python 3.11+, feedparser, anthropic, pydantic, PyYAML, python-dotenv, pytest.

---

## 파일 구조

```
news/
  requirements.txt              # 의존성
  sources.yaml                  # 신문사 RSS URL + 카테고리 매핑 규칙
  .env.example                  # SMTP/수신자/모델 환경변수 템플릿
  src/news_digest/
    __init__.py
    models.py                   # Article, Issue, CategoryDigest 데이터 모델
    config.py                   # sources.yaml + .env 로드
    ingest.py                   # RSS → list[Article] (raw)
    normalize.py                # 24시간 필터 + 공통 카테고리 매핑
    summarize.py                # 카테고리별 Claude 요약
    render.py                   # CategoryDigest → HTML 이메일 본문
    send.py                     # HTML을 SMTP로 발송
    main.py                     # 파이프라인 오케스트레이션
  tests/
    fixtures/sample_feed.xml    # RSS 파싱 테스트용 고정 피드
    test_normalize.py
    test_render.py
    test_ingest.py
    test_config.py
```

각 모듈의 책임:

| 모듈 | 하는 일 | 의존 |
|---|---|---|
| `models` | 단계 간 주고받는 데이터 타입 정의 | pydantic |
| `config` | 설정/자격증명 로드 | PyYAML, python-dotenv |
| `ingest` | 피드 URL → 원시 기사 목록 | feedparser, models |
| `normalize` | 시간 필터 + 카테고리 매핑 | models |
| `summarize` | 카테고리별 LLM 요약·중복 제거 | anthropic, models |
| `render` | 요약 → HTML 문자열 | models |
| `send` | HTML 발송 | smtplib(stdlib) |
| `main` | 위 단계 연결 | 전부 |

---

## Task 1: 프로젝트 골격 + 의존성

**Files:**
- Create: `requirements.txt`
- Create: `src/news_digest/__init__.py`
- Create: `.env.example`

- [ ] **Step 1: requirements.txt 작성**

```
feedparser==6.0.11
anthropic>=0.40
pydantic>=2
PyYAML>=6
python-dotenv>=1
pytest>=8
```

- [ ] **Step 2: 패키지 초기화 파일 생성**

`src/news_digest/__init__.py` (빈 파일이 아니라 역할 주석 한 줄):

```python
# 일일 뉴스 요약 이메일 에이전트 패키지
```

- [ ] **Step 3: .env.example 작성**

```
# Anthropic API 키
ANTHROPIC_API_KEY=sk-ant-...
# 요약 모델 (기본 claude-opus-4-8)
NEWS_DIGEST_MODEL=claude-opus-4-8
# SMTP 설정 (Gmail이면 앱 비밀번호 사용)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=you@gmail.com
SMTP_PASSWORD=app-password-here
# 발신/수신 주소
MAIL_FROM=you@gmail.com
MAIL_TO=you@gmail.com
```

- [ ] **Step 4: 가상환경 생성 및 설치**

Run: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
Expected: 모든 패키지 설치 성공

- [ ] **Step 5: Commit**

```bash
git add requirements.txt src/news_digest/__init__.py .env.example
git commit -m "chore: 뉴스 요약 에이전트 골격 + 의존성"
```

---

## Task 2: 데이터 모델

**Files:**
- Create: `src/news_digest/models.py`

- [ ] **Step 1: models.py 작성**

```python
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
    """카테고리 안의 핵심 이슈 하나 (LLM 출력)."""

    headline: str
    summary: str
    source_indices: list[int]  # 입력 기사 목록에서의 인덱스


class CategoryDigest(BaseModel):
    """한 카테고리의 요약 결과 (LLM 출력)."""

    issues: list[Issue]
```

- [ ] **Step 2: import 확인**

Run: `.venv/bin/python -c "from src.news_digest.models import Article, Issue, CategoryDigest; print('ok')"`
Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add src/news_digest/models.py
git commit -m "feat(models): Article·Issue·CategoryDigest 데이터 모델"
```

---

## Task 3: 설정 로드 (config.py)

**Files:**
- Create: `sources.yaml`
- Create: `src/news_digest/config.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: sources.yaml 작성**

```yaml
# 신문사별 카테고리 RSS 피드 + 공통 카테고리 매핑
# category 는 공통 카테고리(정치/경제/사회/국제/IT) 중 하나
feeds:
  - source: 연합뉴스
    category: 정치
    url: https://www.yna.co.kr/rss/politics.xml
  - source: 연합뉴스
    category: 경제
    url: https://www.yna.co.kr/rss/economy.xml
  - source: 한겨레
    category: 정치
    url: https://www.hani.co.kr/rss/politics/
  - source: 경향신문
    category: 사회
    url: https://www.khan.co.kr/rss/rssdata/society_news.xml
# 카테고리 추가는 위 목록에 feed 항목을 더 넣으면 된다.
```

(주: 실제 RSS URL은 신문사가 바꿀 수 있으므로 Task 8 실행 시 한 번씩 열어 확인한다.)

- [ ] **Step 2: 실패하는 테스트 작성**

`tests/test_config.py`:

```python
# config 로더가 sources.yaml의 feed 목록을 읽는지 검증
from pathlib import Path

from src.news_digest.config import load_feeds


def test_load_feeds_parses_yaml(tmp_path: Path):
    yaml_text = (
        "feeds:\n"
        "  - source: 연합뉴스\n"
        "    category: 정치\n"
        "    url: https://example.com/a.xml\n"
    )
    p = tmp_path / "sources.yaml"
    p.write_text(yaml_text, encoding="utf-8")

    feeds = load_feeds(p)

    assert len(feeds) == 1
    assert feeds[0]["source"] == "연합뉴스"
    assert feeds[0]["category"] == "정치"
    assert feeds[0]["url"] == "https://example.com/a.xml"
```

- [ ] **Step 3: 테스트 실패 확인**

Run: `.venv/bin/python -m pytest tests/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError` 또는 `ImportError: cannot import name 'load_feeds'`

- [ ] **Step 4: config.py 구현**

```python
# sources.yaml 과 .env 환경변수를 읽어오는 설정 로더
from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv


def load_feeds(path: Path) -> list[dict]:
    """sources.yaml 의 feed 목록을 반환한다."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data["feeds"]


def load_settings() -> dict:
    """.env 에서 SMTP·모델·주소 설정을 읽어 dict 로 반환한다."""
    load_dotenv()
    return {
        "model": os.environ.get("NEWS_DIGEST_MODEL", "claude-opus-4-8"),
        "smtp_host": os.environ["SMTP_HOST"],
        "smtp_port": int(os.environ["SMTP_PORT"]),
        "smtp_user": os.environ["SMTP_USER"],
        "smtp_password": os.environ["SMTP_PASSWORD"],
        "mail_from": os.environ["MAIL_FROM"],
        "mail_to": os.environ["MAIL_TO"],
    }
```

- [ ] **Step 5: 테스트 통과 확인**

Run: `.venv/bin/python -m pytest tests/test_config.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add sources.yaml src/news_digest/config.py tests/test_config.py
git commit -m "feat(config): sources.yaml·.env 로더"
```

---

## Task 4: RSS 수집 (ingest.py)

**Files:**
- Create: `tests/fixtures/sample_feed.xml`
- Create: `src/news_digest/ingest.py`
- Test: `tests/test_ingest.py`

- [ ] **Step 1: 고정 피드 fixture 작성**

`tests/fixtures/sample_feed.xml`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>테스트 피드</title>
    <item>
      <title>첫 번째 기사</title>
      <link>https://example.com/1</link>
      <description>첫 기사 요약</description>
      <pubDate>Wed, 18 Jun 2026 08:00:00 +0900</pubDate>
    </item>
    <item>
      <title>두 번째 기사</title>
      <link>https://example.com/2</link>
      <description>둘째 기사 요약</description>
      <pubDate>Wed, 18 Jun 2026 07:30:00 +0900</pubDate>
    </item>
  </channel>
</rss>
```

- [ ] **Step 2: 실패하는 테스트 작성**

`tests/test_ingest.py`:

```python
# 고정 RSS 피드를 파싱해 Article 목록으로 바꾸는지 검증
from pathlib import Path

from src.news_digest.ingest import parse_feed

FIXTURE = Path(__file__).parent / "fixtures" / "sample_feed.xml"


def test_parse_feed_returns_articles():
    articles = parse_feed(FIXTURE.read_text(encoding="utf-8"), source="연합뉴스", category="정치")

    assert len(articles) == 2
    first = articles[0]
    assert first.title == "첫 번째 기사"
    assert first.link == "https://example.com/1"
    assert first.source == "연합뉴스"
    assert first.category == "정치"
    assert first.summary == "첫 기사 요약"
    assert first.published.year == 2026
```

- [ ] **Step 3: 테스트 실패 확인**

Run: `.venv/bin/python -m pytest tests/test_ingest.py -v`
Expected: FAIL — `cannot import name 'parse_feed'`

- [ ] **Step 4: ingest.py 구현**

```python
# RSS 피드를 읽어 Article 목록으로 변환한다
from __future__ import annotations

from datetime import datetime, timezone

import feedparser

from .models import Article


def parse_feed(feed_text: str, source: str, category: str) -> list[Article]:
    """RSS 텍스트를 파싱해 해당 신문사·카테고리의 Article 목록을 만든다."""
    parsed = feedparser.parse(feed_text)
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


def _entry_datetime(entry) -> datetime | None:
    """feedparser 의 published_parsed(struct_time)를 UTC datetime 으로 바꾼다."""
    t = entry.get("published_parsed")
    if t is None:
        return None
    return datetime(*t[:6], tzinfo=timezone.utc)


def fetch_feed(url: str, source: str, category: str) -> list[Article]:
    """URL 에서 피드를 가져와 Article 목록으로 변환한다 (네트워크)."""
    parsed = feedparser.parse(url)
    return parse_feed(_reserialize(parsed), source, category) if False else _from_parsed(parsed, source, category)


def _from_parsed(parsed, source: str, category: str) -> list[Article]:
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
```

> 주: `fetch_feed`는 `feedparser.parse(url)`이 URL을 직접 받으므로 네트워크 호출이다. 테스트는 `parse_feed`(텍스트 입력)로만 한다. `_from_parsed`/`parse_feed`의 중복 루프는 Step 5에서 정리한다.

- [ ] **Step 5: 중복 로직 정리 (리팩터)**

`parse_feed`와 `_from_parsed`가 같은 루프를 가지므로, `parse_feed`가 `feedparser.parse(feed_text)` 후 `_from_parsed`를 호출하도록 통일한다:

```python
# RSS 피드를 읽어 Article 목록으로 변환한다
from __future__ import annotations

from datetime import datetime, timezone

import feedparser

from .models import Article


def _entry_datetime(entry) -> datetime | None:
    t = entry.get("published_parsed")
    if t is None:
        return None
    return datetime(*t[:6], tzinfo=timezone.utc)


def _from_parsed(parsed, source: str, category: str) -> list[Article]:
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
```

- [ ] **Step 6: 테스트 통과 확인**

Run: `.venv/bin/python -m pytest tests/test_ingest.py -v`
Expected: PASS (2건 파싱)

- [ ] **Step 7: Commit**

```bash
git add src/news_digest/ingest.py tests/test_ingest.py tests/fixtures/sample_feed.xml
git commit -m "feat(ingest): RSS → Article 파서"
```

---

## Task 5: 정규화 (normalize.py)

**Files:**
- Create: `src/news_digest/normalize.py`
- Test: `tests/test_normalize.py`

- [ ] **Step 1: 실패하는 테스트 작성**

`tests/test_normalize.py`:

```python
# 24시간 필터 + 카테고리별 그룹화 검증
from datetime import datetime, timedelta, timezone

from src.news_digest.models import Article
from src.news_digest.normalize import filter_recent, group_by_category


def _article(title: str, category: str, hours_ago: float) -> Article:
    now = datetime(2026, 6, 18, 9, 0, 0, tzinfo=timezone.utc)
    return Article(
        title=title,
        link="https://example.com/" + title,
        source="테스트",
        published=now - timedelta(hours=hours_ago),
        category=category,
    )


def test_filter_recent_drops_old_articles():
    now = datetime(2026, 6, 18, 9, 0, 0, tzinfo=timezone.utc)
    articles = [_article("새 기사", "정치", 2), _article("오래된 기사", "정치", 30)]

    recent = filter_recent(articles, now=now, hours=24)

    assert [a.title for a in recent] == ["새 기사"]


def test_group_by_category():
    now = datetime(2026, 6, 18, 9, 0, 0, tzinfo=timezone.utc)
    articles = [
        _article("정치1", "정치", 1),
        _article("경제1", "경제", 1),
        _article("정치2", "정치", 1),
    ]

    grouped = group_by_category(articles)

    assert set(grouped.keys()) == {"정치", "경제"}
    assert len(grouped["정치"]) == 2
    assert len(grouped["경제"]) == 1
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `.venv/bin/python -m pytest tests/test_normalize.py -v`
Expected: FAIL — `cannot import name 'filter_recent'`

- [ ] **Step 3: normalize.py 구현**

```python
# 수집된 기사를 24시간 이내로 거르고 카테고리별로 묶는다
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta

from .models import Article


def filter_recent(articles: list[Article], now: datetime, hours: int = 24) -> list[Article]:
    """now 기준 hours 시간 이내에 발행된 기사만 남긴다."""
    cutoff = now - timedelta(hours=hours)
    return [a for a in articles if a.published >= cutoff]


def group_by_category(articles: list[Article]) -> dict[str, list[Article]]:
    """기사를 category 값으로 묶는다 (category None 은 '기타')."""
    grouped: dict[str, list[Article]] = defaultdict(list)
    for a in articles:
        grouped[a.category or "기타"].append(a)
    return dict(grouped)
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `.venv/bin/python -m pytest tests/test_normalize.py -v`
Expected: PASS (2건)

- [ ] **Step 5: Commit**

```bash
git add src/news_digest/normalize.py tests/test_normalize.py
git commit -m "feat(normalize): 24시간 필터 + 카테고리 그룹화"
```

---

## Task 6: 렌더 (render.py)

**Files:**
- Create: `src/news_digest/render.py`
- Test: `tests/test_render.py`

- [ ] **Step 1: 실패하는 테스트 작성**

`tests/test_render.py`:

```python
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
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `.venv/bin/python -m pytest tests/test_render.py -v`
Expected: FAIL — `cannot import name 'render_html'`

- [ ] **Step 3: render.py 구현**

```python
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
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `.venv/bin/python -m pytest tests/test_render.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/news_digest/render.py tests/test_render.py
git commit -m "feat(render): 카테고리별 HTML 이메일 본문 생성"
```

---

## Task 7: 요약 (summarize.py)

**Files:**
- Create: `src/news_digest/summarize.py`

> 외부 LLM 호출이라 단위 테스트는 생략한다. import 와 프롬프트 구성만 검증하고, 실제 호출은 Task 8 통합 실행에서 확인한다.

- [ ] **Step 1: summarize.py 구현**

```python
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
```

- [ ] **Step 2: import 확인**

Run: `.venv/bin/python -c "from src.news_digest.summarize import summarize_all, summarize_category; print('ok')"`
Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add src/news_digest/summarize.py
git commit -m "feat(summarize): 카테고리별 Claude 요약 (구조화 출력)"
```

---

## Task 8: 발송 + 오케스트레이션 (send.py, main.py)

**Files:**
- Create: `src/news_digest/send.py`
- Create: `src/news_digest/main.py`

> 발송도 외부(SMTP) 연동이라 단위 테스트 대신 통합 실행으로 검증한다.

- [ ] **Step 1: send.py 구현**

```python
# 렌더된 HTML 을 SMTP 로 발송한다
from __future__ import annotations

import smtplib
from email.mime.text import MIMEText


def send_email(html: str, subject: str, settings: dict) -> None:
    """HTML 본문을 settings 의 SMTP 설정으로 발송한다."""
    msg = MIMEText(html, "html", "utf-8")
    msg["Subject"] = subject
    msg["From"] = settings["mail_from"]
    msg["To"] = settings["mail_to"]

    with smtplib.SMTP(settings["smtp_host"], settings["smtp_port"]) as server:
        server.starttls()
        server.login(settings["smtp_user"], settings["smtp_password"])
        server.send_message(msg)
```

- [ ] **Step 2: main.py 구현**

```python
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
```

> 주: `summarize_all`의 `source_indices`는 카테고리별 기사 목록(`grouped[category]`)의 인덱스이고, `links_by_category[category]`도 같은 목록 순서로 만들어지므로 인덱스가 일치한다.

- [ ] **Step 3: 전체 테스트 통과 확인**

Run: `.venv/bin/python -m pytest -v`
Expected: 모든 단위 테스트 PASS

- [ ] **Step 4: RSS URL 유효성 점검**

`sources.yaml`의 각 URL을 실제로 한 번 열어 200 응답·항목 존재를 확인한다. 깨진 URL은 신문사 RSS 안내 페이지에서 최신 주소로 고친다.

Run: `.venv/bin/python -c "import feedparser; [print(f['url'], len(feedparser.parse(f['url']).entries)) for f in __import__('yaml').safe_load(open('sources.yaml'))['feeds']]"`
Expected: 각 URL 옆에 0보다 큰 항목 수

- [ ] **Step 5: 통합 실행 (수동, 자격증명 필요)**

`.env`를 실제 값으로 채운 뒤 실행해 메일 수신을 확인한다.

Run: `.venv/bin/python -m src.news_digest.main`
Expected: `발송 완료: ...` 출력 + 수신함에 카테고리별 요약 메일 도착

- [ ] **Step 6: Commit**

```bash
git add src/news_digest/send.py src/news_digest/main.py
git commit -m "feat: SMTP 발송 + 파이프라인 오케스트레이션"
```

---

## Task 9: 매일 아침 스케줄 (launchd)

**Files:**
- Create: `docs/launchd-setup.md`

- [ ] **Step 1: launchd plist 안내 문서 작성**

`docs/launchd-setup.md` 에 매일 아침 7시 실행용 plist 예시와 설치 명령(`launchctl load`)을 적는다. 절대경로(`.venv/bin/python`, 프로젝트 경로)와 `StandardOutPath`/`StandardErrorPath` 로그 위치를 포함한다. 제약(맥이 켜져 있어야 함)을 명시한다.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>net.dosmas.newsdigest</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/leegahee/workspace/news/.venv/bin/python</string>
    <string>-m</string>
    <string>src.news_digest.main</string>
  </array>
  <key>WorkingDirectory</key><string>/Users/leegahee/workspace/news</string>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>7</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>/Users/leegahee/workspace/news/digest.log</string>
  <key>StandardErrorPath</key><string>/Users/leegahee/workspace/news/digest.err</string>
</dict>
</plist>
```

설치: `launchctl load ~/Library/LaunchAgents/net.dosmas.newsdigest.plist`

- [ ] **Step 2: Commit**

```bash
git add docs/launchd-setup.md
git commit -m "docs: 매일 아침 launchd 스케줄 설정 안내"
```

---

## 자체 검토 결과

- **스펙 커버리지:** RSS 수집(Task 4)·24시간 필터+카테고리(Task 5)·LLM 위임 요약(Task 7)·HTML 이메일(Task 6)·SMTP 발송(Task 8)·launchd 스케줄(Task 9) — 스펙의 6단계 모두 매핑됨. 본문 크롤링 미포함·중복 제거 LLM 위임·로컬 스케줄이라는 세 핵심 결정도 반영됨.
- **타입 일관성:** `Article`/`Issue`/`CategoryDigest`는 Task 2에서 정의하고 이후 동일 시그니처로 사용. `source_indices`(카테고리별 기사 인덱스)와 `links_by_category`(같은 순서)가 일치하도록 main에서 보장.
- **플레이스홀더:** 없음. 모든 코드 스텝에 실제 코드 포함. RSS URL은 Task 8 Step 4에서 검증하도록 명시.
- **모델 ID:** `claude-opus-4-8` + adaptive thinking + `messages.parse` 구조화 출력 — claude-api 스킬 기준 확인됨.
