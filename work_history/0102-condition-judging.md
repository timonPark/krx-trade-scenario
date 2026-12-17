# #102 조건 판정

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/102 |
| 브랜치 | issue/102-condition-judging |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-15 12:40 |
| 완료 시간 | 2026-12-15 13:22 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/110 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-15 13:02 | after 3. PR 확인 대기 | 2026-12-15 13:21 |

## 이력

### 2026-12-15 12:40 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #102 (마일스톤 M3, 라벨 FEAT, 에픽 #11). 막는 이슈 #100 CLOSED. 원래 브랜치 main (깨끗함). main 최신에서 issue/102-condition-judging 을 만들었다. #102 를 in-progress 로 표시했다.

### 2026-12-15 12:51 before 6~9. 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

- 되짚기: 조건 하나를 판정 자료로 판정해 충족·불충족·확인 못 함을 돌려준다. 순매도 연속은 #104. 여쭐 것 없음.
- 정한 것 (구현 쪽, Claude):
  - `strategy/conditions.py`: `JudgingData`(판정 자료, frozen dataclass), `Verdict`(결과 met·unmet·unknown 과 이유), `judge_condition(condition, data, siblings)`. siblings 는 같은 규칙의 다른 조건들이다 (돌파일 지표가 연속 종가 조건을 찾는다).
  - 확인 못 함의 이유는 받지 못한 항목(`Missing`)의 이유를 그대로 쓴다 (예: price:unreachable). 값이 없는데 Missing 도 없으면 "no_value".
  - 지표 "오늘"은 끝난 일봉으로 계산한 값(진행 중인 오늘 봉은 없다). 돌파일 지표는 돌파일까지의 일봉으로 `collect/indicators.compute_indicators` 를 다시 쓴다.
  - 연속 종가 N일 = 오늘 종가 + 끝난 일봉의 마지막 N−1 개. 돌파일은 그 가운데 첫날 (N=1 이면 오늘. 오늘 봉은 아직 없어 지표를 낼 수 없으므로 확인 못 함).
  - 공시는 승인일 당일 것도 "승인 뒤"로 센다. 날짜만 있어 승인 시각과 견줄 수 없고, 알림 쪽으로 기우는 편이 안전하다.
  - "규칙이 실행된 날부터 N거래일 경과" = 실행일 다음의 끝난 일봉 수 + 오늘(1) ≥ N. 실행일이 오늘이면 0. 이것은 "실행일을 1일째로 셀 때 N일이 지난 날(N+1일째)"이고, REQUIREMENTS 6장 "기간이 지난 날 재점검 알림"과 맞다. 모델 docstring("days 거래일째")을 이 뜻으로 고친다.
  - 순매도 연속은 확인 못 함(이유 "judged_in_104")을 돌려준다. 확인 못 함은 행동하지 않으므로 #104 전에 잘못 주문할 일이 없다.
- 카테고리: FEAT.
- 과거 기록: #100 (모델). 회고대로 검사 하나마다 테스트의 실패를 먼저 본다.
- 플랜 (TDD, 조건 종류마다 테스트 → 실패 확인 → 구현):
  1. 가격 범위·가격·손절 가격 − N → 확인: 경계 테스트
  2. 종가·연속 종가·거래량·지표(오늘·돌파일)
  3. 재무 셋, 공시, 경과 거래일 둘, Missing → 확인 못 함
  4. 소스 검사 테스트, TRD 거래량 줄 → 확인: 테스트, diff
  5. 세 도구 리뷰, 돌연변이

### 2026-12-15 12:53 FEAT 1. TDD

