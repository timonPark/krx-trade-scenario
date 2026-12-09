# #23 코드 규칙을 검사기로 잡기: 함수 길이와 타입

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/23 |
| 브랜치 | issue/23-rule-checks |
| 이슈 카테고리 | CHORE |
| 시작 시간 | 2026-12-09 17:54 |
| 완료 시간 | 2026-12-09 17:58 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/34 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-09 17:57 | after 3. PR 확인 대기 (사용자가 PR 을 확인하고 의견을 주기를 기다림) | 2026-12-09 17:58 |

## 이력

### 2026-12-09 17:54 before 1. 이슈 식별자 받기

사용자가 #21 의 남은 하위 이슈를 먼저 끝내자고 했고, 추천 순서(#23 → #24 → #27 → #25)에 "네 진행하시죠"라고 했다. 23번.

### 2026-12-09 17:54 before 2. 이슈 읽기

`gh issue view 23 --json title,body,labels,milestone,blockedBy,comments`. 라벨 `CHORE`, 마일스톤 없음, 부모 에픽 #21, 막는 이슈 없음, 댓글 없음.

### 2026-12-09 17:54 before 3. 브랜치 생성

작업 폴더가 깨끗했다. 원래 브랜치는 `main`. `main` 의 최신에서 `issue/23-rule-checks` 를 만들었다.

### 2026-12-09 17:54 before 4. 체크아웃

`git branch --show-current` → `issue/23-rule-checks`

### 2026-12-09 17:54 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. `scripts/project-status.sh 23 in-progress` → "#23 → In Progress", `scripts/project-status.sh 21 in-progress` → "#21 → In Progress".

### 2026-12-09 17:56 before 6. 브레인스토밍

읽은 것: `frontend/.oxlintrc.json`, `backend/pyproject.toml` 의 ruff 설정, `npx oxlint --rules`(두 규칙 모두 있음), 새 규칙을 켰을 때 지금 코드의 위반(화면: `LoginScreen` 24줄 하나 / 백엔드 ANN: `test_health` 반환 타입 하나, `test_serve` 의 `*args: Any` 둘).

되짚기: 함수 길이와 타입 표기를 리뷰가 아니라 검사 명령이 잡게 한다. 지금 코드가 통과하도록 걸리는 곳을 함께 고친다.

