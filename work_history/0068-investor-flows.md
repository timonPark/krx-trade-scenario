# #68 외국인·기관 수급

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/68 |
| 브랜치 | issue/68-investor-flows |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-14 08:26 |
| 완료 시간 | 2026-12-14 09:15 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/90 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-14 09:12 | after 3. PR 확인 대기 | 2026-12-14 09:14 |

## 이력

### 2026-12-14 08:26 before 1~5. 이슈 읽기 · 브랜치 · 기록 · 진행 표시

이슈 #68 (M2 조회와 수집, 라벨 FEAT). 막는 이슈 #63, #64 모두 CLOSED. 원래 브랜치 main. main 최신에서 issue/68-investor-flows 를 만들었다. #68 과 에픽 #10 을 in-progress 로 표시했다.

### 2026-12-14 08:27 before 6. 브레인스토밍

되짚기: 종목 자료(`GET /api/stocks/{code}/data`)에 네이버 증권의 최근 20거래일 외국인·기관 순매수를 더하고, 화면에 최근 5거래일 표를 보인다. M3 의 "외국인 3거래일 연속 순매도" 조건이 이 값을 쓴다. 지금 종목 자료에는 토스(현재가, 일봉, 지표)와 DART(재무, 공시)만 있고, 네이버를 부르는 코드는 없다.

어긋남과 정한 것 (모두 구현 쪽 결정):
- 가장 최근 날 줄이 잠정치일 수 있다(naver-api.md 5절, "#68 에서 정한다"). 응답만으로는 잠정인지 가를 수 없고(토스 거래량은 두 거래소 합이라 견줄 수 없다), 받은 그대로 둔다. 그 줄을 연속 판정에 넣을지는 값을 쓰는 M3 규칙 판정이 정한다(TRD 11장 줄이 남아 있다). naver-api.md 에 적는다.
- 테스트가 실제 네이버에 닿지 않게: `KRX_NAVER_BASE_URL` 설정을 더하고, 모든 테스트에서 닫힌 포트를 가리키게 한다(토스·DART 와 같은 방식). 가짜 네이버 서버를 더한다.
- 하나라도 줄에 필드가 없거나 정수로 읽지 못하면 수급 전체를 비운다(이슈 완료 기준 2). 빈 배열도 받지 못한 것(naver-api.md 7절).
- 이유 이름: `naver_unreachable`(닿지 못함), `naver_failed`(200 이 아님), `naver_changed`(응답 모양이 바뀜), `naver_no_data`(빈 배열: 없는 종목이거나 경로가 바뀜).
- 순서는 일봉(`daily`)과 같이 오래된 날부터. 단위는 주. 이름 `StockData.flows: list[DailyFlow]`, `DailyFlow(date, foreign_net, institution_net)` (이슈의 "주고받는 것" 그대로).
- 머리말: `User-Agent: Mozilla/5.0` 만 보낸다. 필요하지 않지만 krx-screener 가 그렇게 보내고 막힐 위험을 줄인다.
- 화면 표 이름 "최근 5거래일 수급 (한국거래소, 주)", 칸 날짜·외국인·기관, 매수 우위는 `+` 를 붙인다. 네이버 화면과 같은 모양이다.

만들 것: `collect/naver.py`(호출과 읽기), 설정, 종목 자료의 `flows`, 화면 표와 이유 문구, 가짜 네이버 서버와 테스트, naver-api.md·TRD 의 종목 자료 설명.
만들지 않을 것: 개인 순매수, 외국인 보유 비율, 하루 한 번 캐시(M6 의 runner), 연속 순매도 판정(M3).
완료 기준: 이슈의 넷 그대로. (1) 가짜 응답으로 20거래일 외국인·기관 순매수가 온다 (2) 필드 하나를 빼면 수급이 비고 missing 에 naver_changed, 나머지 항목은 그대로 (3) 닿지 못하면 수급이 비고 missing 에 naver_unreachable (4) 화면에 최근 5거래일 수급 표가 보인다. 더해서 빈 배열과 200 이 아닌 응답도 테스트한다.
여쭐 것: 없음 (돈·위험·쓰는 방식에 닿는 것이 없다).
이슈 카테고리: FEAT. 새 기능을 저장소 없이 API·화면·테스트로 지나간다.

### 2026-12-14 08:27 before 7. 이슈 카테고리 확정

FEAT. 이슈 라벨과 같다.

### 2026-12-14 08:27 before 8. 과거 기록 확인

0067-financials-disclosures.md (DART 를 종목 자료에 더한 FEAT, 같은 모양: 바깥 호출 → missing 이유 → 화면 표), 0063-naver-flow.md (경로 조사).

