# #105 규칙 판정과 낼 주문

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/105 |
| 브랜치 | issue/105-rule-judging |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-15 13:20 |
| 완료 시간 | 2026-12-15 14:02 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/111 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-15 13:34 | after 3. PR 확인 대기 | 2026-12-15 14:02 |

## 이력

### 2026-12-15 13:20 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #105 (마일스톤 M3, 라벨 FEAT, 에픽 #11). 막는 이슈 #102 CLOSED. 원래 브랜치 main (깨끗함). main 최신에서 issue/105-rule-judging 을 만들었다. #105 를 in-progress 로 표시했다.

### 2026-12-15 13:24 before 6~9. 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

- 되짚기: 전략·판정 자료·진행 상태·투입 금액을 받아 이번 확인에서 낼 주문, 바뀐 손절 가격, 중단 사유, 알림을 돌려준다. 저장과 주문 제출은 없다. 여쭐 것 없음.
- 정한 것 (구현 쪽, Claude):
  - `strategy/judge.py`: `Progress`(진행 상태), `Order`, `RuleOutcome`, `CheckResult`, `judge_rules(strategy, data, progress, budget)`.
  - 실행된 규칙과 지금 손절 가격은 진행 상태 하나에서만 온다: 판정 자료의 같은 칸을 진행 상태 값으로 덮어 쓴 뒤 조건을 판정한다 (두 곳의 값이 어긋날 수 없게).
  - 매수 수량은 `Fraction` 으로 정확히 계산해 내린다: floor((투입 금액 × 누적 비중 − 누적 매수액) ÷ 현재가).
  - 매도는 규칙 순서대로 남은 보유에서 뺀다 (한 확인에서 1차·2차 목표를 함께 넘어도 보유보다 많이 팔지 않는다). 손절이 하나라도 충족하면 손절 전량 매도 하나만 내고 다른 매도·매수는 내지 않는다.
  - 매수와 매도가 함께 충족하면 매수는 "sell_first"로 남기고 내지 않는다 (TRD 6장).
  - 현재가가 없어 매수 가격을 정할 수 없으면 주문하지 않고 "no_price".
- 카테고리: FEAT. 과거 기록: #100·#102. 뼈대로 실패를 먼저 본다.
- 플랜 (TDD): 판정 대상 거르기(시점·한 번만·선행·막는) → 조건 합치기 → 행동별 주문·수량 → 매도 우선·손절 하나 → 테스트, 리뷰, 돌연변이.

### 2026-12-15 13:25 FEAT 1. TDD

- 테스트 18개를 먼저 썼다 (`tests/test_strategy_judge.py`). 아무것도 판정하지 않는 뼈대로 돌려 16 failed 를 봤다 (통과한 2개는 "같은 입력 같은 결과"와 "주문 없음"을 보는 것이라 뼈대도 통과).
- 구현: `strategy/judge.py` — `Progress`, `Order`, `RuleOutcome`, `CheckResult`, `judge_rules`. 판정 대상 거르기(other_timing·already_ran·waits_for_after·blocked), 조건 합치기, 행동별 주문(수량은 Fraction 으로 정확히 내림), 손절 먼저 판정해 손절이 나가면 남은 보유가 없게, 매도가 있으면 매수는 sell_first.
- 결과: 18 passed (전략 테스트 75 passed). ruff·format·함수 길이 통과.

### 2026-12-15 13:28 FEAT 2. 테스트·검사 통과

- backend: `uv run pytest` → 449 passed, ruff check·format(89 files), 함수 길이 통과.
- frontend: `npm test` → 99 passed, lint 통과, build → built, check:api → 같다.

### 2026-12-15 13:31 FEAT 3. 코드 리뷰

세 도구(Claude 서브에이전트, Codex, agy)가 같은 지시로 동시에 리뷰했다. 세 도구 모두 마쳤다 (agy 앞뒤 작업 트리 변화는 내가 덧붙인 기록 파일뿐).

### 2026-12-15 13:31 FEAT 4. 리뷰 검증 · 반영