구현 쪽이 정한 것:
- 백엔드 ANN 에서 `ANN401`(Any 금지)은 끈다. Any 도 명시한 타입이고, 규칙 3 은 "명시"를 요구할 뿐 Any 를 막지 않는다.
- 백엔드 줄 수는 `def` 줄부터 끝까지, 빈 줄·주석만 있는 줄·docstring 을 빼고 센다. 화면 oxlint 의 `skipBlankLines`, `skipComments` 와 같은 기준으로 맞췄다 (docstring 은 파이썬의 문서 주석이라 주석으로 본다). 중첩 함수는 바깥 함수의 줄에도 들어간다 (oxlint 와 같다).
- 백엔드 검사가 보는 폴더는 `src`, `tests`, `scripts`. `migrations` 는 뺀다.
- 화면의 `explicit-function-return-type` 은 기본 옵션 그대로다. 인자로 넘기는 콜백처럼 문맥이 타입을 정하는 함수는 잡지 않는다 (#6 리뷰가 지적한 테스트 콜백의 반환 타입은 이 검사로 잡히지 않는다).

- 만들 것: 두 설정, `backend/scripts/check_function_length.py`, 위반 세 곳의 수정(`LoginScreen` 나누기, `test_health` 반환 타입), CLAUDE.md·README.md·backend/README.md 의 검사 명령
- 만들지 않을 것: 지역 변수의 타입 표기 검사
- 완료 기준: 이슈의 네 기준 그대로
- 이슈 카테고리: `CHORE`. 검사 설정이다.

### 2026-12-09 17:56 before 7. 이슈 카테고리 확정

`CHORE` (이슈에 붙은 것과 같다).

### 2026-12-09 17:56 before 8. 과거 기록 확인

`0026-screen-tests.md`: 화면 개발 도구를 넣은 CHORE. 일부러 깨뜨려 실패를 본 방식을 따르되, 이번에는 위반을 저장소 밖(scratchpad)의 임시 파일로 넣는다.

### 2026-12-09 17:56 before 9. 플랜 작성

1. oxlint 두 규칙 → 확인: 20줄 통과, 21줄과 반환 타입 없는 함수 실패
2. ruff ANN, 줄 수 검사 스크립트 → 확인: 20줄 통과, 21줄 실패, 타입 없는 함수 `ruff check` 실패
3. 지금 코드의 위반 고치기 → 확인: 모든 검사 통과
4. 검사 명령 문서 → 확인: CLAUDE.md, README.md 에 새 검사가 있다

### 2026-12-09 17:56 CHORE 1. 환경설정

- 화면 `.oxlintrc.json`: `max-lines-per-function` (max 20, 빈 줄·주석 제외), `typescript/explicit-function-return-type`. `LoginScreen`(24줄)에서 로그인 요청 부분을 `useLoginSubmit` 으로 뺐다. 화면 테스트 21개가 그대로 통과한다.
- 백엔드 `pyproject.toml`: `select` 에 `ANN`, `ignore = ["ANN401"]`. `test_health` 에 `-> None`. `backend/scripts/check_function_length.py` 를 만들었다.
- 일부러 깨뜨려 확인 (모두 scratchpad 의 임시 파일, 저장소는 건드리지 않음):
  - oxlint: 20줄 함수 → exit 0 / 21줄 함수 → "has too many lines (21). Maximum allowed is 20", exit 1 / 반환 타입 없는 함수 → "explicit-function-return-type: Missing return type on function"
  - 줄 수 검사: def + docstring + 빈 줄 + 주석 + 19줄(센 줄 20) → 통과 / 21줄 → "twentyone 가 21줄이다 (최대 20줄)", exit 1
  - `ruff check --config pyproject.toml`: `def untyped(a, b)` → ANN201, ANN001 ×2
- 검사 명령: CLAUDE.md "실행과 검사", README.md 176줄에 `uv run python scripts/check_function_length.py`, backend/README.md 에 두 줄.

### 2026-12-09 17:56 CHORE 2. 완료 확인

사용자가 직접 한 일이 없어 멈추지 않는다. 결과는 PR 확인에서 본다.

### 2026-12-09 17:57 after 1. 테스트·검사 통과

backend: `uv run pytest` → 90 passed / `ruff check` (ANN 포함) → All checks passed / `ruff format --check` → 36 files already formatted / `check_function_length.py` → 통과. frontend: `npm test` → 21 passed / `npm run lint` (새 규칙 포함) → 통과 / `npm run build` → built / `npm run check:api` → 백엔드와 같다.

### 2026-12-09 17:57 after 2. 커밋 · 푸시 · PR

커밋 `d302550` 를 푸시하고 PR https://github.com/timonPark/krx-trade-scenario/pull/34 를 만들었다.

### 2026-12-09 17:57 after 3. PR 확인

PR 주소를 사용자에게 알리고 멈췄다.

### 2026-12-09 17:58 after 4. 추가 작업 또는 머지

사용자가 "네 머지하세요"라고 했다. 추가 의견 없음. squash 머지한다.

### 2026-12-09 17:58 after 5. 회고

없음. 겪은 일 둘을 살폈으나 환경에서 고칠 점이 아니다.

- 화면 21줄 경계를 확인할 임시 파일을 처음에 22줄로 만들어 한 번 다시 만들었다. 내가 줄 수를 잘못 센 것이다.
- 저장소 밖 파일에 `ruff check` 를 돌리면 설정을 찾지 못해 `--config pyproject.toml` 을 붙였다. 한 번에 풀렸고 되풀이될 일이 아니다.

### 2026-12-09 17:58 after 6. 최종 기록

결과: 함수 길이(20줄)와 타입 표기를 검사기가 잡는다. 화면 oxlint 두 규칙, 백엔드 ruff ANN(ANN401 제외)과 `scripts/check_function_length.py`. 걸리던 `LoginScreen` 과 `test_health` 를 고쳤다. PR #34 squash 머지(`6903a9c`). 완료 기준 네 개 모두 채움.
