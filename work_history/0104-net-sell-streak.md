# #104 외국인·기관 순매도 연속 조건

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/104 |
| 브랜치 | issue/104-net-sell-streak |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-15 16:10 |
| 완료 시간 | 2026-12-15 16:10 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/118 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-15 15:53 | after 3. PR 확인 대기 | 2026-12-15 16:10 |

## 이력

### 2026-12-15 16:10 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #104 (마일스톤 M3, 라벨 FEAT, 에픽 #11). 막는 이슈 #102 CLOSED, #101 OPEN(관찰 중). 사용자와 정한 대로 #101 을 기다리지 않고 진행한다: #101 이 정할 것은 "판정에 쓸 날의 규칙" 하나이므로, 그것을 바꿀 수 있는 한 곳(상수)으로 두고 가장 안전한 기준으로 만든다. #101 의 결과가 나오면 그 값과 문서만 맞춘다. 원래 브랜치 main. issue/104-net-sell-streak 를 만들고 in-progress 로 표시했다.

### 2026-12-15 15:44 before 6~9. 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

- 정한 것 (구현 쪽, Claude):
  - 판정에 쓸 날: 오늘 앞의 날짜 줄만 쓴다 (오늘 날짜 줄은 장중 잠정치일 수 있어 세지 않는다). 2026-12-15 12:00 관찰에서 장중에는 오늘 줄이 없고 전날 줄은 일별시세 거래량과 같았다. 이 기준은 `strategy/conditions.py` 의 한 함수(`flows_for_judging`)에만 있고, #101 의 결과로 바꾼다.
  - 최근 N 줄 = 판정에 쓸 줄을 날짜순으로 놓고 마지막 N 개. 네이버는 거래일만 주므로 거래일 연속이다.
  - 0 은 순매도가 아니다 (불충족).
  - `docs/naver-api.md` 5절에 "판정에 쓸 날(임시, #101 에서 확정)"을 적는다.
- 카테고리 FEAT. 과거 기록 #102 (조건 판정의 확인 못 함 이유 방식).
- 플랜: 테스트(외국인·기관, 0·양수, 오늘 줄 제외, Missing, 줄 부족) → 실패 확인 → 구현 → 리뷰·돌연변이.

### 2026-12-15 15:45 FEAT 1. TDD

- 테스트 6개를 먼저 썼고 6 failed 를 봤다 (확인 못 함 "judged_in_104" 를 돌려주던 자리).
- 구현: `flows_for_judging`(오늘 앞의 줄만, 날짜순), `judge_net_sell_streak`(최근 N 줄 모두 음수). Missing → 확인 못 함, 줄 부족 → too_few_flows.
- `docs/naver-api.md` 5절에 "판정에 쓸 날(임시)"을 적었다.
- 결과: 조건·규칙 판정 테스트 62 passed. ruff·함수 길이 통과.

### 2026-12-15 15:48 FEAT 2. 테스트·검사 통과

- backend: `uv run pytest` → 482 passed, ruff check·format(91 files), 함수 길이 통과.
- frontend: `npm test` → 99 passed, lint 통과, build → built, check:api → 같다.
- 바로잡기: 머리말의 시작 시간 16:10 은 내가 손으로 잘못 적은 값이다. 실제 시작은 15:44 무렵이다 (이력의 시각이 명령으로 얻은 값).

### 2026-12-15 15:49 FEAT 3·4. 코드 리뷰 · 리뷰 검증 · 반영

세 도구(Claude 서브에이전트, Codex, agy) 모두 마쳤다.

