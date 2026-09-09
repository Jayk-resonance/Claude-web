import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "daily_briefing"))

import run
from gmail_sender import build_mime_message
from send_email import build_email


def sample_data():
    first_article = {
        "title": "Battery <script>alert(1)</script>",
        "url": "https://example.com/article-0?a=1&b=2",
        "publishedAt": "2026-08-24T08:00:00+09:00",
        "category": "EV 배터리 기술/산업",
        "summary": "첫 문장입니다.\n둘째 문장입니다.\n셋째 문장입니다.",
        "impact_score": 8,
        "impact_reason": "직접성 3 + 규모 2 + 확정성 2 + 신규성 1 = 8",
        "impact_components": {
            "business_proximity": 3,
            "materiality": 2,
            "certainty_timing": 2,
            "novelty": 1,
        },
        "is_repeat": False,
    }
    articles = [first_article]
    for index in range(1, 8):
        articles.append(
            {
                "title": f"Battery article {index}",
                "url": f"https://example.com/article-{index}",
                "publishedAt": "2026-08-24T08:00:00+09:00",
                "category": "EV 배터리 기술/산업",
                "summary": "첫 문장입니다.\n둘째 문장입니다.\n셋째 문장입니다.",
                "impact_score": 7,
                "impact_reason": "직접성 2 + 규모 2 + 확정성 2 + 신규성 1 = 7",
                "impact_components": {
                    "business_proximity": 2,
                    "materiality": 2,
                    "certainty_timing": 2,
                    "novelty": 1,
                },
                "is_repeat": False,
            }
        )
    return {
        "date_str": "2026-08-24",
        "articles": articles,
        "insight_article_url": articles[0]["url"],
        "insight": (
            "## 배경\n**확인된 사실** <img src=x onerror=alert(1)>\n"
            "## 핵심 내용\n핵심\n"
            "## 산업 영향\n영향\n"
            "## SK온 관점에서의 시사점\n시사점"
        ),
    }


