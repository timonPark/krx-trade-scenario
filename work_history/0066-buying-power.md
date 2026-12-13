# #66 매수 가능 금액 보기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/66 |
| 브랜치 | issue/66-buying-power |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-12 11:03 |
| 완료 시간 | 2026-12-14 08:23 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/89 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-12 11:19 | after 3. PR 확인 대기 | 2026-12-14 08:22 |

## 이력

### 2026-12-12 11:03 before 1. 이슈 식별자 받기

사용자가 오늘(토요일, 장 없음) 장과 관계없이 확인할 수 있는 #66 을 하고 마무리하자고 했다.

### 2026-12-12 11:03 before 2. 이슈 읽기

FEAT, M2, 에픽 #10. 막는 이슈 #61, #64 모두 CLOSED. 댓글 없음.

### 2026-12-12 11:03 before 3. 브랜치 생성

원래 브랜치 main. main 최신에서 issue/66-buying-power 를 만들었다.

### 2026-12-12 11:03 before 4. 체크아웃

issue/66-buying-power 로 옮겼다.

### 2026-12-12 11:03 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들고 #66 을 In Progress 로 표시했다 (에픽 #10 은 이미 In Progress).

### 2026-12-12 11:09 before 6. 브레인스토밍

되짚기: 내 돈(매수 가능 금액)을 현재 비밀번호를 다시 넣어야 보게 한다. 지금은 볼 방법이 없다. 닿는 곳: `broker/toss.py`(조회 하나), 새 API `POST /api/account/buying-power`, 연결 설정의 토스증권 칸, 가짜 토스 서버.
어긋남: 없음. 요청 모양과 값(`cashBuyingPower` 하나, 원, 문자열)은 docs/toss-api.md 10절이 정했다. 사용자께 여쭐 것 없음.
방법: 현재가와 같은 함께 쓰는 토큰 조회(`get_with_shared_token`)에 계좌 헤더를 더해 부른다. 비밀번호 확인은 토스 키 저장과 같은 `require_password`(틀리면 잠금 횟수), 키는 세션 메모리에 있으면 그것, 없으면 `open_saved_toss` 로 푼다 (`unlock_toss_key` 는 비밀번호를 한 번 더 세어 버렸다).
- 만들 것: API, 토스 조회 함수, 화면의 "매수 가능 금액" 줄, 테스트.
- 만들지 않을 것: 늘 보이는 금액, 투입 금액 입력(M5), 금액 저장.
- 완료 기준: 이슈의 여덟 항목 (테스트로 확인).
- 카테고리: FEAT.

### 2026-12-12 11:09 before 7. 이슈 카테고리 확정

FEAT. 이슈 라벨과 같다.

### 2026-12-12 11:09 before 8. 과거 기록 확인

work_history/0064-*(로그인 동안 토스 키, 현재가), 0065-*(IP 확인, 비밀번호 재확인) 의 방식을 따른다: 세션 키, require_password, 가짜 토스 서버의 호출자 기록.

### 2026-12-12 11:09 before 9. 플랜 작성

1. 가짜 토스 서버에 `/api/v1/buying-power` (금액, 실패, 부른 키·계좌 헤더 기록) → 확인: 아래 테스트가 쓴다
2. API 테스트 먼저(맞는 비밀번호, 틀림 403+횟수, 잠김 423, 키 없음 409, 재시작 뒤, 계정 B, 토스 실패 422·502, 비밀 없음, 조회 경로만) → 확인: 실패를 본다
3. `fetch_buying_power`, `api/buying_power.py` → 확인: 테스트 통과
4. 화면 테스트 먼저(금액·기준 시각, 실패 문구, 키 없으면 줄 없음) → 구현 → 확인: npm test
5. 검사 전체 → 확인: CLAUDE.md 의 명령

### 2026-12-12 11:09 before 8. 과거 기록 확인 (바로잡음)

앞 항목을 바로잡는다: 0065 는 일봉·지표(0065-daily-indicators.md)라 관련 없다. 겹치는 기록은 0064-session-key-price.md 하나이고, 비밀번호를 다시 받는 모양은 코드의 IP 확인(api/ip_check.py, IpCard.tsx)을 따랐다.

### 2026-12-12 11:09 FEAT 1. TDD

