# #7 텔레그램 알림 설정

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/7 |
| 브랜치 | issue/7-telegram-alerts |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-10 10:30 |
| 완료 시간 | 2026-12-10 10:51 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/38 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-10 10:50 | PR 확인 대기 | 2026-12-10 10:51 |

## 이력

### 2026-12-10 10:30 before 1~4. 이슈 식별자 받기 · 이슈 읽기 · 브랜치 생성 · 체크아웃

- 사용자가 추천 목록에서 #7 을 골랐다.
- 라벨 FEAT, 마일스톤 M1 계정과 연결 설정, 부모 에픽 #1. 막는 이슈 #5 는 닫혀 있다. 댓글 없음.
- 원래 브랜치 main. main 최신에서 issue/7-telegram-alerts 를 만들고 옮겼다.

### 2026-12-10 10:30 before 5. 이슈 기록 생성 · 진행 표시

work_history/0007-telegram-alerts.md 를 만들었다. #7 과 에픽 #1 을 프로젝트에서 In Progress 로 표시했다.

### 2026-12-10 10:32 before 6. 브레인스토밍

**되짚기**: 사용자가 "연결 설정" 화면에서 텔레그램 봇 토큰과 대화방 ID 를 넣으면, 서버가 시험 메시지를 보내 보고 성공했을 때만 서버 열쇠로 암호화해 계정별로 저장한다. 뒤 단계(M5 승인 확인, M6 알림)가 이 저장된 정보로 메시지를 보낸다. 지금은 메뉴만 있고 화면은 "준비 중"이며, `account_secrets` 테이블, `notify/` 구현, 암호화 의존성이 모두 없다.

**어긋남과 놓친 경우**
- 이슈와 문서의 충돌 없음. TRD 4장 ERD 의 `account_secrets` 는 설계만 있으므로, 이 이슈는 `account_id`, `telegram_encrypted` 두 열만 만들고 토스·IP 열은 #8·#9 가 더한다 (지금 단계가 요구하는 것만).
- 개발용 `.env` 에 `KRX_TELEGRAM_KEY` 가 없어, 머지 후 서버가 뜨지 않는다. 사용자에게 만드는 명령을 알린다. `scripts/dev-servers.sh` 도 같은 영향을 받는다.
- 봇 토큰은 텔레그램 주소의 경로에 들어간다. httpx 의 INFO 로그가 주소를 찍으므로 그 로거를 WARNING 으로 묶고, 로그에 토큰이 없는지 테스트한다.
- 토큰에 `/`, `?` 가 섞이면 요청 경로가 바뀐다. 텔레그램 토큰 모양(`<숫자>:<영문·숫자·_·->`)이 아니면 텔레그램을 부르지 않고 `invalid_token`.

**사용자에게 여쭐 것**: 없음 (돈, 위험, 쓰는 방식에 닿는 선택이 없다).

**구현 방법 (직접 정함)**
- 암호화: `cryptography` 의 AES-GCM. 열쇠는 `KRX_TELEGRAM_KEY`(32자 이상 문자열, 세션 열쇠와 같은 규칙)의 SHA-256. 저장값은 nonce 12바이트 + 암호문, 평문은 `{bot_token, chat_id}` JSON, 덧붙인 자료(AAD)는 계정 id 라서 다른 계정의 행으로 옮겨도 풀리지 않는다. 버린 대안: Fernet(AES-CBC+HMAC) — TRD 7장이 토스 키에 AES-GCM 을 정했으므로 한 가지로 맞춘다.
- 텔레그램 응답 판정: 401·404 → `invalid_token`, 400·403 → `chat_not_found`(대화방 없음, 봇이 막힘, 봇이 먼저 말할 수 없음), 연결 실패·시간 초과·그 밖의 상태 → `unreachable`. 시간 제한 10초.
- 패키지: 저장과 암호화는 `accounts/secrets.py`, 전송은 `notify/telegram.py`, 경로는 `api/connection.py` (TRD 3장).
- 가짜 텔레그램 서버: 테스트 안에서 `http.server` 로 127.0.0.1 의 빈 포트에 띄우고, 받은 메시지를 모은다. "닿지 못함"은 닫힌 포트를 가리켜 만든다.
- 화면: `ConnectionScreen` 하나와 `connection.ts`(API 호출). 토스·IP 칸은 제목과 "준비 중"만 둔다.

