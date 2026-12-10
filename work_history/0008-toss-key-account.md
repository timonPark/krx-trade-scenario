# #8 토스 키 저장과 계좌 선택

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/8 |
| 브랜치 | issue/8-toss-key-account |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-10 13:24 |
| 완료 시간 | |
| PR | |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|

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
