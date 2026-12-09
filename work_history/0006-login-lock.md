# #6 로그인 잠금

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/6 |
| 브랜치 | issue/6-login-lock |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-09 17:33 |
| 완료 시간 | 2026-12-09 17:44 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/30 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-09 17:42 | after 3. PR 확인 대기 (사용자가 PR 을 확인하고 의견을 주기를 기다림) | 2026-12-09 17:44 |

## 이력

### 2026-12-09 17:33 before 1. 이슈 식별자 받기

사용자가 다음 추천 이슈(#6)를 "네 진행하세요"로 받았다. 6번.

### 2026-12-09 17:33 before 2. 이슈 읽기

제목 "로그인 잠금", 라벨 `FEAT`, 마일스톤 `M1 계정과 연결 설정`, 부모 에픽 #1. 막는 이슈 #5 는 닫혔다. 댓글 없음.

### 2026-12-09 17:33 before 3. 브랜치 생성

작업 폴더가 깨끗했다. 원래 브랜치는 `main`. `main` 의 최신에서 `issue/6-login-lock` 을 만들었다.

### 2026-12-09 17:33 before 4. 체크아웃

`git branch --show-current` → `issue/6-login-lock`

### 2026-12-09 17:33 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. `scripts/project-status.sh 6 in-progress` → "#6 → In Progress", `scripts/project-status.sh 1 in-progress` → "#1 → In Progress".

### 2026-12-09 17:40 before 6. 브레인스토밍

읽은 것: `accounts/service.py`(`authenticate`, `verify_account_password`), `accounts/models.py`, `accounts/sessions.py`, `api/auth.py`, `api/app.py`(거절 처리기), 마이그레이션, 테스트 fixture, TRD 4장 ER(`failed_logins`, `locked_until` 이 M1 예정 열로 있음)·7장 보안, REQUIREMENTS 136줄, 에픽 #1 의 423 `{ retry_after_seconds }`, 화면 `auth.ts`·`LoginScreen.tsx`.

되짚기: 지금은 로그인을 몇 번이든 틀릴 수 있다. 비밀번호 추측을 막기 위해 한 계정을 5번 연속 틀리면 10분 잠근다. 횟수와 판정은 `verify_account_password` 와 로그인이 같이 쓰는 한 곳에 둔다. 현재 비밀번호를 받는 경로는 아직 없다(#8, #9 에서 생긴다).

어긋남:
- TRD 7장은 거절 본문을 `{ reason }` 으로 정했고, 이슈는 423 본문을 `{ retry_after_seconds }` 로 적었다. 둘 다 지키도록 423 본문을 `{ reason: "locked", retry_after_seconds }` 로 한다 (내가 정함).
- 현재 비밀번호를 받는 경로가 아직 없으므로, `AccountLocked` 를 423 으로 바꾸는 일은 경로마다가 아니라 앱의 예외 처리기 하나로 한다. 그러면 #8, #9 의 경로는 따로 할 일이 없다.

여쭐 것: 없음. 값(5번, 10분)은 REQUIREMENTS 2장 136줄에 있다.

구현 방법:
- `accounts` 에 `failed_logins int not null default 0`, `locked_until timestamptz null` 을 더한다 (TRD ER 에 적힌 이름).
- 비밀번호 확인 한 곳(`check_password_with_lockout`)이 행을 `FOR UPDATE` 로 잡고: 잠겼으면 `AccountLocked` → 맞으면 횟수 0 → 틀리면 +1, 5가 되면 `locked_until = now + 10분`, 횟수 0. 행 잠금은 동시에 여러 번 틀린 시도가 횟수를 덮어쓰지 않게 한다. 버린 대안: 횟수를 그대로 두고 잠금 판정 때 지우기 — "풀린 뒤 0 에서" 를 따로 처리해야 해 더 복잡하다.
- `retry_after_seconds` 는 남은 초를 올림한다. 화면은 이를 분으로 올림해 "로그인이 잠겼습니다. N분 뒤에 다시 시도해 주세요" 를 보인다.
- 시각은 `datetime.now(UTC)` (테스트는 time-machine 으로 옮긴다).

- 만들 것: 마이그레이션과 모델 두 열, 잠금 판정, 423 처리기와 OpenAPI 응답, 화면의 잠금 안내, TRD 반영
- 만들지 않을 것: 관리자의 잠금 풀기, IP 별 제한, 현재 비밀번호를 받는 경로(#8, #9)
- 완료 기준: 이슈의 아홉 기준 그대로. 각각 백엔드 테스트 또는 화면 테스트 하나로 확인한다.
- 이슈 카테고리: `FEAT`. 새 동작을 더한다.

### 2026-12-09 17:40 before 7. 이슈 카테고리 확정

`FEAT` (이슈에 붙은 것과 같다).

### 2026-12-09 17:40 before 8. 과거 기록 확인

`0005-login.md`: 로그인과 `verify_account_password` 를 만든 기록. 세션 만료를 time-machine 으로 테스트한 방법을 그대로 쓴다. `0026-screen-tests.md`: 화면 테스트의 `fetch` 응답표를 그대로 쓴다.

### 2026-12-09 17:40 before 9. 플랜 작성

1. 테스트: 함수 단위(`verify_account_password` 의 횟수·잠금), API(423, 10분 뒤 풀림, 성공 시 초기화, 잠긴 동안 밀리지 않음, 풀린 뒤 0, 없는 아이디 401, 재시작 유지) → 확인: 실패를 본다
2. 마이그레이션·모델, 잠금 판정, 423 처리기 → 확인: `uv run pytest` 통과
3. `npm run gen:api`, 화면 안내 문구와 화면 테스트 → 확인: `npm test` 통과
4. TRD 4장 ER(만들어짐 #6), 7장 잠금 줄, README ER → 확인: `grep locked_until`

### 2026-12-09 17:36 FEAT 1. TDD

- 백엔드: `tests/test_login_lock.py` 에 11개(6번째 423, 10분 뒤 풀림, 성공 시 초기화, 잠긴 동안 밀리지 않음, 풀린 뒤 0, 없는 아이디 401, 재시작 유지, 계정마다 따로, `verify_account_password` 5번째 잠금, 로그인·현재 비밀번호 한 횟수, 현재 비밀번호 경로 423). 처음엔 `AccountLocked` 가 없어 수집 오류로 실패.
- 구현: `accounts` 에 `failed_logins`, `locked_until` (마이그레이션 `aa127daeb49c`), `service.py` 의 `check_password_with_lock`(행 `FOR UPDATE`), `AccountLocked`, 앱의 423 처리기 `answer_locked`, 로그인 OpenAPI 에 423 `Locked`.
- 현재 비밀번호 경로 테스트는 시험용 경로를 앱에 붙였는데, 빌드한 화면이 "/" 에 붙어 있으면 405 가 났다. 시험용 경로를 경로 목록 맨 앞으로 옮겼다.
- 개발용 저장소가 비어 있어(`alembic current` 가 없음) `alembic revision --autogenerate` 가 멈췄다. `alembic upgrade head` 로 #5 마이그레이션을 먼저 올렸다.
- `uv run pytest` → 86 passed
- 화면: `npm run gen:api`, `auth.ts` 에 423 안내(분 올림). `App.test.tsx` 에 잠금 안내 1개, `auth.test.ts` 에 1개 — 먼저 2 failed 를 본 뒤 구현, `npm test` → 20 passed.
- 문서: TRD 4장 ER 과 README ER 의 두 열을 "만들어짐 (#6)", TRD 89줄, TRD 7장에 잠금 규칙 한 줄.

### 2026-12-09 17:36 FEAT 2. 테스트·검사 통과

`uv run pytest` → 86 passed / `ruff check` 통과 / `ruff format --check` → 35 files already formatted / `npm test` → 20 passed / `npm run lint` 통과 / `npm run build` 통과 / `npm run check:api` → 백엔드와 같다.

### 2026-12-09 17:42 FEAT 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code (새 서브에이전트) | Opus 5.5 | 약 53초 |
| Codex | gpt-6-astra | 47초 |
| agy | Gemini 4 Neon (Medium) | 182초 |

agy 실행 앞뒤의 `git status --porcelain` 은 같았다. 세 리뷰 모두 높음 지적 없음, 완료 기준 충족, 잠금 우회 경로 없음.

### 2026-12-09 17:42 FEAT 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Claude, Codex, agy | backend/tests/test_login_lock.py | 동시 요청 테스트가 없어 `FOR UPDATE` 를 지워도 통과한다 | 적합 | `with_for_update` 를 지우고 돌려도 11개 모두 통과했다 |
| Codex, Claude | backend/tests/test_login_lock.py:120 | 계정마다 따로인 것을 로그인 경로로만 본다. `verify_account_password` 와 다른 계정의 횟수는 보지 않는다 | 적합 | CLAUDE.md "다른 계정으로 접근하는 테스트"에 해당 |
| Codex, Claude | backend/tests/test_login_lock.py:76 | 잠긴 동안 비교도 세기도 하지 않는다는 것을 확인하지 않는다 | 적합 | 잠금 판정을 비교 뒤로 옮겨도 통과하는 테스트뿐이었다 |
| agy | backend/tests/test_login_lock.py:154 | "이미 로그인한 세션은 끊지 않는다" 를 직접 확인하는 테스트가 없다 | 적합 | 이슈 본문의 문장. 간접 확인뿐이었다 |
| agy, Claude | frontend/src/auth.ts:22 | `'retry_after_seconds' in body` 가 객체가 아닌 JSON 본문에서 TypeError. 사유가 아니라 필드로 가린다 | 적합 | 문자열에 `in` 은 TypeError 를 던진다. TRD 7장 "사유로 고른다" 와도 다르다 |
| Codex | frontend/tests/auth.test.ts:80, App.test.tsx:99 | 새 테스트 콜백의 반환 타입 `Promise<void>` 가 없다 | 적합 | CLAUDE.md 코드 규칙 3. 이번에 더한 테스트만 고친다 (기존 테스트는 범위 밖) |
| Claude | backend/src/krx_trade_scenario/accounts/service.py:116 | FOR UPDATE 조회를 이름 없이 인라인했다 | 적합 | 코드 규칙 1. `find_account_row_for_update` 로 뺀다 |
| Claude | backend/src/krx_trade_scenario/accounts/service.py:73 | 행 잠금을 잡은 채 Argon2 비교 → 몰리면 연결 풀 고갈 | 부적합 | 리뷰 스스로 "고칠 필요 없음". 같은 네트워크 전용이고 같은 계정의 시도를 줄 세우는 것이 의도다 |

### 2026-12-09 17:42 FEAT 5. 반영

- 백엔드 테스트 4개 추가: 동시에 10번 틀리면 정확히 401 다섯, 423 다섯 / 한 계정의 `verify_account_password` 잠금이 다른 계정의 횟수에 닿지 않음 / 잠긴 동안 비교·세기 없음(`password_matches` 호출 기록) / 잠겨도 기존 세션 `/api/auth/me` 200.
- `service.py`: `find_account_row_for_update`.
- `auth.ts`: `body?.reason === 'locked'` 를 먼저 본다. `auth.test.ts` 에 객체가 아닌 본문 테스트, 새 테스트 콜백에 `Promise<void>`.
- 되돌려 확인 (파일을 scratchpad 에 복사해 두고 바꾼 뒤 복사본으로 되돌림): `with_for_update` 제거 → 동시 테스트 실패 / 잠금 판정을 비교 뒤로 → 잠긴 동안 테스트 실패 / `auth.ts` 의 사유 확인 제거 → 객체 아닌 본문 테스트 실패.
- `uv run pytest` → 90 passed, `ruff` 통과, `npm test` → 21 passed, lint·build·check:api 통과.

### 2026-12-09 17:42 after 1. 테스트·검사 통과

backend: `uv run pytest` → 90 passed / `ruff check` → All checks passed / `ruff format --check` → 35 files already formatted. frontend: `npm test` → 21 passed / `npm run lint` → 통과 / `npm run build` → built / `npm run check:api` → 백엔드와 같다.

### 2026-12-09 17:42 after 2. 커밋 · 푸시 · PR

커밋 `6cbd2c1` 를 푸시하고 PR https://github.com/timonPark/krx-trade-scenario/pull/30 를 만들었다.

### 2026-12-09 17:42 after 3. PR 확인

PR 주소를 사용자에게 알리고 멈췄다.

### 2026-12-09 17:44 after 4. 추가 작업 또는 머지

사용자가 "머지하세요"라고 했다. 추가 의견 없음. squash 머지한다.

### 2026-12-09 17:44 after 5. 회고

1. 도구: "일부러 깨뜨려 확인"하는 방법이 문서에 없다
   - 겪은 일: FEAT 5 에서 `FOR UPDATE` 를 지워 본 뒤 `git checkout` 으로 되돌리려 했는데, 커밋하지 않은 리뷰 반영분까지 지우는 명령이라 권한 검사에 막혔다. 파일을 scratchpad 에 복사해 두고 바꾼 뒤 복사본으로 되돌리는 방법으로 바꿨다. #26 에서도 같은 확인을 했다.
   - 고칠 곳: `docs/issue-workflow/categories.md` FEAT 1 에 "테스트가 그 동작을 지키는지는 구현의 핵심 줄을 잠시 바꿔 실패를 본다. 되돌릴 때는 git 이 아니라 미리 복사해 둔 파일로 되돌린다"를 적는다.
2. 정보: 개발용 저장소가 최신이 아니면 마이그레이션을 만들 수 없다는 안내가 없다
   - 겪은 일: FEAT 1 에서 `alembic revision --autogenerate` 가 "Target database is not up to date" 로 멈췄다. 개발용 저장소에 #5 마이그레이션이 올라가 있지 않았다.
   - 고칠 곳: `backend/README.md` 명령 블록에 `uv run alembic revision --autogenerate -m "<이름>"  # 개발용 저장소가 head 여야 한다` 를 더한다.
3. 정보: 앱에 시험용 경로를 붙이면 화면 mount 뒤에 붙어 405 가 난다
   - 겪은 일: FEAT 1 에서 현재 비밀번호 경로 테스트가 405 로 실패했고, 원인이 `create_app` 이 "/" 에 빌드한 화면을 붙이는 것임을 찾는 데 한 번 더 돌렸다. #8, #9 도 같은 일을 겪을 수 있다.
   - 고칠 곳: `backend/tests/conftest.py` 에 시험용 경로를 맨 앞에 붙이는 도우미를 두거나, `create_app` 의 주석에 "화면 mount 는 마지막이어야 한다"를 적는다.

### 2026-12-09 17:44 after 6. 최종 기록

결과: 로그인 잠금(5번 연속 실패 → 10분, 423 `{ reason: "locked", retry_after_seconds }`, 화면 안내)을 만들었다. 로그인과 현재 비밀번호가 한 횟수를 쓰고 행 잠금으로 동시 시도를 막는다. PR #30 squash 머지(`56ec4bb`). 이슈의 완료 기준 아홉 개 모두 테스트로 채움. 개발용 저장소에도 `alembic upgrade head` 를 돌렸다.
