# #67 재무와 공시

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/67 |
| 브랜치 | issue/67-financials-disclosures |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-11 16:20 |
| 완료 시간 | 2026-12-12 09:51 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/87 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-11 16:41 | after 3. PR 확인 대기 | 2026-12-12 09:51 |

## 이력

### 2026-12-11 16:20 before 1. 이슈 식별자 받기

#62 를 닫은 뒤 사용자가 "다음 이슈"라고 했다. #62 가 막던 #67 로 정했다.

### 2026-12-11 16:20 before 2. 이슈 읽기

라벨 `FEAT`, 마일스톤 `M2 조회와 수집`, 부모 에픽 #10. 막는 이슈 #62·#64 모두 CLOSED. 댓글 없음.

### 2026-12-11 16:20 before 3. 브랜치 생성

작업 폴더 깨끗함. 원래 브랜치 `main`. `main` 최신에서 `issue/67-financials-disclosures` 를 만들었다.

### 2026-12-11 16:20 before 4. 체크아웃

`issue/67-financials-disclosures` 로 옮겼다.

### 2026-12-11 16:20 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들고 #67 을 In Progress 로 표시했다. 에픽 #10 은 이미 In Progress.

### 2026-12-11 16:21 before 6. 브레인스토밍

읽은 것: 이슈 본문, `docs/dart-api.md`(#62), `backend/src/krx_trade_scenario/api/stock_data.py`, `config.py`, `outbound.py`, `broker/toss.py`, `tests/fake_server.py`·`fake_toss.py`·`test_stock_data.py`, `frontend/src/StockDataCard.tsx`·`stockView.ts`·`stock.ts`, `frontend/tests/App.test.tsx` 의 종목 자료 테스트.

되짚기: "종목 자료"(`GET /api/stocks/{code}/data`)에 DART 의 세 분기 재무와 90일 공시를 더한다. M3 의 재무 조건과 M4 의 작성 가능 판정("최근 분기 재무를 받을 수 있을 것")이 이 값을 쓴다. 지금은 토스의 현재가·일봉·지표만 있다.

정한 것 (모두 Claude 가 정함, 사용자에게 여쭐 것 없음 — 돈·위험·쓰는 방식에 닿지 않는다):
- 설정 `KRX_DART_KEY` 와, 테스트가 가짜 서버를 가리키는 `KRX_DART_BASE_URL`(비우면 https://opendart.fss.or.kr). 토스·텔레그램과 같은 방식.
- 고유번호 목록(약 3.6MB)은 프로세스 메모리에 받은 날짜와 함께 두고 하루 한 번 새로 받는다.
- 최근 분기: 오늘 전에 끝난 분기부터 거꾸로 네 분기까지 보고서를 불러 처음 `000` 인 것. 세 분기는 최근·직전·전년 같은 분기. 분기마다 그 분기와 같은 해의 앞 분기 보고서를 받아 단독(현금흐름, 4분기 손익)을 구한다. 한 요청에서 받은 보고서는 다시 부르지 않는다.
- 연결/별도: 최근 분기 보고서를 `CFS` 로 부르고 `013` 이면 `OFS` 로, 정한 것을 세 분기 모두에 쓴다 (분기마다 섞이지 않게).
- 매출채권은 분기말 잔액이라 단독과 누적에 같은 값을 둔다.
- 영업이익률은 영업이익 ÷ 매출액 × 100, 소수 둘째 자리. 매출액이 없거나 0 이면 null.
- 공시의 종류: `list.json` 이 종류를 주지 않아 공시 유형(A~J) 열 개를 하나씩 불러 붙인다. 버린 대안: 제목으로 종류 짐작 (틀릴 수 있음).
- 최대주주 지분 변동 표시: `docs/dart-api.md` 6절의 규칙 (제목에 "최대주주", 또는 최대주주가 낸 대량보유 보고). 최대주주는 `majorstock.json` 의 보고자별 마지막 보고 가운데 비율이 가장 큰 보고자. 받지 못하면 제목 규칙만 쓴다.
- `missing` 의 이유: `no_dart_key`, `dart_unreachable`, `dart_key_refused`(010·011·012·901), `dart_failed`(그 밖), `not_in_dart`(고유번호 없음), `no_report`(보고서 없음), `not_in_report`(계정 줄 없음), `no_previous_report`(단독을 구할 앞 분기 보고서 없음).
- 응답 모양: 이슈의 `QuarterFinancials`(`quarter` "2026Q3", `period` latest·previous·year_ago, 값마다 `{standalone, cumulative}`)와 `Disclosure`(`date`, `title`, `kind`, `largest_holder_change`).
- 화면: 재무 표 둘("분기 단독", "연초부터 누적", 억 원 단위)과 공시 표(날짜, 제목, 종류, 최대주주 표시).

만들 것: `collect/dart.py`(DART 호출), `collect/financials.py`(순수 계산), `api/stock_data.py` 확장, 설정, `.env.example`, 가짜 DART 서버와 테스트, 화면과 화면 테스트, API 타입.
만들지 않을 것: 실행 중 재무 다시 받기(M6), 뉴스, 금융업 계정 맞춤.
완료 기준: 이슈의 다섯 가지 + 다른 계정으로 접근 테스트는 해당 없음(계정마다 다른 값이 아니라 공통 키) — 종목 자료의 기존 계정 테스트가 그대로 통과.
이슈 카테고리: FEAT.

### 2026-12-11 16:21 before 7. 이슈 카테고리 확정

`FEAT`. 이슈 라벨과 같다.

### 2026-12-11 16:21 before 8. 과거 기록 확인

겹치는 기록: `work_history/0064-session-key-price.md`(종목 자료와 missing), `work_history/0065-daily-indicators.md`(종목 자료에 칸 더하기, 가짜 토스 일봉). 같은 모양(가짜 서버 → API 테스트 → 화면 테스트)을 따른다.

### 2026-12-11 16:21 before 9. 플랜 작성

1. 순수 계산(`collect/financials.py`): 분기 고르기, 단독·누적, 영업이익률, 최대주주 → 확인: 단위 테스트 (셀트리온 실제 값의 관계를 본뜬 가짜 값)
2. DART 호출(`collect/dart.py`)과 가짜 DART 서버 → 확인: 키 없음·010·013·닿지 못함 테스트, DEBUG 로그에 키 없음
3. 종목 자료 API 에 financials·disclosures → 확인: 이슈 완료 기준 1~5 의 API 테스트
4. 화면: 재무 표 둘과 공시 표, missing 문구 → 확인: App.test.tsx
5. `npm run gen:api`, `.env.example`, TRD 의 종목 자료 설명 → 확인: check:api

### 2026-12-11 16:29 FEAT 1. TDD (백엔드)

- `collect/financials.py`(순수 계산): 분기 고르기, 단독·누적(손익·현금흐름·잔액), 4분기 단독, 영업이익률, 최대주주. 테스트 `tests/test_financials.py` 11개.
- `collect/dart.py`(호출): `outbound.call` 로 고유번호(하루 한 번, 메모리), 재무, 공시(유형 열 개), 대량보유. status 로 `no_dart_key`·`dart_unreachable`·`dart_key_refused`·`dart_failed`, 013 은 None.
- `api/stock_dart.py`: 세 분기와 90일 공시를 `StockData.financials`·`disclosures` 로. 설정 `KRX_DART_KEY`, `KRX_DART_BASE_URL`.
- 가짜 DART 서버 `tests/fake_dart.py`, API 테스트 `tests/test_stock_dart.py` 12개 (완료 기준 1~5, 연결 없으면 별도, 고유번호 하루 한 번, 키 거부·한도 구분).
- 토스만 보는 기존 테스트는 DART 키가 없어 생기는 줄을 빼고 본다 (`conftest.toss_missing`). 모든 테스트가 실제 DART 에 닿지 않게 `KRX_DART_BASE_URL` 을 닫힌 포트로 둔다.
- `uv run pytest` → 299 passed.

### 2026-12-11 16:31 FEAT 1. TDD (화면과 실제 DART 확인)

- 화면 테스트 4개를 먼저 써 실패를 확인했다 (4 failed). `frontend/src/financeView.ts`(재무 표 둘, 공시 표, 억 원), `stock.ts`(DART 항목·이유 문구), `StockDataCard.tsx`(표 그리기)로 통과시켰다. `npm run gen:api` 로 타입을 만들었다.
- `.env.example` 에 `KRX_DART_KEY`, `KRX_DART_BASE_URL` 설명을 더했다.
- 실제 DART 확인 (조회만, `.env` 의 키, 출력에 키 없음): `read_dart_data('068270', 2026-12-11)` → 2026Q3·2026Q2·2025Q3, 2026Q3 매출액 단독·누적과 현금흐름 누적이 #62 조회와 같고, 현금흐름 단독 = 9개월 누적 − 반기 누적. 공시 23건(유형별로 나눠 부른 합이 #62 의 전체 조회 23건과 같음), 최대주주 대량보유 보고 2건 표시. missing 없음. 고유번호를 처음 받는 요청은 약 6초.

### 2026-12-11 16:31 FEAT 2. 테스트·검사 통과

백엔드: `uv run pytest` 299 passed, ruff check·format, 함수 길이 통과. 화면: `npm test` 80 passed, lint, build, check:api 통과.

### 2026-12-11 16:35 FEAT 3. 코드 리뷰

세 도구가 같은 지시로 리뷰했다 (Claude 서브에이전트, Codex, agy). agy 앞뒤로 `git status` 가 같았다.
- Claude: 중간 3, 낮음 7, 빠진 테스트 7
- Codex: 중간 3, 낮음 1 (이슈 본문은 GitHub 연결 실패로 읽지 못함)
- agy: 높음 2, 중간 6, 낮음 5

### 2026-12-11 16:35 FEAT 4. 리뷰 검증

같은 지적은 합쳤다. 모두 코드에서 직접 확인했다.

| # | 지적 (낸 도구) | 판정 | 근거 |
|---|---|---|---|
| 1 | `amount_of`: 누적만 비면 missing 에 없음, 그 보고서의 값이 비어도 이유가 `no_previous_report` (Claude·Codex·agy) | 적합 | `financials.py` 의 `amount_of` 는 단독이 None 일 때만 이유를 정한다 |
| 2 | DART 의 예상 밖 값(`int()`, `float()`, `strptime`)이 `ValueError` 로 올라가 종목 자료 전체가 500 (Claude·Codex·agy) | 적합 | `guarded`·`holder_or_none` 은 `DartRefused` 만 잡는다. 토스 값까지 잃는다 |
| 3 | 공시 5쪽 상한을 넘으면 말없이 잘림, 쪽 넘김 테스트 없음 (Claude·Codex·agy) | 적합 | `MAX_PAGES` 에서 멈추고 표시 없음. 상한을 없애고 `total_page` 까지 받는다 |
| 4 | 타입 명시 빠짐: `fake_dart.py` 의 `parts`·`rows`, `financeView.ts` 의 `won` (Claude·Codex·agy) | 적합 | 코드 규칙 3 |
| 5 | 정한 값(연결→별도, 네 분기, 유형 열 개, 이유 이름, 호출 수)이 문서에 없음 (Claude) | 적합 | `docs/dart-api.md` 7절 "하루 열 번 안팎"이 틀려졌다 |
| 6 | 매출액·영업이익이 손익계산서(IS)에만 있어 단일 포괄손익계산서 회사는 빔 (Claude·agy) | 적합 | 순이익처럼 CIS 로 이어 찾는다 |
| 7 | 12월 결산 가정 (Claude) | 적합(문서) | 코드는 그대로 두고 문서의 "확인하지 못함"에 적는다 |
| 8 | 함수 이름 `get`, `get_json`, `list_of`, `ReportBook.get` (Claude) | 적합 | 코드 규칙 1 |
| 9 | 고유번호를 받는 동안 전역 잠금 (Claude) | 부적합 | 하루 한 번 몇 초이고, 잠그지 않으면 같은 목록을 동시에 여러 번 받는다 |
| 10 | 1억 미만이 "0억"·"-0억" (Claude·agy) | 적합 | `Math.round(value / EOK)` |
| 11 | `find_latest` 가 `000` 에 빈 목록이면 그 분기로 정함 (agy) | 적합 | `if rows is not None` |
| 12 | 보고자·제출인 이름의 앞뒤 공백 (agy) | 적합 | `flr_nm`, `repror` 를 strip 하지 않는다 |
| 13 | 빠진 테스트: 최근 분기가 4분기인 API 경로, 쪽 넘김, 대량보유만 실패, 공시만 실패, 날짜가 바뀌면 고유번호 다시 받기, 010·닿지 못함에서도 키 없음 (Claude·agy) | 적합 | 모두 없다 |

### 2026-12-11 16:41 FEAT 5. 반영

적합 판정 12개를 반영했다 (9번은 부적합).
1. `amount_of`: 단독과 누적을 따로 보고, 이번 보고서의 값이 비면 `not_in_report`, 같은 해 앞 분기 보고서가 없을 때만 `no_previous_report`. 1분기 손익 누적은 `thstrm` 으로.
2. `guarded` 가 `ValueError` 를 `dart_failed` 로, `holder_or_none` 도 `ValueError` 를 잡는다. 비율이 숫자가 아닌 보고는 건너뛴다.
3. 공시 쪽 상한을 없애고 `total_page` 까지 받는다.
4. 타입 명시 (`fake_dart.py` 의 `parts`·`rows`, `financeView.ts` 의 `wonRow`).
5. `docs/dart-api.md` 4·5·7절에 정한 것(연결→별도, 네 분기, 유형 열 개, 이유 이름, 호출 약 20번)과 확인하지 못한 것(12월 결산 가정)을 적었다. TRD 에는 종목 자료의 필드 설명이 없어 고칠 줄이 없다 (플랜 5단계의 "TRD 의 종목 자료 설명"은 해당 없음).
6. 손익 세 값 모두 IS 다음 CIS.
8. 이름: `request_dart`, `read_dart_json`, `rows_in`, `ReportBook.report_of`.
10. 1억 미만은 만 원 단위, -0 없음.
11. `find_latest` 는 줄이 있는 보고서만.
12. 보고자·제출인 이름을 strip.
13. 테스트 더함: 단위 4개(누적만 빔, 이번 보고서 값 빔, CIS 매출, 비율 "-"·공백), API 7개(4분기 최근, 값 모양 틀림에도 현재가 유지, 대량보유만 실패, 공시만 실패, 쪽 넘김, 다음 날 고유번호 다시 받기, 010·닿지 못함에서 키 없음), 화면 1개(작은 금액).
실제 DART 로 다시 조회해 값이 앞과 같음을 확인했다.

### 2026-12-11 16:41 after 1. 테스트·검사 통과

백엔드: `uv run pytest` 311 passed, ruff check·format, 함수 길이 통과. 화면: `npm test` 81 passed, lint, build, check:api 통과.

### 2026-12-11 16:41 after 2. 커밋 · 푸시 · PR

https://github.com/timonPark/krx-trade-scenario/pull/87

### 2026-12-12 09:51 after 3. PR 확인

사용자가 서버를 띄워 화면을 본 뒤 "머지해주세요"라고 했다. 추가 의견 없음.

### 2026-12-12 09:51 after 5. 회고

1. 정보: 코드 리뷰를 맡길 때 이슈 본문을 프롬프트에 넣어 넘긴다
   - 겪은 일: FEAT 3. 코드 리뷰에서 Codex 가 GitHub 연결 실패로 이슈 본문을 읽지 못해 "완료 기준 충족 여부는 확정하지 못했다"고 했다.
   - 고칠 곳: docs/issue-workflow/ 의 FEAT 코드 리뷰 단계에 "리뷰 도구에는 이슈 본문(`gh issue view <번호>` 출력)을 프롬프트에 함께 넘긴다"를 더한다.

### 2026-12-12 09:51 after 6. 최종 기록

PR #87 을 squash 머지했다. 종목 자료에 DART 재무(세 분기, 분기 단독·누적)와 최근 90일 공시, 최대주주 지분 변동 표시가 들어갔다.

### 2026-12-12 09:56 after 5. 회고 (바로잡음)

제안 1(리뷰에 이슈 본문 넘기기)을 거둔다. 다른 두 리뷰가 이슈 기준으로 봐서 빠진 결함이 없었고, Codex 에 무엇을 넘길지는 Claude 가 정한 것이라 환경의 문제가 아니다. 이번 회고의 제안은 없음. 사용자가 반영하지 않기로 했다.
