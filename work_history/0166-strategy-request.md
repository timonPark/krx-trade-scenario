# #166 전략 요청의 첫 경로와 실행 기록

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/166 |
| 브랜치 | issue/166-strategy-request |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-23 17:37 |
| 완료 시간 | |
| PR | |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-23 17:46 | 실제 확인 대기: 사용자가 시험 계정에 토스 키를 넣고 조회를 지시 | 2026-12-23 17:47 |

## 이력

### 2026-12-23 17:37 before 1. 이슈 식별자 받기

이슈 166 하나. 에픽은 #12.

### 2026-12-23 17:37 before 2. 이슈 읽기

본문·라벨(FEAT)·마일스톤(M4)·막는 이슈를 읽었다. 막는 #164, #165 는 닫혔고 댓글은 없다. 에픽 #12 의 본문과 댓글 8개도 읽었다. 먼저 한 작업(작업 폴더, 기록, 브랜치)은 없다.

### 2026-12-23 17:37 before 3. 브랜치 · 작업 폴더 생성

origin/main(b045cb8)에서 issue/166-strategy-request 브랜치와 작업 폴더를 만들었다.

### 2026-12-23 17:37 before 4. 작업 폴더 준비

.env 복사, uv sync, npm ci 를 마쳤고 git status --short 가 비어 있다. 과거 자료는 필요 없다.

### 2026-12-23 17:37 before 5. 이슈 기록 생성 · 진행 표시

기록 파일을 만들고, 프로젝트에서 #166 과 에픽 #12 를 진행 중으로 표시했다.

### 2026-12-23 17:39 before 6. 브레인스토밍

되짚기: 전략 화면에서 종목코드로 전략을 요청하면 요청이 저장되고, 첫 두 단계의 판정 결과가 화면과 실행 기록에 남는다. 지금은 요청 API, 화면, 두 테이블이 모두 없다. 뒤의 #167~#174 가 이 구조 위에 단계를 더한다.