| # | 지적 (도구) | 판정 | 확인한 것 · 반영 |
|---|---|---|---|
| 1 | 수급 날짜를 일봉 날짜와 맞춰 보지 않아, 최근 날이 오래됐거나 중간 날이 빠져도 남은 줄로 판정 (셋 모두, 높음) | 적합 | `collect/naver.py` 가 이 확인을 M3 에 넘겨 두었다. 판정할 거래일을 끝난 일봉의 마지막 N 일로 정하고, 그날마다 수급 줄이 없으면 확인 못 함("flows_missing_day"). 테스트 2개 |
| 2 | 전 거래일 줄도 잠정치일 수 있다는 12-14 08:33 관찰과 어긋남 (Claude 중간, agy 높음) | 적합 (문서) · 코드는 #101 로 | 근거가 서로 어긋난다: 12-15 에 일별시세 경로도 12-11 거래량을 408,809 로 줘서, 08:33 관찰이 견준 584,152 의 출처부터 의심스럽다. 지금 바꾸면(가장 최근 줄도 빼기) 매수 막기가 하루 늦어지는 반대 위험도 있다. `docs/naver-api.md` 에 두 관찰과 의문을 적고, 판정에 쓸 날을 바꿀 곳을 `judging_days` 하나로 모았다. #101 관찰(12-16 13:00)로 확정한다 |
| 3 | 예시 7번 "외국인 3거래일 연속 순매도" 줄의 규칙 판정 테스트가 없음 (Claude) | 적합 | `judge_rules` 로 알림이 나오고 주문은 없는 테스트를 더했다 |
| 4 | 기록에 전체 검사 결과 없음, 시각이 앞뒤 안 맞음 (Claude, agy) | 적합 | FEAT 2 를 적었고, 머리말 시작 시간이 손으로 잘못 적은 값임을 바로잡았다 |
| 5 | `net_of` 의 investor 타입, docstring, Missing 하위 항목 기준 (Claude, agy) | 적합 | Literal, docstring, `flows.` 하위 항목도 본다 |
| 6 | 빠진 테스트: 오늘 줄을 빼면 모자라는 경우, 뒤 날짜 줄, days=1, Missing 과 값이 함께 (Claude, agy) | 적합 | 모두 더했다 |
| 7 | 테스트 도우미 이름 `flows` (Claude) | 적합 | `flow_rows` |

돌연변이 확인 (복사 → 한 줄 바꿈 → 테스트 → `cp` 되돌림 → `cmp` 같음):

| 바꾼 것 | 실패한 테스트 |
|---|---|
| 빠진 날 무시 | 4개 (test_flows_that_stop_early_or_skip_a_day_are_unknown 등) |
| 0 을 순매도로 | test_a_zero_or_buying_day_breaks_the_streak, test_institutions_are_judged_the_same_way |
| 기관도 외국인 값 | test_institutions_are_judged_the_same_way |
| Missing 무시 | test_missing_or_too_few_flows_give_unknown |
| 오늘을 판정일에 넣기 | 8개 |
| (처음) 수급 줄에서 오늘을 빼는 줄 지우기 | 실패 없음: 판정일을 일봉에서 가져와 그 줄이 아무 일도 하지 않았다. 그 줄을 없애고 판정일을 정하는 `judging_days` 하나로 모은 뒤, 거기에 오늘을 넣는 돌연변이로 8 failed 를 봤다 |

모두 되돌린 뒤 66 passed.

### 2026-12-15 15:52 after 1. 테스트·검사 통과

- backend: `uv run pytest` → 486 passed, ruff check·format(91 files), 함수 길이 통과.
- frontend: `npm test` → 99 passed, lint 통과, build → built, check:api → 같다.

### 2026-12-15 15:53 after 2. 커밋 · 푸시 · PR

PR https://github.com/timonPark/krx-trade-scenario/pull/118

### 2026-12-15 16:10 after 4. 추가 작업 또는 머지

사용자가 "머지해주세요"라고 했다. 추가 의견 없음.

### 2026-12-15 16:10 after 5. 회고

제안: 등록 때 "막는 이슈"를 걸면서, 막는 것이 일부(이번에는 값 하나)뿐인 경우에도 이슈 전체를 막아 두었다. 그 탓에 #101 관찰을 이유로 M3 전체가 하루 멈출 뻔했다 (사용자 지적). 등록 문서(registration.md)의 "막는 이슈를 정한다"에 "조사 결과가 값 하나만 바꾸면 막지 말고, 그 값을 바꿀 곳을 한 곳에 두고 안전한 기본값으로 먼저 만든다"를 더하자.

### 2026-12-15 16:10 after 6. 최종 기록

결과: PR #118 을 squash 머지했다. 순매도 연속 조건이 판정된다. 판정에 쓸 날은 `judging_days` 에서 #101 결과로 확정한다.
