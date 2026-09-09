"""Validate briefing JSON, render HTML, and optionally send through Gmail API."""

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(__file__))

from config import CATEGORIES, RECIPIENT_EMAIL
from send_email import build_email
from sources import classify_domain

KST = timezone(timedelta(hours=9))
APPROVED_RECIPIENTS = tuple(
    RECIPIENT_EMAIL if isinstance(RECIPIENT_EMAIL, list) else [RECIPIENT_EMAIL]
)
DEFAULT_OUTPUT = Path(tempfile.gettempdir()) / "email_output.json"
REQUIRED_INSIGHT_SECTIONS = (
    "## 배경",
    "## 핵심 내용",
    "## 산업 영향",
    "## SK온 관점에서의 시사점",
)
IMPACT_COMPONENT_RANGES = {
    "business_proximity": (0, 3),
    "materiality": (0, 3),
    "certainty_timing": (0, 2),
    "novelty": (0, 2),
}


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Briefing input JSON")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Rendered email JSON")
    parser.add_argument(
        "--to",
        nargs="+",
        default=list(APPROVED_RECIPIENTS),
        help="Approved recipients",
    )
    parser.add_argument(
        "--send",
        action="store_true",
        help="Send through the local Gmail API credentials; rendering is the safe default",
    )
    return parser.parse_args(argv)


def validate_input(data: dict) -> None:
    if not isinstance(data, dict):
        raise ValueError("입력은 JSON 객체여야 합니다.")

    articles = data.get("articles")
    if not isinstance(articles, list) or len(articles) < 8:
        raise ValueError("articles에는 기사 8건 이상이 필요합니다.")
    if len(articles) > 15:
        raise ValueError("articles는 최대 15건까지 허용됩니다.")
    if not isinstance(data.get("insight"), str) or not data["insight"].strip():
        raise ValueError("insight가 비어 있습니다.")
    missing_sections = [
        section for section in REQUIRED_INSIGHT_SECTIONS if section not in data["insight"]
    ]
    if missing_sections:
        raise ValueError(f"insight 필수 섹션이 없습니다: {', '.join(missing_sections)}")

    date_str = data.get("date_str")
    end = datetime.strptime(
        date_str or datetime.now(KST).strftime("%Y-%m-%d"), "%Y-%m-%d"
    ).replace(hour=9, tzinfo=KST)
    start = end - timedelta(days=1)

    seen_urls = set()
    for index, article in enumerate(articles, start=1):
        if not isinstance(article, dict):
            raise ValueError(f"기사 {index}가 객체가 아닙니다.")
        for field in (
            "title",
            "url",
            "publishedAt",
            "category",
            "summary",
            "impact_score",
            "impact_reason",
            "impact_components",
            "is_repeat",
        ):
            if field not in article or article[field] in (None, ""):
                raise ValueError(f"기사 {index}의 {field}가 비어 있습니다.")

        parsed = urlparse(str(article["url"]))
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(f"기사 {index}의 URL은 http/https 원문 링크여야 합니다.")
        if classify_domain(str(article["url"])) == "BLOCKLIST":
            raise ValueError(f"기사 {index}의 URL은 차단된 출처입니다.")
        if article["url"] in seen_urls:
            raise ValueError(f"기사 {index}의 URL이 중복되었습니다.")
        seen_urls.add(article["url"])

        if article["category"] not in CATEGORIES:
            raise ValueError(f"기사 {index}의 category가 허용 목록에 없습니다.")
        score = article["impact_score"]
        if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 10:
            raise ValueError(f"기사 {index}의 impact_score는 1~10 정수여야 합니다.")
        reason = article["impact_reason"]
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"기사 {index}의 impact_reason에 점수 근거가 필요합니다.")
        components = article["impact_components"]
        if not isinstance(components, dict) or set(components) != set(IMPACT_COMPONENT_RANGES):
            raise ValueError(f"기사 {index}의 impact_components 구성이 올바르지 않습니다.")
        for name, (minimum, maximum) in IMPACT_COMPONENT_RANGES.items():
            value = components[name]
            if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
                raise ValueError(
                    f"기사 {index}의 impact_components.{name}은 {minimum}~{maximum} 정수여야 합니다."
                )
        if not isinstance(article["is_repeat"], bool):
            raise ValueError(f"기사 {index}의 is_repeat는 true/false여야 합니다.")

        expected_score = max(1, sum(components.values()))
        if article["is_repeat"] and components["novelty"] == 0:
            expected_score = min(expected_score, 4)
        if score != expected_score:
            raise ValueError(
                f"기사 {index}의 impact_score가 구성요소 합계 또는 반복기사 상한과 일치하지 않습니다."
            )
        summary = article["summary"]
        if not isinstance(summary, str) or len([line for line in summary.splitlines() if line.strip()]) != 3:
            raise ValueError(f"기사 {index}의 summary는 문장마다 줄을 나눈 3개 줄이어야 합니다.")
        published = datetime.fromisoformat(str(article["publishedAt"]).replace("Z", "+00:00"))
        if published.tzinfo is None or not start <= published < end:
            raise ValueError(f"기사 {index}의 publishedAt이 KST 수집 범위를 벗어났거나 시간대가 없습니다.")

    if data.get("insight_article_url") not in seen_urls:
        raise ValueError("insight_article_url은 articles에 포함된 원문 URL이어야 합니다.")


def main(argv=None):
    args = _parse_args(argv)
    if tuple(args.to) != APPROVED_RECIPIENTS:
        raise ValueError(
            f"현재 허용된 수신자는 {', '.join(APPROVED_RECIPIENTS)}입니다."
        )

    with args.input.open(encoding="utf-8") as file:
        data = json.load(file)
    validate_input(data)

    date_str = data.get("date_str") or datetime.now(KST).strftime("%Y-%m-%d")
    articles = data["articles"]
    insight_article = next(
        article for article in articles if article["url"] == data["insight_article_url"]
    )
    email_params = build_email(
        articles,
        data["insight"],
        insight_article,
        date_str,
        recipients=list(args.to),
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as file:
        json.dump(email_params, file, ensure_ascii=False, indent=2)

    print(f"[OK] 제목: {email_params['subject']}")
    print(f"     수신자: {email_params['to']}")
    print(f"     HTML → {args.output}")

    if args.send:
        from gmail_sender import send_email_via_api

        message_id = send_email_via_api(
            email_params["to"],
            email_params["subject"],
            email_params["textBody"],
            email_params["htmlBody"],
        )
        print(f"[SENT] Gmail API message id: {message_id}")

    return email_params


if __name__ == "__main__":
    main()