- 테스트 17개를 먼저 썼다 (`tests/test_strategy_conditions.py`). 모든 조건을 확인 못 함으로 돌려주는 뼈대를 두고 돌려 16 failed 를 봤다 (통과한 1개는 소스 검사: 뼈대도 순수했다).
- 구현: `strategy/conditions.py` — `JudgingData`(판정 자료), `Verdict`, `judge_condition`, 조건 종류마다 판정 함수. 순매도 연속은 #104 까지 확인 못 함("judged_in_104").
- 테스트 자료: 돌파일 RSI 는 오르내리는 일봉 15개 + 돌파일 + 크게 오른 어제로 만들어, 돌파일 값과 어제 값이 다르게 했다 (어제 값으로 판정하면 실패한다).
- 문서: TRD 5장 거래량 줄(장 마감은 15:19 까지의 오늘 봉 거래량), "규칙이 실행된 날부터 N거래일" 줄의 세는 법. 모델 docstring 도 같은 뜻으로.
- 결과: 17 passed (모델 테스트와 함께 45 passed). ruff·format·함수 길이 통과.

### 2026-12-15 12:56 FEAT 2. 테스트·검사 통과

- backend: `uv run pytest` → 419 passed, ruff check·format(87 files), 함수 길이 통과.
- frontend: `npm test` → 99 passed, lint 통과, build → built, check:api → 같다.

### 2026-12-15 12:59 FEAT 3. 코드 리뷰

세 도구(Claude 서브에이전트, Codex, agy)가 같은 지시로 동시에 리뷰했다. agy 앞뒤 `git status` 차이는 내가 그사이 기록 파일에 FEAT 2 를 덧붙인 것 하나뿐이었다 (agy 의 변경 없음). 세 도구 모두 마쳤다.

### 2026-12-15 12:59 FEAT 4. 리뷰 검증 · 반영

| # | 지적 (도구) | 판정 | 확인한 것 · 반영 |
|---|---|---|---|
| 1 | 돌파일을 "오늘 − (N−1)"로 고정해, 연속이 N일보다 길면 돌파일이 날마다 밀리고 다른 날 RSI 로 매수가 나갈 수 있음 (Claude 높음, agy 중간) | 적합 | 사실 확인. 오늘부터 거꾸로 걸어 연속이 끊기기 직전 날을 돌파일로 잡는다. 연속이 오늘 시작이면 "breakout_today", 가진 일봉의 처음까지 이어지면 too_few_candles. TRD 지표 줄에 적었다. 테스트 3개 |
| 2 | 연속 종가 조건이 둘 이상이면 첫 것만 봄 (Codex 높음) | 적합 | 정확히 하나가 아니면 확인 못 함 "needs_one_streak_condition". 테스트 1개 |
| 3 | 일봉을 못 받았거나 실행일까지 거슬러 가지 않아도 경과일을 불충족으로 판정 (셋 모두) | 적합 | daily 누락이거나 첫 일봉이 실행일보다 뒤면 확인 못 함. 테스트 1개 |
| 4 | 판정 자료의 일봉이 "오늘 앞"이라는 약속만 믿음 (Claude) | 적합 | `past_candles` 로 오늘 이후 일봉을 한 곳에서 거른다. 테스트 1개 |
| 5 | 승인 당일 공시를 센다고 정했지만 TRD 에 없고 경계 테스트도 없음 (Claude) | 적합 | 판단은 그대로 두고(날짜만 있어 알리는 쪽이 안전) TRD 공시 줄에 적고 당일 테스트를 더했다 |
| 6 | 재무가 없을 때 다른 분기·항목의 이유가 붙음 (셋 모두) | 적합 | 그 분기·그 항목 → 그 분기 → 재무 전체 순으로 이유를 찾는다 (`financial_unknown`). 테스트 1개 |
| 7 | `figure` 의 `object`·`getattr` 타입 (Claude, agy) | 적합 | `Amount \| None` 으로 직접 읽는다 |
| 8 | 이름이 하는 일을 드러내지 않음 (Claude) | 적합 | `unknown_with_reason`, `quarter_value`, `matches_disclosure_type`, `too_few_candles_verdict` |
| 9 | 소스 검사가 broker.toss 의 함수 import 와 상대 import 를 놓침 (Claude, agy) | 적합 | toss 에서는 TossCandle·TossPrice 만, 상대 import 금지 |
| 10 | 완료 기준의 "RSI 76.7" 숫자가 테스트에 없음 (Claude) | 적합 | 돌파일까지 변화가 −233, +767 뿐인 일봉으로 RSI 가 정확히 76.7 이 되게 만들어, 76.7 이면 불충족·76.8 이면 충족 |
| 11 | 테스트 도우미 이름(rising_then_flat)과 자료가 다름 (agy) | 적합 | 10번으로 바꾸며 지웠다 |
| 12 | 빠진 테스트: 종가·거래량 None, 공시 Missing, 현금 ②만·최근 영업이익 0, 누적 경로, 오늘 지표, 순매도 judged_in_104, 정기공시 아닌 정정, no_value (셋 모두) | 적합 | 모두 더했다 (17 → 29개) |
| 13 | `JUDGES: dict[str, Callable[..., Verdict]]` 인자 타입 없음 (Claude) | 부적합 | 조건 종류마다 인자 타입이 달라 하나의 Callable 타입으로 좁히면 오히려 틀린 표기가 된다. 판별은 `kind` 로 하고 각 함수는 타입을 명시했다 |

