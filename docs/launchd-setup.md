# 매주 월요일 오전 9시 자동 실행 (launchd)

macOS `launchd`로 매주 월요일 오전 9시에 주간 뉴스 요약 메일을 발송한다. 수집 시간창은 7일(`.env`의 `NEWS_DIGEST_WINDOW_HOURS=168`).

> **제약:** 이 방식은 그 시각에 맥이 켜져 있어야(절전이면 깨어 있어야) 동작한다. 꺼져 있으면 그 회차는 건너뛴다. 항상 받고 싶으면 추후 클라우드 스케줄로 옮긴다.

## plist 위치

`~/Library/LaunchAgents/net.dosmas.newsdigest.plist`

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
  <dict><key>Weekday</key><integer>1</integer><key>Hour</key><integer>9</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>/Users/leegahee/workspace/news/digest.log</string>
  <key>StandardErrorPath</key><string>/Users/leegahee/workspace/news/digest.err</string>
</dict>
</plist>
```

`WorkingDirectory`가 `news/`이므로 실행 시 `news/.env`에서 OpenAI 키·SMTP 설정을 읽는다.

## 등록 / 해제 / 확인

```bash
# 등록 (또는 plist 수정 후 재적용)
launchctl unload ~/Library/LaunchAgents/net.dosmas.newsdigest.plist 2>/dev/null
launchctl load -w ~/Library/LaunchAgents/net.dosmas.newsdigest.plist

# 등록 확인 (목록에 net.dosmas.newsdigest 가 보이면 OK)
launchctl list | grep newsdigest

# 즉시 한 번 실행해 테스트
launchctl start net.dosmas.newsdigest

# 해제 (자동 발송 중지)
launchctl unload ~/Library/LaunchAgents/net.dosmas.newsdigest.plist
```

## 요일·시각 변경

plist의 `Weekday`/`Hour`/`Minute` 값을 바꾼 뒤 `unload` → `load -w`로 재적용한다.
`Weekday`는 0 또는 7=일요일, 1=월요일 … 6=토요일. `Weekday`를 빼면 매일 실행된다.

## 로그

- 표준 출력: `news/digest.log` (예: `발송 완료: 2026-06-18, 카테고리 3개`)
- 오류: `news/digest.err`