### 2026-12-14 08:27 before 9. 플랜 작성

1. 설정 `naver_base_url` 과 가짜 네이버 서버, 모든 테스트에서 닫힌 포트 → 확인: 기존 테스트가 그대로 통과
2. `collect/naver.py` 와 종목 자료 `flows` → 확인: 완료 기준 1~3 과 빈 배열·400 의 API 테스트 (먼저 실패 확인)
3. 화면 표와 이유 문구, `npm run gen:api` → 확인: App.test.tsx (먼저 실패 확인)
4. naver-api.md·TRD 의 결정 반영 → 확인: 문서에 잠정치 처리와 이유 이름이 있다
5. 실제 네이버로 068270 을 받아 본다 (공개 경로, 키 없음) → 확인: 20줄이 오고 네이버 화면 값과 같다

### 2026-12-14 08:33 FEAT 1. TDD

- 백엔드: `tests/test_stock_flows.py` 7개를 먼저 써서 모두 실패를 봤다 (flows 키 없음 등). `collect/naver.py`, 설정 `naver_base_url`, `StockData.flows` 로 통과. 가짜 네이버 서버 `tests/fake_naver.py`, 모든 테스트에서 네이버 주소를 닫힌 포트로(`conftest.isolate_settings`), `toss_missing` 이 flows 를 뺀다.
- 화면: App.test.tsx 에 둘. 표 테스트는 `StockDataCard.tsx` 를 되돌린 채 × 를 본 뒤 통과. 이유 문구 테스트는 `stock.ts` 를 먼저 고친 뒤에 써서 실패를 보지 못했다.
- 실제 네이버(공개 경로, 키 없음)로 068270 을 받았다: 20줄, 최근 12-11 외국인 +44,749 기관 -6,159 (원본 응답과 같다). 12-14(월) 08:33 에도 12-11 줄 거래량이 토요일과 같은 408,809 라 naver-api.md 5절에 더했다.
- 문서: naver-api.md (잠정치는 받은 그대로, 이유 이름 표), `.env.example` 의 `KRX_NAVER_BASE_URL`.

### 2026-12-14 08:33 FEAT 2. 테스트·검사 통과

백엔드 pytest 337 passed (함수 길이 수정 전 전체), 수정 뒤 종목 자료 테스트 62 passed, ruff check·format, 함수 길이 통과. 화면 npm test 95 passed, lint, build, check:api 통과.

### 2026-12-14 08:51 FEAT 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | Claude Opus 5.5 (새 서브에이전트) | 약 73초 |
| Codex | gpt-6-astra | 52초 |
| agy | Gemini 4 Neon (Medium) | 137초 |

agy 실행 앞뒤의 `git status` 가 같았다. Codex 는 GitHub 연결 실패로 이슈 원문을 읽지 못하고 기록의 완료 기준을 썼다. 기다리는 명령이 `time` 출력의 "real" 을 찾다 끝나지 않아(zsh 의 time 은 "total") 손으로 껐다.

### 2026-12-14 08:51 FEAT 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Claude·Codex·agy | backend/src/krx_trade_scenario/collect/naver.py:84 | 같은 날짜가 겹쳐도 통과 | 적합 | 정렬만 하고 겹침을 보지 않는다. 연속 판정이 하루를 이틀로 센다 |
| Claude·Codex·agy | collect/naver.py:41-45 | 쉼표 위치·밑줄·공백을 따지지 않고 정수로 읽음 | 적합 | `int("1_000")` 이 1000, "1,2,3" 이 123 |
| Claude·agy | collect/naver.py:54 | bizdate 가 정수나 7자리여도 날짜로 읽힘 | 적합 | strptime 이 "2026111" 을 2026-11-01 로 읽는다 |
| Claude | collect/naver.py:48-59 | itemCode 를 보지 않음 | 적합 | 다른 종목 줄이 와도 쓴다 |
| Claude·Codex | collect/naver.py:73-84 | 20줄보다 적거나 날이 빠지거나 오래된 응답이 그대로 통과 | 부적합 (문서만 반영) | 새로 상장한 종목은 정당하게 짧다. 빠진 날과 오래된 값은 응답만으로 가를 수 없고 거래일 달력이 필요하다. 값을 쓰는 M3 판정이 토스 일봉 날짜와 견준다고 naver-api.md 에 적고, 짧은 응답이 그대로 오는 테스트를 더했다 |
| Claude·agy | backend/tests/test_stock_flows.py | bizdate·객체 아닌 줄·JSON 아닌 본문·User-Agent 테스트 없음 | 적합 | 해당 테스트가 없다 |
| agy | backend/tests/test_service_urls.py:11 | naver_base_url 의 공백·끝 `/` 테스트 없음 | 적합 | 목록이 셋뿐 |
| Claude | frontend/tests/App.test.tsx:787 | "최근 날부터" 순서를 보지 않음 | 적합 | `.reverse()` 를 지워도 통과한다 |
| Claude | work_history "FEAT 2" | 함수 길이 수정 뒤 전체 pytest 결과 없음 | 적합 | after 1 에서 전체를 다시 돌려 적는다 |
| Claude | work_history "before 9" 4번 | TRD 가 바뀌지 않음 | 적합 (기록만) | TRD 에는 종목 자료의 필드나 이유 이름 목록이 없고 수급 경로 줄(28)과 11장 줄(361)은 그대로 맞다. 고칠 곳이 없다 |
| Claude | frontend/tests/App.test.tsx:794 | 이유 문구 테스트가 실패를 본 적 없음 | 적합 | 반영에서 실패를 본다 |
| Codex | frontend/tests/App.test.tsx:787 | 테스트 콜백·map 콜백의 반환 타입 없음 | 부적합 | 이 파일의 기존 테스트가 모두 같은 모양(`async () =>`, `(h: HTMLElement) => h.textContent`)이다. 주변 스타일을 따른다 |

