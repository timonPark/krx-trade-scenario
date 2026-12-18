# #142 PR 에 넘기기 전 점검 칸

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/142 |
| 브랜치 | issue/142-handoff-check |
| 이슈 카테고리 | DOCS |
| 시작 시간 | 2026-12-18 10:14 |
| 완료 시간 | |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/144 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-18 10:15 | after 3. PR 확인 대기 | |

## 이력

### 2026-12-18 10:14 before 1~9. 이슈 읽기 · 브랜치 · 기록 · 진행 표시 · 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

#117 회고 1·2번에서 나온 이슈 (에픽 #141). 사용자가 회고 제안을 골라 이슈로 등록하고 바로 진행하라고 했다.
브레인스토밍: 이슈대로 간다. 하나 정했다: 저장소가 공개(PUBLIC)라 화면 캡처를 PR 에 올리지 않는다. 앱 화면에는 계정·보유 종목이 찍힐 수 있다. 캡처는 올리지 않는 `captures/` 에 두고 PR 에는 경로와 본 것을 적는다 (구현 쪽이 정함).
카테고리: DOCS. 과거 기록: 0022·0032-workflow-docs (워크플로우 문서 손보기, 같은 방식으로 문서만 고침).
플랜: 1. after 1단계에 이상한 결과 규칙, 3단계에 점검 요약, PR 본문에 `## 넘기기 전 점검` 과 세 질문 → 확인: 완료 기준 네 줄을 문서에서 하나씩 찾는다. 2. `.gitignore` 에 `captures/` → 확인: git check-ignore.

### 2026-12-18 10:14 DOCS 1. 문서 작성

docs/issue-workflow/README.md: after 1단계(캡처 경로 captures/, 이상한 결과의 원인을 결과물에 보이게, 끝난 상태), 3단계(점검 요약 알리기), PR 본문 규칙(`## 넘기기 전 점검` 과 세 질문, "확인함" 한 마디는 답이 아님, 화면 변경 없음과 이유). .gitignore 에 captures/.

### 2026-12-18 10:14 after 1~2. 테스트·검사 통과 · 커밋 · 푸시 · PR

문서만 바뀌어 코드 검사는 돌리지 않았다. PR https://github.com/timonPark/krx-trade-scenario/pull/144
