import re
from html import escape
from datetime import datetime, timedelta, timezone

from config import CATEGORIES, RECIPIENT_EMAIL

KST = timezone(timedelta(hours=9))


def _format_date_kst(published_at: str) -> str:
    """ISO8601 문자열을 KST MM/DD 형식으로 변환."""
    try:
        dt = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
        dt_kst = dt.astimezone(KST)
        return dt_kst.strftime("%m/%d")
    except Exception:
        return ""


def _impact_circle(score: int) -> str:
    """impact_score에 따라 색상 동그라미 + 점수를 반환."""
    if score >= 8:
        color, label = "#e53935", "빨강"
    elif score >= 5:
        color, label = "#1a73e8", "파랑"
    else:
        color, label = "#aaaaaa", "회색"
    return (
        f'<span style="font-size:16px;color:{color}" title="{label}">●</span>'
        f'<span style="font-size:12px;margin-left:3px">{score}</span>'
    )


def _article_sort_key(article: dict) -> tuple:
    """Skill 점수와 구성요소 순서로 기사 우선순위를 정한다."""
    components = article.get("impact_components") or {}
    return (
        article.get("impact_score", 0),
        components.get("business_proximity", 0),
        components.get("materiality", 0),
        components.get("certainty_timing", 0),
        components.get("novelty", 0),
    )


def _group_articles(articles: list[dict]) -> list[tuple[str, list[dict]]]:
    """카테고리별로 묶고, 강한 기사가 있는 카테고리를 먼저 배치한다."""
    grouped = {}
    for article in articles:
        grouped.setdefault(article.get("category", ""), []).append(article)

    category_index = {category: index for index, category in enumerate(CATEGORIES)}
    ordered_categories = sorted(
        grouped,
        key=lambda category: (
            max(_article_sort_key(article) for article in grouped[category]),
            -category_index.get(category, len(CATEGORIES)),
        ),
        reverse=True,
    )
    return [
        (category, sorted(grouped[category], key=_article_sort_key, reverse=True))
        for category in ordered_categories
    ]


def _render_insight_html(insight_text: str) -> str:
    """인사이트 텍스트를 HTML로 변환한다.

    ## 소제목  →  굵은 섹션 헤딩
    **text**   →  <strong>text</strong>
    """
    lines = []
    for line in insight_text.split("\n"):
        if not line.strip():
            continue
        safe_line = escape(line)
        if line.startswith("## "):
            heading = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', safe_line[3:].strip())
            lines.append(
                f"<p style='margin:20px 0 4px 0;font-weight:bold;font-size:15px;"
                f"color:#1a1a1a;border-left:3px solid #1a73e8;padding-left:8px'>{heading}</p>"
            )
        else:
            rendered = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', safe_line)
            lines.append(f"<p style='margin:0 0 10px 0'>{rendered}</p>")
    return "".join(lines)


def _render_plain_text(article_groups: list[tuple[str, list[dict]]], insight_text: str, date_str: str, top_article: dict) -> str:
    """HTML을 표시하지 못하는 수신자를 위한 텍스트 대체 본문을 만든다."""
    lines = [
        f"AI Morning Brief — {date_str}",
        "EV · 배터리 · ESS 핵심 동향 | AI 자동생성 브리핑",
        "",
        "오늘의 주요 기사",
    ]
    for category, articles in article_groups:
        lines.extend(["", f"## {category} ({len(articles)}건)"])
        for article in articles:
            summary = str(article.get("summary", "")).replace("\\n", "\n")
            lines.extend(
                [
                    "",
                    f"{_format_date_kst(article.get('publishedAt', ''))} "
                    f"| Impact Score: {article.get('impact_score', '')}/10",
                    str(article.get("title", "")),
                    str(article.get("url", "")),
                    summary,
                ]
            )
    lines.extend(["", "주목 기사 인사이트", str(top_article["title"]), str(top_article["url"]), "", insight_text, "", f"{date_str} KST 09:00 기준"])
    return "\n".join(lines)


