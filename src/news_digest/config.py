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
        "model": os.environ.get("NEWS_DIGEST_MODEL", "gpt-4o"),
        "max_per_category": int(os.environ.get("NEWS_DIGEST_MAX_PER_CATEGORY", "30")),
        "window_hours": int(os.environ.get("NEWS_DIGEST_WINDOW_HOURS", "24")),
        "smtp_host": os.environ["SMTP_HOST"],
        "smtp_port": int(os.environ["SMTP_PORT"]),
        "smtp_user": os.environ["SMTP_USER"],
        "smtp_password": os.environ["SMTP_PASSWORD"],
        "mail_from": os.environ["MAIL_FROM"],
        "mail_to": os.environ["MAIL_TO"],
    }
