# #9 IP 허용 확인

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/9 |
| 브랜치 | issue/9-ip-check |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-10 13:52 |
| 완료 시간 | |
| PR | |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-10 13:52 | 브레인스토밍 질문의 답 대기 | 2026-12-10 13:54 |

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
