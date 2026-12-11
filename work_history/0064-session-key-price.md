# #64 로그인 동안 토스 키 쓰기와 종목 현재가 보기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/64 |
| 브랜치 | issue/64-session-key-price |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-11 10:25 |
| 완료 시간 | 2026-12-11 11:20 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/73 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-11 10:44 | after 3. PR 확인 대기 | 2026-12-11 11:19 |

## 이력

### 2026-12-11 10:25 before 1. 이슈 식별자 받기

사용자가 다음 작업을 진행하라고 했다. #61 이 막던 #64.

### 2026-12-11 10:25 before 2. 이슈 읽기

라벨 `FEAT`, 마일스톤 `M2 조회와 수집`, 부모 에픽 #10. 막는 이슈 #61 CLOSED. 댓글 없음.

### 2026-12-11 10:25 before 3. 브랜치 생성

작업 폴더 깨끗함. 원래 브랜치 `main`. `main` 의 최신에서 `issue/64-session-key-price` 를 만들었다.

### 2026-12-11 10:25 before 4. 체크아웃

`git branch --show-current` → `issue/64-session-key-price`

### 2026-12-11 10:25 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. #64 → In Progress (에픽 #10 은 이미 In Progress).

### 2026-12-11 10:26 before 6. 브레인스토밍

되짚기: 로그인할 때 그 비밀번호로 토스 키를 풀어 세션 메모리에 두고, 비밀번호 없이 종목 현재가를 본다. 뒤의 조회(일봉, 매수 가능 금액, M6)가 쓸 세션 키 꺼내기와 토큰을 다시 쓰는 토스 클라이언트를 함께 만든다.

읽은 것: `accounts/sessions.py`, `api/auth.py`, `accounts/toss_key.py`, `broker/toss.py`, `api/app.py`, `api/toss_connection.py`, `api/ip_check.py`, `outbound.py`, `tests/fake_toss.py`, `tests/fake_server.py`, `tests/conftest.py`, 화면 `api.ts`, `submit.ts`, `AppShell.tsx`, `IpCard.tsx`, `App.test.tsx`. 비밀번호 바꾸기 기능은 아직 없다.

어긋남과 정한 것 (Claude 가 정함):
- 현재가 응답은 `docs/toss-api.md` 8절대로 `GET /api/v1/prices?symbols=`, `lastPrice` 문자열, `timestamp`.
- 세션 메모리: 세션 id(쿠키 토큰의 HMAC) → {계정 id, 풀린 키, 만료 시각}. 세션을 찾지 못하거나 만료면 그 자리에서 지운다(`find_session_account`), 로그아웃(`end_session`)도 지운다. 새로 넣을 때 만료된 것을 함께 치운다. 세션이 다시 불리지 않아도 만료 시각을 넘긴 키는 쓰지 않는다.
- 키 교체: 이슈는 "그 세션"만 말하지만, 같은 계정의 다른 세션(다른 기기)의 낡은 키가 토스에서 거부되므로 그 계정의 모든 세션 키를 새 키로 바꾼다.
- 로그인 때 풀기: 비밀번호를 이미 확인했으므로 `unlock_toss_key`(비밀번호를 다시 확인) 대신 저장된 암호문을 그 비밀번호로 바로 푼다. 키가 없으면 그냥 로그인.
- 토큰: client_id 마다 하나를 메모리에 둔다 (토스가 클라이언트당 하나만 유효). 동시에 두 요청이 토큰을 따로 받아 서로 끊지 않게 잠금을 둔다. `expired-token`·`token-revoked` 면 한 번 새로 받아 다시 부른다.
- 실패: 토스가 현재가를 주지 못하면 200 에 `missing: [{item: "price", reason}]`. reason 은 `unreachable`, `ip_not_allowed`, `invalid_key`, `stock_not_found`.
- 화면: "전략" 메뉴를 "준비 중" 대신 "종목 자료" 칸으로 채운다. 조회 GET 이 거절 문구를 받을 수 있게 `api.ts` 의 `send` 가 본문 없는 GET 도 보내게 한다.

여쭐 것: 없음 (규칙은 에픽의 사용자 결정 표에 있다).

