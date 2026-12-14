# #94 종목 자료 모으기를 collect 로 옮기기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/94 |
| 브랜치 | issue/94-collect-stock-data |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-14 11:44 |
| 완료 시간 | 2026-12-14 12:02 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/97 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-14 11:58 | after 3. PR 확인 대기 | 2026-12-14 12:01 |

## 이력

### 2026-12-14 11:44 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #94 (마일스톤 없음, 라벨 REFACTOR, 에픽 #91). 막는 이슈 #92 CLOSED. 원래 브랜치 main. main 최신에서 issue/94-collect-stock-data 를 만들었다. #94 를 in-progress 로 표시했다 (에픽 #91 은 이미 In Progress).

### 2026-12-14 11:45 before 6~9. 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

- 되짚기: 종목 자료를 모으는 일(바깥 실패를 받지 못한 항목으로, 끝난 일봉 거르기, 지표의 too_few_candles, DART 분기·공시)을 `api/` 에서 `collect/` 로 옮긴다. M3·M4·M6 이 HTTP 를 거치지 않고 받게 하려는 것이다. 응답 JSON 은 그대로. 여쭐 것 없음.
- 정한 것 (구현 쪽):
  - `collect/missing.py` 의 `Missing(item, reason)` frozen dataclass 하나.
  - `collect/stock.py`: `read_price`, `read_daily`(일봉·지표 함께, `asked_at` 을 받음), `read_flows`.
  - `collect/stock_dart.py`: `api/stock_dart.py` 의 모으는 일을 옮기고 `read_name`, `read_dart` 로 내놓는다. 값은 `QuarterReport`(분기 이름, period, 값 dict[str, Amount], 영업이익률 쌍)와 `DisclosureRecord`(날짜, 제목, 종류, 최대주주 지분 변동). `api/stock_dart.py` 는 지운다.
  - pydantic 응답 모델(`QuarterFinancials`, `Disclosure`, `WonAmount`, `Ratio`)은 `api/stock_data.py` 로 옮기고, 옮겨 담는 함수만 둔다. 스키마 이름은 그대로라 api-types 가 바뀌지 않는다.
- 만들지 않을 것: 응답 모양·경로 변경, 연속 순매도 판정, 화면.
- 카테고리: REFACTOR (이슈 라벨과 같음). 과거 기록: 0067-financials-disclosures.md, 0068-investor-flows.md.
- 플랜:
  1. 바꾸기 전 종목 자료 테스트 통과 확인
  2. `collect/` 다섯 함수를 HTTP 없이 부르는 테스트를 먼저 쓴다 → 확인: import 실패
  3. 옮긴다 → 확인: 새 테스트와 기존 종목 자료 테스트가 기대값을 고치지 않고 통과
  4. `npm run gen:api` 뒤 api-types 차이 없음, 전체 검사

### 2026-12-14 11:52 REFACTOR 1. 리팩토링

- 바꾸기 전 종목 자료 테스트 80 passed.
- 새 테스트 `tests/test_collect_stock.py` 10개(다섯 함수 × 받음·받지 못함)를 먼저 써서 import 실패를 봤다.
- 옮긴 것:
  - `collect/missing.py`: `Missing(item, reason)`.
  - `collect/stock.py`: `read_price`, `read_daily(key, code, asked_at)`(끝난 일봉·지표·too_few_candles, 일봉을 못 받으면 지표를 비우고 이유는 일봉에만), `read_flows`.
  - `collect/stock_dart.py` (`api/stock_dart.py` 를 git mv): `read_name`, `read_dart`, 값은 `QuarterReport`, `DisclosureRecord`. pydantic 모델을 뺐다.
  - `api/stock_data.py`: 응답 모델(`WonAmount`, `Ratio`, `QuarterFinancials`, `Disclosure` 를 여기로)과 옮겨 담는 함수만. 바깥 실패를 잡는 줄이 없다.
- 경로 함수 이름을 `read_stock_name` 으로 바꿨다가 OpenAPI 의 operation id 가 바뀌어 `read_name` 으로 되돌렸다 (collect 함수는 `stock_dart.read_name` 으로 부른다).
- `npm run gen:api` 뒤 api-types 의 차이는 `MissingItem` 설명 문구 한 줄뿐이다: 설명이 지운 파일(`api/stock_dart.py`)을 가리켜 `(collect/missing.py)` 로 고쳤다. 응답 모양은 같다. 완료 기준("차이가 없다")에서 이 문구만 어긋난다.
- 기존 종목 자료 테스트는 import 한 줄(`read_dart_data` → `collect.stock_dart.read_dart`) 말고 고치지 않았다. 90 passed.

