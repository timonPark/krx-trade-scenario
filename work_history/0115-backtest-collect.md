# #115 5년치 과거 자료 모으기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/115 |
| 브랜치 | issue/115-backtest-collect |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-16 14:14 |
| 완료 시간 | 2026-12-16 15:05 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/126 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-16 14:45 | after 3. PR 확인 대기 | 2026-12-16 15:04 |

## 이력

### 2026-12-16 14:14 before 1. 이슈 식별자 받기

115번 (사용자가 "네 진행하세요").

### 2026-12-16 14:14 before 2. 이슈 읽기

라벨 FEAT, 마일스톤 M3.5, 부모 #113. 막는 이슈 #114 는 CLOSED.

### 2026-12-16 14:14 before 3. 브랜치 생성

원래 브랜치 main. main 최신에서 issue/115-backtest-collect.

### 2026-12-16 14:14 before 4. 체크아웃

issue/115-backtest-collect 로 옮김.

### 2026-12-16 14:14 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들고 #115, #113 을 In Progress 로 표시.

### 2026-12-16 14:17 before 6. 브레인스토밍

**되짚기**: #116(하루씩 다시 돌리기)이 읽을 5년치 일봉·재무(접수일 포함)·공시·수급을 종목마다 캐시 폴더에 모으는 명령을 만든다. 사용자가 비밀번호로 토스 키를 풀어 직접 돌린다. 지금 collect/ 는 최근 자료만 받는다.

