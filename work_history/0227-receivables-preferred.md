# #227 매출채권의 다른 계정과 우선주의 재무 찾기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/227 |
| 브랜치 | issue/227-receivables-preferred |
| 이슈 카테고리 | FIX |
| 시작 시간 | 2026-12-24 15:09 |
| 완료 시간 | |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/246 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-24 15:25 | PR 확인 대기 | |

## 이력

### 2026-12-24 15:09 before 1. 이슈 식별자 받기

#227 하나. 다른 세션이 #167 을 동시에 처리한다.

### 2026-12-24 15:09 before 2. 이슈 읽기

본문, 라벨(FIX), 마일스톤(M4), 에픽 #12 의 본문과 댓글을 읽었다. 막는 이슈 없음.

### 2026-12-24 15:09 before 3. 브랜치 · 작업 폴더 생성

`origin/main`(b297161)에서 `issue/227-receivables-preferred` 와 작업 폴더를 만들었다.

### 2026-12-24 15:09 before 4. 작업 폴더 준비

`.env` 복사, `uv sync`, `npm ci` 성공. `git status --short` 비어 있음. `.env` 에 `KRX_DART_KEY` 가 있다.

### 2026-12-24 15:10 before 5. 이슈 기록 생성 · 진행 표시

기록 파일을 만들고 #227 과 에픽 #12 를 프로젝트에서 In Progress 로 바꿨다.

### 2026-12-24 15:11 before 6. 브레인스토밍

