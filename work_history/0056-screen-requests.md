# #56 화면 요청과 보내는 중 상태 한 곳으로 모으기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/56 |
| 브랜치 | issue/56-screen-requests |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-10 14:55 |
| 완료 시간 | 2026-12-10 15:08 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/59 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-10 15:04 | PR 확인 대기 | 2026-12-10 15:07 |

## 이력

### 2026-12-10 14:55 before 1~4. 이슈 식별자 받기 · 이슈 읽기 · 브랜치 생성 · 체크아웃

- 사용자가 #56 진행을 말했다. 라벨 REFACTOR, 마일스톤 없음, 부모 에픽 #54, 막는 이슈 없음, 댓글 없음.
- 원래 브랜치 main. main 최신에서 issue/56-screen-requests 를 만들고 옮겼다.

### 2026-12-10 14:56 before 5. 이슈 기록 생성 · 진행 표시

기록을 만들고 #56 을 In Progress 로 표시했다. 에픽 #54 는 이미 In Progress.

### 2026-12-10 14:56 before 6~9. 브레인스토밍 · 이슈 카테고리 확정 · 과거 기록 확인 · 플랜 작성

- 되짚기: 화면의 서버 요청(보내기·읽기·본문 없는 POST)과 거절 문구 처리를 `api.ts` 하나로, 카드의 보내는 중·안내 상태를 `useSubmit` 하나로 모은다. 사용자에게 보이는 문구는 그대로이고, 로그인 화면은 요청이 예외로 끝나도 버튼이 다시 눌리게 된다.
- 어긋남·여쭐 것: 없음. 인터페이스는 이슈의 "주고받는 것"이 정했다.
- 구현 결정 (내가 정함): 공용 제출 상태, 안내 컴포넌트(`NoteView`), `SAVED_PLACEHOLDER` 는 한 파일 `submit.tsx` 에 둔다. 텔레그램 저장은 `send` 로 바꾸며 성공 본문(`TelegramStatus`)을 읽게 된다 — 서버는 늘 그 본문을 돌려준다.
- 카테고리: REFACTOR (라벨과 같다).
- 과거 기록: `0005-login.md`, `0007-telegram-alerts.md`, `0008-toss-key-account.md`, `0009-ip-check.md` (각 화면을 만든 이슈), `0055-outbound-calls.md` (같은 에픽의 백엔드 쪽).
- 플랜:
  1. 시작 전 `npm test` 통과 확인
  2. 로그인 응답 본문이 JSON 이 아닐 때 버튼이 다시 눌리는 테스트를 먼저 쓰고 실패 확인
  3. `api.ts` 를 만들고 `auth.ts`·`connection.ts`·`toss.ts`·`ip.ts` 가 쓴다 → 확인: 기존 테스트 통과, `fetch(` 가 `api.ts` 에만
  4. `submit.tsx` 를 만들고 네 화면이 쓴다 → 확인: 2번 테스트 통과, `setSending` 이 `submit.tsx` 에만
  5. 검사 전체

### 2026-12-10 14:59 REFACTOR 1. 리팩토링

- 시작 전 `npm test` 58 passed.
- 새 테스트 "로그인 응답을 읽지 못해도 로그인 버튼이 다시 눌린다"(성공 응답 본문이 JSON 이 아님)를 먼저 써서 실패를 확인했다 (버튼이 막힌 채, 처리되지 않은 rejection).
- `api.ts`: `send`, `getJson`, `getJsonOrNull`, `postWithoutBody`, `lockedMessage`, `Result`. `auth.ts`·`connection.ts`·`toss.ts`·`ip.ts` 가 이것만 쓴다. `callWithRefusals`·`TossResult`·`SaveResult` 를 지웠다.
- `submit.ts`: `useSubmit` (`useNotes` + `useSending`), `Note`, `SAVED_PLACEHOLDER`. `NoteView.tsx`: 안내 컴포넌트 (컴포넌트만 내보내는 파일로 나눠 fast refresh 경고를 없앴다). 로그인, 텔레그램, 토스, IP 확인이 모두 쓴다.
- 완료 기준 grep: `fetch(` 는 `api.ts` 에만, `ip.ts` 는 `toss.ts` 를 가져오지 않는다, `setSending` 은 `submit.ts` 에만. 기존 테스트 파일은 지운 줄 0, 더한 줄은 새 테스트 12줄뿐.