**만들 것**: 이슈의 "내놓는 것" 전부 — `account_secrets`(마이그레이션), `GET /api/connection`, `PUT /api/connection/telegram`, `notify/` 의 계정 전송 함수, 연결 설정 화면, `KRX_TELEGRAM_KEY`·`KRX_TELEGRAM_BASE_URL` 과 `.env.example` 설명, 서버 시작 검사, 가짜 텔레그램 서버. TRD 4장 ERD(와 README 의 같은 그림)에 만든 열 반영.

**만들지 않을 것**: 이슈의 범위 밖(상태 변화·주문 알림, 저장 정보 지우기, 대화방 ID 찾기), 화면 위쪽의 텔레그램 상태 표시, 토스·IP 칸의 동작.

**완료 기준**: 이슈의 완료 기준 여덟 개 그대로. 백엔드 HTTP 테스트와 화면 Testing Library 테스트가 통과하고, 사용자가 실제 봇으로 시험 메시지를 받는다.

**이슈 카테고리**: FEAT. 저장소·API·화면을 지나는 새 기능이다.

### 2026-12-10 10:32 before 7. 이슈 카테고리 확정

FEAT. 이슈의 라벨과 같다.

### 2026-12-10 10:32 before 8. 과거 기록 확인

겹치는 기록: `0005-login.md`, `0006-login-lock.md` (FEAT, 같은 에픽 #1. 저장소 테이블·API·화면을 함께 만든 작업).
가져올 것: 마이그레이션은 개발용 저장소가 head 여야 autogenerate 된다(#6 회고 2). 테스트 표 비우기(`empty_test_tables`)에 새 테이블을 더한다. 반영하며 더한 테스트는 구현 파일을 scratchpad 에 복사해 두고 깨뜨려 본다(code-review.md).

### 2026-12-10 10:32 before 9. 플랜 작성

1. `cryptography` 의존성, 설정(`telegram_key`, `telegram_base_url`), 서버 시작 검사 → 확인: `test_serve` 에 열쇠 없으면 뜨지 않는 테스트 통과
2. `accounts/secrets.py`: 암호화·복호화 함수와 `account_secrets` 모델, 마이그레이션 → 확인: 암호화 함수 단위 테스트(왕복, 다른 계정 id 로 안 풀림), 저장 바이트에 원래 값 없음
3. 가짜 텔레그램 서버(테스트) + `notify/telegram.py` 전송과 응답 판정 → 확인: 성공·invalid_token·chat_not_found·unreachable 테스트, 로그에 토큰 없음
4. `api/connection.py`: `GET /api/connection`, `PUT /api/connection/telegram` → 확인: 401, 처음 false, 저장 후 true, 실패 세 가지에서 저장값 불변, 응답에 비밀 없음, 다른 계정 격리
5. `notify/` 의 계정 전송 함수 → 확인: 저장 후 이 함수로 보낸 메시지를 가짜 서버가 받음
6. `.env.example`, TRD 4장 ERD 와 README 그림 반영 → 확인: 문서에 두 환경변수와 만든 열
7. 화면: `connection.ts`, `ConnectionScreen`, AppShell 연결, `npm run gen:api` → 확인: App.test 에 미입력·연결됨·실패 이유·입력 유지 테스트
8. 브라우저 확인: `scripts/dev-servers.sh start` 로 띄워 화면이 보이는지 → 확인: 스크린샷

### 2026-12-10 10:41 FEAT 1. TDD

- 백엔드: 테스트를 먼저 썼다(`test_connection.py` 17개, `test_telegram_secret.py` 7개, `test_serve.py` 열쇠 검사 3개). 모듈이 없어 수집 단계에서 실패하는 것을 본 뒤 구현했다: `cryptography`·`httpx` 를 실행 의존성으로, 설정 `telegram_key`·`telegram_base_url`, 서버 시작 검사, `account_secrets`(마이그레이션 d868eb0abc53), `accounts/secrets.py`, `notify/telegram.py`, `api/connection.py`. 가짜 텔레그램 서버는 `tests/fake_telegram.py`.
- 로그 테스트가 지키지 못하던 것을 찾음: httpx 로그 억제를 지워도 테스트가 통과했다. 원인은 테스트 저장소를 만드는 Alembic 의 `fileConfig` 가 기존 로거를 꺼 두는 것. 테스트 안에서 httpx·httpcore 로거를 다시 켜게 고친 뒤, 억제를 지우면 `test_no_response_or_log_reveals_the_saved_values` 가 `assert '123456:fake...en_for-tests' not in 'DEBUG ...'` 로 실패하는 것을 봤다 (scratchpad 복사본으로 되돌리고 cmp 확인).
- 화면: `App.test.tsx` 에 7개(안내 문구·미입력, 저장 성공, 이미 저장됨, 실패 이유 세 가지, 빈 칸)를 먼저 써 7개 실패를 본 뒤 `connection.ts`, `ConnectionScreen.tsx`, `TelegramCard.tsx`, AppShell 연결, `npm run gen:api`.
- 문서: `.env.example` 에 두 환경변수, TRD 4장·README 의 ERD, TRD 7장에 암호화와 응답 판정 규칙, `backend/README.md` 와 `categories.md` 의 필요한 환경변수.
- 브라우저 확인: 테스트 저장소 + 가짜 텔레그램 서버 + 빌드한 화면(8200)으로 로그인 → 연결 설정 → 틀린 토큰("봇 토큰이 맞지 않습니다", 넣은 값 남음) → 맞는 토큰("연결됨", 가짜 서버가 시험 메시지 1건 받음) → 새로 고침 후에도 "연결됨"과 "저장됨" 안내. 백엔드 로그에 토큰 없음.
- 알릴 것(이 이슈 밖): `scripts/dev-servers.sh start` 가 이 PC 에서 개발 화면을 띄우고도 실패로 끈다. Vite 가 `localhost`(IPv6)에서만 듣는데 스크립트는 `127.0.0.1:8201` 을 확인한다. 고치지 않고 빌드한 화면으로 확인했다.

### 2026-12-10 10:41 FEAT 2. 테스트·검사 통과

- `uv run pytest` → 126 passed
- `ruff check`, `ruff format --check`, `check_function_length.py` → 통과
- `npm test` → 28 passed, `npm run lint` → 오류 없음, `npm run build` → 성공, `npm run check:api` → 같음

### 2026-12-10 10:49 FEAT 3. 코드 리뷰

세 도구에 code-review.md 의 본보기 지시를 같은 내용으로 동시에 줬다. "특히 볼 것": 토큰·대화방 ID 노출, 다른 계정으로 보내기, 실패했는데 저장되거나 전에 저장한 값이 바뀌는 것. agy 실행 앞뒤의 `git status` 가 같았다.

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code (새 서브에이전트) | Opus 5.5 | 약 92초 |
| Codex | gpt-6-astra | 76초 |
| agy | Gemini 4 Neon (Medium) | 217초 |

### 2026-12-10 10:49 FEAT 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Claude, Codex, agy | api/connection.py:50, api/app.py | 모양이 틀린 요청의 422 기본 응답이 받은 입력(토큰)을 `detail[].input` 으로 되돌려 준다 | 적합 | 재현: `{"bot_token":"123:SECRET"}` → 응답에 `123:SECRET`. 에픽의 "실패 응답은 `{ reason }`" 과도 어긋난다 |
| Codex, agy | api/connection.py:77 | 422 `{reason}` 이 OpenAPI 에는 `HTTPValidationError` 로만 선언됨 | 적합 | `openapi()` 의 422 가 HTTPValidationError 였다 |
| Claude, agy | config.py:38, .env.example | `KRX_TELEGRAM_BASE_URL=` 로 비우면 `''` 가 되어 모든 전송이 unreachable. 끝의 `/` 도 `//bot` 이 된다 | 적합 | 재현: `repr(telegram_base_url) == "''"` |
| Claude, agy | fake_telegram.py, test_connection.py | 404·403·429·5xx 판정 테스트 없음 | 적합 | 가짜 서버는 401·400 만 냈다 |
| Claude, agy | test_connection.py:188 | 노출 테스트가 chat_not_found·unreachable·모양 틀린 요청을 보지 않음 | 적합 | 사실 |
| Claude, Codex | test_connection.py:212 | 두 계정이 모두 저장한 경우의 테스트 없음 | 적합 | 사실 |
| Claude, agy | App.test.tsx | GET 실패, PUT 네트워크 실패, 연결됨에서 교체 실패, 앞뒤 공백 제거한 본문 테스트 없음 | 적합 | 사실 |
| agy | App.test.tsx:109-175 | 상수와 `test.each` 콜백에 타입 없음 | 적합 | 명시할 수 있다 |
| Claude | accounts/secrets.py:28, 36 | `telegram_cipher`, `account_binding` 이 명사형이라 하는 일이 안 읽힌다. docstring 없음 | 적합 | 코드 규칙 1 |
| Claude | notify/telegram.py:23 | 모듈 루프 변수 타입 없음 | 적합 | 미리 선언해 명시할 수 있다 |
| Codex, agy, Claude | secrets.py:48, fake_telegram.py:55, conftest.py:143, test_connection.py | 튜플 풀기(`nonce, body = ...` 등)에 타입 없음 | 부적합 | 파이썬 문법이 풀기 대입에 타입 표기를 허용하지 않는다. 오른쪽 함수의 반환 타입이 명시되어 있다 |
| Claude | accounts/secrets.py:65-75 | `KRX_TELEGRAM_KEY` 를 바꾸면 "연결됨"이 남고 전송이 InvalidTag 를 던진다 | 부적합 | 에픽이 "연결됨은 저장하는 순간 확인을 통과했다는 뜻이고, 뒤에 무효가 되어도 바뀌지 않는다"고 정했다. 전송 실패의 처리는 이 함수를 쓰는 M6 의 일이다. 열쇠를 바꾸면 다시 넣어야 한다는 것은 `.env.example` 에 적혀 있다 |
| Claude | accounts/secrets.py:53-62 | 같은 계정의 첫 저장이 동시에 두 번 오면 PK 충돌 500 | 부적합 | 버튼은 보내는 동안 막혀 있고 한 사람이 쓰는 계정이다. 저장값은 망가지지 않는다 |
| Claude | api/connection.py:24 | 입력 최대 길이 없음 | 부적합 | 긴 값은 텔레그램이 거부해 저장되지 않는다. 실제로 일어나는 실패가 아니다 |
| Claude | ConnectionScreen.tsx:22-26 | 상태를 못 불러오면 텔레그램 칸이 그려지지 않는다 | 부적합 | 상태를 모르는 채 "미입력"을 보이면 틀린 표시가 된다. 오류 안내가 보인다 (테스트는 더함) |
| Claude | connection.ts:29-32 | 모양 틀린 422 에 "서버 응답 422" | 부적합 | 화면이 빈 칸을 먼저 막고 늘 두 문자열을 보내므로 일어나지 않는다 |
| Codex | — | 이슈 원문을 읽지 못해 완료 기준 확인 못 함 | 해당 없음 | 다른 두 리뷰가 완료 기준을 확인했다 |

### 2026-12-10 10:49 FEAT 5. 반영

- 모양이 틀린 요청: 앱에 `RequestValidationError` 처리기를 두어 422 `{ reason: "invalid_request" }` 로 답한다 (모든 경로). 텔레그램 저장과 로그인의 OpenAPI 422 를 `Refusal` 로 선언하고 `npm run gen:api`. logout·me·GET connection 의 기본 422 선언은 쿠키 매개변수에서 생긴 것으로 실패할 수 없어 그대로 뒀다.
- `KRX_TELEGRAM_BASE_URL`: 비우거나 공백이면 실제 텔레그램, 끝의 `/` 는 뗀다.
- 이름: `make_telegram_cipher`, `make_account_binding`(docstring 더함). 모듈 루프 변수 `_logger_name: str` 선언.
- 테스트 더함: 백엔드 12개(모양 틀린 요청 3, 드문 응답 4, 두 계정 1, 빈 주소 3, OpenAPI 1), 노출 테스트에 실패 이유별·모양 틀린 요청 추가. 화면 3개(교체 실패 시 연결됨 유지, 상태 못 불러옴, 네트워크 실패)와 공백 제거 본문 확인, 상수·콜백 타입.
- 먼저 실패를 본 것: 모양 틀린 요청 3, 빈 주소 3, OpenAPI 1, 노출 테스트 — 고치기 전 8개 실패.
- 처음부터 통과해 깨뜨려 본 것 (scratchpad 복사본으로 되돌리고 cmp 같음): 공백 제거를 빼면 "저장하면" 실패, 거절 시 연결 끊기면 "교체하다" 실패, 오류 안내 숨기면 "불러오지" 실패, 네트워크 문구 바꾸면 "닿지 못하면" 실패, 404·403 판정을 빼면 `rarer[404]`·`[403]` 실패, 그 밖의 상태를 chat_not_found 로 바꾸면 `rarer[429]`·`[500]` 실패, 다른 계정 행을 읽게 하면 `own_destination` 실패.
- 검사: `pytest` 138 passed, ruff·format·함수 길이 통과(노출 테스트가 24줄이 되어 요청 모음 함수로 나눔). `npm test` 31 passed, lint 오류 없음, build 성공, check:api 같음.

### 2026-12-10 10:49 after 1. 테스트·검사 통과

- `uv run pytest` → 138 passed. ruff check, ruff format --check, check_function_length.py 통과
- `npm test` → 31 passed, `npm run lint` 오류 없음, `npm run build` 성공, `npm run check:api` 같음

### 2026-12-10 10:50 after 2. 커밋 · 푸시 · PR

커밋 ec8fcbe 를 푸시하고 PR #38 을 만들었다: https://github.com/timonPark/krx-trade-scenario/pull/38

### 2026-12-10 10:51 after 3. PR 확인

사용자가 추가 의견 없이 머지하라고 했다.

### 2026-12-10 10:51 after 4. 추가 작업 또는 머지

추가 의견 없음. PR #38 을 squash 머지했다 (f278ddc).

### 2026-12-10 10:51 after 5. 회고

1. 자동 검사: 테스트에서 라이브러리 로그가 꺼져 있어 로그 노출 테스트가 아무것도 지키지 못한다
   - 겪은 일: FEAT 1 에서 httpx 로그 억제를 지워도 로그 테스트가 통과했다. 테스트 저장소를 만드는 Alembic 의 `fileConfig` 가 기존 로거를 모두 꺼 두기 때문이었다. 테스트 안에서 로거를 다시 켜서 해결했다. #8(토스 키)도 같은 테스트를 쓴다.
   - 고칠 곳: `backend/migrations/env.py` 의 `fileConfig(config.config_file_name)` 에 `disable_existing_loggers=False` 를 넘기고, `test_connection.py` 의 다시 켜는 줄을 지운다.
2. 도구: `scripts/dev-servers.sh start` 가 이 PC 에서 개발 화면을 띄우고도 실패로 끈다
   - 겪은 일: FEAT 1 의 브라우저 확인. Vite 가 `localhost`(IPv6 ::1)에서만 듣는데 스크립트는 `127.0.0.1:8201` 로 응답을 확인한다. 빌드한 화면을 백엔드(8200)로 띄워 우회했다.
   - 고칠 곳: `frontend/vite.config.ts` 의 `server` 와 `preview` 에 `host: '127.0.0.1'` 을 둔다.
3. 도구: 기록 파일을 만드는 명령이 없다
   - 겪은 일: before 5 에서 양식을 손으로 옮기며 빈 칸을 `|  |` 로 적어, before 7 의 `work_history.py set` 이 "이미 채워져 있다"며 실패했고 한 번 더 고쳤다.
   - 고칠 곳: `scripts/work_history.py` 에 `new <번호> <영문 이름>` 을 더해 이슈 제목·주소·브랜치·시작 시간을 채운 파일을 만들게 하고, `docs/issue-workflow/README.md` before 5 에 그 명령을 적는다.
4. 워크플로우: 리뷰 지시가 파이썬이 허용하지 않는 타입 표기를 지적하게 둔다
   - 겪은 일: FEAT 4 에서 세 도구가 모두 튜플 풀기 대입(`nonce, body = ...`)의 타입 누락을 지적했고 모두 부적합 판정했다.
   - 고칠 곳: `docs/issue-workflow/code-review.md` 지시 본보기의 3번에 "(파이썬의 풀기 대입처럼 문법이 허용하지 않는 곳은 빼고)"를 더한다.

### 2026-12-10 10:51 after 6. 최종 기록

결과: "연결 설정" 화면에서 텔레그램을 넣고 시험 메시지로 확인한 뒤 암호화해 저장한다. `GET /api/connection`, `PUT /api/connection/telegram`, `account_secrets`, `notify/` 의 계정 전송 함수가 생겼다. PR #38 머지(f278ddc). 사용자가 할 일: `.env` 에 `KRX_TELEGRAM_KEY` 를 넣고, 본인의 봇으로 시험 메시지를 받아 본다.
