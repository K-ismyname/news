# 일일 뉴스 요약 이메일 에이전트

매일 아침, 한국 신문사들의 RSS를 수집해 **카테고리별로 정리·요약한 HTML 이메일**을 자동으로 보내주는 파이프라인이다. 여러 신문사를 가로질러 모은 뒤 같은 사건은 하나로 묶고, 중요도순으로 핵심 이슈만 추려 보여준다.

- **결과물의 뼈대는 카테고리**(정치·경제·사회 등)다. 신문사는 카테고리를 채우기 위한 수집 소스일 뿐이다.
- 요약은 **OpenAI(gpt-4o)** 가 담당하며, 중복 사건 묶기도 LLM이 처리한다(별도 클러스터링 파이프라인 없음).
- 매일 정해진 시각에 macOS `launchd`가 자동 실행한다.

---

## 동작 흐름

```
[수집]        →   [정규화·필터]      →   [요약]            →   [렌더]          →   [발송]
 RSS 피드          24시간 필터 +          OpenAI(gpt-4o)        HTML 이메일          SMTP(Gmail)
 (sources.yaml)    공통 카테고리 그룹      카테고리별 요약        출처 신문사명 포함
                                                                                       ▲
                                                                            launchd (매일 09:00)
```

매일 09:00에 `launchd`가 `python -m src.news_digest.main`을 실행하면 위 단계가 순서대로 돈다.

1. **수집** — `sources.yaml`에 적힌 신문사별 카테고리 RSS를 `feedparser`로 읽어 기사 목록을 만든다.
2. **정규화·필터** — 최근 24시간 이내 기사만 남기고, 공통 카테고리로 묶는다.
3. **요약** — 카테고리별 기사 목록을 OpenAI에 통째로 넘겨 "같은 사건은 묶고 중요도순으로 핵심 이슈를 요약"하게 한다. 출력은 구조화(JSON 스키마)로 받는다.
4. **렌더** — 요약 결과를 카테고리 섹션으로 나눈 HTML 이메일 본문으로 만든다. 각 이슈에 출처 신문사명을 링크로 단다(같은 신문사는 한 번만).
5. **발송** — Gmail SMTP로 보낸다.

---

## 디렉터리 구조

```
news/
├── README.md                    # 이 문서
├── requirements.txt             # 의존성
├── sources.yaml                 # 신문사 RSS URL + 카테고리 매핑
├── .env.example                 # 환경변수 템플릿
├── .env                         # 실제 키·자격증명 (git 제외)
├── .gitignore
├── src/news_digest/
│   ├── __init__.py
│   ├── models.py                # Article / Issue / CategoryDigest 데이터 타입
│   ├── config.py                # sources.yaml + .env 로드
│   ├── ingest.py                # RSS → Article 목록
│   ├── normalize.py             # 24시간 필터 + 카테고리 그룹화
│   ├── summarize.py             # 카테고리별 OpenAI 요약
│   ├── render.py                # CategoryDigest → HTML 이메일 본문
│   ├── send.py                  # HTML을 SMTP로 발송
│   └── main.py                  # 파이프라인 진입점 (run)
├── tests/
│   ├── fixtures/sample_feed.xml
│   ├── test_config.py
│   ├── test_ingest.py
│   ├── test_normalize.py
│   └── test_render.py
└── docs/
    ├── launchd-setup.md         # 매일 9시 스케줄 설정 안내
    └── superpowers/             # 설계 spec + 구현 계획
```

### 모듈별 책임

| 모듈 | 하는 일 | 핵심 함수 |
|---|---|---|
| `models` | 단계 간 주고받는 데이터 타입 정의 | `Article`, `Issue`, `CategoryDigest` |
| `config` | 설정·자격증명 로드 | `load_feeds`, `load_settings` |
| `ingest` | RSS 피드 → 기사 목록 | `fetch_feed`, `parse_feed` |
| `normalize` | 시간 필터 + 카테고리 그룹화 | `filter_recent`, `group_by_category` |
| `summarize` | 카테고리별 LLM 요약·중복 묶음 | `summarize_all`, `summarize_category` |
| `render` | 요약 → HTML 문자열 | `render_html` |
| `send` | HTML 발송 | `send_email` |
| `main` | 위 단계 연결 | `run` |

### 데이터 타입

- **`Article`** — 기사 한 건. `title`, `link`, `source`(신문사), `published`(발행시각), `summary`(RSS 요약), `category`.
- **`Issue`** — 카테고리 안의 핵심 이슈. `headline`, `summary`, `source_indices`(입력 기사 목록에서의 인덱스). LLM이 채운다.
- **`CategoryDigest`** — 한 카테고리의 요약 결과. `issues: list[Issue]`.

`source_indices`로 이슈와 원문 기사를 잇는다. 렌더 단계에서 이 인덱스로 기사의 출처·링크를 찾아 붙인다.

---

## 설정

### 1. `sources.yaml` — 수집 소스

