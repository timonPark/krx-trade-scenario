# #56 화면 요청과 보내는 중 상태 한 곳으로 모으기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/56 |
| 브랜치 | issue/56-screen-requests |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-10 14:55 |
| 완료 시간 | |
| PR | |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|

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