### 2026-12-14 08:51 FEAT 5. 반영

- `naver.py`: 순매수는 `[+-]?\d{1,3}(,\d{3})*` 모양만, bizdate 는 8자리 숫자 문자열만, itemCode 가 요청한 종목이어야, 같은 날이 두 번이면 `naver_changed`. 20줄보다 적은 응답은 받는다고 독스트링과 naver-api.md 에 적었다.
- 테스트: 값 모양 7가지(parametrize), 본문 모양 4가지(객체, `[None]`, HTML, `[1, 2]`), 같은 날 두 번, 3줄 응답, User-Agent, naver_base_url 설정, 화면 표의 날짜 순서. 가짜 네이버가 bytes 를 JSON 아닌 본문으로 돌려준다. 앞의 "배열이 아님" 테스트는 parametrize 에 합쳤다.

실패를 본 것 (scratchpad 에 복사 → 줄을 바꿈 → 돌림 → 복사본으로 되돌리고 cmp 같음):
- 숫자 모양 검사를 뺌 → `[foreignerPureBuyQuant-1,2,3]`, `[-1_000]`, `[organPureBuyQuant- 100]` FAILED
- bizdate 모양 검사를 뺌 → `[bizdate-2026111]`, `[bizdate-20261211]` FAILED (처음 넣은 "2026121" 은 12-01 로 읽혀 다른 줄과 겹쳐 겹침 검사로 걸렸다. 겹치지 않는 "2026111" 로 바꿨다)
- itemCode 검사를 뺌 → `[itemCode-005930]` FAILED
- 겹침 검사를 뺌 → `test_the_same_day_twice_is_a_changed_shape` FAILED
- HEADERS 를 비움 → `test_twenty_trading_days_...` FAILED
- BASE_URL_FIELDS 에서 naver 를 뺌 → `test_base_urls_lose_spaces_and_the_trailing_slash[naver_base_url]` FAILED
- `stockView.ts` 의 `.reverse()` 를 지움 → "최근 5거래일의 외국인·기관 순매수가 최근 날부터 주 단위로 보인다" ×
- `stock.ts` 의 naver_changed 문구를 지움 → "수급을 받지 못하면 표 없이 이유가 보인다" ×

### 2026-12-14 09:08 FEAT 1. TDD (화면 확인 의견 반영)

사용자가 화면을 확인하며 준 의견 셋을 #68 안에서 반영했다 (새 이슈로 넘기려 한 것은 잘못이었다).
1. "자료 보기"를 누르면 받는 대로 위에서 아래로 그린다
2. 기다리는 동안 진행 막대를 보인다
3. 종목 이름을 보인다

정한 것 (구현 쪽):
- `GET /api/stocks/{code}/data` 하나를 출처별 다섯으로 나눴다: `/name`(DART 회사 목록), `/price`, `/daily`(일봉·지표, 토스), `/flows`(네이버), `/dart`(재무·공시). 화면이 다섯을 함께 부르고 온 칸부터 그린다. SSE 한 줄기보다 단순하고 기존 테스트 모양을 그대로 쓴다. 이슈 완료 기준의 `/data` 는 이제 `/flows` 다.
- 토스 칸만 토스 키가 필요하다 (409). 이름·수급·재무·공시는 로그인만 있으면 된다. 토스 키가 없어도 그 칸들은 보인다.
- 종목 이름은 이미 날마다 받는 DART 회사 목록의 `corp_name`. 바깥 호출이 늘지 않는다. 받지 못하면 제목에 종목코드만 있고 "종목 이름: <이유>".
- 진행 막대는 카드 위 하나, 다섯 칸 가운데 답이 온 수만큼 찬다 (거절된 칸도 센다). 오지 않은 칸은 "○○ 받는 중" 자리로 둔다. 모두 오면 막대와 자리가 사라진다.
- 다시 누르거나 종목코드를 고치면 늦게 온 앞 요청의 칸은 버린다 (요청 번호로 가린다).

