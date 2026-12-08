# #5 관리자 계정 만들기와 로그인

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/5 |
| 브랜치 | issue/5-login |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-08 17:22 |
| 완료 시간 | 2026-12-08 17:37 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/20 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-08 17:35 | after 3. PR 확인 대기 (사용자가 PR 을 확인하고 의견을 주기를 기다림) | 2026-12-08 17:36 |

## 이력

### 2026-12-08 17:22 before 1. 이슈 식별자 받기

사용자가 "다음 이슈 진행하세요"라고 했다. #4 다음 순서인 5번.

### 2026-12-08 17:22 before 2. 이슈 읽기

제목 "관리자 계정 만들기와 로그인", 라벨 `FEAT`, 마일스톤 `M1 계정과 연결 설정`, 부모 에픽 #1. 막는 이슈 #2, #4 는 모두 닫혔다. 댓글 없음.

### 2026-12-08 17:22 before 3. 브랜치 생성

작업 폴더가 깨끗했다. 원래 브랜치는 `main`. `origin/main` 의 최신에서 `issue/5-login` 을 만들었다.

### 2026-12-08 17:22 before 4. 체크아웃

`git branch --show-current` → `issue/5-login`

### 2026-12-08 17:22 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. `scripts/project-status.sh 5 in-progress` → "#5 → In Progress".

### 2026-12-08 17:26 before 6. 브레인스토밍

읽은 것: 이슈 본문, 에픽 #1 의 구현 결정, `docs/TRD.md` 2·3·4·7장, `prototype/screens-PROTOTYPE.html` 의 로그인과 메뉴, `backend/` 의 설정·DB·마이그레이션·CLI, `frontend/src/`.

되짚기: 이 PC 의 주인이 명령으로 첫 관리자 계정을 만들고, 화면에서 아이디와 비밀번호로 들어가 메뉴를 본다. 로그인하지 않으면 로그인 화면과 상태 확인 API 만 열린다. 지금은 계정도 테이블도 없고, 화면은 서버 상태 한 줄뿐이다.

어긋남과 정하는 것 (구현 쪽이 정함):

