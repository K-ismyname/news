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