테스트: 백엔드는 기존 종목 자료 테스트를 새 경로로 옮겨 먼저 77개 실패(404)를 봤다. 이름 셋(셀트리온, 목록에 없음, DART 키 없음)과 로그인만 필요한 세 칸을 더했다. 화면은 기존 테스트를 칸별 응답으로 옮겨 19개 실패를 본 뒤 통과. 실패를 본 것: 진행 막대를 빼면 "받은 칸부터 그리고..." ×, 이름을 빼면 제목 테스트 셋 ×, 재무·공시 자리를 빼면 "받은 칸부터 그리고..." ×. 처음 쓴 늦은 응답 테스트(종목코드만 고침)는 요청 번호 검사를 빼도 통과해, 다른 종목을 다시 누르는 경우로 바꿨고 그 검사를 빼면 × 를 봤다.

### 2026-12-14 09:11 FEAT 2. 테스트·검사 통과 (의견 반영 뒤)

백엔드 pytest 356 passed, ruff check·format, 함수 길이 통과. 화면 npm test 99 passed, build, check:api 통과. lint 가 둘을 잡아 고쳤다: 테스트의 Promise 콜백 반환 타입, `useStockForm` 22줄 (제출 앞의 불필요한 `setShown(null)` 을 빼고 `isReceiving` 으로 나눔). 고친 뒤 lint 통과, 화면 테스트 99 passed.

### 2026-12-14 09:12 after 2. 커밋 · 푸시 · PR

https://github.com/timonPark/krx-trade-scenario/pull/90

### 2026-12-14 09:14 after 3. PR 확인

개발 서버(백엔드 --reload, 화면 vite)가 새 코드를 다시 읽은 상태에서 사용자가 화면을 확인했다: "네 좋아요 확인했어요". 추가 의견 없음.

### 2026-12-14 09:15 after 4. 머지

PR #90 을 squash 로 머지했다.

### 2026-12-14 09:15 after 5. 회고

1. 도구: 개발 서버가 코드 변경을 스스로 다시 읽는다는 것을 FEAT 절에 적는다
   - 겪은 일: 화면 확인을 위해 `dev-servers.sh stop/start` 를 했는데, 사용자가 쓰던 서버를 끊었다. start 는 백엔드 `--reload` 와 vite 로 띄우므로 다시 띄울 필요가 없었다 (after 3 에서 확인).
   - 고칠 곳: `docs/issue-workflow/categories.md` FEAT 의 서버 문단에 "코드를 고친 뒤 다시 띄우지 않는다(자동으로 다시 읽는다). 사용자가 쓰는 중일 수 있어 끄기 전에 묻는다"를 더한다.
2. 워크플로우: PR 전에 사용자가 화면을 보고 준 의견도 이 이슈 안에서 처리한다고 적는다
   - 겪은 일: 커밋 전에 화면 확인을 부탁했다가 나온 의견(받는 대로 그리기, 진행 막대, 종목 이름)을 새 이슈로 넘기려 했고 사용자가 바로잡았다. after 4 는 PR 확인의 의견만 말한다.
   - 고칠 곳: `docs/issue-workflow/README.md` after 4 "하는 일"에 "PR 전이라도 사용자가 이 이슈의 화면을 보고 준 의견은 같다"를 더한다.
3. 도구: 리뷰 세 도구를 기다리는 명령을 문서에 적는다
   - 겪은 일: `time` 출력의 "real" 을 찾는 대기 명령이 zsh 의 time 형식("total")과 맞지 않아 끝나지 않았다 (FEAT 3).
   - 고칠 곳: `docs/issue-workflow/code-review.md` 에 "백그라운드로 띄운 뒤 `wait <PID>` 로 기다린다" 같은 확인된 명령을 적는다.

### 2026-12-14 09:15 after 6. 최종 기록

종목 자료에 외국인·기관 수급이 들어갔다. 화면 의견에 따라 칸마다 따로 받아 위에서부터 그리고, 진행 막대와 종목 이름을 더했다. 사용자가 화면에서 확인했다.