신문사별 카테고리 RSS를 정의한다. 신문사·카테고리를 추가하려면 항목만 더 넣으면 된다(코드 수정 불필요).

```yaml
feeds:
  - source: 연합뉴스
    category: 정치
    url: https://www.yna.co.kr/rss/politics.xml
  - source: 경향신문
    category: 사회
    url: https://www.khan.co.kr/rss/rssdata/society_news.xml
```

`category`는 사용자가 보게 될 공통 카테고리 이름이다. 같은 카테고리에 여러 신문사를 넣으면 함께 묶여 요약된다.

### 2. `.env` — 키와 자격증명

`.env.example`을 복사해 `.env`를 만들고 값을 채운다. `.env`는 `.gitignore`에 포함돼 커밋되지 않는다.

```
OPENAI_API_KEY=sk-...
NEWS_DIGEST_MODEL=gpt-4o        # 요약 모델 (기본 gpt-4o)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587                   # STARTTLS 포트
SMTP_USER=you@gmail.com
SMTP_PASSWORD=<Gmail 앱 비밀번호 16자리>
MAIL_FROM=you@gmail.com
MAIL_TO=받는사람@gmail.com
```

> **Gmail 앱 비밀번호:** 일반 로그인 비밀번호로는 SMTP 발송이 막혀 있다. 계정에 2단계 인증을 켠 뒤 <https://myaccount.google.com/apppasswords> 에서 16자리 앱 비밀번호를 발급받아 `SMTP_PASSWORD`에 넣는다.

---

## 설치

```bash
cd news
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

의존성: `feedparser`, `openai`, `pydantic`, `PyYAML`, `python-dotenv`, `pytest`.

---

## 실행

### 수동 1회 실행 (실제 발송)

```bash
cd news
.venv/bin/python -m src.news_digest.main
# → "발송 완료: 2026-06-18, 카테고리 3개"
```

### 매일 자동 실행 (launchd)

매일 오전 9시 자동 발송이 `launchd`에 등록돼 있다. 등록·해제·시각 변경·로그 위치는 [docs/launchd-setup.md](docs/launchd-setup.md) 참고.

```bash
launchctl list | grep newsdigest        # 등록 확인
launchctl start net.dosmas.newsdigest   # 즉시 1회 테스트
```

> **제약:** launchd 방식은 그 시각에 맥이 켜져 있어야(절전이면 깨어 있어야) 동작한다. 꺼져 있으면 그 회차는 건너뛴다.

---

## 테스트

```bash
cd news
.venv/bin/python -m pytest -q
```

순수 로직(설정 로드, RSS 파싱, 24시간 필터·그룹화, HTML 렌더)을 단위 테스트로 검증한다. 외부 연동인 요약(OpenAI)과 발송(SMTP)은 단위 테스트 대신 실제 1회 실행으로 확인한다.

---

## 커스터마이징

- **신문사·카테고리 추가** → `sources.yaml`에 `feed` 항목 추가.
- **요약 모델 변경** → `.env`의 `NEWS_DIGEST_MODEL`(예: `gpt-4.1`).
- **요약 방식·톤 변경** → `summarize.py`의 `SYSTEM` 프롬프트와 `_build_prompt` 수정.
- **이메일 모양 변경** → `render.py`의 인라인 스타일 상수(`_CAT`, `_ISSUE`, `_FOOTER` 등) 수정.
- **수집 시간창 변경** → `main.py`의 `filter_recent(..., hours=24)` 값 조정.
- **발송 시각 변경** → launchd plist의 `Hour`/`Minute` (docs 참고).

---

## 설계상의 결정

이 세 가지가 프로젝트를 단순하게 유지한다.

1. **신문사 HTML 본문을 직접 크롤링하지 않는다.** RSS 피드의 제목·링크·요약만 쓴다. 본문 크롤링은 사이트별 파서·잦은 파손·페이월·약관 문제를 부르는 함정이라 범위에서 제외했다.
2. **중복 제거를 LLM에 위임한다.** 임베딩·클러스터링 파이프라인을 따로 만들지 않고, 카테고리별 기사 목록을 통째로 모델에 넣어 같은 사건을 묶게 한다.
3. **로컬 스케줄(launchd).** 항상 켜진 서버 대신 맥에서 매일 실행한다. 추후 클라우드 스케줄로 이전 가능.

---

## 알려진 한계

- **신문사마다 RSS 날짜 필드가 달라** 일부 피드가 누락될 수 있다. `published_parsed` → `updated_parsed` 순으로 폴백하지만, 둘 다 없는 피드(예: 한겨레 정치)는 24시간 필터에서 전부 빠진다. 그런 피드는 별도 날짜 추출이 필요하다.
- launchd는 맥이 꺼져 있으면 그 회차를 건너뛴다(위 제약 참고).
- 본문 전체가 아닌 RSS 요약만 쓰므로, 요약 품질은 신문사가 RSS에 제공하는 description 길이에 영향을 받는다.
