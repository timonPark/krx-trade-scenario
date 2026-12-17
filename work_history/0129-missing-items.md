# #129 받지 못한 항목의 이름과 찾는 법을 한 곳으로

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/129 |
| 브랜치 | issue/129-missing-items |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-17 13:22 |
| 완료 시간 | 2026-12-17 13:34 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/132 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-17 13:33 | after 3. PR 확인 대기 | 2026-12-17 13:34 |

## 이력

### 2026-12-17 13:22 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #129 (마일스톤 M3.5, 라벨 REFACTOR, 에픽 #128). 막는 이슈 없음. 사용자가 구조 점검 후보 가운데 적절한 것만 이슈로 등록하고 바로 진행하라고 했다. 원래 브랜치 main (깨끗함, 추적하지 않는 backend/.cache 만 있음). main 최신에서 issue/129-missing-items 를 만들었다.

### 2026-12-17 13:22 before 6~9. 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

- 되짚기: 받지 못한 항목의 이름을 만드는 곳(collect/stock.py, collect/stock_dart.py)과 찾는 곳(strategy/conditions.py, strategy/eligibility.py)이 글자를 따로 쓴다. 이름은 collect/missing.py 의 상수·함수로 만들고, 찾기는 reason_for(목록 순서로 항목 자체나 아래 항목)·exact_reason(정확히 같은 이름) 둘로 모은다. #116 이 과거 자료에서 Missing 을 만들 때 같은 이름을 쓰게 하려는 것이다.
- 어긋남: daily·disclosures 는 지금 정확 비교로 있는지 보고 앞부분 비교로 이유를 찾는다. 이 두 항목에는 아래 항목이 없어 reason_for 하나로 바꿔도 결과가 같다. 재무는 아래 항목까지 찾으면 다른 값의 이유가 나오므로 exact_reason 을 쓴다.
- 여쭐 것 없음.
- 구현 방법: 상수(PRICE, DAILY, FLOWS, NAME, DART, FINANCIALS, DISCLOSURES)와 financial_item(분기, 값=None). reason_for 는 Missing 을 돌려주고, 판정은 unknown_with_reason 이 "<항목>:<이유>" 글자를 만든다. 지표 이름(ma120 등)은 Indicators 의 칸 이름에서 오므로 그대로 둔다. 버린 대안: Literal 타입으로 이름을 묶기 (financials.<분기>.<값> 처럼 만들어지는 이름이 있어 함수가 필요하다).
- 만들 것: 위 상수·함수, 테스트. 만들지 않을 것: 분기 고르기(#130), 판정 자료 나누기(#131), 화면 문구.
- 완료 기준: 이슈의 완료 기준 넷 (reason_for·exact_reason 테스트, strategy/ 에 .item 직접 비교 없음, collect/ 에 글자 직접 쓰기 없음, 검사 통과·기대값 변경 없음).
- 카테고리: REFACTOR (동작은 같고 모양만 바뀐다).
- 과거 기록: 겹치는 REFACTOR 기록 없음. Missing 을 만든 #65·#67 기록이 이름 규칙의 출처다.
- 플랜:
  1. 지금 테스트 통과 확인 → 확인: uv run pytest
  2. reason_for·exact_reason 테스트 먼저 → 확인: 실패를 본다
  3. collect/missing.py 에 상수·함수 → 확인: 새 테스트 통과
  4. collect/ 두 파일과 strategy/ 두 파일을 바꾼다 → 확인: grep 두 개가 비고, 기존 테스트 기대값 변경 없이 통과
  5. 실행과 검사 전부 → 확인: 명령 출력

### 2026-12-17 13:27 REFACTOR 1~2. 리팩토링 · 테스트·검사 통과

- 시작 전: #101 after 1 에서 같은 코드로 pytest 573 passed.
- 새 테스트 tests/test_collect_missing.py 7개를 먼저 써서 import 실패를 본 뒤 collect/missing.py 에 상수(PRICE, DAILY, FLOWS, NAME, DART, FINANCIALS, DISCLOSURES), financial_item, reason_for, exact_reason 을 더했다.
- collect/stock.py, collect/stock_dart.py 는 상수와 financial_item 으로 이름을 만든다. strategy/conditions.py, strategy/eligibility.py 는 reason_for·exact_reason 으로만 찾는다 (unknown_of 로 "<항목>:<이유>" 를 만든다).
- 검사: pytest 580 passed (기존 573 + 새 7, 기존 테스트 변경 없음), ruff check·format 통과, 함수 길이 통과. 프론트 테스트 99 passed, lint·build·check:api 통과.
- grep "\.item ==\|\.item\.startswith" strategy/ → 없음. collect/stock.py·stock_dart.py 의 Missing("…") 글자 → 없음 (설명문 한 곳만).

### 2026-12-17 13:33 REFACTOR 3~5. 코드 리뷰 · 리뷰 검증 · 반영

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | 서브에이전트 (Opus 5.5) | 약 52초 |
| Codex | gpt-6-astra | 37초 |
| agy | Gemini 4 Neon (Medium) | 88초 (앞뒤 git status 같음) |

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Codex | strategy/conditions.py:137 외 4곳 | daily·disclosures 가 있는지 보는 곳이 정확 비교에서 아래 항목까지 보는 비교로 바뀌어, `daily.part` 만 있는 입력의 결과가 달라진다 | 적합 | 지금 그런 이름을 만드는 곳은 없지만 이슈는 "동작 그대로"다. 있는지는 exact_reason, 이유는 지금처럼 unknown_with_reason 으로 되돌렸다. 테스트 test_only_an_item_below_daily_does_not_count_as_daily_missing 을 더하고, 137줄을 reason_for 로 바꾸면 `daily.part:unreachable` 로 실패하는 것을 본 뒤 복사본으로 되돌렸다 (cmp 같음) |
| Claude, agy | collect/missing.py:27 | financial_item 매개변수 이름이 이슈의 quarter_label 과 다르다 | 적합 | quarter_label 로 바꿨다 |
| Claude | collect/missing.py:30 | `if value` 는 빈 글자를 값 없음으로 본다 | 적합 | `if value is not None` 으로 바꿨다 |
| Claude | collect/missing.py:33 | is_at_or_below 의 매개변수 이름이 헷갈린다 | 적합 | missing_item, wanted 로 바꿨다 |
| Claude | strategy/conditions.py:137 외 | 찾고 나서 unknown_with_reason 이 다시 찾는다 | 부적합 | Codex 지적을 반영하며 "있는지는 정확 비교, 이유는 아래 항목까지"라는 지금 동작을 그대로 옮긴 것이다. 한 번으로 줄이면 그 동작이 바뀐다 |
| Claude | tests/test_collect_missing.py:24 | 판정 쪽에서 daily·disclosures 이유 글자를 고정하는 테스트가 없다 | 부적합 | 이미 있다: test_strategy_conditions.py 253·297·348줄, test_strategy_eligibility.py 199줄 |

반영 뒤 검사: pytest 581 passed, ruff check·format·함수 길이 통과, 프론트 99 passed·lint·build·check:api 통과.

### 2026-12-17 13:33 after 1~2. 테스트·검사 통과 · 커밋 · 푸시 · PR

검사는 반영 뒤 결과와 같다 (pytest 581 passed, 나머지 통과). PR https://github.com/timonPark/krx-trade-scenario/pull/132 . 화면 변경 없음.

### 2026-12-17 13:34 after 3~4. PR 확인 · 머지

사용자가 머지하라고 했다. 추가 의견 없음.

### 2026-12-17 13:34 after 5. 회고

1. 이슈: 동작을 바꾸지 않는 정리 이슈는 바꿀 함수마다 지금의 동작(비교 방식, 순서)을 초안에 적는다
   - 겪은 일: 처음 초안은 reason_for 하나로 모두 바꾸게 적었고, 처음 보는 눈과 Codex 리뷰가 이것이 일부 결과를 바꾼다고 두 번 잡았다 (REFACTOR 3~5 이력).
   - 고칠 곳: docs/issue-workflow/registration.md 초안 점검에 "REFACTOR 이슈는 바꿀 함수마다 지금의 동작을 확인해 적는다"를 더한다.
2. 도구: 푸시 직후 gh pr merge 가 조용히 실패했다
   - 겪은 일: 기록 커밋을 푸시하고 바로 머지하자 출력 없이 PR 이 열린 채였고, 다시 부르니 머지됐다.
   - 고칠 곳: docs/issue-workflow/README.md after 4단계에 "머지 뒤 `gh pr view --json state` 가 MERGED 인지 확인하고, 아니면 한 번 더 부른다"를 더한다.

### 2026-12-17 13:34 after 6. 최종 기록

결과: PR #132 를 squash 머지했다. 받지 못한 항목의 이름은 collect/missing.py 의 상수·financial_item 으로 만들고, 판정은 reason_for·exact_reason 으로만 찾는다. 동작 변경 없음.