만들 것: 세션 토스 키 보관, 로그인·로그아웃·만료·키 교체 연결, 토큰을 다시 쓰는 토스 현재가 조회, `GET /api/stocks/{stock_code}/data`, "종목 자료" 화면, REQUIREMENTS 6장·TRD 7장 수정. 만들지 않을 것: 일봉·지표, 매수 가능 금액, M6 의 실행용 키. 완료 기준: 이슈의 열 가지.

판단한 이슈 카테고리: `FEAT`.

### 2026-12-11 10:26 before 7. 이슈 카테고리 확정

`FEAT`. 라벨과 같다.

### 2026-12-11 10:26 before 8. 과거 기록 확인

겹치는 기록: `0008-toss-key-account.md` (토스 키 암호화와 `unlock_toss_key`), `0009-ip-check.md` (비밀번호로 풀어 토스 부르기, 가짜 토스 서버), `0055-outbound-calls.md` (바깥 호출과 실패 응답), `0056-screen-requests.md` (`send`·`useSubmit`), `0057-test-setup.md` (가짜 서버 뼈대). 그 구조를 그대로 쓴다.

### 2026-12-11 10:26 before 9. 플랜 작성

1. 가짜 토스: 키마다 다른 토큰, 현재가 경로, 토큰 만료 흉내, 현재가 실패 흉내 → 확인: 기존 테스트 통과
2. 세션 키 보관과 로그인·로그아웃·만료 연결 (테스트 먼저) → 확인: 완료 기준 1·2·3
3. 토큰 재사용과 만료 시 다시 받기, 계정 분리 (테스트 먼저) → 확인: 완료 기준 4·5
4. 종목 자료 API: 현재가, missing, 422 (테스트 먼저) → 확인: 완료 기준 6·7·8·10
5. 키 교체 시 세션 키 바꾸기 (테스트 먼저) → 확인: 교체 뒤 새 키의 client_id 로 토큰을 받는다
6. 화면 "종목 자료" 칸 (Testing Library 먼저) → 확인: 완료 기준 9
7. 문서: REQUIREMENTS 6장 토스 키 보관, TRD 7장 → 확인: 사용자 결정 표의 내용이 있다
8. `npm run gen:api`, 전체 검사 → 확인: 모두 통과

### 2026-12-11 10:34 FEAT 1. TDD

- 가짜 토스: 키마다 다른 토큰(새로 받으면 앞 토큰은 token-revoked), `expire_tokens()`, 현재가 경로와 `price_failure`, 현재가를 부른 키 기록(`price_callers`). 기존 227 테스트 통과를 먼저 확인했다.
- 백엔드 테스트 `tests/test_stock_data.py` 18개를 먼저 쓰고 실패(모듈 없음)를 확인한 뒤 구현했다. 처음 돌렸을 때 만료 세션 테스트가 실패했다: 쿠키가 만료되면 테스트 도구(브라우저도)가 쿠키를 보내지 않아 그 세션이 다시 불리지 않는다. 요청마다 만료된 세션 키를 치우도록(`forget_expired_session_toss`, `require_account` 에서) 고쳐 통과시켰다.
- 구현: `accounts/session_toss.py`(세션 메모리), `sessions.py`(찾지 못한 세션·로그아웃 때 지우기, `keep_session_toss`), `toss_key.py`(`open_saved_toss`), `api/auth.py`(로그인 때 풀어 두기, `require_session_toss`), `api/toss_connection.py`(키 교체 때 세션 키 바꾸기), `broker/toss.py`(함께 쓰는 토큰, `fetch_price`, `reason_for_read_failure`), `api/stock_data.py`, `api/app.py`(409 `toss_key_locked`).
- 화면 테스트 5개(현재가·시각, 409 두 가지, 받지 못한 자료, 6자리 아님)를 먼저 쓰고 실패를 확인한 뒤 `stock.ts`, `StockDataCard.tsx` 를 만들고 "전략" 화면에 넣었다. `api.ts` 의 `send` 는 본문 없는 GET 도 보낸다.
- 문서: REQUIREMENTS 6장 "토스 키 보관"(화면 조회용과 켜진 전략용), TRD 7장 "세션의 토스 키".

### 2026-12-11 10:35 FEAT 2. 테스트·검사 통과

`uv run pytest` → 245 passed, `ruff check` · `ruff format --check` 통과, 함수 길이 검사 종료 0, `npm test` → 66 passed, lint 0, build 0, `check:api` → 같다.

### 2026-12-11 10:42 FEAT 3. 코드 리뷰

