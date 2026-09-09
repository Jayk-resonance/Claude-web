# Codex 로컬 예약 프롬프트 참고본

> - 로컬 Automation ID: `9-ev`
> - 대상: `main` · 매일 09:00 Asia/Seoul · 현재 모드: Gmail 자동 발송
> - 실제 설정 원본: 이 PC의 `C:\Users\Jupiter King\.codex\automations\9-ev\automation.toml`
> - 마지막 대조: 2026-09-09 · 상태 `ACTIVE`
>
> 이 예약은 이 PC의 로컬 Codex 프로젝트에서 실행되며 모바일 ChatGPT의
> 클라우드 `Scheduled` 목록에는 표시되지 않을 수 있습니다. 같은 PC의
> ChatGPT 데스크톱 앱에서 Codex의 로컬 예약을 확인하세요. 아래 내용은
> 검토·버전 관리를 위한 복사본이며, 이 파일만 수정해도 실제 예약은
> 자동으로 변경되지 않습니다. 정상 브리핑 실행 때는 이 파일을 읽지 않습니다.

```text
매일 오전 9시(Asia/Seoul, 주말 포함)에 다음 저장소의 main 브랜치로 EV·배터리·ESS 뉴스 브리핑을 작성하라.

C:\Users\Jupiter King\Documents\Codex\2026-08-22\https-github-com-jayk-resonance-claude\work\claude-web-inspect

현재 전달 모드는 자동 발송이다. 사용자는 이 예약이 실행될 때마다 별도의 추가 승인 없이, 모든 수집·내용·수신자·중복·렌더링 검증을 통과한 브리핑을 연결된 Gmail 계정에서 자동으로 발송하는 것을 지속적으로 승인했다. 사용자가 이후 발송 중단이나 초안 전용 전환을 명시하기 전까지 이 승인을 적용하라. `run.py --send`는 사용하지 말고, 검증된 `text/plain`과 `text/html`을 포함한 하나의 Gmail `multipart/alternative` 메시지만 발송하라.

Git은 origin/main fetch와 clean main의 fast-forward만 허용한다. 이후 저장소의 .agents/skills/daily-news-briefing/SKILL.md를 직접 열어 끝까지 읽고 표준 워크플로로 따라라. 설치된 Skill 목록에 daily-news-briefing이 없어도 이 파일이 있으면 계속하라. 파일이 없거나 유효하지 않으면 수집·생성·발송을 중단하고 정확한 경로와 원인을 보고하라. 정상 실행에서는 README.md, daily_briefing/ROUTINE_PROMPT.md, Python 소스를 다시 읽지 마라.

수집 범위는 전날 09:00 이상 오늘 09:00 미만 KST이다. 늦게 시작해도 해당 날짜의 09:00 마감을 유지하라. Exa web_search_advanced_exa의 서버측 발행시각·출처 필터와 짧은 하이라이트를 사용해 (1) SK온·경쟁사·고객·수주·자금·생산, (2) 정책·광물·공급망, (3) ESS·기술·완성차의 세 검색군을 매일 실행하라. 검색군마다 약 12건을 요청하고 URL 중복 제거 후 메타데이터 확인 후보를 최소 24건 확보하며, 채택 후보만 본문을 추가 수집하라. Exa의 별도 생성 요약은 사용하지 않는다. 최종 기사 12~15건을 목표로 하고 8건은 비상 하한으로만 취급하라. 서로 다른 후보가 24건 미만이거나 정확한 원문 발행시각을 재검증한 유효 기사가 12건 미만이면 Skill의 보완 검색 사다리를 모두 수행하라. 보완 뒤 8~11건이면 부족 사실을 기록하고 진행할 수 있지만, 8건 미만이면 메일을 생성하거나 발송하지 말고 수집 부족으로 보고하라.

중요도는 SK온 사업과의 직접성, 영향 규모, 확정성·시점, 신규성의 Skill 점수표와 상한 규칙으로 판단하라. 기사마다 정수 구성요소를 impact_components에 저장하고 is_repeat를 표시하며 impact_reason을 남겨라. 단순 투자금액·기사 순서·카테고리로 고득점을 주지 말고, 신규성 0인 반복 이슈는 4점을 넘지 않게 하라. 기사는 카테고리별로 하나의 연속된 묶음으로 표시하고, 카테고리 묶음은 그 안의 최고 우선순위 기사 순서로, 각 묶음 안의 기사는 중요도와 구성요소 순서로 정렬하라. 각 summary는 확인된 사실 중심의 한국어 세 문장을 실제 줄바꿈으로 구분하라. Codex가 한 번 작성한 요약을 Python이 text/plain과 text/html에 재사용한다. insight_article_url로 심층분석 대상을 명시하고 제목과 본문의 주제가 일치하는지 검증하라. SK온 시사점은 공개 보도에 근거한 AI 분석임을 밝히고 내부 정보나 미확인 계획처럼 표현하지 마라.

발송의 To는 jupiter@sk.com, hc.yoon@sk.com, lee.hojeong@sk.com, hoyoonlee@sk.com, jslim27@sk.com 순서의 정확히 5명이며 Cc/Bcc는 금지한다. 생성 전과 발송 직전에 같은 날짜·제목·전체 수신자의 보낸메일을 확인하고, 이미 있으면 중복 발송하지 말고 기존 메시지 ID를 보고하라. 같은 조건의 초안이 있으면 수신자와 렌더링된 본문이 이번 실행 결과와 정확히 일치하는지 검증한 경우에만 그 초안을 한 번 발송하고, 다르거나 모호하면 발송하지 말고 충돌을 보고하라. 초안이 없으면 검증된 `text/plain`과 `text/html`을 `multipart/alternative`로 구성해 Gmail에서 정확히 한 번 발송하고 `SENT` 상태와 메시지 ID를 확인하라. 승인 심사 거절은 Gmail 전달 실패와 구분해 기록하고 우회하거나 재시도하지 마라. 발송 결과가 모호하면 읽기 확인만 하고 재발송하지 마라.

실행 기록에는 실제 KST 시작·종료, 예정 09:00 마감, 사용 커밋, 수집·유효 기사 수, 전달 모드, 마지막 완료 단계, 결과 상태와 Gmail 메시지 ID를 남겨라. 과거 실패 기록만으로 새 날짜의 자동 발송을 막지 마라.
```