- 되짚기: 회사가 매출채권을 다른 계정으로 내거나 종목이 우선주이면, DART 에 자료가 있는데도 받지 못해 살 수 있는 종목이 작성 불가가 된다. 재무 계산(`collect/financials.py`), 분기 고르기(`collect/stock_dart.py`), 회사 찾기(`collect/dart.py`), 판정(`strategy/conditions.py`), 과거 자료 파일(`backtest/store.py`), 화면 표(`financeView.ts`)를 건드린다.
- 만들 것(내놓는 것): 다른 계정까지 찾은 매출채권, 우선주의 재무와 공시 (#168 이 쓴다). 확인 못 함의 이유 `receivables_account_changed`
- 만들지 않을 것: 금융업·12월 결산이 아닌 회사 가려내기(#168), 매출액의 다른 계정, 과거 자료 다시 모으기, 이유의 화면 문구(#168)
- 완료 기준과 확인 수단: 이슈의 열 가지 그대로. 앞의 여덟은 가짜 DART 서버와 화면 테스트, 실제 조회는 `.env` 의 DART 키(있음), 문서는 읽어서 확인한다.
- 구현 방법 (구현 쪽이 정함):
  - 분기 재무가 매출채권을 계정마다 함께 들고 있고, 두 분기를 아는 `quarter_reports` 가 쓸 계정을 고른다. 이 함수는 앱과 과거 자료 다시 돌리기가 함께 쓰므로 규칙이 한 곳에만 있다. 버린 안: 판정 함수에서 고르기 (화면과 판정의 금액이 달라질 수 있다).
  - 직전 분기의 매출채권은 고른 계정이 있으면 그것, 없으면 그 분기에서 차례가 앞선 계정이다. 판정에는 쓰지 않는다.
  - API 는 계정 ID 대신 "기타채권이 섞였는가"만 준다. 화면은 이름만 바꾸면 된다.
  - 분기마다 섞임이 다르면 "매출채권"과 "매출채권(기타채권 포함)" 두 줄로 나눠 보이고, 다른 줄에 금액이 있는 칸은 "-" 다. 한 이름 아래 다른 뜻의 금액을 두지 않기 위해서다.
  - 받은 값이 모자라면 지금처럼 그 이유가 먼저고, 값이 다 있는데 계정이 다를 때 `receivables_account_changed` 다.
- 화면 흐름: 종목코드를 넣고 "자료 보기" → 재무 표의 매출채권 칸에 금액이 보인다. 우선주는 재무와 공시가 보이는데 "받지 못한 자료"에 "종목 이름: DART 에 없는 종목입니다"가 함께 남아 어색하다. 이름은 지금 동작 그대로 두라고 이슈와 사용자의 시작 지시에 있어 그대로 두고, PR 확인에서 알린다.
- 여쭐 것: 없음. 결정 기록: 쓰지 않음 (되돌리기 쉽다).
- 이슈 카테고리: FIX. 있는 자료를 찾지 못하는 잘못이고 테스트로 재현된다.

### 2026-12-24 15:11 before 7. 이슈 카테고리 확정

FIX. 이슈의 라벨과 같다.

### 2026-12-24 15:11 before 8. 과거 기록 확인

0067-financials-disclosures.md (수집 코드를 만듦), 0115-backtest-collect.md 와 0116-history-replay.md (과거 자료 파일과 다시 돌리기), 0117-backtest-report.md (매출채권이 비는 것을 처음 적음), 0162-dart-exceptions.md (계정의 차례와 우선주 규칙을 확인함).

### 2026-12-24 15:11 before 9. 플랜 작성

1. 버그 재현: 네 계정, 두 분기의 계정 고르기, 우선주(숫자·영문자), 옛 파일 읽기, 판정 이유, 화면 이름의 테스트를 쓴다 → 확인: 고치기 전에 이슈의 증상으로 실패
2. 매출채권: 분기 재무가 계정마다 금액을 들고, `quarter_reports` 가 계정을 고르고, 판정이 계정을 견준다 → 확인: 1의 재무·판정 테스트 통과
3. 우선주: 공시를 내는 회사 찾기를 앱과 모으기가 함께 쓴다 → 확인: 1의 우선주 테스트 통과, 이름은 그대로
4. 과거 자료 파일에 계정을 적고, 없는 옛 줄은 첫째 계정으로 읽는다 → 확인: 저장 테스트, 원래 폴더의 자료를 읽기만 해서 견줌
5. API 와 화면의 이름 → 확인: `npm run gen:api`, 화면 테스트, 캡처
6. 문서(`docs/dart-api.md` 4절, TRD 5·11장) → 확인: "지금 코드는 찾지 않는다"가 남지 않음
7. 전체 검사, 실제 DART 조회(009150, 005935), 리뷰

플랜 판단: 적절 (기준 열 가지를 1~7단계가 맡고, 빼도 되는 단계가 없다)

### 2026-12-24 15:13 FIX 1. 버그 재현

테스트로 재현했다. 고치기 전 `uv run pytest` 네 파일: 12 failed, 96 passed, 4 errors. 화면 테스트 2 failed.

- `test_stock_dart.py::test_receivables_are_found_under_each_of_the_four_accounts`: 둘째~넷째 계정이면 매출채권이 비고 `not_in_report`. 첫째 계정은 새로 더할 "기타채권 포함" 값이 없어 실패
- `test_stock_dart.py::test_a_preferred_stock_takes_the_common_stocks_financials_and_disclosures[068275, 06827K]`: 재무와 공시가 없고 `not_in_dart`
- `test_backtest_collect.py::test_a_preferred_stock_is_collected_from_the_common_stocks_company`: 우선주의 `financials.json` 이 없음 (FileNotFoundError)
- `test_strategy_conditions.py` 의 새 테스트 둘과 `test_backtest_store.py`(파일 전체가 열리지 않아 errors): 분기 재무에 계정을 담을 자리가 없음 (TypeError)
- `App.test.tsx`: "매출채권(기타채권 포함)" 글자를 찾지 못함, 뜻이 다른 금액이 "매출채권" 한 줄에 섞임
- 고치기 전에도 통과한 새 테스트: 우선주의 이름을 채우지 않음, 보통주도 없으면 `not_in_dart` (지금 동작을 지키는 테스트)

### 2026-12-24 15:15 FIX 2. 코드 수정

- 원인: 매출채권을 계정 하나로만 찾았고, 우선주의 코드로만 DART 회사 목록을 찾았다.
- 매출채권: 분기 재무(`QuarterFigures`)가 있는 계정을 모두 담고(`receivables_by_account`), `quarter_reports` 가 최근 분기와 전년 같은 분기에 함께 있는 계정으로 맞춘다. 앱과 과거 자료 다시 돌리기가 같은 함수를 쓴다. 판정은 두 분기의 계정이 다르면 확인 못 함(`receivables_account_changed`)이다.
- 우선주: `filing_corp_of` 를 종목 자료와 모으기가 함께 쓴다. 종목 이름은 `corp_of` 그대로다.
- 과거 자료 파일: `receivables_by_account` 를 더해 쓰고, 없는 옛 줄은 첫째 계정으로 읽는다.
- API 에 `receivables_include_others` 를 더하고 화면의 이름을 가른다. 과거 자료 검증 보고서에서 새 이유가 코드로 보이지 않게 문구 하나를 더했다.
- 문서: `docs/dart-api.md` 4절, TRD 5장(조건 표)과 11장.
- 구현 뒤 바뀐 파일의 테스트: 백엔드 일곱 파일 162 passed, `App.test.tsx` 84 passed. 그 뒤 직전 분기와 계정이 여럿 겹칠 때의 테스트를 하나 더했다.

### 2026-12-24 15:16 FIX 3. 테스트·검사 통과

- 백엔드 `uv run pytest -n 8`: 781 passed, 건너뜀 0. `ruff check`, `ruff format --check`, 함수 길이 통과
- 화면 `npm test`: 125 passed, 건너뜀 0. lint, build, check:api 통과
- `issue-graph.test.sh`: 통과 41, 실패 0. CLAUDE.md 192줄

### 2026-12-24 15:17 FIX 4. 실제 확인

확인용 저장소 `krx_trade_scenario_227` 과 시험 계정으로 앱을 띄워 진짜 DART 로 "종목 자료"를 조회했다. 토스 키는 넣지 않아 현재가와 일봉은 비었고, 이 이슈와 관계없다. 끝나고 서버를 끄고 저장소를 지웠다.

- 009150: 매출채권(기타채권 포함) 23,569억 · 23,061억 · 19,098억. DART 원본 줄 "매출채권및기타채권" 2,356,871,728,011원과 같다.
- 005935: 재무 세 분기와 공시 146건. 매출채권 1,060,974억은 삼성전자(005930) 원본 줄 "매출채권" 106,097,351,000,000원과 같다.
- 00680K(영문자 우선주): 미래에셋증권의 재무와 공시 303건. 105560(KB금융)과 함께 금융업이라 매출채권은 `not_in_report` 그대로다 (명령으로 확인).
- 옛 과거 자료: 원래 폴더의 906종목 20,493분기를 읽기만 했다. 매출채권이 있는 1,975분기가 모두 첫째 계정이고, 파일의 값과 어긋난 것은 0건이다.
- 두 줄로 나뉘는 화면: 실제 응답에서 전년 분기의 표시만 바꿔 390px 너비로 보았다. 페이지 오류 0건.
- 범위 밖에서 찾은 것: 390px 너비에서 "종목 자료" 화면이 옆으로 넘친다. 짧은 이름이어도 485px 이고, 이번 이름이면 519px 다. 고치지 않고 PR 확인에서 알린다.
- 캡처: `captures/227-009150.png`, `227-005935.png`, `227-005935-top.png`, `227-mixed-390.png`

### 2026-12-24 15:22 FIX 5. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | claude-opus-5-6 (새 서브에이전트) | 72초 |
| Codex | gpt-6-astra | 34초 |
| agy | Gemini Neon (Medium) | 234초 |

agy 실행 앞뒤의 `git status` 와 변경 내용이 같다.

### 2026-12-24 15:22 FIX 6. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합·범위 밖인 이유 |
|---|---|---|---|---|
| agy | conditions.py:244 | 전년 같은 분기와 견주는 조건에 매출채권을 쓰면 계정이 달라도 견준다 | 적합 | `FinancialItem` 에 receivables 가 있다. 지금 쓰는 전략은 없지만, 계정이 섞일 수 있게 된 것은 이번 변경이다 |
| Claude | report.py:77 | "계정"은 용어집에서 로그인하는 단위다 | 적합 | GLOSSARY 83줄. "항목"으로 바꾼다 |
| Claude | test_backtest_report.py | 새 문구의 테스트가 없다 | 적합 | 문구를 지워도 실패하는 테스트가 없다 |
| Codex | financeView.ts:68 | 새 배열이 읽기 전용이 아니다 | 적합 | 코드 규칙 9 |
| agy | test_stock_dart.py:384 | 앞선 계정의 금액이 빈 경우의 테스트가 없다 | 적합 | 이슈의 "처음 값이 있는 계정" |
| Claude | stock_dart.py:60, financials.py:94 | 계정의 기본값이 None 이라, 금액만 있고 계정이 없는 두 분기를 견준다 | 부적합 | 앱과 과거 자료에서 재무를 만드는 세 곳(`to_report`, `quarter_figures`, `to_filed_report`)이 모두 계정을 채운다. 기본값은 테스트만 쓴다 |
| agy | financials.py:257 | 계정의 차례가 dict 의 순서에 기댄다 | 부적합 | `receivables_in` 이 차례대로 담고 JSON 도 순서를 지킨다. 필드의 주석에 적혀 있다 |
| agy | dart.py:147 | 끝자리가 0 이면 같은 코드를 두 번 찾는다 | 부적합 | 메모리의 표를 한 번 더 볼 뿐 결과가 같다 |

### 2026-12-24 15:24 FIX 7. 반영

적합 다섯 건을 고쳤다. `judge_vs_year_ago` 도 매출채권의 계정이 다르면 확인 못 함이고, 보고서 문구는 "두 분기의 매출채권 항목이 달라 견줄 수 없음"이다.

더한 테스트는 지키는 줄을 잠시 바꿔 실패를 보고 복사본으로 되돌렸다 (같은지 확인함).
- `test_receivables_against_a_year_ago_need_the_same_account`: 결과가 확인 못 함이 아니라 충족
- `test_a_changed_receivables_account_is_said_in_words`: 코드 `receivables_account_changed` 가 그대로 나옴
- `test_an_account_without_an_amount_is_passed_over`: 처음 쓴 모양은 구현을 망가뜨려도 통과했다. 전년에도 첫째 계정이 있게 고친 뒤 실패하는 것을 보았다 (빈 금액이 0 으로 들어감)

### 2026-12-24 15:24 after 1. 테스트·검사 통과

- 백엔드 785 passed, 건너뜀 0. ruff, 함수 길이 통과. 화면 125 passed, 건너뜀 0. lint, build, check:api 통과. issue-graph 통과 41, 실패 0. CLAUDE.md 192줄
- 실제 확인 다시: 반영은 DART 를 부르거나 응답을 다루는 곳을 바꾸지 않았지만 009150 과 005935 를 다시 조회해 같은 금액을 받았다.
- 내놓는 것: 네 계정으로 찾은 매출채권, 우선주의 재무와 공시, `receivables_account_changed` 가 모두 있다. 옛 이름 없음. 규칙 문서는 고치지 않았다.
- 결과물: 캡처 네 장을 보았고, 반영 뒤 화면은 타입만 바뀌었다. 페이지 오류 0건.

### 2026-12-24 15:25 after 2. 커밋 · 푸시 · PR

https://github.com/timonPark/krx-trade-scenario/pull/246
마이그레이션과 결정 기록은 없다. 푸시할 때 `origin/main` 에 새 커밋이 없었다.