세 도구에 같은 지시를 줬다 (특히 볼 것: 풀린 키가 다른 계정·세션에 쓰이거나 로그아웃·만료 뒤 남는 것, 토큰·키가 응답·로그에 나오는 것). Claude 서브에이전트 지적 15, Codex 5, agy 4. agy 실행 앞뒤 `git status` 같음. 세 도구 모두 다른 계정·세션에 키가 쓰이는 길은 찾지 못했다.

### 2026-12-11 10:42 FEAT 4. 리뷰 검증

| # | 지적 (도구) | 판정 | 확인한 것 |
|---|---|---|---|
| 1 | 정지된 계정의 세션, 계정 행이 없는 세션의 키를 지우지 않음 (Claude, agy) | 적합 | `require_account` 의 403 분기, `find_session_account` 의 계정 없음 분기에 지우기가 없었다 |
| 2 | 요청이 전혀 없으면 만료된 키가 메모리에 무기한 남음 (Codex) | 적합 | 치우기가 `require_account`·`hold_session_toss` 에서만 돈다. 브라우저를 닫으면 남는다 |
| 3 | 로그인 때 키 풀기가 세션 저장 뒤라, 풀다 실패하면 세션 행이 남음 (Claude) | 적합 (순서만) | `start_session` 이 커밋한 뒤 `open_saved_toss`. 손상된 암호문을 잡아 넘기는 것은 실제로 일어나는 실패가 아니라 하지 않음 |
| 4 | 토큰이 로그아웃·키 교체 뒤에도 남음 (Claude, agy) | 부적합 | 토큰은 키가 아니고, M6 의 켜진 전략이 같은 토큰을 함께 쓴다. 이슈 기준은 키. TRD 에 토큰을 두는 기간을 적었다 |
| 5 | 전역 잠금이 다른 계정의 토큰 발급까지 줄 세움 (Claude, agy) | 부적합 | 계정이 몇 개뿐이고 토큰 발급은 하루 한 번꼴. 단순하게 두고 TRD 에 적었다 |
| 6 | 토큰 캐시가 client_secret 을 보지 않음 (Claude) | 부적합 | 같은 client_id 를 두 계정이 다른 secret 으로 저장하려면 둘 다 토스 확인을 통과해야 한다 |
| 7 | `has_session_toss` 가 잠금 없이 읽고 테스트용 표시 없음, `drop_expired` 의 잠금 전제 (Claude, agy) | 적합 | 잠금과 docstring 을 더했다 |
| 8 | `bearer` 이름 (Claude) | 적합 | `bearer_headers` 로 바꿨다 |
| 9 | 응답의 `symbol` 을 확인하지 않음 (Claude) | 부적합 | 한 종목만 요청한다 (docs/toss-api.md 8절) |
| 10 | 가짜 토스의 `urlsplit` 두 번 (Claude) | 적합 | 한 번으로 |
| 11 | 빠진 테스트: invalid_key, 한 번만 다시 받기, 다른 계정·다른 세션에 영향 없음, 비었거나 틀린 현재가 응답, 만료 쿠키가 그대로 오는 경우 (Claude, agy) | 적합 | 동시 요청 테스트는 시간에 기대는 테스트라 뺐다 |
| 12 | 로그인과 키 교체가 겹치면 낡은 키가 세션에 들어감 (Codex) | 부적합 | 같은 사람이 동시에 로그인과 키 교체를 해야 하고, 그래도 다시 로그인하면 풀린다. 돈에 닿지 않는다 |
| 13 | IP 확인의 토큰이 현재가 조회의 새 토큰에 끊길 수 있음 (Codex) | 부적합 | M1 의 IP 확인 코드이고, 겹쳐도 사용자가 다시 누르면 된다. 이 이슈 범위 밖 |
| 14 | 종목코드를 바꿔도 앞 종목의 자료가 보이고 종목코드가 표시되지 않음 (Codex) | 적합 | 입력을 바꿔도 `data` 가 남았다 |
| 15 | 화면 콜백의 타입 표기 (Codex) | 부적합 | 기존 화면 코드(`IpCard.tsx` 등)의 관례이고 린트·타입 검사가 통과한다 |

### 2026-12-11 10:42 FEAT 5. 반영