class DailyBriefingTests(unittest.TestCase):
    def test_renderer_escapes_external_html(self):
        data = sample_data()
        email = build_email(
            data["articles"], data["insight"], data["articles"][0], data["date_str"]
        )
        self.assertIn("&lt;script&gt;", email["htmlBody"])
        self.assertIn("&lt;img", email["htmlBody"])
        self.assertIn("<strong>확인된 사실</strong>", email["htmlBody"])
        self.assertNotIn("<script>", email["htmlBody"])
        self.assertIn("Battery <script>alert(1)</script>", email["textBody"])

    def test_mime_message_is_multipart_alternative(self):
        data = sample_data()
        email = build_email(
            data["articles"], data["insight"], data["articles"][0], data["date_str"]
        )
        message = build_mime_message(
            email["to"], email["subject"], email["textBody"], email["htmlBody"]
        )
        self.assertEqual("multipart/alternative", message.get_content_type())
        self.assertEqual(
            ["text/plain", "text/html"],
            [part.get_content_type() for part in message.get_payload()],
        )

    def test_main_renders_only_to_approved_recipients(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.json"
            output_path = Path(directory) / "output.json"
            input_path.write_text(json.dumps(sample_data(), ensure_ascii=False), encoding="utf-8")

            run.main([
                "--input", str(input_path),
                "--output", str(output_path),
                "--to",
                "jupiter@sk.com",
                "hc.yoon@sk.com",
                "lee.hojeong@sk.com",
                "hoyoonlee@sk.com",
                "jslim27@sk.com",
            ])

            email = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(
                [
                    "jupiter@sk.com",
                    "hc.yoon@sk.com",
                    "lee.hojeong@sk.com",
                    "hoyoonlee@sk.com",
                    "jslim27@sk.com",
                ],
                email["to"],
            )

    def test_rejects_unapproved_recipient(self):
        with self.assertRaisesRegex(ValueError, "허용된 수신자"):
            run.main(["--input", "unused.json", "--to", "someone@example.com"])

    def test_rejects_unsafe_url(self):
        data = sample_data()
        data["articles"][0]["url"] = "javascript:alert(1)"
        with self.assertRaisesRegex(ValueError, "http/https"):
            run.validate_input(data)

    def test_rejects_blocklisted_source(self):
        data = sample_data()
        data["articles"][0]["url"] = "https://evcube.net/article"
        with self.assertRaisesRegex(ValueError, "차단된 출처"):
            run.validate_input(data)

    def test_rejects_fewer_than_eight_articles(self):
        data = sample_data()
        data["articles"] = data["articles"][:7]
        with self.assertRaisesRegex(ValueError, "8건 이상"):
            run.validate_input(data)

    def test_rejects_short_summary(self):
        data = sample_data()
        data["articles"][0]["summary"] = "한 줄 요약입니다."
        with self.assertRaisesRegex(ValueError, "3개 줄"):
            run.validate_input(data)

    def test_rejects_missing_or_blank_score_reason(self):
        for reason in (None, "   "):
            data = sample_data()
            data["articles"][0]["impact_reason"] = reason
            with self.assertRaisesRegex(ValueError, "impact_reason"):
                run.validate_input(data)

    def test_rejects_missing_or_mismatched_impact_components(self):
        data = sample_data()
        del data["articles"][0]["impact_components"]
        with self.assertRaisesRegex(ValueError, "impact_components"):
            run.validate_input(data)

        data = sample_data()
        data["articles"][0]["impact_components"]["novelty"] = 0
        with self.assertRaisesRegex(ValueError, "구성요소 합계"):
            run.validate_input(data)

    def test_repeat_without_new_information_is_capped_at_four(self):
        data = sample_data()
        article = data["articles"][0]
        article["impact_components"] = {
            "business_proximity": 3,
            "materiality": 3,
            "certainty_timing": 2,
            "novelty": 0,
        }
        article["is_repeat"] = True
        article["impact_score"] = 7
        with self.assertRaisesRegex(ValueError, "반복기사 상한"):
            run.validate_input(data)

        article["impact_score"] = 4
        run.validate_input(data)

    def test_categories_are_grouped_and_ranked_by_their_strongest_article(self):
        data = sample_data()
        data["articles"][0].update(title="직접 경쟁사", category="SK온/배터리 경쟁사")
        data["articles"][1].update(
            title="간접 시장",
            category="EV Maker",
            impact_score=8,
            impact_components={
                "business_proximity": 2,
                "materiality": 3,
                "certainty_timing": 2,
                "novelty": 1,
            },
        )
        data["articles"][2].update(
            title="경쟁사 후속 기사",
            category="SK온/배터리 경쟁사",
        )
        email = build_email(data["articles"], data["insight"], data["articles"][0], data["date_str"])
        for body in (email["textBody"], email["htmlBody"]):
            article_section = body.split("주목 기사 인사이트", 1)[0]
            self.assertLess(article_section.index("직접 경쟁사"), article_section.index("경쟁사 후속 기사"))
            self.assertLess(article_section.index("경쟁사 후속 기사"), article_section.index("간접 시장"))
            self.assertEqual(1, article_section.count("SK온/배터리 경쟁사"))

    def test_exact_kst_window_and_timezone_required(self):
        for timestamp in ("2026-08-23T08:59:59+09:00", "2026-08-24T09:00:00+09:00", "2026-08-24T08:00:00"):
            with self.subTest(timestamp=timestamp):
                data = sample_data()
                data["articles"][0]["publishedAt"] = timestamp
                with self.assertRaisesRegex(ValueError, "KST 수집 범위"):
                    run.validate_input(data)
        data = sample_data()
        data["articles"][0]["publishedAt"] = "2026-08-23T00:00:00Z"
        run.validate_input(data)

    def test_rejects_missing_or_unknown_insight_article(self):
        for url in (None, "https://example.com/missing"):
            data = sample_data()
            data["insight_article_url"] = url
            with self.assertRaisesRegex(ValueError, "insight_article_url"):
                run.validate_input(data)

    def test_selected_insight_is_not_replaced_by_first_tied_article(self):
        data = sample_data()
        data["articles"][0]["title"] = "구동부품 공장"
        data["articles"][1]["title"] = "경쟁사 자금 확보"
        data["articles"][1]["impact_score"] = 8
        data["articles"][1]["impact_components"] = {
            "business_proximity": 3,
            "materiality": 2,
            "certainty_timing": 2,
            "novelty": 1,
        }
        data["insight_article_url"] = data["articles"][1]["url"]
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            target = Path(directory) / "output.json"
            source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            email = run.main(["--input", str(source), "--output", str(target)])
        for body in (email["textBody"], email["htmlBody"]):
            insight = body.split("주목 기사 인사이트", 1)[1]
            self.assertIn("경쟁사 자금 확보", insight)
            self.assertNotIn("구동부품 공장", insight)

    def test_scores_sort_across_categories_and_summary_lines_survive(self):
        data = sample_data()
        data["articles"][0].update(
            title="낮은 중요도",
            category="EV Maker",
            impact_score=4,
            impact_components={
                "business_proximity": 1,
                "materiality": 1,
                "certainty_timing": 1,
                "novelty": 1,
            },
        )
        data["articles"][1].update(
            title="높은 중요도",
            category="SK온/배터리 경쟁사",
            impact_score=9,
            impact_components={
                "business_proximity": 3,
                "materiality": 3,
                "certainty_timing": 2,
                "novelty": 1,
            },
        )
        email = build_email(data["articles"], data["insight"], data["articles"][1], data["date_str"])
        for body in (email["textBody"], email["htmlBody"]):
            self.assertLess(body.index("높은 중요도"), body.index("낮은 중요도"))
        self.assertIn("첫 문장입니다.<br>둘째 문장입니다.<br>셋째 문장입니다.", email["htmlBody"])
        self.assertIn("첫 문장입니다.\n둘째 문장입니다.\n셋째 문장입니다.", email["textBody"])


if __name__ == "__main__":
    unittest.main()
