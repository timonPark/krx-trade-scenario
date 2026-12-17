# #131 판정 자료를 종목 자료와 진행 상태로 나누기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/131 |
| 브랜치 | issue/131-split-judging-data |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-17 13:52 |
| 완료 시간 | 2026-12-17 14:20 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/134 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-17 14:05 | after 3. PR 확인 대기 | 2026-12-17 14:19 |

## 이력

### 2026-12-17 13:52 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #131 (마일스톤 M3.5, 라벨 REFACTOR, 에픽 #128). 막는 이슈 #129 CLOSED. 원래 브랜치 main (깨끗함). main 최신에서 issue/131-split-judging-data 를 만들었다.

### 2026-12-17 13:53 before 6~9. 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

- 되짚기: JudgingData 에 그날의 종목 자료와 진행 상태(손절가, 승인일, 승인 뒤 날 수, 실행된 규칙)가 섞여 있다. judge_rules 는 실행된 규칙과 손절가를 Progress 로 덮어쓰고, 사도 되는 종목 판정은 쓰지 않는 진행 상태를 채워 넘겨야 한다. #116 은 날마다 진행 상태를 바꿔 가며 판정하므로 둘을 나눈다.
- 진행 상태를 쓰는 조건은 다섯이다: 가격·종가(손절가 기준일 때), 공시(승인일 뒤), 승인 뒤 날 수, 규칙 실행 뒤 날 수. 나머지 조건과 사도 되는 종목 판정은 종목 자료만 쓴다.
- 여쭐 것 없음.
- 구현 방법 (Claude 가 정함):
  - MarketData(timings, today, price, close, volume, candles, reports, disclosures, flows, missing).
  - Progress 를 strategy/judge.py 에서 strategy/conditions.py 로 옮기고 approved_on, days_since_approval 을 더한다 (judge 가 conditions 를 가져오므로 반대로는 순환한다). judge.py 는 그대로 Progress 를 내보낸다.
  - judge_condition(condition, data, siblings, progress=None). 진행 상태를 쓰는 다섯 조건은 PROGRESS_JUDGES 표에 두고 (condition, data, progress) 를 받는다. 그 조건을 progress 없이 부르면 ValueError (코드의 실수라 판정 결과로 숨기지 않는다).
  - 매개변수 이름 data 는 그대로 두고 타입만 MarketData 로 바꾼다 (바뀌는 줄을 줄인다).
  - 버린 대안: 진행 상태 칸을 모든 조건에 넘기기 (사도 되는 종목 판정이 지어낸 진행 상태를 넘겨야 하는 지금 문제가 그대로 남는다).
- 만들 것: 위 변경과 테스트. 만들지 않을 것: #116 의 MarketData 만들기, 판정 규칙 변경.
- 완료 기준: 이슈의 여섯.
- 카테고리: REFACTOR.
- 과거 기록: work_history/0102·0104·0106 (조건 판정, 순매도 연속, 사도 되는 종목 판정)이 JudgingData 칸을 더해 온 곳이다.
- 플랜:
  1. conditions.py 에 MarketData·Progress, 조건 판정의 시그니처 → 확인: import 오류 없이 ruff 통과
  2. judge.py·eligibility.py 를 새 모양으로 → 확인: 같음
  3. 전략 테스트 다섯 파일을 새 모양으로 (기대값은 고치지 않는다). 손절가가 진행 상태에서 온다는 테스트, 진행 상태 없이 진행 상태 조건을 부르면 ValueError 테스트를 더한다 → 확인: tests/test_strategy_*.py 통과
  4. 실행과 검사 전부

### 2026-12-17 13:58 REFACTOR 1~2. 리팩토링 · 테스트·검사 통과

- 시작 전: #130 머지 뒤 main 에서 pytest 589 passed.
- strategy/conditions.py: JudgingData → MarketData (진행 상태 칸 넷을 뺌). Progress 를 judge.py 에서 옮기고 approved_on, days_since_approval 을 더했다. 가격·종가·공시·승인 뒤 날 수·규칙 실행 뒤 날 수 조건은 PROGRESS_JUDGES 에서 progress 를 받는다. judge_condition 의 progress 는 선택이고, 진행 상태 조건을 progress 없이 부르면 ValueError.
- strategy/judge.py: judge_rules 의 덮어쓰기(replace)를 없애고 combined_verdict 가 progress 를 넘긴다. strategy/eligibility.py 는 타입 이름만 바뀌었다.
- 테스트: 다섯 파일의 판정 자료를 MarketData 와 Progress 로 나눴다. 기대값은 그대로이고, 진입 기한 테스트만 승인 뒤 날 수를 판정 자료 대신 진행 상태로 넘기게 고쳤다. 새 테스트 둘(test_the_stop_price_comes_from_the_progress, test_a_condition_on_the_progress_needs_the_progress)은 각각 price_of 를 고정값으로, ValueError 를 판정 결과로 바꾸면 실패하는 것을 본 뒤 복사본으로 되돌렸다 (cmp 같음).
- 검사: pytest 591 passed, ruff check·format·함수 길이 통과, 프론트 99 passed·lint·build·check:api 통과.

