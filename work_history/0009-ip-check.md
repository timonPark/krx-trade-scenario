# #9 IP 허용 확인

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/9 |
| 브랜치 | issue/9-ip-check |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-10 13:52 |
| 완료 시간 | 2026-12-10 14:12 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/50 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-10 13:52 | 브레인스토밍 질문의 답 대기 | 2026-12-10 13:54 |
| 2026-12-10 14:10 | PR 확인 대기 | 2026-12-10 14:12 |

## 이력

### 2026-12-10 13:52 before 1~4. 이슈 식별자 받기 · 이슈 읽기 · 브랜치 생성 · 체크아웃

- 사용자가 #9 진행을 말했다. 라벨 FEAT, 마일스톤 M1 계정과 연결 설정, 부모 에픽 #1, 막는 이슈 #8 CLOSED, 댓글 없음.
- 원래 브랜치 main. main 최신에서 issue/9-ip-check 를 만들고 옮겼다.

### 2026-12-10 13:52 before 5. 이슈 기록 생성 · 진행 표시

기록을 만들고 #9 를 In Progress 로 표시했다. 에픽 #1 은 이미 In Progress.

### 2026-12-10 13:52 before 6. 브레인스토밍 (여쭐 것)

- 되짚기: 연결 설정의 "이 PC 의 IP" 칸에서 비밀번호로 저장된 토스 키를 풀어 토스에 조회를 한 번 보내, 이 PC 의 IP 를 토스가 받는지 확인하고 결과(주소, 허용 여부, 시각)를 저장한다. M5·M6 이 켜기 전에 같은 함수를 쓴다.
- 어긋남: 이슈는 "현재 공인 IP 를 알아내는 방법은 `docs/toss-api.md` 를 따른다"고 했지만, 그 문서 5장은 토스에 그런 API 가 없고 "토스 밖의 방법이 필요하다"고만 적었다. 다른 문서에도 방법이 없다. CLAUDE.md 가 적은 바깥 서비스는 토스, DART, 네이버, 텔레그램, AI 뿐이다.
- 여쭐 것: 공인 IP 를 알려 주는 바깥 서비스(예: 요청한 쪽 주소를 돌려주는 공개 서비스)를 새로 부를지. 부르면 이 PC 의 IP 가 그 서비스에 알려지고 바깥 의존이 하나 는다. 부르지 않으면 이슈가 정한 대로 주소 없이 허용 여부만 보여 준다.

### 2026-12-10 13:54 before 6. 브레인스토밍 (결과)