**어긋남과 놓친 경우 (구현 쪽이 정함)**
- 5년 첫날에도 판정하려면 그 앞 자료가 필요하다: 일봉은 120일 평균·ATR 등에 약 200거래일, 수급은 20거래일, 공시는 20거래일, 재무는 전년 같은 분기와 그 앞 분기. 그래서 "판정 첫날 = 오늘 − 5년"으로 두고 일봉은 그 300일 전, 수급·공시는 40일 전, 재무는 (첫날의 해 − 1)년 1분기부터 받는다.
- DART 호출이 하루 약 2만 건 한도(#114, 기간 미확인)를 넘는다: 종목당 약 40번(분기 27개 + 공시 유형 10개 + 대량보유). 상태 020 을 `dart_limit` 로 가려, 걸리면 그 실행의 DART 받기를 멈추고 나머지(네이버)는 계속한다. 다음 날 다시 돌리면 이어진다. 그래서 한도의 기간도 실제로 확인된다.
- 이어 받기 단위는 "종목 × 자료 종류" 파일 하나다. 끝까지 받았을 때만 파일을 쓴다(임시 파일 뒤 이름 바꾸기). 있는 파일은 다시 부르지 않는다. 끊기면 그 종목 그 자료만 다시 받는다.
- 거래대금 10억 거르기는 종목마다 첫 일봉 200개로 한다(그 호출이 어차피 첫 쪽이다). 걸러진 종목은 그 뒤를 부르지 않는다. 고른 종목 목록은 `stocks.json` 으로 남겨 #116 이 쓴다.
- 리츠·인프라는 빼지 않는다: 실제 작성 가능 판정(#106)도 빼지 않으므로 같은 대상이어야 검증과 실제가 같다.
- 공시 종류는 지금처럼 유형 10개를 따로 부른다: 정기공시 정정 조건이 종류를 쓰기 때문이다. 최대주주는 지금의 대량보유 보고로 정한다(과거 시점의 최대주주가 아님. 제목 규칙은 그대로라 영향은 대량보유 보고서 판별뿐).
- 재무의 접수일은 `rcept_no` 앞 8자리(#114). 정정 보고서가 오면 그 날짜가 되어 늦게 쓰는 쪽이라 미래 자료가 섞이지 않는다.
- 호출 간격은 `outbound.call` 한 곳에서 주소(호스트:포트)마다 지킨다: 토스 1/15초, DART 0.2초, 네이버 0.3초. 페이지를 넘기는 기존 함수 안의 호출, 토큰 재발급까지 빠짐없이 걸린다. 설정하지 않으면(웹 서버) 지금과 같다.
- 오래 돈다: 네이버 약 3~4시간, DART 는 한도 때문에 3~4일에 나눠 돈다. 맥이 잠들면 멈추므로 `caffeinate -i` 로 돌리라고 README 에 적고, PR 때 사용자에게 알린다. 진행은 종목마다 화면에 한 줄.

**만들 것**
- `uv run krx-backtest collect`: 아이디·비밀번호를 물어 토스 키를 푼다. 종목 목록(네이버 시가총액 목록, 스팩 제외) → 토스 일봉(거래대금 거르기, `nextBefore` 이어 받기) → DART 재무·공시 → 네이버 수급(`bizdate` 이어 받기).
- `backend/.cache/backtest/<종목코드>/{candles,financials,disclosures,flows}.json`, `stocks.json`, `failures.json`. 읽는 함수(`backtest/store.py`).
- 기존 함수에 이어 받는 인자: 토스 일봉 `before`, 네이버 수급 `bizdate`·`pageSize`, 공시 기간 시작일. 네이버 종목 목록 함수. DART `dart_limit`.
- `.gitignore` 에 `backend/.cache/`. 문서: backend/README.md 실행법, dart-api.md 이유 표.

**만들지 않을 것**: 하루씩 다시 돌리기·보고서(#116·#117), 상장폐지 종목·지수, 두 출처를 동시에 받는 병렬화(단순하게 차례대로).

**완료 기준**: 이슈의 여덟 개 그대로 (가짜 세 서버로 종목마다 네 파일, 일봉 이어짐·겹침 없음, 분기마다 접수일, 두 번째 실행은 다시 부르지 않음, 한 종목 실패에도 계속·실패 목록, 호출 간격, 캐시·로그에 키 없음, 검사 통과). 더해 DART 한도 020 에서 DART 만 멈추고 네이버는 받는다.

**이슈 카테고리**: FEAT. 사용자가 실행하는 새 명령과 새 파일을 만든다.

사용자께 여쭐 것: 없음 (대상·기간·한도·비용은 에픽과 #114 가 정했다).

### 2026-12-16 14:17 before 7. 이슈 카테고리 확정

FEAT (이슈 라벨과 같다).

### 2026-12-16 14:18 before 8. 과거 기록 확인

- 0055-outbound-calls: 바깥 호출은 `outbound.call` 한 곳으로 모으고 비밀이 주소에 실린다. 호출 간격도 여기서 지키기로 한 근거.
- 0065-daily-indicators, 0067-financials-disclosures, 0068-investor-flows, 0094-collect-stock-data: 가짜 토스·DART·네이버 서버(tests/fake_*.py)와 받지 못한 항목(Missing)의 방식. 이번에도 가짜 서버를 늘려 쓴다.
- 0114-history-depth: 호출 수, 이어 받기 방식(nextBefore, bizdate), 접수일 = rcept_no 앞 8자리, 종목 목록 출처.

### 2026-12-16 14:18 before 9. 플랜 작성

1. `outbound` 호출 간격 (주소마다 최소 간격) → 확인: 간격을 정한 주소에 두 번 부르면 사이가 간격 이상이라는 테스트
2. 기존 함수에 이어 받는 인자: 토스 `fetch_daily_candle_page(before)` (nextBefore 함께), 네이버 `fetch_flows(bizdate, page_size)`·`fetch_listed_stocks(market)`, DART `dart_limit`·공시 시작일 → 확인: 각 함수의 테스트 (가짜 서버를 늘림)
3. `backtest/store.py` 캐시 쓰기·읽기 (임시 파일 뒤 이름 바꾸기) → 확인: 쓴 것을 읽어 같은 값
4. `backtest/collect.py` 모으기: 종목 목록 → 일봉(거르기·이어 받기) → DART → 네이버, 실패 목록, 이어 받기 → 확인: 이슈 완료 기준 1~7 의 테스트 (가짜 세 서버)
5. `backtest/cli.py` `krx-backtest collect` (아이디·비밀번호로 키 풀기) → 확인: 명령 테스트 (가짜 서버, 테스트 저장소)
6. `.gitignore`, backend/README.md 실행법(caffeinate, 며칠에 나눠 돌림), dart-api.md 이유 표 → 확인: 문서 읽기
7. 검사 모두 통과 → 리뷰 세 도구 → 반영

### 2026-12-16 14:31 FEAT 1. TDD

플랜의 동작마다 테스트를 쓰고 통과시켰다.

| 동작 | 테스트 | 먼저 실패를 봤는가 |
|---|---|---|
| 주소마다 호출 간격 (`outbound.keep_gap`) | test_outbound: 간격 지킴, 다른 주소는 안 기다림 | 봄 (import 실패) |
| 토스 일봉 한 쪽 `fetch_daily_candle_page(before)` | test_backtest_sources 2개 | 같은 명령에서 구현까지 써서 따로 보지 못함 |
| 네이버 `fetch_flows(bizdate, page_size)`, `fetch_listed_stocks` | test_backtest_sources 2개 | 봄 (import 실패) |
| DART 020 → `dart_limit`, 공시 시작일 `since` | test_backtest_sources 2개 | 봄 (2 failed) |
| 캐시 쓰기·읽기 `backtest/store.py` | test_backtest_store 5개 | 구현을 먼저 써서 보지 못함 |
| 모으기 `backtest/collect.py` | test_backtest_collect 11개 (완료 기준 1~6, DART 한도, 키 거부·목록 실패 중단) | 처음 돌렸을 때 2개 실패 (테스트 쪽 거름 조건) |
| 명령 `krx-backtest collect` | test_backtest_cli 2개 (키·토큰·DART 키가 캐시·출력·로그에 없음, 틀린 비밀번호) | 보지 못함 |

- 가짜 서버를 늘렸다: 토스 `histories`(종목별 일봉, before·nextBefore), 네이버 `bizdate`·시가총액 목록, DART 보고서 줄에 `rcept_no`.
- 바꾼 기존 테스트: test_stock_dart 의 020 기대값 `dart_failed` → `dart_limit` (이번에 이유를 나눴다). 공시만 실패하는 경우는 다른 상태(800)로 바꿔 그 테스트의 뜻을 지켰다.
- 화면: `frontend/src/stock.ts` 에 `dart_limit` 문구 (종목 자료에서도 이 이유가 나올 수 있다).
- 문서: backend/README.md 실행법(caffeinate, 며칠에 나눠 돎, 끊기면 다시 실행), TRD 패키지 표에 backtest/, dart-api.md 이유 표, naver-api.md 리츠·인프라 결정, .gitignore.

### 2026-12-16 14:31 FEAT 2. 테스트·검사 통과

- backend: `uv run pytest` → 559 passed (176초), `ruff check` → All checks passed, `ruff format --check` → 103 files already formatted, `check_function_length.py` → 통과(출력 없음).
- frontend: `npm test` → 99 passed, `npm run lint` → 통과, `npm run build` → built, `npm run check:api` → api-types.gen.ts 가 지금의 백엔드와 같다.

### 2026-12-16 14:40 FEAT 3. 코드 리뷰

세 도구에 같은 지시(docs/issue-workflow/code-review.md 본보기, 특히 볼 것: 미래 자료, 이어 받기의 겹침·빠짐, 반쯤 받은 자료, 키 노출, 주문 API)를 동시에 주었다.

- Codex (model: gpt-6-astra): 지적 7개.
- agy: 지적 12개. 실행 앞뒤 `git status` 같음.
- Claude Code (새 서브에이전트): 버그 10개, 코드 규칙, 빠진 테스트. 주문 API 호출 없음, 키 노출 없음 확인.

### 2026-12-16 14:40 FEAT 4. 리뷰 검증

같은 지적은 합쳤다.

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Codex·agy·Claude | stock_dart.py holder_or_none | 대량보유 조회 실패(020 포함)를 삼켜 덜 된 공시가 완성본으로 남음 | 적합 | `read_disclosures` 가 `holder_or_none` 으로 모든 DartRefused 를 None 으로 바꾼다. 모으기는 `strict_holder=True` 로 올려 보내게 함 |
| Codex·Claude | collect.py filed_reports | 최근 분기의 연결/별도 구분을 5년 내내 써 다른 구분의 분기가 빠짐 | 적합 | 구분에 보고서가 없는 분기는 다른 구분 ReportBook 으로 받음 |
| Codex | collect.py filed_report | 앞 분기 보고서가 나중에 정정되면 그 값이 이 분기 접수일부터 쓰임 | 적합 | 접수일 = 계산에 쓴 두 보고서 가운데 늦은 날 |
| Codex | collect.py collect_history | 날을 넘겨 이어 받으면 판정 첫날이 바뀌어 자료마다 기간이 다름 | 적합 | 판정 첫날을 period.json 에 고정 |
| agy | collect.py Period.first_quarter | 1~5월에 돌리면 판정 첫날의 전년 같은 분기가 빠짐 | 적합 | 2028-02-29 → 첫날 2023-02-28 의 최근 분기 2022Q3, 필요한 2021Q3·Q2 가 빠졌다. 첫날 기준 두 분기 전의 전년 같은 분기의 앞 분기부터로 바꿈 |
| Claude | collect.py collect_flows | 오늘 줄(잠정치)이 캐시에 영구히 남음 | 적합 | 오늘 줄을 빼고 씀 (naver-api.md 5절) |
| Codex | collect.py older_flows | 같은 쪽을 되풀이하면 덜 받은 수급을 완성본으로 씀 | 적합 | 더 옛날이 없는데 빈 응답도 아니면 naver_changed 실패 |
| agy·Claude | collect.py older_candles | 더 옛날이 안 오는데 nextBefore 가 남으면 끝없이 돎 | 적합 | 그때 TossRefused("unreachable") |
| agy | collect.py collect_all_dart | 한도로 멈출 때 이미 다른 이유로 실패한 항목을 한 번 더 적음 | 적합 | 이미 남은 (종목, 항목)은 두지 않음 |
| agy | naver.py fetch_listed_stocks | 목록 쪽 사이 순위가 바뀌면 같은 종목이 두 번 | 적합 | 종목코드로 한 번만 |
| Claude | collect.py collect_history | 끊기면 지난 실행의 failures.json 이 남음 | 적합 | finally 로 이번 실행의 실패를 씀 |
| Claude | outbound.py wait_for_gap | 잠금을 쥔 채 기다려 다른 주소도 막음 | 적합 | 보낼 때를 잡고 잠금 밖에서 기다림 |
| Claude | collect.py collect_dart corp_of | 회사 목록 실패가 모든 종목의 DART 를 멈춤 | 부적합 | 회사 목록 없이는 어느 종목도 받을 수 없어 멈추는 것이 맞다 (로그에 이유가 남고 다음 실행에 잇는다) |
| Claude | dart-api.md 4절 | 정정 보고서의 rcept_no 가 원본인지 확인 안 됨 | 적합 | 가짜 서버로는 확인할 수 없어 문서에 "확인하지 못함"과 위험을 적음 |
| Claude | stock_dart.py | 과거 공시를 지금의 최대주주로 판별하는 한계가 문서에 없음 | 적합 | dart-api.md 에 적음 |
| Claude | collect.py 거래대금 미달 | 다시 실행마다 첫 쪽을 다시 부름 | 적합 (문서) | 의도한 동작. README 에 적음 |
| 셋 모두 | collect.py·cli.py·outbound.py·테스트 | 지역 변수 타입 표기 빠짐 | 적합 | settings, figures, found, missing, parser, sub, parts, period, reports 에 붙임 |
| Claude | collect.py older_*·filed_on, naver.py listed_page, cli.py collect | 이름이 하는 일을 드러내지 않거나 함수와 겹침 | 적합 | fetch_older_candles, fetch_older_flows, read_filing_day, fetch_listed_page, collect_parser |
| Codex·agy·Claude | 테스트 | 원자적 쓰기 중단, 진행 중 오늘 봉, 이어 받는 도중 실패, 짧은 상장 수급, 겹치는 쪽, pace 호출, stderr·키 없는 계정 | 적합 | 테스트 추가 (반영 이력) |

### 2026-12-16 14:41 FEAT 5. 반영

적합 판정을 모두 반영했다 (리뷰 검증 표). 더한 테스트는 지키는 줄을 바꿔 실패를 본 뒤 저장소 밖에 복사해 둔 파일로 되돌렸다 (`cmp` 같음: collect.py, store.py).

| 테스트 | 바꾼 줄 | 본 실패 |
|---|---|---|
| test_holder_limit_leaves_no_disclosures | strict_holder=False | 1 failed |
| test_a_later_corrected_previous_report_delays_the_filing_day | 접수일 = 이 분기 보고서만 | 1 failed |
| test_a_quarter_only_in_separate_statements_is_kept | 다른 구분 안 봄 | 1 failed |
| test_the_first_day_stays_when_collection_resumes_later | period.json 대신 매번 계산 | 1 failed |
| test_flows_reach_back_and_do_not_repeat_days | 오늘 줄 거르기 지움 | 1 failed |
| test_overlapping_candle_pages_keep_each_day_once | 겹친 날 거르기 지움 | 1 failed |
| test_an_aborted_run_leaves_its_own_failures | finally 지움 | 1 failed |
| test_a_stock_listed_twice_is_collected_once | 종목코드 중복 거르기 지움 | 1 failed |
| test_a_repeated_flow_page_is_a_failure | naver_changed 대신 받은 데까지 | 1 failed |
| test_todays_unfinished_candle_is_left_out | closed_candles 지움 | 1 failed |
| test_a_failure_midway_leaves_no_half_file | 도중 실패를 삼키고 받은 데까지 | 1 failed |
| test_a_write_cut_off_before_the_rename_leaves_no_file | 임시 파일 없이 바로 씀 | 1 failed |

- 나머지 더한 테스트(test_a_young_stock_keeps_the_flows_it_has, test_collect_paces_the_services, test_an_account_without_a_toss_key_is_told_so, stderr 확인)는 이번 수정이 아니라 있던 동작을 지키는 것이라 실패를 따로 보지 않았다.
- 가짜 서버: 토스 `history_fail_after`·`overlapping_pages`, 네이버 `ignores_bizdate`, DART `receipts`.
- 문서: dart-api.md 4절(정정 보고서 확인하지 못함과 위험, 접수일 규칙, 지금의 최대주주로 판별하는 한계), README(뺀 종목의 첫 쪽 재호출, period.json).

### 2026-12-16 14:44 after 1. 테스트·검사 통과

- backend: `uv run pytest` → 573 passed (202초), `ruff check` → All checks passed, `ruff format --check` → 103 files already formatted, `check_function_length.py` → 통과.
- frontend: `npm test` → 99 passed, `npm run lint` → 통과, `npm run build` → built, `npm run check:api` → 같다.

### 2026-12-16 14:45 after 2. 커밋 · 푸시 · PR

커밋 66759aa, PR https://github.com/timonPark/krx-trade-scenario/pull/126

### 2026-12-16 14:45 after 3. PR 확인

PR 주소를 알리고 멈춘다. 화면 변경: 종목 자료의 "받지 못함" 이유에 DART 호출 한도 문구 하나 (dart_limit 일 때만 보임). 그 밖에 화면 변경 없음.

### 2026-12-16 15:04 after 4. 추가 작업 또는 머지

사용자: "네 머지할께요". 추가 의견 없음. 그 전에 사용자 질문으로 셀트리온 한 종목을 실제 네이버·DART 로 받아 크기를 쟀다 (공시 1,029건 159KB, 수급 1,260일 89KB, 재무 27분기 13KB, 일봉은 같은 모양으로 150KB, 합계 약 410KB. 실패 없음). 스크립트와 결과: ~/krx-research/0115/.

### 2026-12-16 15:05 after 5. 회고

1. 도구: 백엔드 전체 테스트(`uv run pytest`)가 약 3분 걸린다는 것을 "실행과 검사"에 적는다
   - 겪은 일: FEAT 2·after 1 에서 전체 테스트가 176초·202초 걸려 명령의 기본 시간 제한(2분)을 넘었고, 두 번 모두 도중에 백그라운드로 옮겨져 결과를 다시 기다렸다.
   - 고칠 곳: CLAUDE.md "실행과 검사" 아래에 "백엔드 테스트는 약 3분 걸린다. 백그라운드로 돌리거나 시간 제한을 늘린다" 한 줄.

### 2026-12-16 15:05 after 6. 최종 기록

결과: `uv run krx-backtest collect` 로 5년치 일봉·분기 재무(접수일)·공시·수급을 backend/.cache/backtest/ 에 모으고, 읽는 함수(backtest/store.py)를 #116 에 넘긴다. PR #126 squash 머지. 실제 5년치 모으기는 사용자가 명령을 돌려서 한다 (DART 는 며칠에 나눠).