### 2026-12-17 14:04 REFACTOR 3~5. 코드 리뷰 · 리뷰 검증 · 반영

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | 서브에이전트 (Opus 5.5) | 약 64초 |
| Codex | gpt-6-astra | 53초 (지적 없음) |
| agy | Gemini 4 Neon (Medium) | 126초 (앞뒤 git status 같음) |

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Claude, agy | strategy/conditions.py:3 | 모듈 설명에 "판정 자료의 Missing" 이 남았다 | 적합 | "종목 자료의 Missing" 으로 고쳤다 |
| agy | eligibility.py:136, judge.py:231 | 이슈가 정한 매개변수 이름 market 과 다르다 (키워드로 부르면 실패) | 적합 | 공개 함수 judge_eligibility, judge_rules 의 매개변수를 market 으로 바꿨다 |
| agy | tests/test_strategy_conditions.py:273 | 진행 상태 조건 다섯 가운데 하나만 ValueError 를 본다 | 적합 | 다섯 조건으로 늘렸다. close 를 종목 자료 조건 표로 옮기면 그 경우가 실패하는 것을 본 뒤 되돌렸다 (cmp 같음) |
| Claude | 빠진 테스트 | 승인일이 진행 상태에서 온다는 것을 직접 보는 테스트가 없다 | 적합 | test_the_approval_day_comes_from_the_progress 를 더했다. 공시 판정의 승인일을 고정값으로 바꾸면 실패하는 것을 본 뒤 되돌렸다 (cmp 같음) |
| Claude | tests/test_strategy_conditions.py:78 | `__dataclass_fields__` 대신 `dataclasses.fields` | 적합 | 바꿨다 |
| Claude | strategy/conditions.py:358 | 코드 실수를 막는 ValueError 는 CLAUDE.md 의 "실제 실패에만 오류 처리"에서 벗어난다 | 부적합 | progress 를 선택으로 둔 대가다. 없으면 진행 상태 조건이 None 을 읽다 AttributeError 로 깨지거나, 판정 결과로 숨으면 주문 판정이 조용히 틀린다. 브레인스토밍에서 정한 대로 남긴다 |
| Claude | strategy/conditions.py:383 | 고정 금액 목표의 가격·종가도 진행 상태를 요구한다 | 부적합 | 조건 종류로만 나누는 편이 단순하고, 진행 상태 없이 가격 조건을 부르는 곳이 없다 |

반영 뒤 검사: pytest 596 passed, ruff check·format·함수 길이 통과, 프론트 99 passed·lint·build·check:api 통과.

### 2026-12-17 14:05 after 1~2. 테스트·검사 통과 · 커밋 · 푸시 · PR

검사는 반영 뒤 결과와 같다 (pytest 596 passed, 나머지 통과). PR https://github.com/timonPark/krx-trade-scenario/pull/134 . 화면 변경 없음.

### 2026-12-17 14:19 after 3~4. PR 확인 · 머지

사용자가 머지하라고 했다. 추가 의견 없음.

### 2026-12-17 14:20 after 5. 회고

1. 이슈: 이슈에 적은 인터페이스(매개변수 이름 포함)를 구현이 바꿀 때는 이슈와 다른 점을 기록에만 두지 말고 그 자리에서 맞춘다
   - 겪은 일: 바뀌는 줄을 줄이려고 매개변수 이름 data 를 남겼다가, 이슈가 정한 market 과 달라 agy 리뷰에서 다시 고쳤다 (REFACTOR 3~5 이력).
   - 고칠 곳: docs/issue-workflow/brainstorming.md 5번 "구현 방법을 정한다"에 "이슈의 '주고받는 것'에 적힌 이름과 타입은 그대로 따른다. 바꾸려면 이유와 함께 이슈 댓글로 남긴다"를 더한다.

### 2026-12-17 14:20 after 6. 최종 기록

결과: PR #134 를 squash 머지했다. 판정 자료는 MarketData 와 Progress(승인일, 승인 뒤 날 수 포함)로 나뉘었고, judge_eligibility(market), judge_rules(strategy, market, progress, committed_amount) 로 부른다. 판정 결과와 주문은 그대로다.