| # | 지적 (도구) | 판정 | 확인한 것 · 반영 |
|---|---|---|---|
| 1 | 같은 확인에서 증액 둘이 함께 맞으면 각각 누적 매수액만으로 계산해 투입 금액의 142% 까지 매수 (셋 모두, 높음) | 적합 | 손으로 따라가 확인 (6주 + 10주). 이번 확인에서 정한 매수액을 더해 다음 수량을 계산한다 → 6주 + 4주. 테스트 1개 (돌파일 RSI 76.8 일봉으로 두 증액이 함께 맞게) |
| 2 | 매도 규칙이 충족했어도 0주·보유 없음이라 주문이 안 생기면 매수가 나감 (셋 모두, 높음·중간) | 적합 | 매도·손절 역할 규칙이 충족했는지(`sell_met`)로 매수를 막는다. 테스트 1개 |
| 3 | 손절선 변경이 여럿 맞으면 마지막 값으로 덮어써 내려갈 수 있음 (셋 모두) | 적합 | 지금 값과 이번 확인에서 이미 올린 값 가운데 높은 쪽과 견준다. 테스트 2개 (둘째 규칙, 같은 값) |
| 4 | 전략 중단과 매수가 같은 확인에 함께 나올 수 있음 (Claude) | 적합 | 중단이 충족하면 매수는 내지 않는다 ("strategy_stops"). TRD 6장에 적었다. 테스트 1개 |
| 5 | 일부 매도를 남은 보유에 곱하는 결정이 TRD 에 없음 (Claude) | 적합 | TRD 6장에 한 확인 안의 차례(손절 먼저, 매도 우선, 매수 누적, 손절선 최고값)를 적었다 |
| 6 | `budget` 은 GLOSSARY 의 _Avoid_ "예산" (Claude, agy) | 적합 | `committed_amount`, 테스트 상수 `COMMITTED_AMOUNT` |
| 7 | `action: object` 타입, `act`·`finish`·`Tally` 이름 (셋 모두) | 적합 | `Action`, `RaiseStop \| StopStrategy \| Notify`, `apply_action`·`build_check_result`·`PendingCheck`·`record_buy`·`record_sell`·`record_non_order_action` |
| 8 | 빠진 테스트: 0주 매도, no_price, 불충족·확인 못 함 우선순위, 손절선 상향 waits_for_after 와 주문 없음, 한 번만 아닌 손절의 재실행, 막는 규칙 테스트가 원래 불충족이라 약함 (Claude, agy) | 적합 | 모두 더했다. 막는 규칙 테스트는 돌파 조건이 실제로 맞는 자료로 바꿨다 (18 → 28개) |
| 9 | 기록에 전체 검사 결과 없음 (Claude) | 부적합 | 리뷰 시점에 FEAT 2 를 적는 중이었다. 지금 기록에 있다 |

돌연변이 확인 (복사 → 한 줄 바꿈 → 테스트 → `cp` 되돌림 → `cmp` 같음):

| 바꾼 것 | 실패한 테스트 |
|---|---|
| 이번 확인의 매수액 무시 | test_two_adds_in_one_check_never_buy_past_the_committed_amount |
| 충족한 매도 무시(주문만 봄) | test_stop_wins_over_a_buy_in_the_same_check, test_a_met_sell_without_shares_still_holds_back_buys |
| 이번 확인에서 올린 손절 무시 | test_a_second_raise_in_one_check_cannot_lower_the_stop |
| 중단 때 매수 허용 | test_stopping_the_strategy_holds_back_buys |
| 0주 매도 허용 | test_a_met_sell_without_shares_still_holds_back_buys, test_selling_half_of_one_share_orders_nothing |
| 막는 규칙 끄기 | test_adds_stop_after_the_first_target |
| 선행 규칙 "하나라도" → "모두" | 5개 (test_raising_the_stop_follows_either_add 등) |
| 한 번만 아닌 규칙도 한 번만 | test_stop_loss_runs_again_after_it_ran |
| 불충족 우선 끄기 | 10개 |
| 손절 먼저 판정 끄기 | 처음에는 아무것도 실패하지 않았다 (본보기의 규칙 차례가 원래 손절이 앞). 목표 규칙을 앞에 둔 전략의 테스트(test_stop_is_judged_before_targets_listed_earlier)를 더해 실패를 봤다 |

모두 되돌린 뒤 28 passed.

### 2026-12-15 13:34 after 1. 테스트·검사 통과

- backend: `uv run pytest` → 459 passed, ruff check·format(89 files), 함수 길이 통과.
- frontend: `npm test` → 99 passed, lint 통과, build → built, check:api → 같다.

### 2026-12-15 13:34 after 2. 커밋 · 푸시 · PR

PR https://github.com/timonPark/krx-trade-scenario/pull/111

### 2026-12-15 13:50 after 3. PR 확인 (사용자 확인 중 고침)

사용자가 테스트 이름 목록을 돌려 28 passed 를 확인했다. 그 목록에서 `test_entry_buys_a_third_of_the_budget` 의 "budget"(GLOSSARY _Avoid_ "예산")이 남아 있는 것을 봐 `..._committed_amount` 로 고쳤다. 28 passed.

### 2026-12-15 14:02 after 4. 추가 작업 또는 머지

사용자가 테스트 목록으로 28 passed 를 확인하고, 화면이 없는지 묻고(없음, M5·M6 에서 보임), "머지 해주세요"라고 했다. 테스트 이름의 budget 을 고친 것 외 추가 작업 없음.

### 2026-12-15 14:02 after 5. 회고

제안 없음. 리뷰가 찾은 높은 지적(증액 둘 동시, 0주 매도 때 매수)은 "같은 확인에서 규칙 둘이 함께 맞는" 경우를 내 테스트가 다루지 않아 놓쳤다. 돌연변이로 "손절 먼저"가 본보기 차례 때문에 안 잡히는 것도 찾았다. 둘 다 지금 절차(세 도구 리뷰, 돌연변이)가 잡아냈으므로 고칠 환경은 없다.

### 2026-12-15 14:02 after 6. 최종 기록

결과: PR #111 을 squash 머지했다. `strategy/judge.py` 에 진행 상태, 낼 주문, 규칙 판정(`judge_rules`)이 생겼다. #107·#108 시나리오와 M6 확인기가 쓴다.
