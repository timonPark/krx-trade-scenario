# #106 사도 되는 종목 판정

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/106 |
| 브랜치 | issue/106-eligibility |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-15 16:15 |
| 완료 시간 | |
| PR | |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|

## 이력

### 2026-12-15 16:15 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #106 (마일스톤 M3, 라벨 FEAT, 에픽 #11). 막는 이슈 #102·#104 CLOSED. 원래 브랜치 main. issue/106-eligibility 를 만들고 in-progress 로 표시했다.

### 2026-12-15 16:15 before 6~9. 브레인스토밍 · 카테고리 · 과거 기록 · 플랜

- 정한 것 (구현 쪽, Claude):
  - `strategy/eligibility.py` 의 `judge_eligibility(data: JudgingData) -> Eligibility`. 판정 자료를 그대로 받아 2·3·4번은 조건 판정(`judge_condition`)을 그대로 부른다 (같은 기준을 두 곳에서 계산하지 않는다).
  - 기준마다 통과·불통과·확인 못 함과 이유. 하나라도 통과가 아니면 사면 안 되는 종목.
  - 2번 실적 = "영업이익(단독) ≥ 1원"(0 초과) 그리고 "전년 같은 분기 이상" 두 조건.
  - 5번 공시: 끝난 일봉의 마지막 20일 가운데 첫날부터 오늘까지 접수된 공시의 제목에 세 낱말 가운데 하나.
- 카테고리 FEAT. 과거 기록 #102·#104.
- 플랜: 테스트(기준 다섯의 통과·불통과·확인 못 함, 모두 통과) → 실패 확인 → 구현 → 리뷰·돌연변이.

### 2026-12-15 16:16 FEAT 1. TDD

- 테스트 9개를 먼저 썼고 뼈대로 9 failed 를 봤다.
- 구현: `strategy/eligibility.py` — `judge_eligibility`, 기준 다섯(`trend`, `earnings`, `cash_conversion`, `foreign_selling`, `new_shares`). 2·3·4번은 `judge_condition` 을 그대로 부른다.
- 결과: 9 passed (조건 판정과 함께 46 passed). ruff·format·함수 길이 통과.