- 백엔드: 정지·계정 없음 분기에서 세션 키 지우기, 만료 시각 타이머(`forget_when_expired`), 로그인에서 키를 세션보다 먼저 풀기, `has_session_toss` 잠금, `bearer_headers`, 가짜 토스 `price_result`.
- 화면: 종목코드를 고치면 앞 자료를 지우고, 자료에 종목코드를 함께 보인다. 테스트를 먼저 쓰고 실패를 본 뒤 고쳤다.
- 더한 백엔드 테스트 9개는 지키는 줄을 바꿔 실패를 봤다 (임시 폴더에 복사 → 바꿈 → 실행 → 되돌림 → `cmp` 같음): 만료 타이머, 정지 계정, 한 세션 로그아웃, 다른 계정 키 교체, invalid_key, 한 번만 다시 받기, 빈 응답 → 각각 1 failed. 예외: "만료 쿠키가 그대로 오는 경우"는 `find_session_account` 의 지우기 줄만 빼도 통과했다. 요청마다 도는 만료 치우기가 같은 일을 하기 때문이며, 동작(401, 키 없음)은 지켜진다.
- TRD 7장에 세션 키를 지우는 때와 토큰을 두는 기간을 더했다.

### 2026-12-11 10:44 after 1. 테스트·검사 통과

`uv run pytest` → 254 passed, `ruff check` · `ruff format --check` 통과, 함수 길이 검사 종료 0, `npm test` → 67 passed, lint 0, build 0, `check:api` → 같다.

### 2026-12-11 10:44 after 2. 커밋 · 푸시 · PR

`issue/64-session-key-price` 에 커밋해 푸시했다. PR: https://github.com/timonPark/krx-trade-scenario/pull/73

### 2026-12-11 10:44 after 3. PR 확인

PR 주소를 사용자에게 알리고 멈췄다.

### 2026-12-11 11:19 after 4. 추가 작업 또는 머지

사용자가 화면이 있는지 물어 개발 서버를 띄웠다. 개발 저장소에 계정이 없어 사용자가 `create-admin` 으로 계정을 만들고, 토스 키를 저장한 뒤 "종목 자료"에서 실제 토스 현재가를 봤다 (서버 기록: 로그인 200, 키 저장 200, `GET /api/stocks/068270/data` 200). 사용자가 "머지해주세요"라고 했다. 개발 서버를 끄고 `gh pr merge --squash` 로 머지한다.

### 2026-12-11 11:20 after 5. 회고

1. 워크플로우: PR 확인을 알릴 때 화면이 바뀌었는지와 볼 방법을 함께 말한다
   - 겪은 일: #71(문서만)과 #64(화면 있음) 두 번 연속 사용자가 "화면 있나요/검증할 수 있나요"를 물었다 (after 3).
   - 고칠 곳: `docs/issue-workflow/README.md` after 3 "하는 일"에 "화면이 바뀌었으면 개발 서버를 띄워 볼 수 있다고 함께 알리고, 바뀌지 않았으면 '화면 변경 없음'이라고 적는다"를 더한다.
2. 도구: 개발 서버를 띄울 때 계정이 없으면 알린다
   - 겪은 일: 개발 서버를 띄웠으나 개발 저장소에 계정이 없어 사용자가 "회원가입했나요?"라고 물었고, `create-admin` 을 따로 안내했다 (after 4).
   - 고칠 곳: `scripts/dev-servers.sh start` 가 계정이 없으면 "계정이 없습니다: <전체 경로>/backend 에서 uv run krx-trade-scenario create-admin" 을 출력한다.
3. 안내 문서: 사용자에게 주는 명령은 전체 경로로 쓴다
   - 겪은 일: `! cd backend && ...` 를 줬더니 "경로를 풀경로로 줘야지"라는 말을 들었다.
   - 고칠 곳: `CLAUDE.md` "사용자에게 보고할 때"에 "사용자가 칠 명령은 저장소의 전체 경로로 쓴다"를 더한다.

### 2026-12-11 11:20 after 6. 최종 기록

결과: 완료 기준 열 가지를 채웠고 PR #73 으로 `main` 에 들어갔다 (3dcfc52). 사용자가 실제 토스로 현재가 조회를 확인했다. #65(일봉과 지표), #66(매수 가능 금액)은 `require_session_toss` 와 `get_with_shared_token` 을 쓴다. 이 항목이 이 기록의 마지막이다.