- 사용자 답: 공인 IP 를 알기 위해 바깥 서비스를 부르는 것에 "네 좋아요" (2026-12-10).
- 구현 방법 (내가 정함):
  - 공인 IP: `https://api.ipify.org` 에 GET 한 번, 본문(평문)을 IP 로 읽는다. 주소는 `KRX_PUBLIC_IP_URL` 로 바꿀 수 있다 (테스트는 가짜). 실패하거나 IP 모양이 아니면 주소 없이(None) 둔다. 버린 대안: 토스 응답에서 주소 읽기 — 문서에 없다 (toss-api.md 4·5장).
  - 확인에 쓰는 조회: 토큰 발급 + 계좌 목록 (#8 의 `list_toss_accounts` 와 같은 길). 토큰의 `access_denied`·계좌 403 `ip-not-allowed` → 거부됨, `invalid_key` → `TossKeyRejected`, `unreachable` → `TossUnreachable`, 계좌 없음(`no_account`) → IP 는 받았으므로 허용됨.
  - `broker/toss.py` 에 `check_ip_allowed(key) -> IpCheckResult(allowed, address)`.
  - 저장: `account_secrets` 의 `ip_address`, `ip_allowed`, `ip_checked_at` (TRD 의 설계 그대로).
  - API: `POST /api/connection/ip-check` `{password}`. `unlock_toss_key` 로 풀기 (틀림 403 `wrong_password`, 잠김 423, 키 없음 409 `no_toss_key`).
  - 화면: `IpCard`. 토스 키가 없으면 버튼 대신 "토스 키를 먼저 넣어 주세요". 토스 칸에서 저장하면 바로 버튼이 보이도록 연결 상태를 `ConnectionScreen` 이 들고 `TossCard` 가 저장 성공을 알린다. 확인한 시각은 한국 시각 `YYYY-MM-DD HH:MM`.
- 만들 것: 위 함수·열·API·화면, 가짜 공인 IP 응답(가짜 토스 서버의 `/ip`), `.env.example`·TRD·README 반영.
- 만들지 않을 것: 이슈의 "범위 밖" 그대로 (승인·실행 때 자동 확인, 주기적 확인, 위쪽 상태 표시). 주문 API 는 부르지 않는다.
- 완료 기준: 이슈의 9개를 테스트로 옮긴다. 사용자 확인은 이슈의 "확인 방법".
- 이슈 카테고리: FEAT.

### 2026-12-10 13:54 before 7~9. 이슈 카테고리 확정 · 과거 기록 확인 · 플랜 작성

- 카테고리: FEAT (라벨과 같다).
- 과거 기록: `0008-toss-key-account.md` (토스 클라이언트, 가짜 토스, 비밀번호 확인, 리뷰에서 나온 호출 한도·repr·교체 실패 유지), `0007-telegram-alerts.md` (같은 화면과 표).
- 플랜:
  1. 공인 IP 읽기와 `check_ip_allowed` 단위 테스트 → 확인: `pytest tests/test_toss_client.py`
  2. 마이그레이션 (열 셋) → 확인: 테스트 DB 에 올라감
  3. `POST /api/connection/ip-check` 와 `GET` 의 ip → 확인: `pytest tests/test_ip_check.py` (허용·거부·틀림·잠김·키 없음·닿지 못함·키 거부·다른 계정·주문 경로 없음·다시 시작 뒤 같음)
  4. `gen:api` 와 `IpCard` → 확인: `npm test` (네 가지 문구, 키 없음 안내, 토스 저장 뒤 버튼)
  5. 문서 → 확인: 읽기

### 2026-12-10 13:59 FEAT 1. TDD

- 클라이언트: `test_toss_client.py` 에 IP 확인 9개를 먼저 써 import 실패를 확인 → `broker/toss.py` 의 `find_public_ip`, `is_ip_allowed`, `check_ip_allowed`, `IpCheckResult`, `TossUnreachable`, `TossKeyRejected` 로 통과. 가짜 토스 서버가 `/ip`(평문)도 흉내 낸다. `KRX_PUBLIC_IP_URL` 추가, 테스트는 기본으로 닫힌 포트.
- 저장소: `account_secrets` 에 `ip_address`, `ip_allowed`, `ip_checked_at` (`8c41d2e7f903`). `accounts/ip_status.py` 에 저장·읽기.
- API: `tests/test_ip_check.py` 13개 (12 실패 확인) → `api/ip_check.py` 와 `GET /api/connection` 의 ip 로 통과.
- 화면: `App.test.tsx` 에 11개 (실패 확인) → `ip.ts`, `IpCard.tsx` 로 통과. 공통 요청 함수 `callWithRefusals` 를 `toss.ts` 에서 내보내 함께 쓴다. 토스 저장 뒤 IP 칸이 바로 버튼을 보이도록 `ConnectionScreen` 이 토스 연결 상태를 들고 `TossCard` 가 `onConnected` 로 알린다. 내가 정한 문구: "현재 비밀번호를 입력해 주세요", "현재 공인 IP", "확인한 시각". 시각은 한국 시각 `YYYY-MM-DD HH:MM`.
- 문서: TRD 7장(IP 허용 확인 결정), TRD·README ERD, toss-api.md 5장, `.env.example`.

### 2026-12-10 14:00 FEAT 2. 테스트·검사 통과

- `uv run pytest` 207 passed, ruff·format·함수 길이 통과
- `npm test` 58 passed, lint 오류 없음 (useIpForm 22줄을 useSending 으로 나눔), build 성공, check:api 같음

### 2026-12-10 14:10 FEAT 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | 새 서브에이전트 (general-purpose) | 약 343초 |
| Codex | gpt-6-astra | 63초 |
| agy | Gemini 4 Neon (Medium) | 344초 |

agy 실행 앞뒤 `git status` 같음. Claude 리뷰어는 전체 pytest 에서 #8 테스트 2개가 `jiho` UniqueViolation 으로 실패했다고 했다. 같은 때 agy 도 같은 테스트 DB 로 pytest 를 돌리고 있었다(agy 는 "테스트 DB 잠금 대기로 중단"). 리뷰가 끝난 뒤 혼자 돌린 전체 pytest 는 212 passed.

### 2026-12-10 14:10 FEAT 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Codex | backend/tests/test_ip_check.py:144 | 계정 분리 테스트가 두 계정에 같은 비밀번호·키를 써서 다른 계정의 키로 부르는 버그를 못 잡는다 | 적합 | 사실. 결과 저장만 갈라 본다 |
| Codex | frontend/src/IpCard.tsx:44 | onChange 의 `e` 와 콜백 반환 타입 없음 | 부적합 | JSX 속성이 타입을 정한다. 기존 화면과 같은 모양 (#8 에서도 같은 판정) |
| Claude, agy | backend/.../api/ip_check.py:61-77 | POST 응답이 IpStatus 를 다시 써 allowed·checked_at 이 null 가능으로 만들어진다 | 적합 | `api-types.gen.ts` 에서 둘 다 `| null`. 이슈 계약은 반드시 있는 값 |
| Claude | backend/.../api/ip_check.py:40-47 | 암호문이 손상되면 InvalidTag 로 500 | 부적합 | #8 의 `unlock_toss_key` 계약(문서 주석에 적힘) 그대로이고, 손상은 이 이슈가 만드는 실패가 아니다 |
| Claude | backend/.../broker/toss.py:174-182 | api.ipify.org 는 IPv4 만 돌려줘 IPv6 로 나가면 주소가 다를 수 있다 | 적합 | 문서에 한계를 적는다 |
| Claude | backend/.../api/ip_check.py:50 | `ask_toss` 이름이 하는 일을 드러내지 않는다 | 적합 | 옆의 `unlock_or_refuse` 와 맞춰 `check_ip_or_refuse` |
| Claude, agy | backend/tests/test_ip_check.py:86-103 | 잠긴 계정을 맞는 비밀번호로 시험하지 않고, 전 결과 유지·틀린 횟수 누적도 보지 않는다 | 적합 | |
| Claude, agy | backend/tests/test_ip_check.py | 로그(caplog)와 모양이 틀린 요청 응답에 비밀이 없는지 보지 않는다 | 적합 | |
| Claude | backend/tests/test_ip_check.py | password 없는 요청이 거절되고 토스를 부르지 않는지 테스트 없음 | 적합 | |
| agy | backend/tests/test_ip_check.py:105-111 | A 가 키를 저장했을 때 키 없는 B 가 409 이고 A 의 키를 쓰지 않는지 테스트 없음 | 적합 | |
| agy | backend/tests/test_ip_check.py:48-72 | 공인 IP 를 알아내지 못했을 때의 API 경로 테스트 없음 | 적합 | |

### 2026-12-10 14:10 FEAT 5. 반영

- `api/ip_check.py`: 응답 모델 `IpCheckAnswer`(allowed: bool, checked_at: datetime 필수)로 나눔. `ask_toss` → `check_ip_or_refuse`. 화면은 `IpCheckAnswer` 타입을 쓴다 (`gen:api`).
- TRD 7장에 공인 IP 서비스가 IPv4 만 돌려준다는 한계를 적음.
- 더한·고친 테스트와 일부러 깨뜨려 본 실패 (모두 되돌리고 `cmp` 로 같음 확인):
  - 행을 계정 id 없이 읽기 → `test_each_account_checks_with_its_own_key_and_keeps_its_own_result`, `test_account_without_a_key_does_not_use_anothers_key` 실패
  - 잠김 확인 제거 → `test_wrong_password_or_locked_account_..._keeps_the_result` 의 잠김 두 경우 실패
  - 확인 전에 결과를 지우게 바꿈 → 같은 테스트 세 경우 모두 실패
  - 틀린 횟수 늘리기 제거 → `test_wrong_password_counts_toward_the_login_lock` 실패
  - 비밀번호를 로그에 찍게 바꿈 → `test_no_response_or_log_reveals_the_key_or_password` 실패
  - password 기본값 "" → `test_request_without_a_password_is_refused_without_calling_toss` 실패
  - 공인 IP 응답이 200 이 아닐 때 "0.0.0.0" → `test_unknown_public_address_is_saved_without_an_address` 실패 (처음에 예외 쪽 줄을 바꿨을 때는 이 테스트가 지나지 않는 길이라 통과했다. 상태 코드 쪽 줄로 다시 확인)

### 2026-12-10 14:10 after 1. 테스트·검사 통과

- `uv run pytest` 212 passed, ruff·format·함수 길이 통과
- `npm test` 58 passed, lint 오류 없음, build 성공, check:api 같음

### 2026-12-10 14:10 after 2. 커밋 · 푸시 · PR

PR: https://github.com/timonPark/krx-trade-scenario/pull/50

### 2026-12-10 14:12 after 3. PR 확인

사용자가 추가 의견 없이 머지하라고 했다.

### 2026-12-10 14:12 after 4. 추가 작업 또는 머지

추가 의견 없음. `mergeable` 이 MERGEABLE 인 것을 확인한 뒤 PR #50 을 squash 머지했다 (상태 MERGED 확인).

### 2026-12-10 14:12 after 5. 회고

1. 워크플로우: 세 리뷰 도구가 같은 테스트 저장소로 동시에 pytest 를 돌려 서로 깨뜨린다
   - 겪은 일: FEAT 3 에서 Claude 리뷰어의 전체 pytest 가 `jiho` UniqueViolation 으로 2개 실패했고 다시 돌린 것은 3분 넘게 끝나지 않았다. agy 는 "테스트 DB 잠금 대기로 중단"했다. 리뷰 뒤 혼자 돌리면 212 passed 였다. 리뷰어가 없는 실패를 보고했고, 리뷰 시간도 길어졌다 (343초, 344초).
   - 고칠 곳: `docs/issue-workflow/code-review.md` 의 리뷰 지시 본보기에서 "(테스트를 돌려 보는 것은 괜찮습니다)" 를 "테스트는 돌리지 마세요. 세 도구가 같은 테스트 저장소를 함께 써서 서로 깨뜨립니다. 검사 결과는 기록 파일의 '테스트·검사 통과' 이력에 있습니다" 로 바꾼다.
2. 이슈: 이슈가 "문서를 따른다"고 가리킨 곳에 그 내용이 없었다
   - 겪은 일: 이슈는 "현재 공인 IP 를 알아내는 방법은 `docs/toss-api.md` 를 따른다"고 했지만 그 문서 5장은 "토스 밖의 방법이 필요하다"고만 적었다. 브레인스토밍에서 멈추고 사용자에게 여쭸다 (before 6).
   - 고칠 곳: `docs/issue-workflow/registration.md` 의 초안 직접 점검에 "완료 기준이나 만들 것이 '문서를 따른다'고 가리키면, 그 문서에 실제로 답이 있는지 확인한다. 없으면 그 값을 정하는 결정을 에픽에 적거나 사용자에게 여쭌다"를 더한다.

### 2026-12-10 14:12 after 6. 최종 기록

결과: 연결 설정에서 토스가 이 PC 의 IP 를 받는지 확인하고 결과를 저장한다. 승인·실행이 쓸 `check_ip_allowed` 가 생겼다. PR #50 머지. M1 의 마지막 하위 이슈다. 실제 토스 확인은 사용자가 본인 키로 할 일로 남았다.
