# 토스증권 Open API: 연결과 IP

M1(계정과 연결 설정)이 쓰는 토스증권 Open API 의 사실이다. 토스 키 저장(#8)과 IP 허용 확인(#9)이 이 문서의 요청·응답 모양을 따른다. 시세, 매수 가능 금액, 주문은 M2 이후에 따로 확인한다.

출처는 토스증권의 공식 문서 두 개와, 사용자가 본인 키로 한 실제 조회 한 번이다 (2026-12-08). 실제 조회는 토큰 발급과 계좌 목록뿐이고 주문은 내지 않았다. 아래에서 "실제 호출"이라고 적은 것이 그 결과이고, 값은 모두 가짜로 바꿨다.

- 개요: https://openapi.tossinvest.com/openapi-docs/overview.md
- FAQ: https://openapi.tossinvest.com/openapi-docs/faq.md

이 두 문서는 개별 API 의 응답 필드를 설명하지 않는다. 같은 사이트의 `llms.txt`, `openapi.json` 은 403, `openapi-docs/` 목록은 404 로 읽을 수 없었다. 그래서 응답 필드 몇 가지는 "확인하지 못함"이다.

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

## 구현이 기억할 것

- **토큰은 약 24시간 유효하다.** 장중(최대 7시간)에 만료될 일은 드물지만, 하루 전에 받은 토큰은 다음 날 장중에 만료될 수 있다. 만료(`401 expired-token`)를 받으면 새로 발급해 다시 시도한다.
- **토큰을 새로 발급하면 앞의 토큰이 끊긴다.** 키를 저장하며 연결을 확인하거나 IP 를 확인할 때 토큰을 새로 받으면, 그 순간 켜져 있던 전략의 토큰이 무효가 된다. M1 에서는 켜진 전략이 없지만, M6 이후에는 토큰을 한 곳에서만 발급하고 함께 써야 한다.
- 토큰 발급의 `invalid_client` 는 "키가 틀림", `access_denied` 는 "IP 거부"로 구분해 사용자에게 알린다.