### 2026-12-14 11:52 REFACTOR 2. 테스트·검사 통과

백엔드 pytest 372 passed, ruff check·format, 함수 길이 통과. 화면 npm test 99 passed, lint, build, check:api 통과.

### 2026-12-14 11:55 REFACTOR 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | Claude Opus 5.5 (새 서브에이전트) | 약 64초 |
| Codex | gpt-6-astra | 40초 |
| agy | Gemini 4 Neon (Medium) | 127초 |

agy 실행 앞뒤의 `git status` 가 같았다. Codex 는 GitHub 연결 실패로 이슈 원문을 읽지 못했다.

### 2026-12-14 11:55 REFACTOR 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Claude·agy | frontend/src/api-types.gen.ts:450 | 완료 기준 "api-types 차이 없음"과 설명 한 줄이 어긋남 | 적합 (알림으로) | 설명이 지운 파일을 가리켜 고친 것이 맞다. 응답 모양은 같다. PR 과 사용자 보고에 예외로 적는다 |
| Claude·Codex·agy | backend/tests/test_collect_stock.py:30-36 | 가짜 토스가 오늘 봉을 주지 않아 asked_at 거르기를 확인하지 못함 | 적합 | `with_today_candle` 기본값이 False 다 |
| agy | backend/tests/test_collect_stock.py | read_daily 의 too_few_candles 경우가 collect 테스트에 없음 | 적합 | HTTP 테스트에만 있다 |
| Claude | backend/src/krx_trade_scenario/api/stock_data.py:166-174 | to_financials 가 네 값은 `**dict`, 하나는 따로 | 적합 | 다섯을 키워드로 직접 쓴다 |
| Claude | backend/src/krx_trade_scenario/api/stock_data.py:87 | period Literal 이 collect 의 Period 와 중복 | 적합 | Period 를 import 한다 |
| Claude | backend/src/krx_trade_scenario/collect/stock_dart.py:42-50 | QuarterReport.values 가 문자열 키 사전 | 부적합 | 같은 사전이 `collect/financials` 의 순수 계산(QuarterFigures)에서 온다. 바꾸려면 #67 의 계산 모듈까지 고쳐야 해 이 이슈(옮기기)의 범위를 넘는다. M3 에서 이 값을 실제로 쓸 때 다시 본다 |

### 2026-12-14 11:55 REFACTOR 5. 반영

- collect 일봉 테스트 셋: 장중 asked_at 이면 오늘 봉이 빠져 199개, 마감 뒤(20:30)면 200개에 마지막이 오늘, 일봉 100개면 `Missing("ma120", "too_few_candles")`.
- `to_financials` 다섯 값을 키워드로 직접, `period: Period`.

실패를 본 것 (scratchpad 복사 → 바꿈 → 돌림 → 되돌리고 cmp 같음):
- `closed_candles` 를 빼고 받은 일봉을 그대로 → `test_read_daily_leaves_out_the_unfinished_candle_by_the_asked_time` FAILED
- asked_at 대신 고정된 장중 시각으로 거름 → `test_read_daily_keeps_the_finished_candle_after_the_close` FAILED
- too_few_candles 를 빈 목록으로 → `test_read_daily_with_too_few_candles_names_each_empty_indicator` FAILED

### 2026-12-14 11:58 after 1. 테스트·검사 통과

백엔드 pytest 374 passed, ruff check·format, 함수 길이 통과. 화면 npm test 99 passed, lint, build, check:api 통과. api-types 의 차이는 MissingItem 설명 한 줄뿐이다.

### 2026-12-14 11:58 after 2. 커밋 · 푸시 · PR

https://github.com/timonPark/krx-trade-scenario/pull/97

### 2026-12-14 12:01 after 3. PR 확인

사용자 확인: "네 머지해주세요". api-types 설명 한 줄의 예외를 알린 뒤 받았다. 추가 의견 없음.

### 2026-12-14 12:02 after 4. 머지

PR #97 을 squash 로 머지했다.

### 2026-12-14 12:02 after 5. 회고

없음. 완료 기준 'api-types 차이 없음'은 등록할 때 내가 쓴 기준이 docstring 이 OpenAPI 설명에 들어가는 것을 놓친 것이다. 이번 한 번의 쓰기 실수이고, 되풀이를 막을 문서·도구의 고칠 점은 찾지 못했다.

### 2026-12-14 12:02 after 6. 최종 기록

종목 자료를 collect 의 다섯 함수로 받는다. 화면과 응답은 같다. 사용자가 PR 을 확인했다.
