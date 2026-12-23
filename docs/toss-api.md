# 토스증권 Open API

이 프로그램이 쓰는 토스증권 Open API 의 사실이다. 1~6절은 M1(계정과 연결 설정)의 토스 키 저장(#8)과 IP 허용 확인(#9), 7~10절은 M2(조회와 수집)의 현재가·일봉·매수 가능 금액(#61)이다. 11절은 M4(전략 작성)의 종목 상태와 구분(#158)이다. 주문은 M6 이후에 따로 확인한다.

출처는 토스증권의 공식 문서 두 개와, 사용자가 본인 키로 한 실제 조회다. 1~6절의 조회는 2026-12-08 에 토큰 발급과 계좌 목록만, 7~10절의 조회는 2026-12-11 08:19 (장 시작 전, 넥스트레이드 프리마켓 시간)에 시세와 매수 가능 금액만 했다. 주문은 내지 않았다. 아래에서 "실제 호출"이라고 적은 것이 그 결과이고, 값은 모두 가짜로 바꿨다.

- 개요: https://openapi.tossinvest.com/openapi-docs/overview.md
- FAQ: https://openapi.tossinvest.com/openapi-docs/faq.md

- 명세 (#158 에서 찾음, 2026-12-23): https://openapi.tossinvest.com/openapi-docs/latest/openapi.json (키 없이 받는다. 버전 1.2.32). API 마다 요청·응답 필드와 오류 모양이 있다. 1~10절은 이 명세를 보기 전에 썼다.

개요와 FAQ 는 개별 API 의 응답 필드를 설명하지 않는다. 같은 사이트의 `llms.txt`, `openapi.json` 은 403, `openapi-docs/` 목록은 404 로 읽을 수 없었다. 그래서 응답 필드 몇 가지는 "확인하지 못함"이다.

표기: **확인함** 은 문서에 적힌 사실, **확인하지 못함** 은 문서에 없어 실제 호출이나 다른 출처가 필요한 것이다.

## 1. 토스 키의 구성

**확인함** (개요, "시작하기" 1번)

- 값은 두 가지다: `client_id`, `client_secret`.
- 발급: 토스증권 WTS 에 로그인해 설정 > Open API 에서 발급받는다.
- `client_id` 의 모양은 `tsck_live_...` 이다 (개요의 예시 `tsck_live_example-client-id`).
- 계좌 비밀번호, 인증서 같은 다른 값은 없다.

## 2. 토큰 발급

**확인함** (개요, "시작하기" 3번과 기능 목록. FAQ, 인증·접속)

```
POST https://openapi.tossinvest.com/oauth2/token
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials&client_id=<client_id>&client_secret=<client_secret>
```

- OAuth 2.0 Client Credentials 방식이다.
- 응답 JSON 의 `access_token` 을 이후 호출의 `Authorization: Bearer <access_token>` 에 쓴다.
- **클라이언트당 유효한 토큰은 하나다.** 새로 발급하면 직전 토큰은 바로 무효가 되어 `401 token-revoked` 를 받는다. 여러 프로세스가 같은 키를 쓰면 하나의 토큰을 함께 써야 한다 (FAQ).
- 만료된 토큰은 `401 expired-token` 을 받는다. 새로 발급해 다시 시도한다.
- 토큰 발급 호출의 한도는 `AUTH` 그룹 초당 5회다.

**확인함** (실제 호출)

성공하면 200 이고 본문은 이 모양이다.

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmYWtlIn0.ZmFrZS1zaWduYXR1cmU",
  "token_type": "Bearer",
  "expires_in": 86399
}
```

- `access_token` 은 점으로 나뉜 세 부분의 JWT 모양 문자열이다.
- `token_type` 은 여섯 글자의 영문이다 (`Bearer` 로 보인다. 실제 값은 가려서 보지 않았다).
- **토큰 유효기간은 약 24시간이다** (`expires_in` 이 86399 초).
- 응답 헤더에 `X-RateLimit-Limit: 5`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` 이 온다.

**확인하지 못함**

- 갱신(refresh) 절차. 응답에 `refresh_token` 이 없었다. 만료되면 새로 발급한다.

## 3. 계좌 목록과 계좌 지정

**확인함** (개요, 기능 목록과 "시작하기" 4번, 에러 표)

```
GET https://openapi.tossinvest.com/api/v1/accounts
Authorization: Bearer <access_token>
```

- 계좌·자산, 주문, 조건주문 API 는 `X-Tossinvest-Account: <accountSeq>` 헤더로 계좌를 지정한다. 예시 값은 `1`, `3` 같은 작은 정수다.
- 헤더가 없으면 `400 account-header-required`, 가리키는 계좌가 없으면 `404 account-not-found`.
- 계좌 목록 호출의 한도는 `ACCOUNT` 그룹 초당 1회로, 가장 낮다.
- 국내 주식 주문은 투자자지시 거래소가 통합(SOR)인 계좌에서만 접수된다. 아니면 `422 investor-exchange-not-integrated` (FAQ). 연결 단계에서 이 설정을 알 수 있는지는 확인하지 못했다.

**확인함** (실제 호출)

`X-Tossinvest-Account` 헤더 없이 200 을 받았다. 본문은 이 모양이다.

```json
{
  "result": [
    { "accountNo": "12345678901", "accountSeq": 1, "accountType": "BROKERAGE" }
  ]
}
```

- `accountNo`: 계좌번호. 11자리 숫자로 된 문자열이다. 화면에는 뒤 4자리만 남기고 가린다.
- `accountSeq`: 계좌를 가리키는 정수. `X-Tossinvest-Account` 헤더에 이 값을 넣는다.
- `accountType`: 계좌 종류. 아홉 글자의 영문 대문자였다. 위 예시의 `BROKERAGE` 는 가짜 값이다.
- 응답 헤더의 `X-RateLimit-Limit` 은 1 이다 (초당 1회).

**확인하지 못함**

- `accountType` 이 가질 수 있는 값의 목록. 계좌가 하나뿐이어서 한 가지만 봤고, 그 값도 가려서 보지 않았다.

## 4. 오류 응답

**확인함** (개요, 에러 응답과 에러 표. FAQ, 인증·접속)

일반 API 의 오류 본문은 이 모양이다. `requestId` 는 응답 헤더 `X-Request-Id` 와 같다. `data` 의 모양은 `code` 마다 다르다.

```json
{
  "error": {
    "requestId": "01HXYZABCDEFG123456789",
    "code": "invalid-request",
    "message": "주문 방향이 올바르지 않습니다.",
    "data": { "field": "side", "allowedValues": ["BUY", "SELL"] }
  }
}
```

| 상황 | 상태 | `code` |
|---|---|---|
| 토큰이 무효하거나 형식이 틀림 | 401 | `invalid-token` |
| `Authorization` 헤더가 없음 | 401 | `edge-blocked` |
| 토큰 만료 | 401 | `expired-token` |
| 새 토큰이 발급되어 이 토큰이 무효 | 401 | `token-revoked` |
| 허용 IP 목록에 없는 주소에서 호출 | 403 | `ip-not-allowed` ("허용되지 않은 IP 주소입니다.") |
| 권한 부족 | 403 | `forbidden` |
| 호출 한도 초과 | 429 | `rate-limit-exceeded`, `edge-rate-limit-exceeded` |

토큰 발급(`/oauth2/token`)의 오류는 위 모양이 아니라 OAuth 2.0 형식이다.

| 상황 | 상태 | 값 |
|---|---|---|
| `client_secret` 이 틀림 | 401 | `invalid_client`. 설명에 `Client authentication failed: client_secret` |
| 파라미터가 빠지거나 형식이 틀림 | 400 | `invalid_request` |
| 허용되지 않은 IP | 문서에 상태가 없다 | `access_denied` |
| 서버 앞단에서 차단 | 403 | `edge-blocked` |

- `invalid_client` 는 허용 IP 설정과 관계없다 (FAQ). 키가 틀린 것과 IP 가 거부된 것은 구분된다.

**확인하지 못함**

- IP 거부 응답에 거부된 IP 주소가 들어 있는지. 문서에 없다.
- 토큰 발급에서 IP 가 거부될 때의 HTTP 상태와 본문 전체 모양 (`access_denied` 라는 값만 문서에 있다).

## 5. 이 PC 의 공인 IP

**확인하지 못함**

- 토스가 호출한 쪽의 공인 IP 를 알려 주는 API 나 화면은 문서에 없다. 4번의 IP 거부 응답에 주소가 들어 있는지도 문서에 없다.
- 그래서 공인 IP 를 보여 주려면 토스 밖의 방법이 필요하다.
- 구현 (#9): 바깥 서비스 `https://api.ipify.org` 에 물어 알아낸다 (사용자가 정함, 2026-12-10). 자세한 것은 TRD 7장.

## 6. 허용 IP 와 가장 가벼운 확인

**확인함** (개요, "시작하기" 2번과 에러 표, 웹소켓 표)

- 허용 IP 는 WTS 설정 > Open API > 허용 IP 관리에서 등록한다. 등록하지 않은 주소의 호출은 403 으로 막힌다.
- 토큰 발급도 IP 를 검사한다 (토큰 발급에서 IP 가 거부되면 `access_denied`).
- 토큰을 가진 채 허용 IP 목록에서 주소가 빠지면 이후 호출이 `403 ip-not-allowed` 를 받고, 웹소켓은 `auth-revoked` 로 끊긴다.

**확인하지 못함**

- 등록할 수 있는 IP 의 개수와 등록 뒤 반영까지 걸리는 시간.
- 문서가 IP 확인용 호출을 따로 정해 두지 않았다. 후보는 토큰 발급 자체(`AUTH` 초당 5회)와 계좌 목록(`ACCOUNT` 초당 1회)이다.
- 허용된 IP 에서 토큰 발급과 계좌 목록이 모두 200 이었다 (실제 호출). 허용되지 않은 IP 에서의 응답은 그런 환경이 없어 보지 못했다.

## 7. 시장: 한국거래소와 넥스트레이드를 합친 값

**확인함** (FAQ. 실제 호출과 네이버 증권 일별시세 비교, 2026-12-11)

- 토스의 국내 시세는 한국거래소(KRX)와 넥스트레이드(NXT, 08:00~20:00 에 거래하는 두 번째 거래소)를 합친 값이다. 거래소를 고르는 매개변수는 없다 (FAQ).
- 토스로 낸 주문도 두 거래소 가운데 한 곳으로 보내져 체결된다 (SOR. 3절의 "통합(SOR) 계좌에서만 주문 접수"). 그래서 **이 프로그램의 시세 기준은 토스가 주는 합친 값이다.** 한국거래소만의 값을 따로 받지 않는다.
- 같은 날 한 종목(넥스트레이드에서도 거래되는 종목)의 토스 일봉과 한국거래소 일별시세를 견주면 이렇게 다르다 (값은 비율을 살린 가짜):

| 값 | 토스 일봉 | 한국거래소 일별시세 | 뜻 |
|---|---|---|---|
| 시가 | 100,000 | 105,400 | 토스는 08:00 넥스트레이드 프리마켓의 첫 체결 |
| 고가·저가 | 같음 | 같음 | |
| 종가 | 103,700 | 102,800 | 토스는 20:00 까지의 마지막 체결 (네이버의 "최종가"와 같다) |
| 거래량 | 1,240,000 | 663,000 | 토스는 두 거래소의 합 |

- 바로 전날은 종가가 같았다. 장 마감 뒤에 가격이 움직인 날만 다르다.
- 넥스트레이드에서 거래되지 않는 종목은 한국거래소 값과 같을 것으로 보지만 확인하지 못했다.

## 8. 현재가

**확인함** (개요: 경로와 "토큰만으로 호출". 실제 호출: 나머지)

```
GET https://openapi.tossinvest.com/api/v1/prices?symbols=005930
Authorization: Bearer <access_token>
```

- 시세는 계좌와 무관해 `X-Tossinvest-Account` 가 필요 없다.
- 종목코드는 6자리 그대로 쓴다 (`A` 를 붙이지 않는다). 영문자가 든 코드도 있다 (`00680K`, [naver-api.md](naver-api.md) 8절).
- 매개변수 이름은 `symbols` 다 (복수형).

```json
{
  "result": [
    { "symbol": "005930", "timestamp": "2026-12-11T08:19:43.000+09:00", "lastPrice": "100000", "currency": "KRW" }
  ]
}
```

- `lastPrice` 는 **문자열**로 된 원 단위 정수다. 숫자로 바꿔 쓴다.
- `timestamp` 는 +09:00 을 붙인 ISO 8601, 밀리초까지.
- 08:19 (한국거래소 장 전, 넥스트레이드 프리마켓 중)에도 그 순간의 체결가가 왔다.
- 기준가(전일 종가)와 등락률은 이 응답에 없다. 랭킹 조회에만 있다 (FAQ).
- 응답 헤더 `X-RateLimit-Limit: 15` (MARKET_DATA 그룹, 초당 15회).

**확인하지 못함**

- 쉼표로 여러 종목을 한 번에 받을 수 있는지 (한 종목만 불렀다).
- 장이 완전히 닫힌 때(20:00 뒤, 휴장일)의 응답. 마지막 체결가가 올 것으로 보지만 보지 못했다.
- 없는 종목코드의 응답 (FAQ 는 상장폐지 종목이 `404 stock-not-found` 라고 한다).

## 9. 일봉

**확인함** (FAQ: 200개, `before`, `adjusted`, 시각 표기. 실제 호출: 나머지)

```
GET https://openapi.tossinvest.com/api/v1/candles?symbol=005930&interval=1d&count=200
Authorization: Bearer <access_token>
```

- 매개변수: `symbol` (단수형, 6자리), `interval` (`1d` 일봉, `1m` 1분봉), `count` (없으면 100개, 최대 200개), `before` (이 시각 이전으로 이어 받기), `adjusted` (기본은 수정주가, `false` 면 당시 실제 가격).
- 계좌 헤더는 필요 없다.

```json
{
  "result": {
    "candles": [
      { "timestamp": "2026-12-11T00:00:00.000+09:00", "openPrice": "100000", "highPrice": "101800", "lowPrice": "97700", "closePrice": "100500", "volume": "68900", "currency": "KRW" },
      { "timestamp": "2026-12-10T00:00:00.000+09:00", "openPrice": "100000", "highPrice": "108800", "lowPrice": "99400", "closePrice": "103700", "volume": "1240000", "currency": "KRW" }
    ],
    "nextBefore": "2026-03-04T00:00:00.000+09:00"
  }
}
```

- **최신 봉이 맨 앞**이다.
- 가격과 거래량은 모두 **문자열**이다.
- **거래대금 필드가 없다.** 필요하면 종가 × 거래량으로 계산한다.
- `timestamp` 는 그 거래일의 자정(+09:00)이다. 시각 부분은 뜻이 없다.
- **진행 중인 오늘 봉이 들어 있다.** 08:19 에 받은 응답의 첫 봉이 그날 봉이었고, 거래량은 프리마켓 체결분뿐이었다. 오늘 봉은 20:00 에 끝난다. 지표는 오늘 봉을 빼고 계산한다.
- **이어 받기는 `nextBefore` 를 쓴다.** `before` 는 넘긴 날짜의 봉을 포함해 돌려준다 (가장 오래된 봉의 날짜를 넘기자 그 봉이 다시 왔다). `nextBefore` 는 받은 것 가운데 가장 오래된 봉의 직전 거래일이다.
- `adjusted=false` 로 받은 200개는 기본 응답과 1개 봉만 달랐다. 기본이 수정주가다 (국내 수정은 "가격 × 수정비율"을 원 단위로 반올림, 거래량은 나누고 버림. FAQ).
- 일봉에도 7절대로 두 거래소를 합친 값이 온다.
- 응답 헤더 `X-RateLimit-Limit: 20` (MARKET_DATA_CHART 그룹, 초당 20회).

**과거 자료로 거슬러 받기** (#114, 2026-12-16 사용자 키로 실제 호출)

- `nextBefore` 를 따라가면 **상장 첫날까지** 온다. 끝에서 `nextBefore` 가 `null` 이다. 셀트리온 27번 5,283개 (2005-07-19 부터), 삼성전자 69번 13,798개 (1975-06-12 부터), 카카오 34번 6,678개 (1999-11-11 부터).
- **5년은 종목당 7번**이다 (200개씩, 세 종목 모두 7번째에 2021-12-16 앞에 닿았다). 약 2,700종목이면 약 19,000번이고, 초당 20회 한도에서 약 16분이다.
- **수정주가는 액면분할을 반영한다.** 카카오 2021-04-15 5:1 분할: 2021-04-07 의 당시 값 542,000원·820,896주가 기본 응답에서는 108,779원·4,090,164주다. 비율은 정확히 5 가 아니라 약 4.98 이고, 가격과 거래량에 같은 비율이 걸린다. 분할일부터는 두 응답이 같다.
- **거래정지 날에도 봉이 있다.** 카카오 분할 정지 기간(2021-04-12 ~ 14)의 봉은 거래량 0, 종가는 직전 거래일 값이다.
- **상장폐지된 종목은 받을 수 없다.** 현대홈쇼핑(057050), 한일현대시멘트(006390), 현진소재(053660) 모두 `404` 에 `{"error": {"code": "stock-not-found", "message": "종목을 찾을 수 없습니다."}}` 다.

**일봉 200개로 지표를 계산할 수 있는가: 된다.**

| 지표 | 필요한 일봉 | 200개로 |
|---|---|---|
| 이동평균 5·20·60·120일 | 각 기간만큼 | 됨 |
| RSI 14 (Wilder) | 15개부터 값이 나오고, 앞쪽의 평활 오차는 봉마다 13/14 배로 준다 | 됨. 180번 넘게 평활하므로 첫 값의 영향이 10만분의 1 아래다 |
| ATR 14 (Wilder) | 15개부터 | 됨. RSI 와 같다 |
| 20거래일 평균 거래대금 | 20개 (종가 × 거래량) | 됨 |

오늘 봉을 빼면 199개다. 상장한 지 200거래일이 안 된 종목은 있는 만큼으로 계산하고, 기간보다 적은 지표는 비운다.

**RSI·ATR 계산 방식: Wilder.** 토스 앱의 일봉 RSI(14) 값과 같은 일봉으로 계산한 값을 견줬다 (2026-12-11, 이틀). 두 날 모두 Wilder 방식과 소수 둘째 자리까지 같았고, 단순평균 방식과는 4~7, EMA 방식과는 0.4~2.4 차이가 났다. 토스 앱은 시그널선(RSI 의 14일 평균)도 함께 그리지만 이 프로그램은 쓰지 않는다. ATR 은 토스 앱에서 견주지 않았고 RSI 와 같은 Wilder 평활로 계산한다.

- Wilder: 첫 평균은 처음 14개 변화의 단순평균, 그다음은 `이전 평균 × 13/14 + 이번 값 × 1/14`.

**확인하지 못함**

- 장이 닫힌 뒤(20:00 뒤) 오늘 봉이 "끝난 봉"으로 바뀌는 때.
- 넥스트레이드에서 거래되지 않는 종목의 시가·종가·거래량.

## 10. 매수 가능 금액

**확인함** (개요: 경로, "현금 기반, KRW·USD", 계좌 헤더. 실제 호출: 나머지)

```
GET https://openapi.tossinvest.com/api/v1/buying-power?currency=KRW
Authorization: Bearer <access_token>
X-Tossinvest-Account: <accountSeq>
```

- `currency` 가 필요하다. 없이 부르면 400 이었다 (오류 본문은 읽지 못했다).
- 종목이나 가격은 받지 않는다.

```json
{ "result": { "currency": "KRW", "cashBuyingPower": "1000000" } }
```

- **값은 하나다: `cashBuyingPower` (현금 기준, 원 단위, 문자열).** 증거금·D+2 같은 다른 값은 없다. 투입 금액의 상한과 "현금"(REQUIREMENTS 6장)으로 이 값을 쓴다. 여럿 가운데 고를 일이 없어 사용자에게 여쭐 것이 없었다.
- 응답 헤더 `X-RateLimit-Limit: 6` (ORDER_INFO 그룹, 초당 6회. 09:00~09:10 에는 3회).

**확인하지 못함**

- `currency` 가 없을 때 400 의 `code`.
- 미수·신용 설정이 있는 계좌에서 값이 어떻게 바뀌는지 (현금 계좌 하나만 봤다).

## 11. 종목의 상태와 구분

**확인함** (명세 1.2.32. 사용자 키로 실제 호출, 2026-12-23 14:51 장중. 기록: `work_history/0158-stock-status-source.md`)

작성 가능 판정(#169)이 보는 상태 다섯과 구분 넷을 받는 곳이다. 토스에 없는 둘은 네이버에서 받는다.

| 항목 | 출처 | 필드와 값 |
|---|---|---|
| 거래정지 | 토스 `/api/v1/stocks` | `koreanMarketDetail.krxTradingSuspended` = `true` |
| 정리매매 | 토스 `/api/v1/stocks` | `koreanMarketDetail.liquidationTrading` = `true` |
| 투자경고 | 토스 `/api/v1/stocks/{종목코드}/warnings` | `warningType` = `INVESTMENT_WARNING` |
| 투자위험 | 위와 같다 | `warningType` = `INVESTMENT_RISK` |
| 관리종목 | **토스에 없음.** 네이버 | `isManagement` ([naver-api.md](naver-api.md) 9절) |
| ETF | 토스 `/api/v1/stocks` | `securityType` = `ETF` |
| ETN | 위와 같다 | `securityType` = `ETN` |
| 리츠 | 위와 같다 | `securityType` = `REIT` |
| 스팩 | **값으로 받을 곳 없음** (토스는 `STOCK` 으로 준다) | 이름으로 가른다 (아래) |

```
GET https://openapi.tossinvest.com/api/v1/stocks?symbols=00680K
GET https://openapi.tossinvest.com/api/v1/stocks/00680K/warnings
Authorization: Bearer <access_token>
```

```json
{
  "result": [
    {
      "symbol": "00680K", "name": "미래에셋증권2우B", "market": "KOSPI",
      "securityType": "STOCK", "isCommonShare": false, "status": "ACTIVE",
      "koreanMarketDetail": { "liquidationTrading": false, "nxtSupported": false, "krxTradingSuspended": false, "nxtTradingSuspended": false }
    }
  ]
}
```

```json
{ "result": [ { "warningType": "INVESTMENT_WARNING", "exchange": null, "startDate": null, "endDate": null } ] }
```

- 계좌 헤더는 필요 없다. 둘 다 `STOCK` 그룹, 초당 5회다. `symbols` 는 쉼표로 200개까지다.
- **영문자가 든 우선주 코드(`00680K`)도 같은 값을 준다.** `isCommonShare` 가 `false` 면 우선주다. 소문자(`00680k`)로 물어도 대문자 종목이 온다.
- 유의사항이 없으면 `result` 가 빈 배열이다. 투자경고·투자위험의 `startDate`, `endDate` 는 본 30종목 모두 `null` 이었다. 날짜로 판정하지 않고 항목이 있는지만 본다.
- `warnings` 에는 단기과열(`OVERHEATED`), 변동성 완화장치(`VI_*`), 신주인수권도 온다 (명세). 판정 기준이 아니므로 두 값만 본다.
- **맞춰 봄**: 네이버의 코스피·코스닥 주식 2,776개 가운데 토스가 2,773개를 줬다. 거래정지는 두 곳 모두 117개로 같은 종목이고, 네이버의 투자경고·투자위험 표시와 토스의 `warningType` 은 물어본 30종목에서 모두 같았다. 리츠는 22개다.
- 토스에 없는 3개(094800 맵스리얼티, 0120X0, 0106J0)는 주식이 아니라 펀드로 보인다. 빈 배열이 오므로 없는 종목과 같이 다룬다.

**`securityType` 의 나머지 값** (코스피·코스닥에서 본 수): `INFRASTRUCTURE_FUND` 2개(맥쿼리인프라, KB발해인프라), `FOREIGN_STOCK` 12개(엘브이엠씨홀딩스 등 외국 회사의 주식), `DEPOSITARY_RECEIPT` 10개(코오롱티슈진 등 외국 회사 주식을 맡기고 발행한 증서). 인프라펀드는 보통주·우선주가 아니므로 작성 불가다. **외국 회사의 주식과 증서를 받을지는 정하지 않았다.** #169 에서 사용자에게 여쭌다.

**스팩을 이름으로 가르는 법** (구현 쪽이 정함): 이름이 `스팩` 또는 `스팩<숫자>호` 로 끝나거나(`스팩(\d+호)?$`), 이름에 `기업인수목적` 이 들어 있으면 스팩이다. 2026-12-23 에 67개다. "스팩"이 들었는지만 보면 일반 회사인 아인스팩씨엔에스(206400)까지 걸린다.

**리츠를 이름으로 가르지 않는다.** "리츠"로 찾으면 메리츠금융지주, 블리츠웨이엔터테인먼트가 걸린다. 토스의 `REIT` 를 쓴다.

**장중에 바뀌는가** (명세): 정리매매·투자경고·투자위험은 하루 한 번 반영되고, 변동성 완화장치만 수 초 안에 반영된다. 거래정지는 "현재 거래정지 여부"(FAQ)라고만 적혀 있다.

**실패할 때의 모양** (실제 호출)

| 경우 | `/stocks` | `/stocks/{종목코드}/warnings` |
|---|---|---|
| 없는 종목 (999999), 상장폐지된 종목 (057050) | **200 에 `{"result": []}`** | 404 `stock-not-found` |
| 여럿 가운데 하나가 없음 | 200, 없는 것만 빠진다 | - |
| 토큰, 한도, 서버 오류 | 4절과 같다 | 4절과 같다 |

**확인하지 못함**

- `liquidationTrading` 이 `true` 인 실제 응답과 그때 `warnings` 의 `LIQUIDATION_TRADING`. 조회한 날 정리매매 중인 종목이 없었다. 범양건영(002410)이 2026-12-28 ~ 2027-01-07 에 정리매매 예정이다 (거래소공시 2026-12-21).
- 장중에 거래가 정지되면 `krxTradingSuspended` 가 얼마 만에 바뀌는지. 명세에 없고, 조회한 날 장중에 새로 정지된 종목의 공시가 없었다. 이 값이 늦으면 막 정지된 종목에 전략을 쓸 수 있다.

## 구현이 기억할 것

- **없는 종목은 오류가 아니다.** `/api/v1/stocks` 는 200 에 빈 배열을 준다 (11절). 빈 배열을 "문제 없는 종목"으로 읽지 않는다.
- **토큰은 약 24시간 유효하다.** 장중(최대 7시간)에 만료될 일은 드물지만, 하루 전에 받은 토큰은 다음 날 장중에 만료될 수 있다. 만료(`401 expired-token`)를 받으면 새로 발급해 다시 시도한다.
- **토큰을 새로 발급하면 앞의 토큰이 끊긴다.** 키를 저장하며 연결을 확인하거나 IP 를 확인할 때 토큰을 새로 받으면, 그 순간 켜져 있던 전략의 토큰이 무효가 된다. M1 에서는 켜진 전략이 없지만, M6 이후에는 토큰을 한 곳에서만 발급하고 함께 써야 한다.
- 토큰 발급의 `invalid_client` 는 "키가 틀림", `access_denied` 는 "IP 거부"로 구분해 사용자에게 알린다.
- **숫자가 문자열로 온다.** 현재가, 일봉, 매수 가능 금액 모두 `"100000"` 처럼 온다. 받는 곳에서 숫자로 바꾸고, 바꾸지 못하면 받지 못한 자료로 다룬다.
- **일봉의 맨 앞은 진행 중인 오늘 봉이다.** 지표와 "지난 날의 종가"는 오늘 봉을 빼고 쓴다.
- **시가와 종가는 두 거래소를 합친 하루의 처음과 끝이다** (7절). 시가는 08:00, 종가는 20:00 의 값이다. 한국거래소 09:00·15:30 의 값이 아니다.
