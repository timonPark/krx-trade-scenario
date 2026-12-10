# #8 토스 키 저장과 계좌 선택

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/8 |
| 브랜치 | issue/8-toss-key-account |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-10 13:24 |
| 완료 시간 | 2026-12-10 13:45 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/46 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-10 13:42 | PR 확인 대기 | 2026-12-10 13:45 |

## 이력

### 2026-12-10 13:24 before 1~4. 이슈 식별자 받기 · 이슈 읽기 · 브랜치 생성 · 체크아웃

- 사용자가 #8 진행을 말했다. 라벨 FEAT, 마일스톤 M1 계정과 연결 설정, 부모 에픽 #1, 막는 이슈 #3·#6·#7 모두 CLOSED, 댓글 없음.
- 원래 브랜치 main. main 최신에서 issue/8-toss-key-account 를 만들고 옮겼다.

### 2026-12-10 13:24 before 5. 이슈 기록 생성 · 진행 표시

기록을 만들고 #8 과 에픽 #1 을 In Progress 로 표시했다.

### 2026-12-10 13:25 before 6. 브레인스토밍

- 되짚기: 사용자가 "연결 설정"에서 토스 키(client_id, client_secret)와 현재 비밀번호를 넣으면, 서버가 비밀번호를 확인하고 그 키로 토큰을 받아 계좌 목록을 가져온다. 하나면 바로, 여럿이면 고른 계좌로 저장한다. 키는 비밀번호로만 풀리게 암호화한다 (REQUIREMENTS 6장 "토스 키 보관", TRD 7장). M5 승인과 M6 실행이 쓸 "비밀번호로 토스 키 풀기" 함수를 내놓는다.
- 지금: 토스 칸은 "준비 중", `GET /api/connection` 의 toss 는 늘 연결 안 됨. `account_secrets` 에 텔레그램 열만 있다. `broker/` 는 비어 있다.
- 어긋남·놓친 경우:
  - 토큰 발급의 IP 거부는 상태 코드가 문서에 없고 `access_denied` 라는 값만 있다 (toss-api.md 4장). 상태와 관계없이 `error == "access_denied"` 이면 ip_not_allowed 로 읽는다. 계좌 목록의 403 `ip-not-allowed` 도 같다.
  - `PUT` 은 고른 계좌가 목록에 있는지 다시 확인해야 하므로 토큰을 한 번 더 받는다. 토큰을 새로 받으면 앞 토큰이 끊기지만 M1 에는 켜진 전략이 없다 (toss-api.md "구현이 기억할 것").
  - 가리지 않은 계좌번호는 응답·로그에 나오면 안 되므로 저장소에도 두지 않는다. 가린 번호와 `accountSeq` 만 둔다.
- 여쭐 것: 없음. 돈·위험·쓰는 방식에 걸리는 결정은 이슈와 문서가 이미 정했다.
- 구현 방법 (내가 정함):
  - 암호화: 계정마다 무작위 32바이트 데이터 열쇠로 `{client_id, client_secret}` 을 AES-GCM 암호화. 그 열쇠를 Argon2id(비밀번호, 계정마다 16바이트 소금)로 계산한 열쇠로 AES-GCM 으로 감싼다. 두 암호문 모두 계정 id 를 덧붙인 자료로 묶는다. Argon2id 매개변수는 argon2-cffi 기본값(time 3, memory 64MiB, parallelism 4). 버린 대안: 비밀번호 열쇠로 키를 바로 암호화 — TRD 가 두 겹으로 정했고, 비밀번호 변경 때 바깥만 다시 감쌀 수 있다.
  - 열: `toss_key_encrypted`, `toss_data_key_wrapped`, `salt`, `brokerage_account`(가린 번호), `toss_account_seq`(정수, 주문 때 `X-Tossinvest-Account` 에 넣을 값). `toss_account_seq` 는 TRD 그림에 없던 열이라 함께 더한다.
  - 가린 계좌번호: 뒤 4자리만 남기고 앞을 `*` 로 바꾼다 (예: `*******8901`). `account_ref` 는 `accountSeq` 의 문자열이다.
  - 토스 클라이언트는 `broker/toss.py` (토큰 발급, 계좌 목록), 주소는 `KRX_TOSS_BASE_URL`(기본 `https://openapi.tossinvest.com`). 응답 판정: 토큰 `access_denied` → ip_not_allowed, 토큰 400·401 → invalid_key, 계좌 403 `ip-not-allowed` → ip_not_allowed, 연결 실패와 그 밖 → unreachable, 빈 목록 → no_account.
  - 화면: `TossCard` (client_id, client_secret, 현재 비밀번호, "저장하고 연결 확인"). 계좌가 여럿이면 라디오 목록과 "이 계좌로 저장".
