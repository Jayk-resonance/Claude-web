# Claude-web — Daily EV/Battery News Briefing

Codex 예약 작업으로 매일 아침(KST 09:00, 주말 포함) EV·배터리·ESS 업계 뉴스를 수집·분류·요약하는 이메일 파이프라인입니다. 현재는 사용자 검토를 위해 **Gmail 초안만 저장하며 발송하지 않습니다**.

## 동작 개요

1. 저장소의 `.agents/skills/daily-news-briefing/SKILL.md`를 직접 읽습니다. 설치된 Skill 목록의 등록 여부에 의존하지 않습니다.
2. Exa 고급검색으로 전날 09:00 이상 오늘 09:00 미만의 후보를 필터링하고 채택 후보만 본문을 읽습니다. 목표는 10~15건이며 8건 미만이면 초안도 만들지 않습니다.
3. Codex가 SK온 사업 직접성·규모·확정성·신규성으로 중요도를 판단하고 기사마다 줄바꿈된 세 문장 요약을 한 번 작성합니다. Exa 생성 요약은 사용하지 않습니다.
4. `daily_briefing/run.py`는 LLM 호출 없이 날짜·수신자·요약 형식 등을 검증하고 동일한 요약으로 텍스트·HTML 본문을 생성합니다. 기사는 카테고리와 무관하게 중요도순으로 표시합니다.
5. 연결된 Gmail에 승인된 수신자 5명을 To로 넣은 `multipart/alternative` 초안을 한 번 저장하고 DRAFT 상태를 확인합니다. 발송 재개에는 사용자의 명시적 승인과 예약 설정 변경이 필요합니다.

입력 JSON에는 `date_str`, `articles`, `insight_article_url`, `insight`가 필요합니다. 기사별로 `title`, `url`, 시간대를 포함한 `publishedAt`, `category`, 실제 줄바꿈 두 개로 구분한 `summary`, `impact_score`, 점수 근거인 `impact_reason`을 기록합니다. `insight_article_url`은 분석 대상 기사의 URL이며 동점 기사 중 첫 항목을 자동으로 고르지 않습니다.

로컬 예약은 실행 시 PC가 깨어 있고 Codex 앱이 실행 중이어야 합니다. 실행 누락·지연과 승인 심사 거절은 별개로 기록합니다. 2026-09-04·05·07에는 수집 이후 발송 승인 심사에서 중단됐고, 09-06에는 PC 절전 후 오후에 실행됐습니다. 승인 거절 시 다른 발송 수단으로 우회하지 않습니다.

## 폴더 구조

```text
.agents/skills/daily-news-briefing/SKILL.md  # Codex 반복 워크플로
daily_briefing/
├── run.py             # JSON 검증 → HTML 빌드, 선택적으로 Gmail API 발송
├── send_email.py      # HTML 이메일 빌더
├── gmail_sender.py    # 로컬 OAuth용 Gmail REST API 발송
├── sources.py         # 출처 신뢰등급·콘텐츠팜 차단 목록
├── config.py          # 수신자·카테고리 설정
└── ROUTINE_PROMPT.md  # 실제 예약 프롬프트 백업
```

## 수동 렌더링

```bash
python daily_briefing/run.py \
  --input daily_briefing/.runtime/briefing_input.json \
  --output daily_briefing/.runtime/email_output.json \
  --to jupiter@sk.com hc.yoon@sk.com lee.hojeong@sk.com hoyoonlee@sk.com jslim27@sk.com
```

렌더링이 기본 동작이며 메일을 보내지 않습니다. 현재 초안 전용 예약에서는 `--send`나 Gmail 발송 도구를 사용하지 않습니다. 로컬 OAuth 발송 기능은 코드에 남아 있지만 별도로 명시적 발송 승인을 받은 수동 작업에서만 사용합니다.
