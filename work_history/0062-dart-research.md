# #62 DART 재무·공시 받는 법 확인

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/62 |
| 브랜치 | issue/62-dart-research |
| 이슈 카테고리 | RESEARCH |
| 시작 시간 | 2026-12-11 16:03 |
| 완료 시간 | 2026-12-11 16:17 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/86 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-11 16:08 | RESEARCH 2. 완료 확인 대기 | 2026-12-11 16:12 |
| 2026-12-11 16:14 | after 3. PR 확인 대기 | 2026-12-11 16:17 |

## 이력

### 2026-12-11 16:03 before 1. 이슈 식별자 받기

추천 이슈 가운데 #62 를 권했고, 사용자가 "네 진행하세요"라고 했다.

### 2026-12-11 16:03 before 2. 이슈 읽기

라벨 `RESEARCH`, 마일스톤 `M2 조회와 수집`, 부모 에픽 #10. 막는 이슈 없음. 댓글 없음.

### 2026-12-11 16:03 before 3. 브랜치 생성

작업 폴더 깨끗함. 원래 브랜치 `main`. `main` 최신에서 `issue/62-dart-research` 를 만들었다.

### 2026-12-11 16:03 before 4. 체크아웃

`issue/62-dart-research` 로 옮겼다.

### 2026-12-11 16:03 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들고 #62 와 에픽 #10 을 In Progress 로 표시했다. 사용자가 DART 키를 `.env` 에 `DART_API_KEY` 로 넣어, 설정 접두사(`KRX_`)와 이슈가 정한 이름에 맞춰 `KRX_DART_KEY` 로 이름만 바꿨다 (값은 출력하지 않음, 길이 40자 확인).

### 2026-12-11 16:04 before 6. 브레인스토밍

읽은 것: 이슈 본문, `REQUIREMENTS.md` 2·5·9장의 DART 줄, `docs/TRD.md` 규칙 조건(재무·공시)과 11장, `docs/toss-api.md`(문서 모양), `backend/src/krx_trade_scenario/outbound.py`.