### 2026-12-10 14:59 REFACTOR 2. 테스트·검사 통과

- `npm test` 59 passed, lint 오류·경고 없음 (useSubmit 23줄을 useNotes·useSending 으로 나눔), build 성공, check:api 같음
- `uv run pytest` 227 passed, ruff·format·함수 길이 통과

### 2026-12-10 15:04 REFACTOR 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | 새 서브에이전트 (general-purpose) | 약 52초 |
| Codex | gpt-6-astra | 48초 |
| agy | Gemini 4 Neon (Medium) | 159초 |

세 도구 모두 테스트를 돌리지 않았다. agy 실행 앞뒤 `git status` 같음.

### 2026-12-10 15:04 REFACTOR 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Codex | LoginScreen.tsx:37 외 | 인라인 async 콜백에 반환 타입 없음 | 부적합 | 받는 쪽 매개변수 타입(`() => Promise<void>`)이 정한다. onChange 등 기존 인라인 콜백과 같은 모양 (#8·#9 판정과 같음) |
| Codex | tests/App.test.tsx:466 | 기다리는 동안 막힘과 다시 보내기를 확인하지 않아 `setSending(true)` 가 빠져도 통과 | 적합 | 사실 |
| Claude | submit.ts:39-41 | 예외를 말없이 삼킨다 (console 에도 남지 않음) | 부적합 | 이슈가 정한 동작("예외는 삼킨다"). 문구를 바꾸지 않기로 한 범위 |
| Claude, agy | api.ts:10 | `lockedMessage` 를 내보내지만 밖에서 쓰지 않음 | 적합 | |
| Claude | TelegramCard.tsx:61 | `Result<unknown>` — 명시할 수 있는 타입이 있다 | 적합 | `Result<TelegramStatus>` |
| Claude, agy | tests/auth.test.ts | 로그아웃이 본문·Content-Type 없이 가는지 보지 않는다 | 적합 | 기존 테스트는 `method` 만 본다 |

### 2026-12-10 15:04 REFACTOR 5. 반영

- `lockedMessage` 의 export 제거, 텔레그램 `applyResult` 를 `Result<TelegramStatus>` 로 (`TelegramStatus` 를 `connection.ts` 에서 내보냄).
- 더한 테스트와 일부러 깨뜨려 본 실패 (모두 되돌리고 `cmp` 로 같음 확인):
  - 로그아웃에 Content-Type 을 붙이면 → "logOut 은 본문과 Content-Type 없이 보낸다" 실패
  - `setSending(true)` 를 지우면 → "로그인 요청을 기다리는 동안 버튼이 막히고, 끝나면 다시 보낼 수 있다" 실패
  - 처음 더한 "로그인 응답을 읽지 못해도…": `setSending(false)` 를 `true` 로 바꾸면 실패. 예외 삼키기(catch)를 지우면 테스트 자체는 통과하지만 vitest 가 처리되지 않은 rejection 으로 실행 전체를 실패시킨다.

### 2026-12-10 15:04 after 1. 테스트·검사 통과

- `npm test` 61 passed, lint 오류·경고 없음, build 성공, check:api 같음
- `uv run pytest` 227 passed, ruff·format·함수 길이 통과

### 2026-12-10 15:04 after 2. 커밋 · 푸시 · PR

PR: https://github.com/timonPark/krx-trade-scenario/pull/59

### 2026-12-10 15:07 after 3. PR 확인

사용자가 추가 의견 없이 머지하라고 했다.

### 2026-12-10 15:08 after 4. 추가 작업 또는 머지

추가 의견 없음. `mergeable` 이 MERGEABLE 인 것을 확인한 뒤 PR #59 를 squash 머지했다 (상태 MERGED 확인).

### 2026-12-10 15:08 after 5. 회고

없음. 겪은 일(fast refresh 경고, 20줄 넘는 훅)은 lint 가 잡았고, 리뷰가 찾은 빠진 테스트는 일부러 깨뜨려 보기로 확인했다.

### 2026-12-10 15:08 after 6. 최종 기록

결과: 화면의 서버 요청은 `api.ts`, 보내는 중·안내 상태는 `useSubmit` 하나를 지난다. 로그인 버튼이 막힌 채 남는 결함을 고쳤다. PR #59 머지.
