# #106 사도 되는 종목 판정

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/106 |
| 브랜치 | issue/106-eligibility |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-15 16:15 |
| 완료 시간 | 2026-12-15 16:29 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/119 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-15 16:24 | after 3. PR 확인 대기 | 2026-12-15 16:29 |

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

### 2026-12-15 16:19 FEAT 2. 테스트·검사 통과

- backend: `uv run pytest` → 495 passed, ruff check·format(93 files), 함수 길이 통과.
- frontend: `npm test` → 99 passed, lint 통과, build → built, check:api → 같다.

### 2026-12-15 16:21 FEAT 3·4. 코드 리뷰 · 리뷰 검증 · 반영

세 도구(Claude 서브에이전트, Codex, agy) 모두 마쳤다.

| # | 지적 (도구) | 판정 | 확인한 것 · 반영 |
|---|---|---|---|
| 1 | "유무상증자결정" 공시가 "유상증자결정" 과 글자가 달라 통과 (Claude) | 적합 | 기준의 이유(새 주식이 나오면 눌린다)에 해당한다. 낱말에 더하고 기본 안 2.1 의 5번도 고쳤다. 테스트 1개 |
| 2 | 필요한 일봉을 140개로 잡아 판정할 수 있는 120~139개 종목을 막음 (Codex 중간, Claude·agy 낮음) | 적합 | 이슈 본문의 140 은 내가 120 + 20 으로 잘못 센 값이다. 120일 평균 120개, 20거래일 전 60일 평균 80개 → 120. 코드와 이슈 본문을 고쳤다. 테스트(119 확인 못 함, 120 판정, 오늘 봉이 섞이면 119) |
| 3 | 추세의 세 비교 가운데 하나만 어긋나는 테스트가 없음 (셋 모두) | 적합 | 하나씩만 깨는 자료 셋(어제 급락, 60일 < 120일, 60일 평균만 내림)을 손으로 계산해 만들었다 |
| 4 | 실적이 양수지만 전년보다 작은 경우, 전년 분기만 없는 경우가 없음 (Claude, agy) | 적합 | 테스트 더함 |
| 5 | 일봉 Missing 인데 옛 일봉이 있으면 통과할 수 있음 (agy) | 적합 | `candles_unknown` 이 daily Missing 을 먼저 본다. 테스트 1개 |
| 6 | 불통과일 때 최종 eligible 을 보지 않음 (Codex, agy) | 적합 | 기준마다 불통과 → eligible 거짓 테스트 |
| 7 | 공시 경계(19개 일봉, 오늘 뒤 접수, 관계없는 공시), 확인 못 함 이유(재무·공시) 테스트 (셋 모두) | 적합 | 더함 |
| 8 | 닿지 않는 None 분기, 쓰지 않는 일반화(met_means), 같은 이름 Outcome, 명사 함수 이름 (Claude, Codex, agy) | 적합 | 분기 제거, `fail_when_met`, `CriterionOutcome`, `judge_*` |
| 9 | "0 보다 크다"를 1원 이상으로 쓴 이유 기록 (Claude) | 적합 | docstring 에 적었다 |
| 10 | GLOSSARY 에 "사도 되는 종목" 없음 (Claude) | 적합 | 더함 |

돌연변이 확인 (복사 → 한 줄 바꿈 → 테스트 → `cp` 되돌림 → `cmp` 같음): 기울기 빼기, 어제 종가 비교 빼기, 60>120 빼기, 140개 요구, 유무상증자 빼기, 오늘 뒤 공시 세기, 전년 비교 빼기, 일봉 Missing 무시, 불통과를 통과로 집계 — 아홉 모두 해당 테스트가 실패했다. 되돌린 뒤 14 passed.

### 2026-12-15 16:24 after 1. 테스트·검사 통과

- backend: `uv run pytest` → 500 passed, ruff check·format(93 files), 함수 길이 통과.
- frontend: `npm test` → 99 passed, lint 통과, build → built, check:api → 같다.

### 2026-12-15 16:24 after 2. 커밋 · 푸시 · PR

PR https://github.com/timonPark/krx-trade-scenario/pull/119

### 2026-12-15 16:29 after 4. 추가 작업 또는 머지

사용자가 화면으로 볼 수 있는지 묻고(없음, M4 부터), "머지해주세요"라고 했다. 추가 의견 없음.

### 2026-12-15 16:29 after 5. 회고

제안 없음. 이슈 본문의 숫자(일봉 140개)를 내가 잘못 세어 적은 것을 리뷰가 찾았다. 등록 때 숫자를 계산으로 다시 확인하는 것은 이미 "초안 점검"의 일이다.

### 2026-12-15 16:29 after 6. 최종 기록

결과: PR #119 를 squash 머지했다. `strategy/eligibility.py` 에 사도 되는 종목 판정이 생겼다. M4 작성기와 M3.5 의 하루씩 다시 돌리기(#116)가 쓴다.