def build_email(
    articles: list[dict],
    insight_text: str,
    top_article: dict,
    date_str: str,
    recipients: list[str] | None = None,
) -> dict:
    """이메일 파라미터(to/subject/textBody/htmlBody)를 반환한다.

    로컬 렌더링과 명시적으로 선택된 Gmail 초안·발송 모드에 공통으로 사용된다.
    """
    subject = f"[AI Morning Brief] {date_str} 배터리 (EV/ESS) 핵심 동향"

    article_groups = _group_articles(articles)
    text_body = _render_plain_text(article_groups, insight_text, date_str, top_article)

    article_rows = ""
    for category, grouped_articles in article_groups:
        safe_category = escape(str(category))
        article_rows += f"""
        <tr>
          <td colspan="3" style="padding:9px 8px;background:#eef3fb;border:1px solid #d7e1f0;font-weight:bold;color:#24466f">
            {safe_category} <span style="font-weight:normal;color:#6d7f96;font-size:11px">({len(grouped_articles)}건)</span>
          </td>
        </tr>"""
        for article in grouped_articles:
            summary = escape(str(article.get("summary", ""))).replace("\\n", "<br>").replace("\n", "<br>")
            title = escape(str(article["title"]))
            url = escape(str(article.get("url", "")), quote=True)
            date_str_cell = _format_date_kst(article.get("publishedAt", ""))
            score = article.get("impact_score", 0)
            article_rows += f"""
        <tr>
          <td style="padding:8px;border:1px solid #ddd;color:#555;font-size:12px;white-space:nowrap">{date_str_cell}</td>
          <td style="padding:8px;border:1px solid #ddd;font-size:13px">
            <a href="{url}" style="color:#1a73e8;text-decoration:none">{title}</a><br>
            <span style="color:#666;font-size:12px">{summary}</span>
          </td>
          <td style="padding:8px;border:1px solid #ddd;text-align:center;white-space:nowrap">{_impact_circle(score)}</td>
        </tr>"""

    insight_html = _render_insight_html(insight_text)
    safe_date = escape(date_str)
    safe_top_title = escape(str(top_article["title"]))
    safe_top_category = escape(str(top_article.get("category", "")))
    safe_top_score = escape(str(top_article.get("impact_score", "")))

    html_body = f"""
<html>
<head>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700&display=swap');
</style>
</head>
<body style="font-family:'Noto Sans KR',Arial,sans-serif;max-width:800px;margin:0 auto;color:#333">

<h2 style="color:#1a1a1a;border-bottom:2px solid #1a73e8;padding-bottom:8px">
  📰 AI Morning Brief — {safe_date}
</h2>
<p style="color:#888;font-size:12px">EV · 배터리 · ESS 핵심 동향 | AI 자동생성 브리핑</p>

<h3 style="color:#333;margin-top:24px">오늘의 주요 기사</h3>
<table style="width:100%;border-collapse:collapse">
  <tr style="background:#f5f5f5">
    <th style="padding:8px;border:1px solid #ddd;text-align:left;width:50px">날짜</th>
    <th style="padding:8px;border:1px solid #ddd;text-align:left">제목 / 요약</th>
    <th style="padding:8px;border:1px solid #ddd;text-align:center;width:60px">중요도</th>
  </tr>
  {article_rows}
</table>

<h3 style="color:#333;margin-top:32px">🔍 주목 기사 인사이트</h3>
<p style="background:#f0f4ff;padding:12px;border-left:4px solid #1a73e8;font-weight:bold">
  {safe_top_title}
  <span style="font-weight:normal;color:#888;font-size:12px"> | {safe_top_category} | Impact Score: {safe_top_score}/10</span>
</p>
<div style="line-height:1.8">
  {insight_html}
</div>

<hr style="margin-top:40px;border:none;border-top:1px solid #eee">
<p style="color:#aaa;font-size:11px;text-align:center">
  본 브리핑은 Codex AI가 자동 생성한 콘텐츠입니다. | {safe_date} KST 09:00 기준
</p>
</body></html>"""

    return {
        "to": recipients or (RECIPIENT_EMAIL if isinstance(RECIPIENT_EMAIL, list) else [RECIPIENT_EMAIL]),
        "subject": subject,
        "textBody": text_body,
        "htmlBody": html_body,
    }