- `verify_account_password(account, password)` 는 이슈가 정한 모양대로 저장소 연결을 인자로 받지 않는다. 함수 안에서 저장소에 연결해 해시를 읽는다.
- 세션: 쿠키에는 무작위 토큰을 담고, 저장소의 `sessions` 에는 `KRX_SESSION_SECRET` 으로 만든 HMAC-SHA256 값만 둔다. 저장소가 새어도 그 값으로는 로그인할 수 없다. 쿠키 이름은 `krx_session`, 수명은 12시간(쿠키와 저장소 둘 다).
- 실패 응답의 본문은 에픽의 약속대로 `{ reason }`: 아이디·비밀번호 틀림 401 `wrong_credentials`, 정지 403 `suspended`, 로그인 안 함 401 `not_logged_in`.
- `KRX_SESSION_SECRET` 이 없으면 `serve` 가 뜨지 않고 알린다 (#4 의 시작 검사에 더한다). 32자보다 짧으면 받지 않는다.
- 아이디는 앞뒤 공백을 빼고 받는다. 비어 있으면 받지 않는다.
- 테스트 전용 데이터베이스는 같은 PostgreSQL 의 `krx_trade_scenario_test` 다. 테스트가 없으면 만들고 마이그레이션을 올린 뒤, 테스트마다 표를 비운다.
- 화면은 React 의 상태로 로그인 여부를 갖고, 처음에 `GET /api/auth/me` 로 판단한다. 메뉴 전환은 주소를 바꾸지 않는 화면 안의 상태로 한다 (라우터 라이브러리를 넣지 않는다).
- 화면 테스트는 DOM 도구를 새로 넣지 않고, API 호출 함수와 "역할에 따라 보이는 메뉴"를 정하는 함수로 한다. 화면 자체는 브라우저로 띄워 확인한다.

사용자만 정할 수 있는 것: 없음.

만들 것: `accounts`·`sessions` 테이블과 마이그레이션, 비밀번호 해시, `create-admin` 명령, 세 개의 API, `require_account`, `verify_account_password`, 테스트 도우미, 로그인 화면과 메뉴 틀, `.env.example` 의 `KRX_SESSION_SECRET`.

만들지 않을 것: 로그인 잠금(#6), 계정 관리 화면과 비밀번호 바꾸기(M8), 프로토타입의 "관리자로 보기".

완료 기준: 이슈의 열세 가지 그대로.

판단한 이슈 카테고리: `FEAT`.

### 2026-12-08 17:26 before 7. 이슈 카테고리 확정

`FEAT`. 이슈에 붙은 라벨과 같다.

### 2026-12-08 17:26 before 8. 과거 기록 확인

`0004-lan-https.md`(FEAT) 가 같은 백엔드의 설정과 `serve` 시작 검사를 만들었다. 이번의 `KRX_SESSION_SECRET` 검사를 그 `find_reason_not_to_serve` 에 더한다. 테스트의 `.env` 격리(`tests/conftest.py`)도 그대로 쓴다. #2·#4 의 회고대로 확인용 서버는 프로세스 번호로 끈다.

### 2026-12-08 17:27 before 9. 플랜 작성

1. 테스트 전용 데이터베이스 도우미를 만든다 → 확인: 테스트가 `krx_trade_scenario_test` 에 마이그레이션을 올리고, 개발용 DB 의 테이블 목록이 그대로다
2. 비밀번호 해시와 `create-admin` 의 테스트를 먼저 쓰고 구현한다 → 확인: 관리자 계정이 Argon2id 해시로 저장되고, 같은 아이디는 늘지 않고, 짧거나 두 번이 다른 비밀번호는 받지 않는다
3. 로그인·로그아웃·내 계정 API 의 테스트를 먼저 쓰고 구현한다 → 확인: 이슈의 API 완료 기준(200·쿠키 속성·401·403·12시간·로그아웃 뒤 401·재시작 뒤 유지)이 테스트로 통과한다
4. `verify_account_password`, `require_account` 의 테스트 → 확인: 통과한다
5. `KRX_SESSION_SECRET` 시작 검사의 테스트를 먼저 쓰고 구현한다 → 확인: 없거나 짧으면 `serve` 가 종료 코드 1
6. 타입을 다시 만들고(`npm run gen:api`) 화면을 만든다. API 함수와 메뉴 함수의 테스트를 먼저 쓴다 → 확인: `npm test` 통과
7. 실제로 띄워 본다: `create-admin` 으로 계정을 만들고 화면에서 틀린 비밀번호·맞는 비밀번호·새로 고침·로그아웃 → 확인: 화면 캡처
8. 테스트·검사 통과, 코드 리뷰, 리뷰 검증, 반영

### 2026-12-08 17:28 FEAT 1. TDD

플랜의 동작마다 테스트를 먼저 쓰고 실패를 본 뒤 구현했다.

- 테스트 기반: `tests/conftest.py` 가 같은 PostgreSQL 에 `krx_trade_scenario_test` 를 만들고 마이그레이션을 올린 뒤, 테스트마다 `accounts`, `sessions` 를 비운다. 앱도 그 데이터베이스를 쓴다. 테스트에는 가짜 `KRX_SESSION_SECRET` 을 넣는다. 계정을 만들고 로그인한 요청 도구(`make_account`, `logged_in`)를 두었다.
- 처음 실행: 새 모듈이 없어 테스트 모음을 불러오지 못하는 것으로 실패를 확인했다. 구현 뒤 한 번 18개가 실패했는데, 테스트용 세션 열쇠가 32자보다 짧아 `serve` 의 새 검사에 걸린 것이라 열쇠를 늘렸다. 만든 쿠키 값에 한글을 넣은 테스트 하나는 테스트 도구가 보낼 수 없어 영문으로 바꿨다.
- 백엔드:
  - `accounts` 와 `sessions` 테이블, Alembic 마이그레이션 `c107a7a9dc05`
  - `accounts/passwords.py`: Argon2id 해시
  - `accounts/service.py`: `Account`, `create_account`, `authenticate`, `verify_account_password`
  - `accounts/sessions.py`: 쿠키에는 무작위 토큰, 저장소에는 `KRX_SESSION_SECRET` 으로 만든 HMAC 값만. 12시간
  - `api/auth.py`: `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `require_account`. 거절은 `{ reason }` 본문
  - `cli.py`: `create-admin` 명령, `KRX_SESSION_SECRET` 이 없거나 32자보다 짧으면 `serve` 가 뜨지 않음
- 브레인스토밍에서 정하지 않았던 것 하나를 정했다 (구현 쪽이 정함): 로그인한 뒤 정지된 계정은 다음 요청부터 `require_account` 가 403 `suspended` 로 막는다. 테스트를 더했다.
- 화면:
  - `npm run gen:api` 로 타입을 다시 만들었다.
  - `auth.ts`(로그인·로그아웃·내 계정, 거절 사유를 안내 문구로), `menu.ts`(역할에 따른 메뉴), `LoginScreen.tsx`, `AppShell.tsx`(왼쪽 메뉴, 아이디·역할, 로그아웃, "준비 중" 자리), `App.tsx`(처음에 내 계정을 물어 로그인 화면과 메뉴를 고른다), `index.css`(프로토타입의 모양).
  - 서버 상태 한 줄을 보여 주던 `api.ts` 의 `getHealth` 와 그 테스트는 쓰는 곳이 없어져 지웠다. 시험 모드 표시는 M6 의 실행 화면이 맡는다.
- `.env.example` 에 `KRX_SESSION_SECRET` 과 만드는 명령, `backend/README.md` 에 `create-admin` 과 세션 열쇠, 테스트 데이터베이스를 적었다.

실제로 띄워 본 것: 개발용 데이터베이스를 건드리지 않도록 테스트 전용 데이터베이스에 확인용 계정 두 개(관리자 `admin`, 사용자 `jiho`, 확인용 비밀번호)를 만들고 서버(8200)와 개발 화면(8201)을 띄워 브라우저 자동화(agent-browser)로 확인했다.

- 처음 열면 로그인 화면만 보인다
- 틀린 비밀번호 → "아이디 또는 비밀번호가 맞지 않습니다"
- 관리자로 로그인 → 메뉴 "전략, 실행 기록, 연결 설정, 관리", 아래에 "admin · 관리자 · 로그아웃". "연결 설정"을 누르면 "연결 설정 / 준비 중"
- 새로 고침 → 로그인 그대로
- 로그아웃 → 로그인 화면, 다시 새로 고쳐도 로그인 화면
- 사용자로 로그인 → "관리" 메뉴가 없고 "jiho · 사용자"
- 확인한 뒤 브라우저를 닫고 서버 둘을 프로세스 번호로 껐다. 개발용 데이터베이스에는 여전히 마이그레이션 표(`alembic_version`)만 있다.
- `create-admin` 은 비밀번호를 화면에 보이지 않게 묻기 때문에 자동으로는 테스트로만 확인했다 (입력을 바꿔 넣은 테스트 5개).

### 2026-12-08 17:28 FEAT 2. 테스트·검사 통과

`uv run pytest` → 64 passed, `ruff check` · `ruff format --check` 통과, `npm test` → 9 passed, `npm run lint` 통과, `npm run build` 통과, `npm run check:api` → 같다.

### 2026-12-08 17:34 FEAT 3. 코드 리뷰

세 도구가 서로의 결과를 모른 채 동시에 리뷰했다.

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | 새 서브에이전트 | 약 1분 48초. 테스트를 돌려 64 passed, 9 passed 확인 |
| Codex | gpt-6-astra | 62초. `gh issue view 5` 는 네트워크 오류로 읽지 못했다 |
| agy | Gemini 4 Neon (Medium) (사용자가 바꾼 설정) | 209초. 실행 앞뒤 `git status` 가 같았다 |

### 2026-12-08 17:34 FEAT 4. 리뷰 검증

같은 지적은 하나로 합쳤다.

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Codex, Claude Code, agy | `tests/conftest.py` | `db` 를 요청하지 않은 테스트는 개발용 DB 를 가리키고, 비우기 전에 붙은 DB 를 확인하지 않는다. 주소의 `?dbname=` 이 테스트 DB 이름을 덮을 수 있다 | 적합 | 모든 테스트가 테스트 DB 를 가리키게 하고, 비우기 전에 `current_database()` 를 확인하며, 주소 뒤 매개변수를 버린다 |
| agy | `tests/conftest.py:107` | `logged_in` 이 같은 요청 도구를 돌려줘 두 계정의 쿠키가 섞인다 | 적합 | 같은 `client` 를 썼다 |
| Codex, Claude Code, agy | `tests/test_auth.py`, `test_account_password.py:25` | 두 계정을 함께 쓰는 테스트가 없다 (CLAUDE.md: 다른 계정으로 접근하는 테스트) | 적합 | 없는 id 만 확인했다 |
| Claude Code, agy | `accounts/sessions.py:22` | 세션 열쇠가 없으면 빈 열쇠로 HMAC 을 만든다. `serve` 밖의 길은 막지 못한다 | 적합 | `(... or "").encode()` |
| Codex, Claude Code, agy | `frontend/src/auth.ts:35`, `App.tsx` | 로그아웃이 실패해도 로그인 화면으로 바뀐다 | 적합 | 응답 상태를 보지 않았다 |
| Codex, Claude Code, agy | `frontend/src/LoginScreen.tsx:15` | 서버에 닿지 못하면 안내가 없다 | 적합 | `catch` 가 없었다 |
| Codex, agy | `AppShell.tsx`, `LoginScreen.tsx` | 함수가 20줄을 넘는다 (코드 규칙 2) | 적합 | 29줄, 30줄 |
| Codex | `migrations/versions/c107a7a9dc05_...py:21` | `upgrade()` 가 20줄을 넘는다 | 부적합 | Alembic 이 만들어 낸 코드다. 손으로 쓰는 함수가 아니다 |
| Codex, Claude Code, agy | 화면 컴포넌트, `LoginScreen.tsx:15`, `conftest.py`, `auth.test.ts` | 반환 타입과 변수 타입이 빠졌다 (코드 규칙 3) | 적합 | |
| Codex | `frontend/src/auth.ts:13` | 만들어 낸 `Refusal`, `LoginRequest` 타입을 쓰지 않는다 | 적합 | 손으로 `{ reason?: string }` 을 적었다 |
| Claude Code | `accounts/service.py:60` | 없는 아이디는 비밀번호 비교를 건너뛰어 응답 시간으로 아이디가 있는지 드러난다 | 적합 | Argon2 비교를 하지 않았다 |
| Claude Code | `accounts/service.py:38` | 64자를 넘는 아이디는 저장소 오류로 끝난다. 동시에 만들면 처리되지 않은 오류가 난다 | 적합 | 길이 검사와 `IntegrityError` 처리가 없었다 |
| Claude Code | `cli.py` | 저장소에 연결하지 못하면 안내 없이 오류 추적이 나온다 | 적합 | 실제로 일어나는 실패다 (저장소를 켜지 않음) |
| Claude Code | `accounts/sessions.py:48` | 만료된 세션 행이 쌓인다 | 적합 | 로그인할 때 그 계정의 만료된 세션을 지운다 |
| Claude Code | `api/app.py` | 로그인하지 않으면 막는 것이 경로마다 따로라, 빠뜨려도 모른다 | 적합 | 공개 경로 목록 밖의 `/api` 경로가 `require_account` 를 거치지 않으면 실패하는 테스트를 더한다 |
| Claude Code | `api/auth.py` | 로그인하지 않아도 로그아웃이 204 다 | 부적합 | 로그아웃은 로그인 경로에 속하고, 세션이 없을 때의 로그아웃은 아무것도 바꾸지 않는다 |
| Claude Code | `frontend/tests` | 화면 렌더 테스트가 없다 | 부적합 | 브레인스토밍에서 DOM 도구를 들이지 않기로 했고, 화면은 브라우저 자동화로 확인했다 (FEAT 1). 필요하면 따로 이슈로 한다 |
| Claude Code | `docs/TRD.md`, `README.md` | 만든 테이블과 정한 값이 문서에 없다 (CLAUDE.md: 문서와 코드를 함께 고친다) | 적합 | |
| Claude Code | `api/app.py:29` | `type: ignore` 로 우회한다 | 적합 | |
| Claude Code | `api/auth.py:19` | 쿠키 이름 상수와 `Cookie()` 매개변수 이름이 따로 논다 | 적합 | |
| Claude Code | `cli.py:139` | `session_secret_problem` 이름과 설명 | 적합 | |
| agy | `tests/conftest.py:22` | 캐시를 비울 때 연결을 닫지 않는다 | 적합 | `dispose()` 를 부르지 않았다 |
| agy | `api/auth.py:102` | 쿠키를 지울 때 속성이 빠졌다 | 적합 | |
| Claude Code, agy | 테스트 | 공백 붙은 아이디, 로그아웃의 쿠키 지우기, 쿠키 없는 로그아웃, 세션 열쇠를 바꾸면 끝나는 세션, `fetchMe` 의 403·500 의 테스트가 없다 | 적합 | |

### 2026-12-08 17:34 FEAT 5. 반영

적합으로 판정한 것을 모두 반영했다.

- 테스트 DB: 모든 테스트가 테스트 DB 를 가리키고(`isolate_settings`), 비우기 전에 붙은 DB 이름을 확인하며, 주소 뒤 매개변수를 버린다. 캐시를 비울 때 연결을 닫는다. `logged_in` 은 부를 때마다 새 요청 도구를 돌려주고, `make_account` 는 비밀번호를 받는다.
- 백엔드: 세션 열쇠가 쓸 수 없으면 `session_key` 가 멈춘다(`Settings.usable_session_secret`). 없는 아이디도 비교용 해시로 한 번 비교한다. 아이디 64자 제한, 동시에 만들 때의 오류 처리. `create-admin` 이 저장소에 닿지 못하면 안내. 로그인할 때 만료된 세션 정리. 공개 경로 목록 `PUBLIC_API_PATHS` 와 그 테스트. `Cookie(alias=SESSION_COOKIE)`, 쿠키를 지울 때의 속성, `type: ignore` 없앰, `find_session_secret_problem`.
- 화면: 만들어 낸 `Refusal`, `LoginRequest` 타입. 서버에 닿지 못하면 "서버에 연결하지 못했습니다". 로그아웃이 실패하면 로그인 그대로 두고 "로그아웃하지 못했습니다" 안내. `LoginScreen` 과 `AppShell` 을 나눠 20줄 이내로, 반환 타입 `ReactElement`.
- 테스트를 더했다: 백엔드 11개(64 → 75), 화면 3개(9 → 12).
- 문서: `docs/TRD.md` 4장과 `README.md` 의 ERD 에 `accounts`, `sessions` 의 확정된 열, TRD 7장에 세션·거절 본문·공개 경로.

반영 뒤: `uv run pytest` → 75 passed, `ruff check` · `ruff format --check` 통과, `npm test` → 12 passed, `npm run lint` 통과, `npm run build` 통과, `npm run check:api` → 같다. 리뷰는 한 번만 하므로 다시 돌리지 않았다.

### 2026-12-08 17:34 after 1. 테스트·검사 통과

위 반영 뒤의 결과와 같다.

### 2026-12-08 17:35 after 2. 커밋 · 푸시 · PR

커밋 `b21773a` 를 `issue/5-login` 에 푸시했다. PR: https://github.com/timonPark/krx-trade-scenario/pull/20 (본문에 바뀐 내용, 작동한다는 증거, 머지 위험을 직접 적었다)

### 2026-12-08 17:35 after 3. PR 확인

PR 주소를 사용자에게 알리고 멈췄다.

사용자가 "머지해"라고 했다. 추가 의견 없음.

### 2026-12-08 17:36 after 4. 추가 작업 또는 머지

`gh pr merge --squash` 로 머지한다.

PR #20 을 squash 머지했다. `main` 의 커밋 `6b94fa6`.

### 2026-12-08 17:37 after 5. 회고

1. 자동 검사: 코드 규칙 2·3 을 사람 대신 검사기가 잡게 한다
   - 겪은 일: 세 리뷰의 지적 24건 가운데 9건이 "함수 20줄 넘음"과 "타입 빠짐"이었다 (FEAT 4 의 표). #4 에서도 같은 종류가 나왔다. 모양이 정해진 규칙이라 검사기로 잡을 수 있다.
   - 고칠 곳: 백엔드는 `backend/pyproject.toml` 의 ruff 에 타입 표기 검사(`ANN`)와 함수 길이 검사를, 화면은 `frontend/.oxlintrc.json` 에 함수 길이와 반환 타입 검사를 켠다. 켠 뒤 지금 코드에서 걸리는 곳을 함께 고친다.
2. 워크플로우: 화면을 만드는 `FEAT` 의 테스트 방법을 정한다
   - 겪은 일: 화면 렌더 테스트 도구가 없어, 로그인 화면·메뉴·로그아웃은 브라우저 자동화로만 확인했고 리뷰가 "렌더 테스트가 없다"고 지적했다 (FEAT 4, 부적합 판정). 뒤의 이슈(#7~#9)는 모두 화면이 있다.
   - 고칠 곳: 화면 테스트 도구(예: `@testing-library/react` 와 `jsdom`)를 넣을지 정해 `docs/TRD.md` 2장의 테스트 줄과 `docs/issue-workflow/categories.md` 의 FEAT 에 적는다. 넣지 않는다면 "화면은 브라우저 자동화로 확인하고 기록에 남긴다"를 규칙으로 적는다.
3. 도구: 리뷰 지시문의 본보기를 문서에 둔다 (#4 회고 1번과 묶음)
   - 겪은 일: 리뷰 지시문을 #4 의 것에서 글자 바꾸기로 만들었다. "새로 만든 파일" 목록 같은 이슈마다 다른 부분을 손으로 맞췄다 (FEAT 3).
   - 고칠 곳: `docs/issue-workflow/code-review.md` 에 지시문 본보기를 두고, 이슈 번호·제목·기록 파일·"특히 볼 것"만 채우게 한다.

### 2026-12-08 17:37 after 6. 최종 기록

결과: 이슈의 완료 기준 열세 가지를 채웠고 PR #20 으로 `main` 에 들어갔다. 머지한 뒤 서버를 쓰려면 `.env` 의 `KRX_SESSION_SECRET`, `uv run alembic upgrade head`, `create-admin` 이 한 번 필요하다. #6(로그인 잠금)과 #7(텔레그램)은 `require_account`, `verify_account_password`, 화면의 메뉴 틀을 쓴다. 이 항목이 이 기록의 마지막이다.