되짚기: "재무와 공시"(#67)가 DART 를 부를 수 있게, 고유번호 찾기·분기 재무 다섯 값·공시 목록·최대주주 지분 변동 공시·호출 한도·키가 로그에 남는지를 확인해 `docs/dart-api.md` 로 남긴다. 지금은 DART 를 부르는 코드도 문서도 없다.

어긋남과 정한 것:
- 이슈는 OpenDartReader 를 쓸지 직접 부를지를 정하라고 한다. DART Open API 는 키를 주소의 `crtfc_key` 에 싣는다. OpenDartReader 는 requests(urllib3)로 부르고 urllib3 는 DEBUG 로그에 요청 경로(쿼리 포함)를 남긴다. 이미 httpx 로그를 막고 주소를 오류에서 지우는 `outbound.call` 이 있으므로 **DART Open API 를 `outbound.call` 로 직접 부르기로 한다** (Claude 가 정함). 버린 대안: OpenDartReader + urllib3 로그 끄기 (pandas 의존이 늘고, 라이브러리 안의 다른 로그·예외 메시지까지 막아야 한다). 라이브러리의 로그 동작은 소스를 읽어 확인해 적는다.
- 실제 조회: 사용자가 키를 이미 `.env` 에 넣었으므로 Claude 가 임시 폴더의 조회 스크립트로 `.env` 의 키를 읽어 셀트리온(068270)을 조회한다. 키는 출력하지 않는다. 조회 전용 API 라 주문·쓰기가 없다.

사용자만 정할 것: 없음 (연결/별도, 단독/누적 계산은 이슈 #67 이 둘 다 두기로 정했고, 조사는 사실만 적는다).

만들 것: `docs/dart-api.md`, `docs/TRD.md` 11장·2장 표(OpenDartReader 줄)의 DART 줄, `REQUIREMENTS.md` 9장의 DART 줄 수정. 임시 폴더의 조회 스크립트(저장소에 넣지 않음).
만들지 않을 것: 저장소 코드, `KRX_DART_KEY` 설정 코드 (#67).
완료 기준: 이슈의 다섯 가지 그대로.
이슈 카테고리: RESEARCH (사실 확인과 문서만, 코드 없음).

### 2026-12-11 16:04 before 7. 이슈 카테고리 확정

`RESEARCH`. 이슈 라벨과 같다.

### 2026-12-11 16:04 before 8. 과거 기록 확인

겹치는 기록: `work_history/0003-toss-api-spec.md`, `work_history/0061-toss-quote-apis.md` (같은 `RESEARCH`, 바깥 API 확인 → 문서). 그 절차를 따른다: 공식 문서 → 임시 폴더의 조회 스크립트(키는 출력하지 않음) → 가짜 값으로 문서에 옮김. #61 회고에서 겪은 gzip 본문 문제를 피하려고 httpx 로 부른다(자동으로 풀림).

### 2026-12-11 16:04 before 9. 플랜 작성

1. 공식 개발가이드(opendart.fss.or.kr)에서 고유번호·단일회사 재무·공시검색·지분공시·오류 코드·한도를 읽는다 → 확인: 경로와 매개변수, 출처 주소가 기록에 있다
2. OpenDartReader 소스에서 키를 싣는 방법과 로그를 확인한다 → 확인: 직접 부르기 결정의 근거가 기록에 있다
3. 임시 폴더 조회 스크립트로 셀트리온을 조회한다 (고유번호, 최근·직전·전년 같은 분기 재무, 90일 공시, 재무 없는 종목) → 확인: 키가 출력에 없고, 계정 이름·단위·누적 여부가 출력에 있다
4. `docs/dart-api.md` 를 쓰고 TRD·REQUIREMENTS 의 DART 줄을 고친다 → 확인: 이슈 완료 기준 다섯 가지, `grep` 로 키 값이 저장소에 없음

### 2026-12-11 16:06 RESEARCH 1. 조사 (공식 문서와 OpenDartReader 소스)

공식 개발가이드를 읽었다 (주소는 `docs/dart-api.md` 의 출처 절에 옮긴다).
- 키는 모든 요청의 `crtfc_key` 매개변수(40자)로 싣는다. 고유번호는 `corpCode.xml` (ZIP 안의 CORPCODE.xml), 공시는 `list.json`, 분기 재무는 `fnlttSinglAcntAll.json` (`fs_div` CFS/OFS, `reprt_code` 11013/11012/11014/11011), 최대주주 변동은 정기보고서의 `hyslrChgSttus.json`, 지분 공시는 `majorstock.json`(대량보유), `elestock.json`(임원·주요주주).
- 상태 코드 표(000, 010, 011, 012, 013, 020 …). 020 "일반적으로 20,000건 이상의 요청" — 기간 단위는 가이드에 없다.
- `list.json` 에 "최대주주 변경" 전용 상세 유형은 없다. 지분공시는 D001~D005, 거래소의 I004.

OpenDartReader 0.4.0 소스: `requests.get(url, params={'crtfc_key': ...})`. 키는 주소의 쿼리로 나가므로 urllib3 의 DEBUG 로그(`"GET /api/...?crtfc_key=..."`)에 남는다. 오류 상태는 `print` 하고 빈 DataFrame 을 돌려줘 실패를 구분할 수 없다. 작업 폴더에 `docs_cache/` 를 만들고, import 할 때 TLS 경고를 전역으로 끈다. pandas·bs4·lxml·click 의존. → **OpenDartReader 를 쓰지 않고 `outbound.call` 로 직접 부른다** (Claude 가 정함, 이유는 위).

### 2026-12-11 16:08 RESEARCH 1. 조사 (실제 조회와 문서)

임시 폴더의 조회 스크립트(`dart_probe.py`, `dart_probe2.py`, 저장소에 넣지 않음)로 `.env` 의 키를 읽어 16:10 경 셀트리온(068270)을 조회했다. 조회 API 만 불렀고 출력에서 키를 가렸다.
- 고유번호: `corpCode.xml` ZIP 3.6MB, 회사 120,258 / 상장 4,024. 셀트리온 `00413046`.
- 재무: 2026 3Q·반기·1Q, 2025 3Q·사업보고서 모두 `000`, 2026 사업보고서 `013`. 계정은 `account_id` 로 골라야 한다 (순이익 이름이 "분기순이익"/"당기순이익"으로 바뀜). IS 는 `thstrm`=분기 단독·`thstrm_add`=누적, CF 는 `thstrm`=누적만, BS 는 분기말 잔액. 2026 3Q 의 `frmtrm_q_amount` 가 2025 3Q 의 `thstrm_amount` 와 같음을 맞춰 봤다.
- 공시: 90일 23건, 지분공시(D) 8건(대량보유 2, 임원·주요주주 6). "최대주주변경" 공시는 없음. `majorstock`·`elestock` 은 기간 없이 오래된 것부터 전부. `hyslrChgSttus` 는 변동 없으면 모든 칸 `"-"`.
- 오류: 가짜 키 → 200 `{"status":"010"}`, 없는 고유번호 → 200 `{"status":"013"}`. 응답 헤더에 한도 정보 없음.
- 한도: 가이드의 020 설명(20,000건)뿐. 웹 검색으로도 기간 단위를 찾지 못했다.

문서: `docs/dart-api.md` 를 새로 썼고(금액·접수번호는 가짜), `docs/TRD.md` 2장 표의 재무·공시 줄(OpenDartReader → 직접 호출)과 11장의 DART 줄, `REQUIREMENTS.md` 9장의 DART 줄을 남은 사실만 남기도록 고쳤다. `grep` 으로 키 값이 `.env` 밖 어디에도 없음을 확인했다.

완료 기준 대조: 1) 고유번호·분기 재무·공시 목록·최대주주 지분 변동 절과 출처 있음 2) 절마다 "확인하지 못함" 있음 3) 재무가 없을 때 모양(4절) 있음 4) TRD 11장·REQUIREMENTS 9장 고침 5) 키 없음.