돌연변이 확인 (복사 → 한 줄 바꿈 → 테스트 → `cp` 되돌림 → `cmp` 같음):

| 바꾼 것 | 실패한 테스트 |
|---|---|
| 돌파일을 하루 전으로 고정 | test_breakout_rsi_above_76_7, test_breakout_day_stays_when_the_streak_runs_longer, test_breakout_rsi_needs_a_finished_breakout_day |
| 오늘 돌파 허용 | test_breakout_rsi_needs_a_finished_breakout_day |
| 경과일의 일봉 부족 허용 | test_days_since_a_rule_without_enough_candles_is_unknown |
| 오늘 이후 일봉 섞기 | test_candles_on_or_after_today_are_ignored |
| 승인 당일 공시 빼기 / 정기공시 아닌 정정 허용 | test_disclosure_edges |
| 누적 무시 | test_cumulative_basis_reads_the_cumulative_value |
| 재무 이유를 전체로만 | test_financial_unknown_names_the_missing_item_of_that_quarter |
| 최근 영업이익 0 허용 | test_cash_conversion_edges |
| broker.toss 의 fetch_price import / 상대 import 더하기 | test_strategy_package_stays_pure |

모두 되돌린 뒤 29 passed.

### 2026-12-15 13:02 after 1. 테스트·검사 통과

- backend: `uv run pytest` → 431 passed, ruff check·format(87 files), 함수 길이 통과.
- frontend: `npm test` → 99 passed, lint 통과, build → built, check:api → 같다.

### 2026-12-15 13:02 after 2. 커밋 · 푸시 · PR

PR https://github.com/timonPark/krx-trade-scenario/pull/110

### 2026-12-15 13:21 after 4. 추가 작업 또는 머지

사용자가 화면 확인 방법을 물었고(화면 없음, 테스트 이름 명령을 알림), "머지하세요"라고 했다. 추가 의견 없음.

### 2026-12-15 13:22 after 5. 회고

제안 없음.
- 지난 회고대로 뼈대로 실패(16 failed)를 먼저 봤다.
- 리뷰가 찾은 높은 지적(돌파일이 날마다 밀림)은 내 테스트 자료가 "연속이 정확히 N일"인 경우만 다뤄서 놓쳤다. 경계를 테스트할 때 "조건이 계속 이어지는 다음 날"도 함께 보는 것은 일반 원칙이라, 워크플로우에 새로 적을 만큼 이번 이슈에만 특별하지 않다.

### 2026-12-15 13:22 after 6. 최종 기록

결과: PR #110 을 squash 머지했다. `strategy/conditions.py` 에 판정 자료(`JudgingData`), 결과(`Verdict`), 조건 판정(`judge_condition`)이 생겼다. 순매도 연속(#104)과 규칙 판정(#105), 사도 되는 종목 판정(#106)이 이것을 쓴다.
