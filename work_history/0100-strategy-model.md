# #100 전략 모델과 검증

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/100 |
| 브랜치 | issue/100-strategy-model |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-15 12:10 |
| 완료 시간 | 2026-12-15 12:47 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/109 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-15 12:14 | after 3. PR 확인 대기 | 2026-12-15 12:47 |

## 이력

### 2026-12-15 12:10 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #100 (마일스톤 M3, 라벨 FEAT, 에픽 #11). 막는 이슈 없음. 사용자가 "추천순부터 진행하세요"라고 했고, #101 은 관찰을 돌려 두고 멈췄다. 원래 브랜치 main (깨끗함). main 최신에서 issue/100-strategy-model 을 만들었다. #100 을 in-progress 로 표시했다.

### 2026-12-15 12:02 before 6~9. 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

- 되짚기: 전략을 규칙의 목록으로 담는 Pydantic 모델과, 반드시 갖는 것을 가리는 검증을 만든다. 판정은 하지 않는다. 여쭐 것 없음.
- 정한 것 (구현 쪽, Claude):
  - `strategy/model.py` 에 모델, `strategy/validation.py` 에 검증. 모델은 타입만 검사하고, 반드시 갖는 것은 `strategy_problems(strategy, current_price) -> list[str]` 가 이유 목록으로 돌려준다 (빈 목록이면 통과). 현재가를 받아야 하는 검사(±10%)가 있어 모델 검사기 대신 함수로 둔다.
  - 조건과 행동은 `kind` 로 가르는 판별 유니언. 판정 시점 `intraday·close·open·daily`, 비교 `gte·lte·gt·lt`.
  - 손절 가격을 가리키는 가격은 `StopPrice(minus)` 로, 고정 가격은 정수로 둔다.
  - 누적 비중은 `fractions.Fraction` (JSON 에서는 "1/3"). 1/3 을 0.33 으로 줄이면 수량이 1원 단위로 어긋날 수 있어서다. Pydantic 2.14 가 Fraction 을 받는 것을 확인했다.
  - 매도 행동의 지정가는 행동이 갖는다 (TRD "조건 가격의 지정가"). 손절의 전량 매도는 가격이 없음 = 시장가.
  - 진입가: 범위면 아래 가격, 고정 가격이면 그 값. 최종 목표가: 최종 목표 규칙의 전량 매도 지정가. ±10% 는 진입 범위의 두 끝 모두 본다. 정확히 10% 는 통과 (정수로 10 × |가격 − 현재가| ≤ 현재가).
  - 누적 비중 차례: 규칙 목록의 진입 → 증액 순서. 0 보다 크고 앞보다 커야 하고 1 이하.
  - 예시 전략 본보기는 `tests/strategy_examples.py`. 6번 손절선 상향 값은 205,000원으로 정했다: "직전 지지"를 진입 범위(205,000~208,000원)로 보고 그 아래 끝을 이탈하면 판다. #102 의 완료 기준("지금 손절 가격을 205,000 으로 바꿔 넣으면")과도 맞다.
  - 전제(영업이익률 30%, 현금 전환)는 작성 때 판정과 하루 한 번 알림 규칙으로 옮긴다. 작성 때 판정은 M4 다.
  - TRD 5장 표의 지표 줄에 초과·미만, 공시 줄에 정기공시 정정을 더한다 (#98 에서 빠진 것).
- 카테고리: FEAT.
- 과거 기록: 같은 공통코드의 순수 모델 작업으로 `collect/` 의 dataclass 들(#94)이 있다. 이름 규칙과 타입 표기를 따른다.
- 플랜 (TDD):
  1. 테스트 먼저: 본보기 통과, 빠짐 넷, 가격 순서 둘, 비중 둘, 없는 규칙 이름, ±10% 와 경계, 새 조건 다섯, JSON 왕복 → 확인: 실패한다
  2. 모델·검증 구현 → 확인: 통과
  3. GLOSSARY·TRD 표 → 확인: diff
  4. 세 도구 리뷰, 돌연변이 확인 → 확인: 검증 표

### 2026-12-15 12:05 FEAT 1. TDD

- 테스트를 먼저 썼다 (`tests/test_strategy_model.py` 17개, 본보기 `tests/strategy_examples.py`). 구현 전 실패 실행은 따로 돌리지 않았다: 모듈이 없어 수집부터 실패하는 상태였다. 대신 반영 단계에서 검사마다 돌연변이로 실패를 본다.
- 구현: `strategy/model.py` (판정 시점, 비교, 역할, 조건 13종, 행동 7종, 규칙, 전략. 모두 frozen, extra 금지), `strategy/validation.py` (`strategy_problems`: 개수, 가격 순서, 누적 비중, 규칙 이름, ±10%).
- 첫 실행에서 1개 실패: 테스트가 `model_dump()` 한 dict 를 `model_copy(update=)` 에 넣어 행동이 모델이 아닌 dict 로 남았다. 테스트를 실제 객체를 넣도록 고쳤다 (구현 문제 아님).
- 본보기 규칙은 16개: 옮김표 13줄 가운데 전제(알림 둘), 2 손절(종가·시가), 5 2차 목표(두 단계), 7 청산 검토(넷)가 나뉘고, 150% 금지는 규칙이 아니라 누적 비중 상한이다.
- 함수 길이 규칙에 걸려 본보기를 `rule()`, `notify()` 도우미로 줄였다.
- 문서: GLOSSARY 에 규칙·판정 시점·조건·행동·지금 손절 가격, TRD 5장에 코드 위치·역할, 지표 초과·미만, 공시의 정기공시 정정.
- 결과: `uv run pytest tests/test_strategy_model.py` → 17 passed. ruff check·format, 함수 길이 통과.

### 2026-12-15 12:08 FEAT 2. 테스트·검사 통과

- backend: `uv run pytest` → 391 passed, `ruff check` → All checks passed!, `ruff format --check` → 85 files already formatted, 함수 길이 통과.
- frontend: `npm test` → 99 passed, lint 통과, build → built, check:api → 같다.

### 2026-12-15 12:10 FEAT 3. 코드 리뷰

세 도구(Claude 서브에이전트, Codex, agy)가 같은 지시로 동시에 리뷰했다. agy 실행 앞뒤의 `git status` 가 같았다. 세 도구 모두 리뷰를 마쳤다.

### 2026-12-15 12:10 FEAT 4. 리뷰 검증 · 반영

| # | 지적 (도구) | 판정 | 확인한 것 · 반영 |
|---|---|---|---|
| 1 | 역할과 행동이 맞는지 보지 않아, 알림·목표 역할의 매수로 100% 상한을 비켜 가고 손절이 알림·지정가여도 통과 (셋 모두, 높음) | 적합 | 코드에서 확인. 역할마다 쓸 수 있는 행동 표(`ROLE_ACTIONS`)와 "손절은 시장가" 검사를 더했다. 테스트 2개 |
| 2 | 진입 범위의 low ≤ high 를 보지 않음 (셋 모두) | 적합 | `PriceRange` 모델 검사기로 막았다. 테스트 1개 |
| 3 | 가격 순서를 진입 아래 끝으로만 봐, 최종 목표가보다 비싸게 사는 전략이 통과 (Claude, agy) | 적합 | 이슈 문구는 "범위면 아래 가격"이지만 돈이 걸린 순서라 두 끝 모두 본다: 처음 손절 < low ≤ high < 최종 목표. 테스트 기대 문구를 바꿨다 |
| 4 | 손절 규칙의 가격 조건이 고정 가격이면 검사가 없음 (Claude) | 적합 | 손절 규칙의 가격·종가 조건은 `StopPrice` 만 받는다 (에픽: 손절 조건은 지금 손절 가격을 가리킨다). 테스트 1개 |
| 5 | `DaysSinceRule.rule` 의 이름을 보지 않음 (셋 모두) | 적합 | 참조 검사에 넣었다. 테스트 1개 |
| 6 | 자기 자신을 선행 규칙으로 가리켜도 통과 (agy) | 적합 | 참조 검사에 넣었다. 테스트 1개 |
| 7 | 올린 손절 가격을 검사하지 않음 (Claude) | 적합 | 처음 손절 < 올린 손절 < 최종 목표. 테스트 1개 (두 끝) |
| 8 | 진입에 범위 조건이 둘이면 첫 것만 봄 (agy) | 적합 | 진입 규칙의 범위 조건은 정확히 하나. 테스트 1개 (없음, 둘) |
| 9 | 플랜은 "고정 가격 진입도 받는다"인데 코드는 범위만 받음 (Claude, agy) | 적합 (기록) | 코드가 맞다: 본보기와 기본 안 모두 범위로 진입한다. 플랜의 그 줄을 이 항목으로 바로잡는다 |
| 10 | 본보기의 시가 손절이 `lte` 인데 예시 문장은 "그 아래" (Claude) | 부적합 | TRD 5장 옮김표가 "가격이 이하"로 정했다. 문서를 따른다 |
| 11 | 지역 변수 타입 표기 빠짐, `role: str` (셋 모두, Claude) | 적합 | 본보기와 테스트의 지역 변수에 타입, `rules_of` 와 테스트 도우미에 `Role` |
| 12 | `count_problems` 이름, 컴프리헨션 변수 `rule` 이 도우미 `rule` 과 겹침, `rules[2]` 위치로 고름 (Claude) | 적합 | `rule_count_problems`, 변수 `each`, 이름(ENTRY)으로 찾기 |
| 13 | `# fmt: skip` 으로 함수 길이를 피함 (Claude) | 적합 | 모두 지우고 포매터대로 두었다. 함수 길이 통과 |
| 14 | 빠진 테스트: 중복 이름, 같은 비중, 0 비중, +10% 경계, 최종 목표 둘 (셋 모두) | 적합 | 모두 더했다 (테스트 17 → 28개) |
| 15 | 기록에 전체 검사 결과가 없음 (Claude, Codex) | 부적합 | 리뷰 시점에 FEAT 2 를 적는 중이었다. 지금 기록에 있다 |

돌연변이 확인 (구현 파일을 스크래치패드에 복사 → 한 줄 바꿈 → 테스트 → `cp` 로 되돌리고 `cmp` 같음):

| 바꾼 줄 | 실패한 테스트 |
|---|---|
| 역할-행동 검사 끄기 | test_buying_outside_entry_and_add_is_refused, test_stop_loss_must_sell_everything_at_market |
| 손절 지정가 검사 끄기 | test_stop_loss_must_sell_everything_at_market |
| 손절 조건 고정가 검사 끄기 | test_stop_loss_conditions_must_follow_the_stop_price |
| 진입 위 끝 검사를 아래 끝으로 | test_entry_not_below_final_target_is_refused |
| 올린 손절 검사 끄기 | test_raised_stop_must_stay_between_the_stop_and_the_final_target |
| 조건 속 규칙 참조 빼기 | test_unknown_rule_in_a_condition_is_refused |
| 자기 참조 검사 끄기 | test_rule_pointing_at_itself_is_refused |
| `after <= before` → `<` | test_weights_that_shrink_or_stay_are_refused |
| 10% 경계 `>` → `>=` | test_entry_exactly_ten_percent_below_passes, ..._above_passes |
| 범위 둘 허용 | test_entry_without_exactly_one_range_is_refused |
| 중복 이름 허용 | test_duplicate_rule_names_are_refused |
| 뒤집힌 범위 허용 (모델) | test_reversed_price_range_cannot_be_made |

모두 되돌린 뒤 28 passed.

### 2026-12-15 12:13 after 1. 테스트·검사 통과

- backend: `uv run pytest` → 402 passed, ruff check → All checks passed!, format → 85 files already formatted, 함수 길이 통과.
- frontend: `npm test` → 99 passed, lint 통과, build → built, check:api → 같다.

### 2026-12-15 12:14 after 2. 커밋 · 푸시 · PR

커밋 700abc6. PR https://github.com/timonPark/krx-trade-scenario/pull/109

### 2026-12-15 12:47 after 4. 추가 작업 또는 머지

사용자가 화면 확인 방법을 물었고(화면 없음, 테스트 이름으로 확인하는 명령을 알림), "머지해주세요"라고 했다. 추가 의견 없음.

### 2026-12-15 12:47 after 5. 회고

제안:
1. FEAT 1 의 "테스트를 먼저 쓰고 실패를 확인"을 이번에 건너뛰었다 (모듈이 없어 당연히 실패한다고 보고 바로 구현했다). 리뷰 뒤 돌연변이로 검사마다 실패를 봤지만, 처음부터 검사마다 실패를 봤다면 리뷰가 찾은 구멍(역할-행동, 진입 위 끝) 가운데 일부를 먼저 찾았을 것이다. 다음 FEAT 부터 검사 하나마다 실패를 먼저 본다. 워크플로우 문서는 이미 그렇게 적혀 있으므로 고칠 것은 없다 (지키지 않은 쪽의 문제).
2. 리뷰 지시의 "특히 볼 것"에 "잘못된 전략을 통과시키는 경우"를 구체적으로 적은 것이 높은 지적을 끌어냈다. 검사 함수를 만드는 이슈에서는 같은 식으로 "무엇이 통과하면 안 되는가"를 적는다. 제안 없음 (지금 양식으로 된다).

### 2026-12-15 12:47 after 6. 최종 기록

결과: PR #109 를 squash 머지했다. `strategy/model.py`(전략·규칙·조건 13종·행동 7종)와 `strategy/validation.py`(반드시 갖는 것의 검사)가 생겼고, 셀트리온 본보기가 테스트 자료로 있다. 다음은 #102(조건 판정)와 #103(기본 안으로 전략 계산)이 이 모델을 쓴다.
