# #184 회고 제안 거르기와 실수 노트

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/184 |
| 브랜치 | issue/184-retro-mistakes |
| 이슈 카테고리 | DOCS |
| 시작 시간 | 2026-12-23 11:04 |
| 완료 시간 |  |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/208 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-23 11:08 | after 3. PR 확인 대기 | |

## 이력

### 2026-12-23 11:05 before 1~5. 이슈 식별자 받기 · 이슈 읽기 · 브랜치와 작업 폴더 생성 · 준비 · 이슈 기록 생성

막는 이슈 없음(에픽 #179 순서 그림의 시작 묶음 1), 마일스톤 없음, 라벨 DOCS. 작업 폴더, `origin/main` 의 기록, 브랜치 어디에도 먼저 한 작업이 없었다. `origin/main`(892e904)에서 작업 폴더 `../krx-trade-scenario-184-retro-mistakes` 를 만들고 `.env`, `uv sync`, `npm ci` 를 갖췄다. `git status --short` 비어 있음. #184 와 에픽 #179 를 In Progress 로 표시했다.

### 2026-12-23 11:06 before 6. 브레인스토밍

되짚기: 회고가 겪은 일을 모두 적은 뒤 세 질문으로 거르게 하고, 받아들인 제안은 다시 확인받지 않고 등록하게 하고, 실수와 사용자의 지적이 한곳에 쌓이게 한다. 지금은 거르는 기준이 없어 같은 제안이 되풀이되고(#142·#143, #181·#188), 등록이 처음부터 다시 확인받는다.

만들 것: 워크플로우 문서의 회고 절과 "사용자의 지적" 규칙, 등록 문서의 "받아들인 회고 제안", `work_history/README.md` 의 실수 노트 양식과 규칙, `/issue-new`·`CLAUDE.md`·루트 `README.md`·두 그림의 해당 부분.

만들지 않을 것: 지난 기록에서 실수 모으기, 채점(#193), 목록 확인(#186), 고친 문서를 먼저 올리는 절차(#190), 템플릿의 "보이기 전에 반박한다"(이슈에 없다). `work_history/mistakes.md` 는 첫 실수가 있을 때 만든다.

구현 쪽이 정한 것
- 실수를 노트에 먼저 더하고 세 질문을 한다. "두 번 이상"은 이번에 더한 항목까지 센다. 그래야 두 번째에 바로 자동 검사를 제안한다.
- 번호를 다시 매기면, 아직 `main` 에 없는 이 이슈 기록에 적은 번호도 함께 바꾼다.
- 기록 파일이 없는 때의 실수는 임시 작업 폴더에서 커밋해 `main` 에 푸시한다. 원래 폴더에는 커밋하지 않는 규칙이 있기 때문이다.
- 무엇을 받아들인 것인지 분명하지 않은 답("좋네요")이면 등록하지 않고 어느 제안인지 여쭌다.
- 이슈가 끝날 때의 알림에 "제안하지 않은 것"도 한 줄씩 넣는다. 이슈의 "확인 방법"이 그 알림을 보는 것이다.

완료 기준: 이슈의 다섯 그대로. 문서만 바뀐다.
판단한 이슈 카테고리: DOCS. 스크립트와 코드를 고치지 않는다.

### 2026-12-23 11:06 before 7. 이슈 카테고리 확정

DOCS. 이슈에 붙은 라벨과 같다.

### 2026-12-23 11:06 before 8. 과거 기록 확인

`0180-merge-approval.md`, `0197-docs-only-checks.md`: 회고 끝에 "제안하지 않는 것"을 이미 손으로 적었다. 이 모양을 양식으로 만든다. `0027-structure-review.md`, `0032-workflow-docs.md` 는 회고·등록 문서를 고친 앞선 이슈다. `0188-issue-graph.md`: 두 변경을 모두 남기려다 옛 문장이 겹쳐 남았다. 충돌을 풀면 `git diff origin/main` 으로 본다.

### 2026-12-23 11:06 before 9. 플랜 작성

1. `work_history/README.md`: 사용자의 지적, 실수 노트 → 확인: 양식 다섯 항목과 이슈의 규칙이 모두 있다
2. `docs/issue-workflow/README.md`: 전체 규칙 한 줄, after 5·6·9단계, 회고 절 → 확인: 세 질문, 두 예외, 회고에서 나온 이슈, 양식이 있다
3. `docs/issue-workflow/registration.md`: "받아들인 회고 제안" 절, 7단계 → 확인: 멈추는 경우와 멈추지 않는 경우가 갈려 있다
4. `/issue-new`, `CLAUDE.md`, 루트 `README.md`, 그림 둘 → 확인: 예외와 어긋나는 문장이 없다. 그림은 캡처해 본다

### 2026-12-23 11:07 DOCS 1. 문서 작성

플랜 1~4 를 했다. 바뀐 문서 여덟: `work_history/README.md`, `docs/issue-workflow/README.md`, `docs/issue-workflow/registration.md`, `.claude/skills/issue-new/SKILL.md`, `CLAUDE.md`(172줄), 루트 `README.md`, `docs/diagrams/` 의 그림 둘.

다시 돌린 명령: 브레인스토밍부터 플랜까지의 기록 네 개를 zsh 변수에 담은 명령(`$H "..."`)으로 넣으려다 "no such file or directory" 로 모두 실패했다. 함수로 바꿔 다시 넣었다. 이슈 등록 명령의 파일을 `.claude/commands/` 에서 찾다 없어서 `.claude/skills/` 에서 다시 읽었다.

### 2026-12-23 11:07 after 1. 테스트·검사 통과

바뀐 파일이 모두 문서(.md, docs/ 의 HTML)라 코드 검사는 돌리지 않았다. 바뀐 문서를 읽는 테스트는 `git grep` 으로 찾아 0건이다. 문서 사이의 제목 링크를 모두 확인해 끊긴 것이 0건이다.
완료 기준 다섯을 문서에서 하나씩 짚었다: 회고 절의 "순서"·"거르는 세 질문"·예외 둘·양식, 등록 문서의 "받아들인 회고 제안", `/issue-new` 3번과 `CLAUDE.md` 의 확인 문단, `work_history/README.md` 의 "실수 노트", 같은 문서 "쓰는 규칙"의 "사용자의 지적은 그때 적는다".
그림: captures/184-issue-registration.png, captures/184-issue-workflow.png 를 봤다. 등록 그림의 새 줄이 "GitHub 프로젝트" 카드에 있어 어울리지 않아 옮기고 다시 캡처했다. 두 그림을 브라우저로 열고 등록 그림의 "사용자 확인" 상자를 눌러 페이지 오류 0건.
알릴 것: 처리 그림의 "마일스톤은 구현 순서 여덟 단계다"는 아홉이 맞다(M3.5). 이 이슈와 관련이 없어 고치지 않았다.

### 2026-12-23 11:08 after 2. 커밋 · 푸시 · PR

PR https://github.com/timonPark/krx-trade-scenario/pull/208 을 만들었다. 만들기 전 `origin/main` 에 새 커밋은 없었다.