- 만들 것: 위의 API 두 개, `GET /api/connection` 의 toss 채우기, 암호화·풀기 함수, 토스 클라이언트, 가짜 토스 서버, 마이그레이션, 화면 칸, `.env.example`·TRD·README 반영.
- 만들지 않을 것: 이슈의 "범위 밖" 그대로 (IP 확인 버튼, 매수 가능 금액·시세·보유, 토큰 보관, 비밀번호 변경 때 다시 감싸기, 키 지우기). 토스 주문 API 는 부르지 않는다.
- 완료 기준: 이슈의 완료 기준 12개를 테스트로 옮긴다. 사용자가 확인하는 길은 이슈의 "확인 방법" (본인의 실제 키로 연결 설정 화면에서 저장, 새로 고쳐도 "연결됨").
- 이슈 카테고리: FEAT. 새 API·저장·화면을 만드는 기능이다.

### 2026-12-10 13:25 before 7~9. 이슈 카테고리 확정 · 과거 기록 확인 · 플랜 작성

- 카테고리: FEAT (라벨과 같다).
- 과거 기록: `0007-telegram-alerts.md` (같은 화면·`account_secrets`·가짜 바깥 서버·422 처리, 리뷰에서 나온 로그·응답 비밀 노출 점검), `0006-login-lock.md` (`verify_account_password` 와 423), `0003-toss-api-spec.md` (토스 응답 모양).
- 플랜 (동작마다 테스트 먼저):
  1. 암호화·풀기 함수와 단위 테스트 (같은 비밀번호로 풀림, 다른 비밀번호·다른 계정으로 안 풀림, 원래 값 없음, 소금이 계정마다 다름) → 확인: `pytest tests/test_toss_secret.py`
  2. 마이그레이션 (열 다섯 개) → 확인: `alembic upgrade head` 가 테스트 DB 에서 통과
  3. 가짜 토스 서버와 `broker/toss.py` (토큰, 계좌 목록, 키 거부, IP 거부, 닿지 못함) → 확인: 클라이언트 테스트
  4. `POST /api/connection/toss/accounts`, `PUT /api/connection/toss`, `GET` 의 toss → 확인: `pytest tests/test_toss_connection.py` (비밀번호 틀림·잠금·네 가지 실패·없는 계좌·다른 계정·응답과 로그에 비밀 없음)
  5. `npm run gen:api` 와 화면 `TossCard` (하나면 바로 저장, 여럿이면 고르기, 실패 문구) → 확인: `npm test`
  6. `.env.example`, TRD(7장·ERD), README 의 ERD → 확인: 읽어 보기

### 2026-12-10 13:33 FEAT 1. TDD

- 암호화: `tests/test_toss_secret.py` 5개를 먼저 써 모듈이 없어 실패를 확인한 뒤 `accounts/toss_key.py` 로 통과.
- 저장소: `account_secrets` 에 열 다섯 개 (`5b3e9f1c2a47`). 개발 DB 가 최신이 아니어서 autogenerate 대신 손으로 썼다. 테스트 DB 에 올라가 기존 테스트 통과.
- 토스 클라이언트: `tests/fake_toss.py` 와 `tests/test_toss_client.py` 11개를 먼저 써 실패 확인 → `broker/toss.py` 로 통과. `KRX_TOSS_BASE_URL` 추가, 테스트는 기본으로 닫힌 포트를 가리킨다.
- API: `tests/test_toss_connection.py` 21개 (18 실패 확인) → `api/toss_connection.py` 로 통과. 고른 계좌가 목록에 없으면 422 `unknown_account` (이유 이름은 내가 정함).
- 화면: `App.test.tsx` 에 10개 (실패 확인) → `toss.ts`, `TossCard.tsx` 로 통과. `lockedMessage` 를 `auth.ts` 에서 내보내 함께 쓴다. 성공 안내 "토스증권에 연결했습니다.", 빈 칸 안내 "토스 키와 현재 비밀번호를 입력해 주세요", 계좌 고르기 안내 "계좌가 여럿입니다. 주문에 쓸 계좌를 골라 주세요" 는 내가 정한 문구다.
- 문서: TRD 7장에 토스 키 암호화 결정, TRD·README ERD 에 열 확정, `.env.example` 에 `KRX_TOSS_BASE_URL`.

### 2026-12-10 13:33 FEAT 2. 테스트·검사 통과

