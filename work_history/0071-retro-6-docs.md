# #71 질문 전 전제 확인, 용어 풀어 쓰기, 조사 전 값 적지 않기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/71 |
| 브랜치 | issue/71-retro-6-docs |
| 이슈 카테고리 | DOCS |
| 시작 시간 | 2026-12-11 10:01 |
| 완료 시간 | |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/72 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-11 10:03 | after 3. PR 확인 대기 | 2026-12-11 10:24 |

## 이력

### 2026-12-11 10:01 before 1. 이슈 식별자 받기

사용자가 #61 회고의 적절한 제안만 이슈로 등록하고 바로 진행하라고 했다. 에픽 #70, 하위 이슈 71.

### 2026-12-11 10:01 before 2. 이슈 읽기

라벨 `DOCS`, 마일스톤 없음, 부모 에픽 #70, 막는 이슈 없음, 댓글 없음.

### 2026-12-11 10:01 before 3. 브랜치 생성

작업 폴더 깨끗함. 원래 브랜치 `main`. `main` 의 최신에서 `issue/71-retro-6-docs` 를 만들었다.

### 2026-12-11 10:01 before 4. 체크아웃

`git branch --show-current` → `issue/71-retro-6-docs`

### 2026-12-11 10:01 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. #71, 에픽 #70 을 In Progress 로 표시했다.

### 2026-12-11 10:01 before 6. 브레인스토밍

되짚기: #61 에서 겪은 세 가지(전제로 답이 나오는 질문, 사용자에게 시킨 직접 가능한 확인, 줄인 용어, 조사 전 값을 적은 이슈)가 되풀이되지 않도록 문서 네 곳에 문장을 더한다. 어긋남 없음. 여쭐 것 없음. 만들 것: 이슈의 네 문장. 만들지 않을 것: 기존 이슈 본문 수정. 완료 기준: 이슈의 네 가지. 카테고리 `DOCS`: 문서만 바뀐다.

### 2026-12-11 10:01 before 7. 이슈 카테고리 확정

`DOCS`. 라벨과 같다.

### 2026-12-11 10:01 before 8. 과거 기록 확인

같은 성격: `0052-review-no-tests.md`, `0042-review-type-rule.md` (회고 제안을 문서 한두 줄로 반영). 절차를 따른다.

### 2026-12-11 10:01 before 9. 플랜 작성

1. 네 곳에 문장을 더한다 → 확인: 완료 기준의 낱말을 grep 으로 찾는다
2. 검사를 돌린다 → 확인: 모두 통과

### 2026-12-11 10:02 DOCS 1. 문서 작성

네 곳에 문장을 더했다: `brainstorming.md` 4번, `categories.md` RESEARCH 1, `CLAUDE.md` "사용자에게 보고할 때", `registration.md` 초안 점검 9번. 완료 기준의 낱말을 grep 으로 각각 1건씩 찾았다.

### 2026-12-11 10:03 after 1. 테스트·검사 통과

`uv run pytest` → 227 passed, `ruff check` · `ruff format --check` 통과, 함수 길이 검사 종료 0, `npm test` → 61 passed, lint 0, build 0, `check:api` → 같다.

### 2026-12-11 10:03 after 2. 커밋 · 푸시 · PR

`issue/71-retro-6-docs` 에 커밋해 푸시했다. PR: https://github.com/timonPark/krx-trade-scenario/pull/72

### 2026-12-11 10:03 after 3. PR 확인

PR 주소를 사용자에게 알리고 멈췄다.

### 2026-12-11 10:24 after 4. 추가 작업 또는 머지

사용자가 화면 검증이 되는지 물어, 문서만 바뀌어 화면으로 볼 것이 없다고 답했다. 사용자가 "네 머지해주세요"라고 했다. `gh pr merge --squash` 로 머지한다.
