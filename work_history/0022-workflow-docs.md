# #22 워크플로우 문서 다듬기: 멈춤 규칙, 리뷰 지시문, 보고 방식

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/22 |
| 브랜치 | issue/22-workflow-docs |
| 이슈 카테고리 | DOCS |
| 시작 시간 | 2026-12-08 17:52 |
| 완료 시간 | 2026-12-08 17:58 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/28 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-08 17:54 | after 3. PR 확인 대기 (사용자가 PR 을 확인하고 의견을 주기를 기다림) | 2026-12-08 17:58 |

## 이력

### 2026-12-08 17:52 before 1. 이슈 식별자 받기

사용자가 추천 순서대로 시작하자고 했다. 첫 번째인 22번.

### 2026-12-08 17:52 before 2. 이슈 읽기

라벨 `DOCS`, 마일스톤 없음, 부모 에픽 #21. 막는 이슈 없음. 댓글 없음.

### 2026-12-08 17:52 before 3. 브랜치 생성

작업 폴더가 깨끗했다. 원래 브랜치는 `main`. `origin/main` 에서 `issue/22-workflow-docs` 를 만들었다.

### 2026-12-08 17:52 before 4. 체크아웃

`git branch --show-current` → `issue/22-workflow-docs`

### 2026-12-08 17:52 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. `scripts/project-status.sh 22 in-progress`, `21 in-progress` 가 각각 In Progress 를 돌려주었다.

### 2026-12-08 17:53 before 6. 브레인스토밍

되짚기: #2~#5 의 회고에서 받아들인 문서 쪽 제안 넷을 반영한다. CHORE 와 RESEARCH 의 멈춤 규칙, 리뷰 지시문 본보기와 리뷰 기록 칸, 사용자에게 보고하는 방식.

어긋남: CHORE 의 멈춤 규칙은 다섯 곳에 같은 말로 적혀 있다 (`CLAUDE.md`, `README.md` 의 그림과 설명, `docs/issue-workflow/README.md`, `categories.md`, 이슈 처리 그림). 모두 함께 고친다.

사용자만 정할 수 있는 것: 없음 (사용자가 회고 판정대로 진행하라고 했다).

만들 것: 이슈의 다섯 완료 기준. 만들지 않을 것: 스크립트와 검사기 (다른 하위 이슈).

판단한 이슈 카테고리: `DOCS`.

### 2026-12-08 17:53 before 7. 이슈 카테고리 확정

`DOCS`. 이슈의 라벨과 같다.

### 2026-12-08 17:53 before 8. 과거 기록 확인

DOCS 기록은 없다. 고칠 내용의 출처는 `0002-api-types.md`, `0003-toss-api-spec.md`, `0004-lan-https.md`, `0005-login.md` 의 회고다.

### 2026-12-08 17:53 before 9. 플랜 작성

1. `categories.md` 의 CHORE 와 RESEARCH 를 고친다 → 확인: 두 절을 읽는다
2. 멈추는 지점을 말하는 곳(`docs/issue-workflow/README.md`, `CLAUDE.md`, `README.md` 의 설명과 그림)을 같은 말로 맞춘다 → 확인: `grep CHORE` 로 다섯 곳을 본다
3. 이슈 처리 그림(`docs/diagrams/issue-workflow.html`)의 CHORE 줄을 고쳐 다시 만든다 → 확인: 화면 캡처
4. `code-review.md` 에 지시문 본보기와 모델·걸린 시간 칸을 더한다 → 확인: 읽는다
5. `CLAUDE.md` 의 "일하는 방식"에 보고 방식을 더한다 → 확인: 읽는다

### 2026-12-08 17:54 DOCS 1. 문서 작성

- `docs/issue-workflow/categories.md`: CHORE 는 사용자가 직접 한 일이 있었을 때만 완료 확인에서 멈춘다. 없으면 결과를 기록하고 after 로 간다. RESEARCH 의 완료 확인은 조사를 마쳤는지의 판단, 남은 것과 지금 더 할 수 없는 이유를 먼저 말한다.
- 멈추는 지점을 같은 말로 맞췄다: `docs/issue-workflow/README.md`, `CLAUDE.md`, `README.md` 의 설명과 Mermaid 그림(CHORE 를 "기다림" 색에서 뺐다).
- `docs/diagrams/issue-workflow.html`: CHORE 줄의 상자를 "환경설정 / 사용자 할 일은 함께", "완료 확인 / 사용자가 한 일이 있을 때만"으로, 아래 설명을 바꿔 다시 만들었다. 화면 캡처로 확인했다.
- `docs/issue-workflow/code-review.md`: 세 도구에 주는 리뷰 지시문 본보기(`<...>` 네 곳만 채운다), 걸리는 시간과 모델을 확인하는 곳, 기록에 "도구·모델·걸린 시간" 표를 더했다.
- `CLAUDE.md` 의 "일하는 방식": 사용자에게 보고할 때는 첫 줄에 답이나 할 일을 쓰고 근거는 꼭 필요한 만큼만.

### 2026-12-08 17:54 after 1. 테스트·검사 통과

문서만 바뀌었지만 모두 돌렸다. `uv run pytest` → 75 passed, `ruff check` · `ruff format --check` 통과, `npm test` → 12 passed, `npm run lint`, `npm run build`, `npm run check:api` 통과.

### 2026-12-08 17:54 after 2. 커밋 · 푸시 · PR

`issue/22-workflow-docs` 에 커밋해 푸시했다. PR: https://github.com/timonPark/krx-trade-scenario/pull/28

### 2026-12-08 17:54 after 3. PR 확인

PR 주소를 사용자에게 알리고 멈췄다.

사용자가 구조 점검 그림의 위치를 물은 뒤(#27 에서 옮긴다고 답함) "머지하세요"라고 했다. 추가 의견 없음.

### 2026-12-08 17:58 after 4. 추가 작업 또는 머지

`gh pr merge --squash` 로 머지한다.

PR #28 을 squash 머지했다. `main` 의 커밋 `0ad060b`.

### 2026-12-08 17:58 after 5. 회고

1. 찾아가기: 그림을 만드는 원본을 저장소에 둔다
   - 겪은 일: 이슈 처리 그림(`docs/diagrams/issue-workflow.html`)을 고치려면 그 그림을 만드는 스크립트가 필요한데, 그 스크립트는 대화의 임시 폴더에만 있다 (DOCS 1). 이슈 등록 그림의 원본(`candidate.json`)도 커밋되지 않는 `.archify/` 에만 있다. 대화가 끝나면 그림을 다시 만들 수 없다.
   - 고칠 곳: 두 원본을 `docs/diagrams/src/` 에 두고, 그림을 다시 만드는 명령을 `docs/diagrams/README.md` 에 적는다. #27 의 구조 점검 그림도 같은 곳에 둔다.

### 2026-12-08 17:58 after 6. 최종 기록

결과: 이슈의 완료 기준 다섯 가지를 채웠고 PR #28 로 `main` 에 들어갔다. 이 항목이 이 기록의 마지막이다.