- 가짜 토스 서버: `/api/v1/buying-power` 응답, `buying_power`·`buying_power_failure`, 부른 (키, X-Tossinvest-Account) 를 `buying_power_callers` 에 쌓는다. 경로 분기를 `answer_toss` 로 나눴다 (함수 길이).
- 백엔드 테스트 16개(`tests/test_buying_power.py`)를 먼저 써서 15개 실패(405)를 봤다. `broker/toss.py` 의 `fetch_buying_power`(함께 쓰는 토큰 + 계좌 헤더, `get_with_shared_token` 에 extra 헤더), `api/buying_power.py` 로 통과.
- 화면 테스트 10개를 먼저 써서 9개 실패를 봤다. `buyingPower.ts`, `BuyingPowerRow.tsx`(토스증권 칸 안, 키를 넣은 뒤에만), TossCard 에 한 줄로 통과.
- 기준 시각은 서버가 토스를 부른 시각(UTC)이고 화면이 한국 시각 HH:MM 으로 보인다 (토스 응답에 시각이 없다).

### 2026-12-12 11:11 FEAT 2. 테스트·검사 통과

백엔드 `uv run pytest` 327 passed, ruff check·format, 함수 길이 통과. 화면 `npm test` 91 passed, lint, build, check:api 통과.

### 2026-12-12 11:16 FEAT 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | Claude Opus 5.5 (새 서브에이전트) | 약 53초 |
| Codex | gpt-6-astra | 60초 |
| agy | Gemini 4 Neon (Medium) | 151초 |

agy 실행 앞뒤의 `git status` 가 같았다. Codex 는 GitHub 연결 실패로 이슈 본문을 읽지 못했다고 적었다 (나머지 둘은 읽었다).

### 2026-12-12 11:16 FEAT 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Claude·Codex·agy | frontend/src/TossCard.tsx:40 | 금액을 본 뒤 다른 계좌로 다시 저장해도 앞 계좌의 금액이 남는다 | 적합 | `connected` 가 계속 true 라 `BuyingPowerRow` 의 상태가 남는다. 다른 계좌의 돈을 지금 계좌의 돈으로 읽을 수 있다 |
| Claude·agy | frontend/tests/App.test.tsx | 성공 뒤 실패하면 금액이 지워지는지 테스트 없음 | 적합 | 실패 테스트는 처음부터 실패하는 경우뿐이다 |
| Codex·agy | backend/tests/test_buying_power.py | 토큰을 다시 받을 때도 계좌 헤더가 실리는지 테스트 없음 | 적합 | `get_with_shared_token` 의 재시도 줄을 지나는 성공 테스트가 없다 |
| Claude | backend/tests/test_buying_power.py:36 | 비밀 점검이 재시작 뒤 비밀번호로 푸는 경로를 지나지 않고, 두 번째 계좌번호가 없다 | 적합 | answers 가 세션 키 경로만 지난다 |
| Claude | backend/tests/test_buying_power.py:136 | 두 계정 테스트가 응답을 보지 않는다 | 적합 | 호출 기록만 단언한다 |
| Claude | backend/src/krx_trade_scenario/api/buying_power.py:27 | `PasswordInput` 이라는 범용 스키마 이름 | 적합 | OpenAPI 스키마 이름이 생성 타입에 그대로 들어가 나중에 부딪힐 수 있다. `IpCheckRequest` 와 같은 모양으로 `BuyingPowerRequest` 로 바꾼다. 모델 합치기는 쓰는 곳이 둘이 되면 한다 |
| Claude | backend/src/krx_trade_scenario/api/buying_power.py:38 | `find_toss` 가 찾기만 하지 않고 풀기도 한다 | 적합 | 코드 규칙 1 |
| Codex | frontend/src/BuyingPowerRow.tsx:23 | `onChange` 의 `e` 와 콜백 반환 타입이 없다 | 적합(컴포넌트) | 코드 규칙 3. 새 컴포넌트의 콜백에 타입을 단다 |
| Codex | frontend/tests/App.test.tsx | 새 화면 테스트의 콜백 반환 타입 없음 | 부적합 | 이 파일의 모든 테스트가 `async () =>` 로 쓰고(테스트 러너가 반환을 쓰지 않음), 새 테스트만 바꾸면 한 파일 안의 모양이 갈린다. 매개변수가 있는 `test.each` 콜백에는 이미 타입이 있다 |

### 2026-12-12 11:16 FEAT 5. 반영