만들 것 (이슈의 "내놓는 것"): `strategy_requests` 와 바뀐 `events`, 실행 기록 추가 함수, 판정 단계 목록(단계를 더하는 자리), 작성 불가 표 한 줄 타입(항목·결과·값), 작성 불가 사유 목록과 고정 화면. 그리고 GLOSSARY 용어 일곱, TRD 4장과 README 의 ERD.
만들지 않을 것: 뒤에서 돌리기와 다시 열었을 때 이어 보기(#167), 나머지 판정(#168, #169), AI(#170), 목록(#174), 주문.

어긋남과 직접 정한 것:
- 응답은 판정이 끝난 뒤에 온다. #167 의 "지금"이 그렇게 적고 있다. 일봉이 모자라면 응답의 상태가 이미 작성 불가다. "요청하면 판정중"은 두 단계를 통과한 요청으로 확인한다.
- 이슈는 `events` 를 "바꾼다"고 하지만 테이블이 아직 없어 새로 만든다. `strategies` 도 없어 `strategy_id` 는 빈 칸으로 두고 외래 키는 #171 이 건다.
- 고쳐지지 않게 하는 법: TRD 는 "애플리케이션 계정에 권한을 주지 않는다"인데 저장소 계정이 하나(테이블의 주인)라 효과가 없다. 저장소의 트리거가 수정·삭제를 거절하게 하고 TRD 를 고친다.
- 없는 종목코드: 종목코드 단계가 토스 일봉을 불러 `stock-not-found` 면 작성 불가다. 토스에 닿지 못하면 작성 불가(자료 없음)와 이유. 버린 대안: 현재가 조회(없는 종목의 응답을 확인하지 못했다, docs/toss-api.md 8절).
- 단계는 앞에서 탈락하면 멈추고 남은 단계는 "보지 않음"으로 적는다. 단계 함수는 표의 한 줄과 모은 자료를 돌려주고, 다음 단계가 그 자료를 받는다.
- 저장소와 API 의 상태·단계·사유는 영문 코드이고 화면이 한국어로 바꾼다 (있는 reason 과 같은 방식).
- 요청 전 안내: `GET /api/strategy-requests/ready` 가 토스 키 없음·다시 로그인 필요를 409 로 알린다.
- 토스가 일봉을 200개까지만 주므로 통과한 값은 "최근 199거래일 확인"으로 적는다. "199거래일"만 적으면 상장 뒤 전체로 읽힌다.

완료 기준과 확인 수단: 이슈의 열두 줄 그대로. API·저장소·다른 계정은 가짜 토스를 쓰는 pytest, 화면은 Testing Library 와 캡처(넓은 화면, 390px)와 눌러 보기, 문서 두 줄은 문서에서 찾기. 진짜 토스 조회는 사용자의 키가 필요해 실제 확인 때 부탁한다.

화면 흐름: 전략 화면에 들어옴 → 키가 없거나 잠겼으면 안내가 보이고 요청 버튼이 막힘 → 종목코드를 넣고 요청 → 버튼이 막히고 판정하는 중 → 결론과 이유, 그 아래 표. 통과하면 "다음 단계 대기"라 더 진행되지 않는다는 것을 적는다. 나갔다 돌아오면 결과가 화면에서 사라지는 것은 #167 이 맡는다. 그래서 여쭐 어색한 곳은 없다.

판단한 이슈 카테고리: FEAT. 없던 기능을 만든다.

### 2026-12-23 17:39 before 7. 이슈 카테고리 확정

FEAT. 이슈의 라벨과 같다.

### 2026-12-23 17:40 before 8. 과거 기록 확인

- 0005-login.md, 0009-ip-check.md: 테이블과 열을 더한 마이그레이션. 모델을 `migrations/env.py` 에 올리고, TRD 와 README 의 ERD 를 함께 고친다.
- 0148-refusal-reasons.md: 화면 문구는 `reasons.ts` 한 곳에 두고, 서버의 이유가 늘면 타입 검사가 실패한다. 이 방식을 따른다.
- 0064-session-key-price.md: 토스 키가 없거나 잠긴 계정의 409 두 가지.
- 0165-alphanumeric-code.md: `StockCode`, `toStockCode`. 토스 칸의 실제 확인은 시험 계정으로 로그인한 창을 띄우고 키만 부탁했다.
- 실행 기록이나 전략 요청을 만든 작업은 찾지 못했다 (`strategy_requests`, `events`, `트리거` 로 검색).

### 2026-12-23 17:40 before 9. 플랜 작성

1. 테이블 둘과 마이그레이션, 실행 기록 추가·읽기 함수, 수정·삭제를 거절하는 트리거 → 확인: pytest (고치기·지우기 실패, 계정 조건)
2. 판정 단계 목록과 두 단계, 요청 저장 → 확인: pytest (119·120거래일, 없는 종목, 토스 실패, 남은 단계 보지 않음)
3. API 셋(요청, 읽기, 요청 전 확인)과 OpenAPI 타입 → 확인: pytest (다른 계정 404, 409 두 가지), `npm run check:api`
4. 화면: 새 전략 요청 카드와 결과, `reasons.ts` 문구 → 확인: Testing Library
5. 문서: GLOSSARY 일곱, TRD 4장, README ERD → 확인: 용어와 테이블 이름 검색
6. 검사 전체 → 가짜 토스로 화면을 눌러 보고 캡처 둘 → 진짜 토스 조회(사용자가 키를 넣음)
7. 리뷰 셋, 검증, 반영

플랜 판단: 적절 (완료 기준 열둘을 1~5단계가 맡고 6단계가 화면 기준 넷을 캡처로 본다. 목록이나 이어 보기처럼 뒤 이슈의 것은 넣지 않았다)

### 2026-12-23 17:41 FEAT 1. TDD

실패를 먼저 봄 (`uv run pytest -n 0 tests/test_history.py tests/test_strategy_requests.py` → 17 failed, 1 passed). 테이블과 읽기·추가 함수만 있고 트리거, 판정, API 가 없는 상태다.
- `test_events_cannot_be_changed_or_deleted` 둘: `Failed: DID NOT RAISE DBAPIError`
- `test_strategy_requests.py` 15건: `assert 404 == 201`, `KeyError: 'status'`, `KeyError: 'id'` 등 (API 가 없음)
- 처음부터 통과한 하나는 `test_events_of_another_account_are_not_read`. 계정 조건을 빼면 실패하는지는 반영 단계의 방법으로 따로 본다.
단계가 끝나지 않음.

### 2026-12-23 17:42 FEAT 1. TDD

백엔드를 구현해 통과시켰다: 트리거, `writability/steps.py`(단계 목록 `STEPS`, 한 줄 `JudgmentLine`), `writability/judging.py`(저장과 차례), `api/strategy_requests.py`(요청, 읽기, 요청 전 확인). 같은 두 파일 18 passed. 트리거를 더한 뒤 이 작업 폴더의 테스트 저장소를 지우고 다시 만들었다.
단계가 끝나지 않음.

### 2026-12-23 17:45 FEAT 1. TDD

화면: 실패를 먼저 봄 (`strategyRequest.test.tsx` 7 failed: `Unable to find role="alert"`, `Unable to find an element with the text: 작성 불가` 등). `StrategyRequestCard.tsx`, `strategyRequest.ts`, `reasons.ts` 의 `REJECTION_MESSAGES` 로 통과시켰다.
브레인스토밍과 달라진 것: 키 안내가 보일 때 요청 버튼은 막지 않는다. 확인이 잠깐 실패했을 때 버튼이 막힌 채 남기 때문이고, 누르면 같은 안내가 나온다.
문서: GLOSSARY 용어 일곱, TRD 4장의 표·ERD, README 의 ERD.

### 2026-12-23 17:45 FEAT 2. 테스트·검사 통과

- `uv run pytest`: 747 passed, 건너뜀 없음 (60.46초). ruff check, ruff format, 함수 길이 통과
- `npm test`: 112 passed. lint, build, `check:api` 통과
- `issue-graph.test.sh`: 통과 41, 실패 0. `CLAUDE.md` 192줄

### 2026-12-23 17:46 FEAT 3. 실제 확인

확인용 저장소 `krx_trade_scenario_166`, `KRX_DRY_RUN=true`, 시험 계정 둘.
가짜 토스로 누른 순서와 본 것 (페이지 오류 0건):
- 키 없는 계정으로 들어옴 → 요청 전에 "연결 설정"에서 토스 키를 넣으라는 안내
- 키 저장 → `123450`(일봉 87개) → 작성 불가, "일봉 수: 87거래일 (120거래일 이상이어야 함)" / `999999` → 없는 종목, 일봉 수는 보지 않음 / `111110`(0개) → 0거래일 / `068270` → 판정중 · 다음 단계 대기 / `06827` → 서버에 보내지 않고 안내
- 서버를 다시 켜고 화면을 엶 → 다시 로그인하라는 안내
- 다른 계정으로 로그인해 같은 요청을 읽음 → 404 `request_not_found`. 주인은 200
- 저장소에서 `events` 를 고치고 지움 → 둘 다 "추가만 할 수 있다"로 거절
- 390px 에서 가로 넘침 없음 (화면 너비와 내용 너비가 모두 390)
고친 것: 없는 종목이면 사유와 판정 줄이 같은 말이라 한 줄로 줄였다. 테스트를 먼저 써서 실패를 봤다 (`expected [ …(2) ] to deeply equal [ '토스증권에 없는 종목입니다. ...' ]`).
캡처: `captures/166-*.png` 7개.
남은 것: 진짜 토스 조회. 사용자의 키가 필요해 부탁한다. 단계가 끝나지 않음.

### 2026-12-23 17:48 FEAT 3. 실제 확인

사용자가 시험 계정에 토스 키를 넣어, 같은 창에서 진짜 토스로 일곱 종목을 요청했다 (2026-12-23 17:47~17:48. 조회만, 주문 API 는 부르지 않음). 페이지 오류 0건.

| 종목코드 | 화면의 결과 | 네이버 일봉 수 (오늘 포함) |
|---|---|---|
| 068270, 00680K | 통과, 최근 199거래일 확인 | 세지 않음 |
| 999999 | 작성 불가, 토스증권에 없는 종목 | - |
| 0156T0 | 작성 불가, 103거래일 | 104 |
| 0039P0 | 작성 불가, 119거래일 | 120 |
| 0159M0 (오늘 상장) | 작성 불가, 0거래일 | 1 |
| 0117P0 | 통과, 최근 136거래일 확인 | 137 |

맞다고 본 이유: 20:00 전이라 오늘 봉은 끝나지 않아 빠지므로 네이버보다 하나씩 적은 것이 맞다. 0039P0 는 기준 바로 아래(119)에서 탈락했다. 200개를 받아 오늘 봉을 뺀 199가 두 종목의 값이다.
없는 종목의 일봉 응답이 실제로도 `stock-not-found` 임을 봤다 (docs/toss-api.md 9절은 상장폐지 종목만 적고 있었다).
캡처 `captures/166-real-toss.png`. 서버를 끄고 키가 든 확인용 저장소를 지웠다 (남은 것 0건).

### 2026-12-23 17:55 FEAT 4. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code (새 서브에이전트) | 이 세션과 같은 모델 (Opus 5.6) | 1분 35초 |
| Codex | gpt-6-astra | 재지 않음 (두 명령을 함께 돌림) |
| agy | Gemini Neon (Medium) | 재지 않음 |

세 도구 모두 끝까지 답했고, 앞뒤로 파일이 같았다. Codex 는 네트워크가 막혀 이슈 본문을 읽지 못해 완료 기준은 대조하지 못했다.

### 2026-12-23 17:55 FEAT 5. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합·범위 밖인 이유 |
|---|---|---|---|---|
| Claude, agy | StrategyRequestCard.tsx:89 | 요청이 성공해도 화면을 열 때의 안내가 남는다 | 적합 | 테스트를 먼저 써서 봄: `expected <div class="note danger"> to be null` |
| Claude | api/strategy_requests.py:94 | 저장소가 담지 못하는 큰 번호는 500 | 적합 | 테스트로 봄: `NumericValueOutOfRange: bigint out of range` |
| Claude | reasons.ts:47 | "판정할 수 없습니다"는 자료 없음과 헷갈린다 | 적합 | 판정은 끝났고 탈락이다. "거래한 날이 모자랍니다"로 바꿈 |
| Claude, Codex, agy | test_strategy_requests.py | 토스 키가 응답·실행 기록·로그에 없다는 테스트가 없다 | 적합 | `assert_no_secrets` 를 쓰는 테스트를 더함 |
| agy | test_strategy_requests.py | 통과한 요청의 기록과 다시 읽기 테스트가 없다 | 적합 | 더함 |
| Claude, agy | strategyRequest.test.tsx | 늦게 온 결과를 버리는 것, 요청이 거절된 것의 테스트가 없다 | 적합 | 둘 다 더함 |
| Codex | steps.py:68 | 자료 받기와 판정이 한 함수에 있다 (규칙 4, 7) | 적합 | 판정을 `judge_daily_answer` 로 나눔 |
| 셋 모두 | strategy_requests.py, strategyRequest.ts, StrategyRequestCard.tsx | frozen·readonly 없음 (규칙 9) | 적합 | 붙임. `Table` 의 `columns` 도 readonly 를 받게 함 |
| 셋 모두 | StrategyRequestCard.tsx:42 | 콜백 타입 없음 (규칙 3) | 적합 | 붙임 |
| Codex | StrategyRequestCard.tsx:19,38 | 코드를 옮긴 주석 (규칙 6) | 적합 | 지우고, 하나는 이유로 바꿈 |
| Claude | judging.py:67 | 첫 탈락에서 멈춰 #168 의 "일곱 기준의 결과와 값"과 어긋날 수 있다 | 사실, 범위 밖 | #166 은 단계마다 한 줄만 정했다. 모두 볼지는 #168 이 `run_steps` 에서 정한다. PR 확인에서 알림 |
| Claude | strategyRequest.ts:58 | 진행 중 단계와 작성됨도 "모두 통과"로 보인다 | 부적합 | 지금 API 는 판정이 끝난 뒤에만 답해 일어나지 않는다. 진행 문구는 #167 의 완료 기준이다 |
| Claude | history/events.py:16 | `add_event` 가 strategy_id 를 받지 않는다 | 부적합 | 전략은 #171 에서 생긴다. 쓰는 단계에서 만든다 (CLAUDE.md "단순하게 쓴다") |
| agy | steps.py:31 | missing_reason 이 str 이라 새 이유를 빠뜨리면 500 | 부적합 | 이미 있는 `Missing.reason` 이 str 인 것과 같은 모양이고, 지금 나오는 이유는 모두 `MissingReason` 에 있다 |

### 2026-12-23 17:55 FEAT 6. 반영

적합한 열 가지를 고쳤다. 테스트 6개를 더함 (백엔드 3, 화면 3).
처음부터 통과한 테스트가 실패할 수 있는지, 구현을 잠시 바꿔 봤다 (복사본으로 되돌리고 `cmp` 로 확인):
- 기록에 가짜 client_id 를 넣음 → `test_secrets_stay_out_of_answers_history_and_logs` 실패
- 통과한 줄을 기록하지 않음 → `test_passing_request_is_recorded_and_reads_the_same` 실패
- 조회 둘에서 계정 조건을 뺌 → `test_another_account_cannot_read_the_request`, `test_events_of_another_account_are_not_read` 실패
- 늦은 답을 버리는 줄과 거절을 알리는 줄을 뺌 → 화면 테스트 둘 실패
진짜 토스 확인은 다시 하지 않았다. 바뀐 것은 화면 안내, 번호 검사, 함수 나누기이고 판정 경계는 테스트가 지킨다.

### 2026-12-23 17:55 after 1. 테스트·검사 통과

- `uv run pytest`: 750 passed (56.69초). ruff check, ruff format, 함수 길이 통과. `alembic heads` 한 줄 (e4a7c1d95b20)
- `npm test`: 116 passed. lint, build, `check:api` 통과
- `issue-graph.test.sh`: 통과 41, 실패 0. `CLAUDE.md` 192줄

### 2026-12-23 17:57 after 1. 화면 다시 보기와 맞춰 볼 것

- 리뷰 반영 뒤 가짜 토스로 다시 눌러 봄: 키 없음 안내 → 키 저장 → `068270` 통과, `999999` 없는 종목, `123450` 작성 불가. 페이지 오류 0건, 390px 에서 가로 넘침 없음
- 찾아서 고친 것: 390px 에서 결과 칸의 "통과", "탈락"이 글자 사이에서 꺾였다. 요청 칸의 표에만 낱말 단위로 줄을 바꾸게 했다. 그 뒤 `npm test` 116 passed, lint, build, `check:api` 통과. 규칙을 모든 표에서 이 칸으로 좁힌 것은 캡처 뒤이고, lint 와 build 만 다시 돌렸다
- 건너뛴 테스트 없음. 내놓는 것 다섯(두 테이블, `add_event`, `STEPS`, `JudgmentLine`, `RejectionReason` 과 고정 화면)이 모두 있다. 바꾸거나 지운 옛 이름 없음
- 실제 확인 다시: 하지 않음. 리뷰 반영으로 `judge_stock_code` 에서 응답을 판정하는 부분을 함수로 나눴다. 토스를 부르는 코드(`read_daily`)와 판정 내용은 그대로이고 테스트가 지킨다. 키를 이미 지워 다시 하려면 사용자가 키를 또 넣어야 하므로, PR 확인에서 알리고 정하게 한다

### 2026-12-23 17:57 after 2. 커밋 · 푸시 · PR

PR: https://github.com/timonPark/krx-trade-scenario/pull/242
