# #105 규칙 판정과 낼 주문

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/105 |
| 브랜치 | issue/105-rule-judging |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-15 13:20 |
| 완료 시간 | |
| PR | |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|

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