적합 판정을 모두 반영했다.
1. `TossCard`: `<BuyingPowerRow key={brokerage_account} />` 로 계좌가 바뀌면 줄을 새로 그린다. 테스트 "금액을 본 뒤 다른 계좌로 다시 저장하면 앞 계좌의 금액이 사라진다".
2. 테스트 "금액을 본 뒤 다시 실패하면 앞의 금액이 사라진다".
3. 테스트 `test_expired_token_is_renewed_once_and_the_account_header_stays`.
4. 비밀 점검에 재시작 뒤 호출과 `SECOND_ACCOUNT_NO` 를 더했다.
5. 두 계정 테스트가 두 응답의 금액도 본다.
6. 요청 모델 이름 `BuyingPowerRequest`, 함수 이름 `find_or_unlock_toss`. `npm run gen:api` 다시.
7. `BuyingPowerRow` 의 콜백 타입.

실패를 본 것 (scratchpad 에 복사 → 줄을 바꿈 → 돌림 → 복사본으로 되돌리고 cmp 같음):
- `get_with_shared_token` 재시도에서 extra 헤더를 뺌 → `test_expired_token_is_renewed_once_and_the_account_header_stays` FAILED
- `find_or_unlock_toss` 가 비밀번호로 풀 때 비밀번호를 로그에 씀 → `test_secrets_stay_out_of_answers_and_logs_and_only_read_paths_are_called` FAILED
- `setShown(null)` 을 지움 → "금액을 본 뒤 다시 실패하면 앞의 금액이 사라진다" ×
- `key` 를 지움 → "금액을 본 뒤 다른 계좌로 다시 저장하면 앞 계좌의 금액이 사라진다" ×

### 2026-12-12 11:18 after 1. 테스트·검사 통과

백엔드 `uv run pytest` 328 passed, ruff check·format, 함수 길이 통과. 화면 `npm test` 93 passed, lint, build, check:api 통과.

### 2026-12-12 11:19 after 2. 커밋 · 푸시 · PR

https://github.com/timonPark/krx-trade-scenario/pull/89

### 2026-12-12 12:03 after 3. PR 확인 (대기 이어짐)

사용자가 PR 확인 중 실제 토스 조회를 해 보려 했으나, 지금 이 PC 의 IP 가 토스에 등록한 IP 와 맞지 않아 조회할 수 없다. 토스 앱의 주문 가능 금액과 견주는 확인은 등록한 IP 에서 다음에 한다. 오늘(2026-12-12) 작업은 여기서 멈춘다.
다시 시작할 때: 등록한 IP 에서 `scripts/dev-servers.sh start` → 연결 설정의 "매수 가능 금액 보기"로 금액을 토스 앱과 견준다 → 사용자의 PR 확인을 받아 after 4(머지)로 간다. 중단 표의 "after 3. PR 확인 대기" 줄이 아직 열려 있다.

### 2026-12-14 08:22 after 3. PR 확인

공인 IP 203.234.253.254 에서 개발 서버를 띄우고, 사용자가 연결 설정의 "매수 가능 금액 보기"로 실제 토스 조회 금액을 보았다. 추가 의견 없음.

### 2026-12-14 08:23 after 4. 머지

PR #89 를 squash 로 머지했다.

### 2026-12-14 08:23 after 5. 회고

1. 도구: `scripts/dev-servers.sh start` 가 저장소(Docker)가 꺼져 있으면 먼저 알리거나 띄우게 한다
   - 겪은 일: after 3 재개 때 Docker 가 꺼져 있어 백엔드가 `connection refused` 트레이스백으로 실패했고, Docker 를 켜고 `docker compose up -d` 를 한 뒤 다시 띄웠다.
   - 고칠 곳: `scripts/dev-servers.sh` 의 start 앞에 54320 포트 확인과 안내(또는 `docker compose up -d`)를 더한다.
2. 워크플로우: 실제 토스 호출로 확인하는 PR 은 after 3 에서 이 PC 의 공인 IP 를 함께 알린다
   - 겪은 일: 2026-12-12 PR 확인 중 IP 가 토스 허용 IP 와 맞지 않아 이틀 멈췄다.
   - 고칠 곳: `docs/issue-workflow/README.md` after 3 "하는 일"에 "실제 토스를 부르는 확인이면 공인 IP 를 알리고 허용 IP 관리에 있는지 묻는다"를 더한다. 또는 `dev-servers.sh status` 가 공인 IP 를 보여 준다.

### 2026-12-14 08:23 after 6. 최종 기록

매수 가능 금액 보기를 main 에 넣었다. 실제 토스 조회로 금액이 화면에 나오는 것을 사용자가 보았다.
