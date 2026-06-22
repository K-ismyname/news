# 주간 뉴스 요약 이메일 에이전트

**중구신문**과 **세무신문**의 RSS를 모아, 각 신문을 **주제별로 묶어 요약한 HTML 이메일**을 **신문별로 따로** 매주 보내주는 파이프라인이다.

- **신문마다 별도 메일** — 중구신문 1통, 세무신문 1통.
- 각 메일 안에서 **OpenAI(gpt-4o)** 가 그 신문 기사를 주제(섹션)별로 묶고, 같은 사건은 하나의 이슈로 합쳐 요약한다.
- 매주 정해진 시각(기본: 월요일 오전 9시)에 macOS `launchd`가 자동 실행한다.

---

## 동작 흐름

```
[수집]        →  [정규화·필터]      →  [신문별 요약]        →  [렌더]            →  [발송]
 RSS 피드         7일 필터 +            OpenAI(gpt-4o)          신문 1통 HTML        SMTP(Gmail)
 (sources.yaml)   신문별 그룹·상한       주제별 묶음·이슈화       주제 섹션 구성        신문마다 따로
                                                                                       ▲
                                                                       launchd (매주 월 09:00)
```

`python -m src.news_digest.main` 을 실행하면 단계가 순서대로 돈다.

1. **수집** — `sources.yaml`의 RSS를 `feedparser`로 읽어 기사 목록을 만든다.
2. **정규화·필터** — 최근 7일 이내 기사만 남기고(`NEWS_DIGEST_WINDOW_HOURS`), **신문별로 묶은 뒤** 신문당 기사 수를 상한으로 자른다(`NEWS_DIGEST_MAX_PER_CATEGORY`, 최신순).
3. **신문별 요약** — 신문 하나의 기사 목록을 OpenAI에 넘겨 "주제(섹션)별로 묶고, 같은 사건은 합쳐 핵심 이슈로 요약"하게 한다. 출력은 구조화(JSON 스키마)로 받는다.
4. **렌더** — 한 신문의 요약을 주제 섹션(H2)으로 나눈 HTML 이메일 본문으로 만든다.
5. **발송** — 신문마다 별도 메일로 Gmail SMTP를 통해 보낸다.

---

## 디렉터리 구조

```
news/
├── README.md
├── requirements.txt             # 의존성
├── sources.yaml                 # 수집 대상 RSS 피드
├── .env.example                 # 환경변수 템플릿
├── .env                         # 실제 키·자격증명 (git 제외)
├── .gitignore
├── src/news_digest/
│   ├── models.py                # Article / Issue / CategoryDigest 데이터 타입
│   ├── config.py                # sources.yaml + .env 로드
│   ├── ingest.py                # RSS → Article 목록
│   ├── normalize.py             # 7일 필터 + 신문별 그룹 + 상한
│   ├── summarize.py             # 신문별 주제 묶음 요약 (OpenAI)
│   ├── render.py                # 한 신문 → 주제 섹션 HTML
│   ├── send.py                  # HTML을 SMTP로 발송
│   └── main.py                  # 파이프라인 진입점 (신문별 분리 발송)
├── tests/
│   ├── fixtures/sample_feed.xml
│   ├── test_config.py
│   ├── test_ingest.py
│   ├── test_normalize.py
│   └── test_render.py
└── docs/
    ├── launchd-setup.md         # 매주 스케줄 설정 안내
    └── superpowers/             # 설계 spec + 구현 계획
```

### 모듈별 책임

| 모듈 | 하는 일 | 핵심 함수 |
|---|---|---|
| `models` | 단계 간 주고받는 데이터 타입 | `Article`, `Issue`, `CategoryDigest` |
| `config` | 설정·자격증명 로드 | `load_feeds`, `load_settings` |
| `ingest` | RSS 피드 → 기사 목록 | `fetch_feed`, `parse_feed` |
| `normalize` | 시간 필터·신문별 그룹·상한 | `filter_recent`, `group_by_source`, `cap_balanced` |
| `summarize` | 신문별 주제 묶음 요약 | `summarize_paper`, `summarize_papers` |
| `render` | 한 신문 → HTML 본문 | `render_paper` |
| `send` | HTML 발송 | `send_email` |
| `main` | 위 단계 연결 + 신문별 발송 | `run` |

### 데이터 타입

- **`Article`** — 기사 한 건. `title`, `link`, `source`(신문), `published`, `summary`(RSS 요약), `category`.
- **`Issue`** — 핵심 이슈 하나. `topic`(주제 섹션 라벨), `headline`, `summary`, `source_indices`(입력 기사 인덱스). LLM이 채운다.
- **`CategoryDigest`** — 한 신문의 요약 결과. `issues: list[Issue]`(주제별로 묶임).

`source_indices`로 이슈와 원문 기사를 잇고, 렌더 단계에서 그 인덱스로 원문 링크를 단다.

---

## 설정

### 1. `sources.yaml` — 수집 소스

```yaml
feeds:
  - source: 중구신문
    category: 중구
    url: https://www.junggunews.com/rss/allArticle.xml
  - source: 세무신문
    category: 세무
    url: https://www.taxtimes.co.kr/data/rss/news.xml
```

