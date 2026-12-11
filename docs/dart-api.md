# DART Open API

이 프로그램이 재무와 공시를 받는 DART(금융감독원 전자공시시스템) Open API 의 사실이다. M2(조회와 수집)의 "재무와 공시"(#67)가 이 문서를 따른다.

출처는 OpenDART 공식 개발가이드와, 사용자의 키로 한 실제 조회다. 실제 조회는 2026-12-11 16시경 셀트리온(068270)을 대상으로 조회 API 만 불렀다. 아래에서 "실제 호출"이라고 적은 것이 그 결과이고, 금액과 접수번호는 가짜로 바꿨다. 고유번호(`corp_code`)와 계정 ID 는 공개된 값이라 그대로 적는다.

- 개발가이드 목록: https://opendart.fss.or.kr/guide/main.do
- 고유번호: https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019018
- 공시검색: https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019001
- 단일회사 전체 재무제표: https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS003&apiId=2019020
- 최대주주 변동현황: https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS002&apiId=2019008
- 대량보유 상황보고: https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS004&apiId=2019021
- 임원·주요주주 소유보고: https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS004&apiId=2019022
- OpenDartReader 0.4.0 소스: https://github.com/FinanceData/OpenDartReader

표기: **확인함** 은 문서나 실제 호출로 확인한 사실, **확인하지 못함** 은 아직 확인하지 못한 것이다.

## 1. 키와 부르는 방법

**확인함** (개발가이드, OpenDartReader 소스)

- 키는 40자 문자열 하나다. https://opendart.fss.or.kr 에서 회원가입 후 인증키 신청으로 발급받는다.
- 모든 요청은 `GET https://opendart.fss.or.kr/api/<이름>.json` 이고, 키를 쿼리 매개변수 `crtfc_key` 로 싣는다. 즉 **키가 요청 주소 안에 있다.**
- 이 프로그램에서는 환경변수 `KRX_DART_KEY` 로 받는다. 모든 계정이 함께 쓴다 (REQUIREMENTS 2장).

**정함: OpenDartReader 를 쓰지 않고 `outbound.call` 로 직접 부른다** (구현 쪽이 정함).

- OpenDartReader 는 `requests.get(url, params={'crtfc_key': ...})` 로 부른다. 키가 주소의 쿼리로 나가고, urllib3 는 DEBUG 로그에 요청 경로를 쿼리째 남긴다.
- 오류 상태(예: `013`, `020`)를 `print` 하고 빈 DataFrame 을 돌려준다. 그래서 "자료 없음"과 "실패"를 가를 수 없다.
- 그 밖에 작업 폴더에 `docs_cache/` 를 만들고, import 할 때 TLS 경고를 전역으로 끈다. pandas, bs4, lxml, click 에 기댄다.
- `outbound.call` 은 httpx·httpcore 로그를 WARNING 으로 올려 두었고, 닿지 못하면 주소를 담지 않은 `Unreachable` 을 던진다. 그래서 키가 로그와 오류에 나가지 않는다. 다만 응답 객체의 `request.url` 에는 키가 있으므로, 그 값을 로그·오류 메시지·응답에 넣지 않는다.

## 2. 응답의 상태

**확인함** (개발가이드. 실제 호출)

- HTTP 상태는 오류에도 200 이다. 성공과 실패는 본문의 `status` 로 가른다.

```json
{ "status": "013", "message": "조회된 데이타가 없습니다." }
```

| `status` | 뜻 | 이 프로그램이 할 일 |
|---|---|---|
| `000` | 정상 | |
| `010` | 등록되지 않은 키 (실제 호출: "등록되지 않은 인증키입니다.") | 키 오류로 `missing` |
| `011` | 사용할 수 없는 키 | 키 오류 |
| `012` | 접근할 수 없는 IP | 키 오류 |
| `013` | 조회된 데이타가 없음 (실제 호출: 아직 나오지 않은 보고서, 없는 고유번호) | 자료 없음 |
| `014` | 파일이 존재하지 않음 | 자료 없음 |
| `020` | 요청 제한 초과 | 실패 |
| `021` | 조회 가능한 회사 개수 초과(최대 100건) | |
| `100` | 필드의 부적절한 값 | 실패 (코드 잘못) |
| `101` | 부적절한 접근 | 실패 |
| `800` | 시스템 점검 | 실패 |
| `900` | 정의되지 않은 오류 | 실패 |
| `901` | 개인정보 보유기간 만료 키 | 키 오류 |

**확인하지 못함**

- 없음.

## 3. 고유번호 찾기

**확인함** (개발가이드. 실제 호출)

```
GET https://opendart.fss.or.kr/api/corpCode.xml?crtfc_key=<키>
```

- 종목코드로 바로 찾는 API 는 없다. 모든 회사의 목록을 ZIP 하나로 받는다. ZIP 안에는 `CORPCODE.xml` 하나가 있다.
- 실제 호출: 약 3.6MB, 회사 120,258개 가운데 `stock_code` 가 있는 상장사 4,024개.
- 항목마다 `corp_code`(8자리), `corp_name`, `corp_eng_name`, `stock_code`(6자리, 상장사만. 비상장사는 공백), `modify_date`(YYYYMMDD).

```xml
<list>
  <corp_code>00413046</corp_code>
  <corp_name>셀트리온</corp_name>
  <corp_eng_name>Celltrion, Inc.</corp_eng_name>
  <stock_code>068270</stock_code>
  <modify_date>20260325</modify_date>
</list>
```

- 목록이 크므로 받아서 종목코드 → 고유번호 표로 두고 하루 한 번 새로 받는다.

**확인하지 못함**

- 같은 `stock_code` 가 둘 이상인 경우가 있는지. 셀트리온은 하나였다.

## 4. 분기 재무

**확인함** (개발가이드. 실제 호출)

```
GET https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json
    ?crtfc_key=<키>&corp_code=00413046&bsns_year=2026&reprt_code=11014&fs_div=CFS
```

- `bsns_year`: 사업연도 4자리 (2015년 이후).
- `reprt_code`: `11013` 1분기, `11012` 반기, `11014` 3분기, `11011` 사업보고서(연간).
- `fs_div`: `CFS` 연결, `OFS` 별도. 셀트리온은 둘 다 왔다.
- 응답 `list` 의 줄마다 `sj_div`(BS 재무상태표, IS 손익계산서, CIS 포괄손익계산서, CF 현금흐름표, SCE 자본변동표), `account_id`, `account_nm`, `thstrm_amount`, `thstrm_add_amount`, `frmtrm_q_amount`, `frmtrm_add_amount`, `frmtrm_amount`, `currency`(KRW), `rcept_no` 가 있다. 금액은 원 단위 정수 문자열이다.
- 한 번에 받는 줄 수는 수백 개다 (실제 호출: 3분기 254줄, 1분기 239줄).

**계정은 `account_id` 로 고른다.** `account_nm` 은 보고서마다 바뀐다: 순이익이 1·3분기는 "분기순이익", 사업보고서는 "당기순이익"이었다.

| 값 | `sj_div` | `account_id` | 실제 호출의 `account_nm` |
|---|---|---|---|
| 매출액 | IS | `ifrs-full_Revenue` | 매출액 |
| 영업이익 | IS | `dart_OperatingIncomeLoss` | 영업이익 |
| 당기순이익 | IS | `ifrs-full_ProfitLoss` | 분기순이익 / 당기순이익 |
| 매출채권 | BS | `ifrs-full_CurrentTradeReceivables` | 매출채권 (장기매출채권은 `ifrs-full_NoncurrentTradeReceivables` 로 따로 있다) |
| 영업활동 현금흐름 | CF | `ifrs-full_CashFlowsFromUsedInOperatingActivities` | 영업활동으로 인한 현금흐름 |

`ifrs-full_ProfitLoss` 는 IS, CIS, SCE 에 모두 나온다. IS 줄을 쓰고, IS 에 없으면 CIS 줄을 쓴다. 지배기업 소유주 몫은 `ifrs-full_ProfitLossAttributableToOwnersOfParent` 로 따로 있다.

**금액 칸의 뜻은 표마다 다르다** (실제 호출로 확인, 3분기 보고서 기준).

| 표 | `thstrm_amount` | `thstrm_add_amount` | `frmtrm_q_amount` | `frmtrm_add_amount` |
|---|---|---|---|---|
| IS (손익) | 그 분기 3개월 단독 | 연초부터 누적 (9개월) | 전년 같은 분기 단독 | 전년 같은 기간 누적 |
| CF (현금흐름) | 연초부터 누적 (9개월) | 없음 | 전년 같은 기간 누적 | 없음 |
| BS (재무상태) | 분기말 잔액 | 없음 | 없음 | 없음 (`frmtrm_amount` 는 직전 사업연도말 잔액) |

- 1분기 보고서는 IS 의 단독과 누적이 같은 값이다.
- 사업보고서(`11011`)의 IS 는 `thstrm_amount` 가 연간 값이고 `thstrm_add_amount` 는 빈 문자열이다. 4분기 단독은 "연간 − 3분기 누적"으로 구한다.
- CF 의 단독은 "이번 누적 − 앞 분기 누적"으로 구한다 (1분기는 누적이 곧 단독).
- 맞춰 봄: 2026 3분기의 `frmtrm_q_amount`(전년 같은 분기 단독)는 2025 3분기 보고서의 `thstrm_amount` 와 같았다. 2026 3분기 CF 누적에서 반기 CF 누적을 빼면 3분기 단독이 된다.

실제 호출의 모양 (금액은 가짜):

```json
{
  "status": "000",
  "message": "정상",
  "list": [
    {
      "rcept_no": "20260000000001", "reprt_code": "11014", "bsns_year": "2026",
      "corp_code": "00413046", "sj_div": "IS", "sj_nm": "손익계산서",
      "account_id": "ifrs-full_Revenue", "account_nm": "매출액",
      "thstrm_nm": "제 36 기 3분기", "thstrm_amount": "1500000000000", "thstrm_add_amount": "4100000000000",
      "frmtrm_q_nm": "제 35 기 3분기", "frmtrm_q_amount": "1000000000000", "frmtrm_add_amount": "2800000000000",
      "ord": "1", "currency": "KRW"
    }
  ]
}
```

**"최근 분기"를 정하는 법**

- 보고서가 나오는 날: 분기·반기보고서는 분기말부터 45일 안, 사업보고서는 사업연도말부터 90일 안에 낸다 (자본시장법 제159조·제160조). 실제 호출의 셀트리온 접수일: 2026 3분기 11-16, 반기 08-14, 2025 사업보고서 2026-03-16.
- 아직 나오지 않은 보고서는 `013` 이다 (실제 호출: 2026 사업보고서).
- 그래서 오늘에서 가까운 분기부터 거꾸로 `(사업연도, reprt_code)` 를 하나씩 불러 처음 `000` 인 것을 최근 분기로 쓴다. 기한이 지나도 늦게 내는 회사가 있으므로 날짜로 정하지 않고 부른 결과로 정한다.
- 세 분기(최근, 직전, 전년 같은 분기)는 최근 분기의 보고서 하나와, 직전 분기의 보고서 하나로 받는다. 전년 같은 분기의 IS 는 `frmtrm_q_amount`·`frmtrm_add_amount` 로 오지만, BS 와 CF 의 단독을 구하려면 전년 보고서도 받는다. 최근 분기가 1분기거나 4분기(사업보고서)면 누적에서 앞 분기를 빼기 위해 보고서를 하나 더 받는다.

**재무가 없을 때**

- 보고서가 없거나 회사가 없으면 HTTP 200, 본문 `{"status": "013", "message": "조회된 데이타가 없습니다."}` 이고 `list` 가 없다 (실제 호출: 2026 사업보고서, 없는 고유번호 `99999999`).
- 보고서는 있는데 계정 하나가 없으면 그 줄이 없다. 0 으로 채우지 않고 비운다.

**정함** (구현 쪽이 정함, #67)

- 최근 분기: 오늘 전에 끝난 분기부터 거꾸로 네 분기까지, 분기마다 `CFS` 다음 `OFS` 를 불러 처음 줄이 있는 보고서. 그때 고른 연결/별도를 세 분기에 같이 쓴다 (분기마다 섞이지 않게).
- 손익 세 값(매출액, 영업이익, 순이익)은 손익계산서(IS)에 없으면 포괄손익계산서(CIS)에서 찾는다. 손익을 포괄손익계산서 하나로 내는 회사가 있기 때문이다.
- 매출채권은 잔액이라 단독과 누적에 같은 값을 둔다.
- 값이 숫자가 아니거나 날짜 모양이 다르면 그 칸(재무 또는 공시) 전체를 `dart_failed` 로 비운다. 현재가·일봉은 그대로 둔다.
- "종목 자료"의 `missing` 이유: `no_dart_key`(키 없음), `dart_unreachable`(닿지 못함), `dart_key_refused`(010·011·012·901), `dart_failed`(그 밖의 상태나 예상 밖 값), `not_in_dart`(고유번호 없음), `no_report`(보고서 없음), `not_in_report`(계정 줄이나 그 보고서의 값이 없음), `no_previous_report`(단독을 구할 같은 해 앞 분기 보고서 없음). 항목은 `financials`, `financials.2026Q3`, `financials.2026Q3.revenue`, `disclosures`.

**확인하지 못함**

- 연결재무제표가 없는 회사(자회사가 없는 회사)에서 `CFS` 가 `013` 인지. 위처럼 `OFS` 로 다시 받게 했으나 실제 회사로 보지 않았다.
- 금융업(은행, 보험, 증권)의 계정. 매출액·영업이익 계정이 다를 것으로 보이나 부르지 않았다.
- 정정 보고서가 나왔을 때 같은 요청이 정정된 값을 주는지.
- 12월 결산이 아닌 회사(3월·6월 결산). 분기 이름과 "오늘 전에 끝난 분기"를 12월 결산으로 정하므로, 이런 회사는 보고서의 분기와 어긋날 수 있다.

## 5. 공시 목록

**확인함** (개발가이드. 실제 호출)

```
GET https://opendart.fss.or.kr/api/list.json
    ?crtfc_key=<키>&corp_code=00413046&bgn_de=20260912&end_de=20261211&page_count=100
```

- `bgn_de`, `end_de`: YYYYMMDD. `corp_code` 를 주면 기간 제한은 가이드에 없다 (주지 않으면 3개월).
- `page_count`: 1~100, 기본 10. `page_no` 로 이어 받는다. 응답에 `total_count`, `total_page` 가 있다.
- `pblntf_ty`: A 정기공시, B 주요사항보고, C 발행공시, D 지분공시, E 기타공시, F 외부감사관련, G 펀드공시, H 자산유동화, I 거래소공시, J 공정위공시. 주지 않으면 모두.
- 항목마다 `corp_cls`, `corp_name`, `corp_code`, `stock_code`, `report_nm`(제목), `rcept_no`(14자리), `flr_nm`(낸 사람), `rcept_dt`(YYYYMMDD), `rm`(비고: "유" 유가증권시장본부 소관, "코" 코스닥, "공" 공정위, "정" 정정 등).
- 최근 것부터 온다 (`sort_mth` 기본 `desc`).
- 실제 호출: 셀트리온 90일 23건, 한 쪽에 다 왔다. 그 가운데 지분공시(D) 8건.
- 공시의 "종류"는 응답에 없다. 종류가 필요하면 `pblntf_ty` 를 바꿔 부르거나, 제목(`report_nm`)으로 가른다. **정함** (#67): 유형 열 개를 하나씩 불러 그 유형의 이름을 붙인다. 실제 호출: 유형별로 부른 합이 전체 조회와 같은 23건이었다. 쪽은 `total_page` 까지 이어 받는다.
- 제목 뒤에 공백이 붙어 오는 것이 있다 (실제 호출). 앞뒤 공백을 지운다.

실제 호출의 한 항목 (접수번호는 가짜):

```json
{
  "corp_code": "00413046", "corp_name": "셀트리온", "stock_code": "068270", "corp_cls": "Y",
  "report_nm": "주식등의대량보유상황보고서(일반)", "rcept_no": "20260000000002",
  "flr_nm": "셀트리온홀딩스", "rcept_dt": "20261027", "rm": ""
}
```

**확인하지 못함**

- 없음.

## 6. 최대주주 지분 변동 공시

**확인함** (개발가이드. 실제 호출)

공시 목록에 "최대주주 변경" 전용 유형은 없다. 관련된 것은 셋이다.

| 출처 | 무엇 | 실제 호출 |
|---|---|---|
| `list.json` 의 지분공시(D) `주식등의대량보유상황보고서` | 5% 이상 보유자(최대주주 포함)의 지분 변동. `flr_nm` 이 낸 사람 | 90일에 2건, 낸 사람은 최대주주인 셀트리온홀딩스 |
| `list.json` 의 지분공시(D) `임원ㆍ주요주주특정증권등소유상황보고서` | 임원과 10% 이상 주주의 보유 변동 | 90일에 6건, 모두 임원 |
| `list.json` 의 거래소공시(I) 제목 "최대주주변경" | 최대주주가 바뀜 | 90일에 없음 |

대량보유 보고의 내용은 `majorstock.json` 으로 받는다.

```
GET https://opendart.fss.or.kr/api/majorstock.json?crtfc_key=<키>&corp_code=00413046
```

- 기간·쪽 매개변수가 없다. 그 회사의 모든 보고가 **오래된 것부터** 온다 (실제 호출).
- 항목마다 `rcept_no`, `rcept_dt`(YYYY-MM-DD), `report_tp`, `repror`(보고자), `stkqy`(보유 주식 수), `stkqy_irds`(증감), `stkrt`(보유 비율 %), `stkrt_irds`(비율 증감), `ctr_stkqy`, `ctr_stkrt`(주요 계약 체결 주식), `report_resn`(사유, 줄바꿈 포함). 숫자는 쉼표가 든 문자열이다 (`"62,385,512"`).

```json
{
  "rcept_no": "20260000000003", "rcept_dt": "2026-10-27", "corp_code": "00413046", "corp_name": "셀트리온",
  "report_tp": "일반", "repror": "셀트리온홀딩스", "stkqy": "70,000,000", "stkqy_irds": "-500,000",
  "stkrt": "30.00", "stkrt_irds": "-0.20", "ctr_stkqy": "20,000,000", "ctr_stkrt": "9.00",
  "report_resn": "주식담보대출 만기연장 /\n보고자 주식매도"
}
```

- `elestock.json`(임원·주요주주)도 같은 모양으로 오래된 것부터 온다. `rcept_dt` 는 YYYY-MM-DD.
- 정기보고서의 `hyslrChgSttus.json`(최대주주 변동현황, `bsns_year`·`reprt_code` 필요)은 셀트리온의 2026 3분기와 2025 사업보고서에서 모든 칸이 `"-"` 였다. 변동이 없으면 이렇게 온다. 분기에 한 번이라 블록딜 같은 사건을 바로 알 수 없다.

**정함** (구현 쪽이 정함): "최대주주 지분 변동 공시"는 `list.json` 의 항목 가운데 제목에 "최대주주"가 든 것과, 제목이 `주식등의대량보유상황보고서` 로 시작하고 낸 사람(`flr_nm`)이 최대주주인 것으로 표시한다. 최대주주는 `majorstock.json` 의 마지막(가장 최근) 보고들 가운데 `stkrt` 가 가장 큰 보고자로 본다. 증감(`stkrt_irds`)이 필요하면 `rcept_no` 로 `majorstock.json` 의 항목을 찾는다.

**확인하지 못함**

- 거래소공시의 "최대주주변경" 제목의 정확한 모양. 90일 안에 그런 공시가 없었다.
- 블록딜(시간외 대량매매)이 따로 공시되는지. 대량보유 보고의 사유(`report_resn`)로만 드러나는 것으로 보이나 사례를 보지 못했다.

## 7. 호출 한도

**확인함** (개발가이드의 상태 표)

- `020` 의 설명: "일반적으로는 20,000건 이상의 요청에 대하여 이 에러 메시지가 발생되나, 요청 제한이 다르게 설정된 경우에는 이에 준하여 발생됩니다."
- 응답 헤더에 한도 정보는 없다 (실제 호출).

**확인하지 못함**

- 20,000건이 하루 단위인지. 가이드에 기간이 없고, FAQ "오픈API 이용한도는 어떻게 되나요?"는 열지 못했다. 이 프로그램은 "종목 자료"를 한 번 볼 때 약 20번 부른다 (재무 보고서 5~9번, 공시 유형 열 번, 대량보유 한 번, 하루 첫 요청이면 고유번호 한 번). 하루 수백 번을 봐도 한도에 닿지 않는다.

## 구현이 기억할 것

- `crtfc_key` 가 주소에 있다. `outbound.call` 로만 부르고, 응답의 `request.url` 을 어디에도 남기지 않는다.
- 성공·실패는 HTTP 상태가 아니라 본문의 `status` 로 가른다. `013` 은 "자료 없음"이지 실패가 아니다.
- 계정은 `account_id` 로 고른다. 손익(IS)은 단독·누적이 둘 다 오고, 현금흐름(CF)은 누적만 온다.
- 고유번호 목록(약 3.6MB)은 하루 한 번 받는다.
- 금액은 원 단위 정수 문자열, 지분 숫자는 쉼표가 든 문자열이다.