- `uv run pytest` 175 passed, ruff·format·함수 길이 통과
- `npm test` 43 passed, lint 오류 없음 (useTossForm 37줄을 훅 다섯으로 나눔), build 성공, check:api 같음

### 2026-12-10 13:41 FEAT 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | 새 서브에이전트 (general-purpose) | 약 94초 |
| Codex | gpt-6-astra | 61초 |
| agy | Gemini 4 Neon (Medium) | 207초 |

agy 실행 앞뒤 `git status` 같음. Codex 는 `< /dev/null` 로 돌려 멈추지 않았다.

### 2026-12-10 13:41 FEAT 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Codex | frontend/src/TossCard.tsx:126 | 계좌가 하나면 목록 직후 저장이 계좌 목록을 다시 불러 초당 1회 한도(429)에 걸린다 | 적합 | toss-api.md 3장의 ACCOUNT 초당 1회. 가짜 서버에 한도를 켜면 저장이 502 가 될 길이 있다 |
| Codex, agy | frontend/src/TossCard.tsx:112, 123-144 | 목록을 받은 뒤 키를 고치거나 다시 눌러 거절돼도 앞의 계좌 목록이 남는다 | 적합 | 입력 변경과 submit 이 options 를 건드리지 않는다 |
| Codex, agy | frontend/tests/App.test.tsx:234 | FIRST_OPTION·SECOND_OPTION 타입 없음 | 적합 | 코드 규칙 3 |
| Codex | frontend/src/TossCard.tsx:100 | `refuse` 변수 타입 없음 | 적합 | 화살표 함수 상수. 함수 선언으로 바꿈 |
| Codex | frontend/src/TossCard.tsx:54 | onChange 의 `e` 타입 없음 | 부적합 | JSX 속성이 타입을 정한다. TelegramCard 와 같은 기존 모양 |
| Claude | backend/.../accounts/toss_key.py:29-58 | TossKey·UnlockedToss 의 repr 에 키 원래 값 | 적합 | pydantic 기본 repr 이 client_secret 을 보인다 |
| Claude | backend/.../accounts/toss_key.py:145-154 | 일부만 찬 행을 빈 값·0 으로 채운다 | 적합 | `or b""`, `or 0` |
| Claude | backend/.../accounts/toss_key.py:157-167 | 풀리지 않을 때 InvalidTag 가 문서에 없다 | 적합 | 문서 주석에 적음 |
| Claude | backend/.../api/toss_connection.py:45 | 빈 비밀번호도 잠금 횟수에 센다 | 부적합 | 로그인도 같다. 현재 비밀번호 확인은 모두 verify_account_password 하나로 센다 (#6) |
| Claude, agy | frontend/src/TossCard.tsx:135-139 | whileSending 에 finally 가 없어 예외 때 버튼이 막힌 채 남는다 | 적합 | 사실 |
| Claude | frontend/src/toss.ts:27-31 | 세션이 끝나면 "서버 응답 401" | 부적합 | 텔레그램 칸도 같다. 세션 만료 안내는 화면 전체의 일이라 이 이슈 범위 밖 |
| Claude | accounts/toss_key.py:20, secrets.py:18 | AES-GCM 봉인 코드 중복 | 부적합 | 이슈를 막지 않는 정리. 구조 점검 후보로 남긴다 |
| Claude | backend/tests/test_toss_connection.py:212 | 틀린 비밀번호·없는 계좌로 교체 실패 때 전 값 유지 테스트 없음 | 적합 | 저장 없는 상태만 시험했다 |
| Claude | backend/tests/test_toss_connection.py:266 | 다른 계정이 unlock 하면 TossKeyMissing 테스트 없음 | 적합 | |
| Claude | backend/tests/test_toss_connection.py:248 | 비밀 노출 테스트가 unknown_account·423 과 repr 를 지나지 않는다 | 적합 | |
| Claude, agy | frontend/tests/App.test.tsx | PUT 실패와 교체 실패 때 "연결됨" 유지 화면 테스트 없음 | 적합 | |
| agy | backend/tests/test_toss_connection.py:109 | 토스 저장이 텔레그램을 지우지 않는지, 새 키 교체 뒤 unlock 이 새 키를 주는지 테스트 없음 | 적합 | |

### 2026-12-10 13:41 FEAT 5. 반영

- `broker/toss.py`: 계좌 목록이 429 면 1초 기다려 한 번 더 부른다. 가짜 서버에 `accounts_rate_limited`. TRD 7장에 적음.
- `accounts/toss_key.py`: TossKey 두 값과 UnlockedToss.key 를 repr 에서 뺌. 일부만 찬 행은 TossKeyMissing. InvalidTag 를 문서 주석에 적음.
- 화면: 키를 고치거나 다시 누르면 계좌 목록을 치운다. whileSending 을 try/finally 로. refuse 를 함수 선언으로. 테스트 상수 타입.
- 더한 테스트와 일부러 깨뜨려 본 실패 (모두 되돌리고 `cmp` 로 같음 확인):
  - TossKey repr 숨김 제거 → `test_key_repr_does_not_show_the_values` 실패
  - 429 다시 부르기 제거 → `test_rate_limited_account_list_is_called_once_more`, `test_list_then_save_passes_the_one_per_second_account_limit` 실패
  - toss_account_seq 빈 값 검사 제거 → `test_partly_stored_key_is_treated_as_missing` 실패
  - 행을 계정 id 없이 읽기 → `test_another_account_cannot_unlock_a_key_it_did_not_save` 실패
  - 계좌 확인 전에 저장 → `test_wrong_password_or_unknown_account_keeps_the_previous_connection[failing_save1]` 실패
  - 키 암호문을 갱신하지 않기 → `test_replacing_with_a_new_key_unlocks_the_new_key_and_account` 실패
  - 토스 저장 때 텔레그램 지우기 → `test_saving_toss_keeps_the_telegram_destination` 실패
  - 화면: 키 변경 때 목록 치우기 제거 → "계좌 목록을 받은 뒤 키를 고치면 앞의 목록이 사라진다" 실패. submit 의 목록 치우기 제거 → "다시 눌러 거절되면 앞의 계좌 목록이 남지 않는다" 실패. 저장 거절 안내 제거 → "계좌를 고른 뒤 저장이 거절되면 이유가 보인다", "저장한 뒤 교체하다 실패하면…" 실패
  - 확인하지 못함: `test_unlocked_toss_repr_does_not_show_the_key` 는 TossKey 숨김을 빼도 UnlockedToss 쪽 숨김으로 통과한다 (두 겹이라). `test_wrong_password_..._[failing_save0]` 과 whileSending 의 finally 는 깨뜨려 보지 않았다.

### 2026-12-10 13:41 after 1. 테스트·검사 통과

- `uv run pytest` 185 passed, ruff·format·함수 길이 통과
- `npm test` 47 passed, lint 오류 없음, build 성공, check:api 같음

### 2026-12-10 13:42 after 2. 커밋 · 푸시 · PR

PR #46: https://github.com/timonPark/krx-trade-scenario/pull/46

### 2026-12-10 13:45 after 3. PR 확인

사용자가 추가 의견 없이 머지하라고 했다.

### 2026-12-10 13:45 after 4. 추가 작업 또는 머지

추가 의견 없음. `mergeable` 이 MERGEABLE 인 것을 확인한 뒤 PR #46 을 squash 머지했다 (상태 MERGED 확인).

### 2026-12-10 13:45 after 5. 회고

1. 이슈: 바깥 API 의 호출 한도가 만들 동작에 미치는 영향을 이슈 초안에서 짚지 않는다
   - 겪은 일: 이슈는 "목록 받기 → 저장" 두 단계를 정했지만, 둘 다 계좌 목록(초당 1회)을 불러 실제 토스에서는 저장이 429 로 실패할 길이 있었다. 문서(toss-api.md 3장)에 한도가 있었는데도 구현과 가짜 서버가 놓쳤고 Codex 리뷰가 잡았다 (FEAT 4).
   - 고칠 곳: `docs/issue-workflow/registration.md` 의 초안 직접 점검에 "바깥 API 를 부르는 하위 이슈는 그 API 의 호출 한도와, 한 동작에서 몇 번 부르는지를 완료 기준에 적는다"를 더한다.
2. 정보: 개발용 저장소가 마이그레이션 최신이 아닌 것을 작업 중에 알게 된다
   - 겪은 일: FEAT 1 에서 `alembic revision --autogenerate` 가 "Target database is not up to date" 로 실패했다. 개발 DB 가 #7 의 마이그레이션도 받지 않은 상태였다. 사용자가 화면을 확인할 때도 같은 이유로 실패한다.
   - 고칠 곳: `scripts/dev-servers.sh start` 가 백엔드를 띄우기 전에 `uv run alembic upgrade head` 를 돌린다.

### 2026-12-10 13:45 after 6. 최종 기록

결과: 연결 설정에서 토스 키를 비밀번호로 암호화해 저장하고 계좌를 고를 수 있다. 승인·실행이 쓸 `unlock_toss_key` 가 생겼다. PR #46 머지. 실제 토스 연결은 사용자가 본인 키로 확인할 일로 남았다.