발송과 그룹은 `source`(신문 이름) 기준이다. 신문을 추가하려면 항목만 더 넣으면 된다(코드 수정 불필요). 단, 그 사이트의 RSS가 발행시각을 제공해야 7일 필터를 통과한다.

### 2. `.env` — 키와 자격증명

`.env.example`을 복사해 `.env`를 만들고 값을 채운다. `.env`는 `.gitignore`에 포함돼 커밋되지 않는다.

```
OPENAI_API_KEY=sk-...
NEWS_DIGEST_MODEL=gpt-4o              # 요약 모델
NEWS_DIGEST_WINDOW_HOURS=168          # 수집 시간창(시간). 주간=168
NEWS_DIGEST_MAX_PER_CATEGORY=10       # 신문당 기사 상한(최신순)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587                         # STARTTLS 포트
SMTP_USER=you@gmail.com
SMTP_PASSWORD=<Gmail 앱 비밀번호 16자리>
MAIL_FROM=you@gmail.com
MAIL_TO=받는사람@example.com
```

> **Gmail 앱 비밀번호:** 일반 로그인 비밀번호로는 SMTP 발송이 막혀 있다. 2단계 인증을 켠 뒤 <https://myaccount.google.com/apppasswords> 에서 16자리 앱 비밀번호를 발급받아 `SMTP_PASSWORD`에 넣는다. 발신 계정(`SMTP_USER`)과 서버(`SMTP_HOST`)는 같은 제공자여야 한다(Gmail이면 `smtp.gmail.com`, 네이버면 `smtp.naver.com`).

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
# → "발송: 중구신문 (10건, 이슈 9개)"
#   "발송: 세무신문 (10건, 이슈 10개)"
#   "완료: 2개 신문, 2026-06-22"
```

### 매주 자동 실행 (launchd)

매주 월요일 오전 9시 발송이 `launchd`에 등록된다. 등록·해제·요일/시각 변경·로그 위치는 [docs/launchd-setup.md](docs/launchd-setup.md) 참고.

```bash
launchctl list | grep newsdigest        # 등록 확인
launchctl start net.dosmas.newsdigest   # 즉시 1회 테스트
```

> **제약:** launchd 방식은 그 시각에 맥이 켜져 있어야 동작한다. 꺼져 있으면 그 회차는 건너뛴다.

---

## 테스트

```bash
cd news
.venv/bin/python -m pytest -q
```

순수 로직(설정 로드, RSS 파싱, 시간 필터·그룹·상한, HTML 렌더)을 단위 테스트로 검증한다. 외부 연동인 요약(OpenAI)·발송(SMTP)은 실제 1회 실행으로 확인한다.

---

## 커스터마이징

- **신문 추가** → `sources.yaml`에 `feed` 항목 추가(RSS가 날짜를 제공해야 함).
- **요약 모델 변경** → `.env`의 `NEWS_DIGEST_MODEL`(예: `gpt-4.1`).
- **수집 기간 변경** → `.env`의 `NEWS_DIGEST_WINDOW_HOURS`(예: 일간 `24`).
- **신문당 기사 수** → `.env`의 `NEWS_DIGEST_MAX_PER_CATEGORY`.
- **요약 방식·톤** → `summarize.py`의 `SYSTEM` 프롬프트.
- **이메일 모양** → `render.py`의 인라인 스타일 상수(`_TOPIC`, `_ISSUE`, `_FOOTER` 등).
- **발송 요일·시각** → launchd plist의 `Weekday`/`Hour`/`Minute`(docs 참고).

---

## 설계상의 결정

1. **신문 HTML 본문을 직접 크롤링하지 않는다.** RSS의 제목·요약·링크만 쓴다. 본문 크롤링은 사이트별 파서·잦은 파손·차단 문제를 부르는 함정이라 제외했다.
2. **주제 분류·중복 묶음을 LLM에 위임한다.** 두 신문의 RSS는 섹션별 피드를 제공하지 않으므로, 전체 기사를 모델에 주고 주제(섹션)로 묶게 한다(임베딩·크롤링 없음).
3. **신문별 분리 발송.** 성격이 다른 신문(지역지·세무 전문지)을 한 메일에 섞지 않고 따로 보낸다.
4. **로컬 스케줄(launchd).** 항상 켜진 서버 대신 맥에서 매주 실행한다. 추후 클라우드 스케줄로 이전 가능.

---

## 알려진 한계

- **RSS에 본문 전체가 없다.** 제목과 요약(중구 약 300자, 세무 약 169자)만 제공되므로, 요약 품질은 RSS description 길이에 좌우된다.
- **섹션별 RSS가 없다.** 사이트 메뉴의 정식 분류(중구: 정치/행정/복지…, 세무: 내국세/관세/지방세…)는 RSS로 오지 않아, 메일의 주제 섹션은 LLM이 추론해 묶은 것이다.
- **RSS에 발행시각이 없는 매체는 7일 필터를 통과하지 못한다**(`published_parsed`/`updated_parsed` 둘 다 없으면 제외).
- **launchd는 맥이 꺼져 있으면 그 회차를 건너뛴다.**