### 2026-12-11 16:12 RESEARCH 2. 완료 확인

남은 것(금융업·연결 없는 회사의 계정, 한도의 기간, "최대주주변경" 제목)은 #67 에 지장이 없다고 알렸다. 사용자가 "완료"라고 했다.

### 2026-12-11 16:13 after 1. 테스트·검사 통과

백엔드: pytest 273 passed, ruff check·format 통과, 함수 길이 검사 통과. 화면: npm test, lint, build, check:api 통과. 문서만 바뀌었다.

### 2026-12-11 16:14 after 2. 커밋 · 푸시 · PR

https://github.com/timonPark/krx-trade-scenario/pull/86

### 2026-12-11 16:17 after 3. PR 확인

사용자가 "네 머지해주세요"라고 했다. 추가 의견 없음.

### 2026-12-11 16:17 after 4. 머지

`gh pr merge 86 --squash` 가 처음에 "Base branch was modified" 로 실패했다. main 은 바뀌지 않았고 PR 은 CLEAN 이었다. 바로 다시 돌려 머지됐다 (adbe9b0).

### 2026-12-11 16:17 after 5. 회고

1. 도구: 기록 파일을 만드는 명령을 `scripts/work_history.py` 에 더한다 (`new <번호> <영문 이름>`)
   - 겪은 일: before 5 에서 기록을 손으로 만들며 빈 칸을 공백 두 개로 적어, before 7 의 `set` 이 "이미 채워져 있다"로 실패했다. 파일을 고쳐 다시 돌렸다.
   - 고칠 곳: `scripts/work_history.py` 에 이슈 제목을 `gh` 로 읽어 양식대로 파일을 만드는 `new` 를 더하고, `docs/issue-workflow/README.md` before 5 의 "하는 일"을 그 명령으로 바꾼다.
2. 도구: 푸시 직후 머지가 "Base branch was modified" 로 실패하면 한 번 다시 돌린다
   - 겪은 일: after 4 에서 기록 커밋을 푸시한 바로 뒤 `gh pr merge` 가 실패했고, main 은 그대로였으며 다시 돌리자 머지됐다.
   - 고칠 곳: `docs/issue-workflow/README.md` after 4 의 "하는 일"에 한 줄.

### 2026-12-11 16:17 after 6. 최종 기록

결과: `docs/dart-api.md` 를 만들고 TRD·REQUIREMENTS 의 DART 줄을 고쳤다. DART 는 `outbound.call` 로 직접 부른다. #67 "재무와 공시"가 이 문서를 따른다.

### 2026-12-11 16:19 after 5. 회고 (바로잡음)

회고 제안 1(기록 생성 명령)을 거둔다. 빈 칸을 공백 두 개로 적은 것은 양식을 정확히 옮기지 않은 Claude 의 실수이고, 환경의 문제가 아니다. 사용자가 지적했다. 남는 제안은 2(머지 재시도 안내) 하나다.

### 2026-12-11 16:20 after 5. 회고 (바로잡음 2)

제안 2도 거둔다. 한 번 생긴 일시적 오류였고 다시 돌려 바로 풀렸다. 이번 회고의 제안은 없음. 사용자가 반영하지 않기로 했다.
