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
