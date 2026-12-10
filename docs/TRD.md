# krx-trade-scenario 기술 설계 (TRD)

> 상태: 초안 (2026-12-07). 구현 전 문서다. "미확인"으로 표시한 곳은 구현하며 사실을 확인한 뒤 고친다.
> 무엇을 만드는지는 [REQUIREMENTS.md](../REQUIREMENTS.md), 상태와 전이는 [workflow.md](workflow.md), 용어는 [GLOSSARY.md](../GLOSSARY.md), 화면은 `prototype/screens-PROTOTYPE.html` 을 따른다.

## 1. 설계 원칙

1. **주문을 내는 판정은 코드가 한다.** AI 는 작성 가능 판정의 매수 근거 판단과 전략 작성까지만 한다.
2. **실행 기록은 지우지도 고치지도 않는다.** 추가만 한다.
3. **프로세스는 하나다.** 웹 서버와 1분 확인이 같은 프로세스에 있고, 풀린 토스 키는 그 프로세스의 메모리에만 있다.
4. **TradingAgents-KR, krx-screener 를 호출하지 않는다.** 코드를 참고해 이 저장소 안에 새로 쓴다.
5. **실제 주문 코드는 마지막에 켠다.** 시험 모드(주문 대신 기록과 알림만)로 먼저 돌린다.

## 2. 기술 구성

| 영역 | 선택 | 비고 |
|---|---|---|
| 언어 | Python 3.13, uv | |
| 웹 서버 | FastAPI, uvicorn (HTTPS) | 8200 포트. 화면 빌드 결과도 같은 주소에서 제공. 같은 네트워크의 기기에서 접속한다 |
| 인증서 | mkcert 로 만든 로컬 인증서 | 접속하는 기기마다 로컬 CA 를 한 번 신뢰 등록 |
| 1분 확인 | 서버 안의 asyncio 반복 작업 | 계정마다 켜진 전략이 있을 때만 돈다 |
| 저장소 | PostgreSQL 16 (docker compose), SQLAlchemy 2, Alembic | 이 PC 의 54320 포트. 다른 프로젝트의 5432~5439 와 겹치지 않게 했다 |
| 전략의 데이터 표현 | Pydantic v2 모델, JSONB 로 저장 | 5장 |
| AI 호출 | Claude Code CLI 헤드리스, JSON 스키마 출력 | 호출부는 갈아 끼울 수 있게 분리. 이 PC 의 구독 하나로 모든 계정의 호출이 나간다 |
| 토스 연동 | httpx (조회·주문), websockets (체결 통지) | |
| 지표 계산 | pandas, 직접 쓴 함수 (이동평균, RSI, ATR) | 계산식을 테스트로 고정 |
| 재무·공시 | OpenDartReader | |
| 수급 | 네이버 증권, httpx | krx-screener 의 경로 참고 |
| 로그인 | 세션 쿠키, Argon2id 비밀번호 해시 | |
| 토스 키 암호화 | cryptography 의 AES-GCM, 열쇠는 비밀번호에서 Argon2id 로 계산 | 7장 |
| 화면 | React, Vite, TypeScript | 개발 서버 8201, 빌드 미리보기 8202. 포트가 쓰이고 있으면 옮겨 가지 않고 멈춘다 |
| 화면 실시간 갱신 | SSE | |
| 알림 | 텔레그램 Bot API, httpx | |
| 테스트 | pytest, 가짜 토스 서버, time-machine. 화면은 vitest, 화면 동작은 Testing Library(jsdom) | 화면 테스트는 사용자가 보는 글자로 요소를 찾고 `fetch` 를 바꿔 끼운다 (`frontend/tests/App.test.tsx`) |
| 코드 검사 | ruff, tsc, oxlint | |

## 3. 구성 요소

```
backend/                       Python 프로젝트 (pyproject.toml, uv.lock)
  src/krx_trade_scenario/
    accounts/      계정, 로그인, 역할, 토스 키와 텔레그램 보관
    collect/       자료 수집: 시세·지표(토스), 재무·공시(DART), 수급(네이버)
    writability/   작성 가능 판정 (코드 판정 → AI 판정)
    writer/        전략 작성기 (AI 호출, 스키마 검증)
    strategy/      전략 모델, 조건 판정, 실행 계획 계산   ← 순수 함수, 바깥을 모른다
    runner/        확인기: 1분 확인, 장 마감 판정, 상태 전이
    broker/        토스 클라이언트 (조회, 주문, 체결 통지), 시험 모드용 가짜 구현
    history/       실행 기록 쓰기와 조회
    notify/        텔레그램, 화면 알림
    api/           HTTP API, SSE
  migrations/      Alembic
  tests/
frontend/                      화면 프로젝트 (package.json, Vite)
  src/
  tests/
docker-compose.yml             PostgreSQL
docs/
prototype/
```

- 백엔드와 프론트엔드는 폴더와 의존성, 테스트, 코드 검사를 따로 가진다. 둘 사이의 약속은 HTTP API 와 SSE 뿐이고, 프론트엔드는 백엔드의 코드를 가져다 쓰지 않는다.
- API 의 요청·응답 타입은 백엔드의 OpenAPI 문서에서 프론트엔드용 TypeScript 타입으로 만들어 낸다. 손으로 두 번 쓰지 않는다.
- 개발할 때는 Vite 개발 서버가 `/api` 를 백엔드로 넘긴다. 실제로 쓸 때는 `frontend/dist` 를 백엔드가 같은 주소에서 내준다. 주소와 인증서가 하나라서 기기마다 신뢰 등록을 한 번만 하면 되고, 원칙 3(프로세스는 하나)도 그대로다.

- `strategy/` 는 입력(전략, 시세 값, 보유 상태)을 받아 "낼 주문"을 돌려주는 순수 함수다. 네트워크와 저장소를 모른다. 가장 많이 테스트한다.
- `runner/` 가 `collect/` 에서 값을 받아 `strategy/` 에 넘기고, 나온 주문을 `broker/` 로 내며, 모든 단계를 `history/` 에 쓴다.
- `broker/` 는 인터페이스 하나에 구현이 둘이다: 토스, 시험 모드.

## 4. 저장 구조

| 테이블 | 내용 | 변경 |
|---|---|---|
| `accounts` | 아이디, 비밀번호 해시, 역할(사용자·관리자), 정지 여부 | 수정 가능 |
| `account_secrets` | 비밀번호로 암호화된 토스 키, 서버 열쇠로 암호화된 텔레그램 정보, 암호화에 쓴 소금 값, 선택한 계좌 | 교체만 |
| `strategies` | 계정, 종목, 상태, 전략(JSONB), 전략 원문, 작성 근거 자료(JSONB), 투입 금액, 실행 계획(JSONB), 승인 기한, 끝난 사유, 손익 | 상태와 금액만 바뀜. 전략 내용은 바뀌지 않음 |
| `positions` | 전략별 보유 수량, 진입분·증액분, 누적 매수액, 누적 매도액, 현재 손절선 | 체결 때마다 갱신 |
| `orders` | 전략, 단계, 매수·매도, 수량, 가격, 유형, 토스 주문 번호, 상태, 체결 수량, 거부 사유 | 상태 갱신 |
| `events` | 실행 기록. 전략, 시각, 종류, 주체, 내용(JSONB) | **추가만** |
| `minute_checks` | 전략, 시각, 가격, 조건별 판정 결과(JSONB) | **추가만** |
| `notifications` | 계정, 시각, 내용, 전송 결과 | **추가만** |

- `events` 와 `minute_checks` 는 수정·삭제 권한을 애플리케이션 계정에 주지 않는다.
- 한 계정에서 진행 중(켜짐·멈춤)인 전략이 하나라는 규칙은 부분 유일 인덱스로 저장소가 보장한다.
- 다른 계정의 행은 모든 조회에서 계정 조건으로 걸러진다. 관리자용 조회는 `accounts` 와 전략의 상태 열만 읽는 별도 경로다.

### 관계 (ERD)

`accounts` 와 `sessions` 는 #5 에서, `account_secrets` 의 `account_id` 와 `telegram_encrypted` 는 #7 에서, 토스 키 열은 #8 에서, IP 확인 열은 #9 에서 만들어 열이 확정됐다 ("만들어짐" 표시). 나머지는 위 표를 관계로 그린 설계이고, 열 이름과 타입은 각 테이블을 만드는 이슈에서 확정한 뒤 이 그림에 반영한다. 같은 그림이 `README.md` 에도 있으므로 함께 고친다. `sessions` 와 `accounts` 의 잠금 열(#6 에서 만들어짐), `account_secrets` 의 IP 확인 열(#9 에서 만들어짐)은 M1 에픽(#1)에서 더하기로 한 것이다.

```mermaid
erDiagram
    accounts ||--o| account_secrets : "비밀 정보 (계정마다 한 줄)"
    accounts ||--o{ sessions : "로그인한 세션"
    accounts ||--o{ strategies : "전략"
    accounts ||--o{ notifications : "알림"
    strategies ||--o| positions : "보유"
    strategies ||--o{ orders : "주문"
    strategies ||--o{ events : "실행 기록"
    strategies ||--o{ minute_checks : "1분 확인"

    accounts {
        bigint id PK "만들어짐 (#5)"
        varchar64 login_id UK "아이디"
        varchar256 password_hash "Argon2id 해시"
        varchar16 role "user 또는 admin"
        boolean suspended "정지 여부"
        int failed_logins "연속으로 틀린 횟수. 만들어짐 (#6)"
        timestamptz locked_until "잠금이 풀리는 시각. 만들어짐 (#6)"
    }
    account_secrets {
        bigint account_id PK,FK "만들어짐 (#7)"
        bytea toss_key_encrypted "무작위 열쇠로 AES-GCM 암호화한 토스 키. 만들어짐 (#8)"
        bytea toss_data_key_wrapped "Argon2id(비밀번호, 소금)로 계산한 열쇠로 감싼 무작위 열쇠. 만들어짐 (#8)"
        bytea salt "소금 값 16바이트. 만들어짐 (#8)"
        int toss_account_seq "고른 계좌의 accountSeq. 만들어짐 (#8)"
        text brokerage_account "고른 계좌의 가린 번호. 만들어짐 (#8)"
        bytea telegram_encrypted "서버 열쇠로 AES-GCM 암호화한 봇 토큰과 대화방 ID. 만들어짐 (#7)"
        text ip_address "마지막 IP 확인의 공인 IP. 알아내지 못하면 비어 있다. 만들어짐 (#9)"
        boolean ip_allowed "마지막 IP 확인의 허용 여부. 만들어짐 (#9)"
        timestamptz ip_checked_at "마지막 IP 확인 시각. 만들어짐 (#9)"
    }
    sessions {
        varchar64 id PK "쿠키 토큰의 HMAC 값. 만들어짐 (#5)"
        bigint account_id FK
        timestamptz expires_at "로그인한 때부터 12시간"
    }
    strategies {
        bigint id PK
        bigint account_id FK
        text stock_code "종목코드 6자리"
        text status "작성됨, 켜짐, 멈춤, 완료, 중단"
        jsonb rules "전략 (규칙의 목록)"
        text original_text "전략 원문"
        jsonb source_data "작성 근거 자료"
        bigint committed_amount "투입 금액"
        jsonb execution_plan "실행 계획"
        timestamptz approval_deadline "승인 기한"
        boolean dry_run "승인 때의 모드"
        text end_reason "끝난 사유"
        bigint profit "손익"
    }
    positions {
        bigint strategy_id PK,FK
        int quantity "보유 수량"
        int entry_quantity "진입분"
        int added_quantity "증액분"
        bigint bought_amount "누적 매수액"
        bigint sold_amount "누적 매도액"
        int stop_price "현재 손절선"
    }
    orders {
        bigint id PK
        bigint strategy_id FK
        text rule_name "단계"
        text side "매수 또는 매도"
        int quantity "수량"
        int price "가격"
        text order_type "지정가 또는 시장가"
        text toss_order_id "토스 주문 번호"
        text status "상태"
        int filled_quantity "체결 수량"
        text reject_reason "거부 사유"
    }
    events {
        bigint id PK
        bigint strategy_id FK
        timestamptz occurred_at "시각"
        text kind "종류"
        text actor "주체"
        jsonb content "내용"
    }
    minute_checks {
        bigint id PK
        bigint strategy_id FK
        timestamptz checked_at "시각"
        int price "가격"
        jsonb rule_results "조건별 판정 결과"
    }
    notifications {
        bigint id PK
        bigint account_id FK
        timestamptz sent_at "시각"
        text content "내용"
        text delivery_result "전송 결과"
    }
```

- `events`, `minute_checks`, `notifications` 는 추가만 한다.
- `strategies` 에는 한 계정에 진행 중(켜짐·멈춤)인 전략이 하나만 있도록 부분 유일 인덱스를 둔다.

## 5. 전략의 데이터 표현

전략은 **규칙의 목록**이다. 규칙 하나는 "조건들이 모두 맞으면 행동 하나를 한다"이다.

```
규칙 = { 이름, 판정 시점, 조건들(모두 충족), 행동, 한 번만 실행 여부, 선행 규칙, 막는 규칙 }
```

선행 규칙은 그 규칙이 실행된 뒤에만 이 규칙을 판정한다는 뜻이고, 막는 규칙은 그 규칙이 실행되면 이 규칙을 더 판정하지 않는다는 뜻이다. 증액 규칙은 1차 목표 규칙을 막는 규칙으로 둔다.

**판정 시점**

| 값 | 뜻 |
|---|---|
| 장중 | 1분마다 현재가로 판정 |
| 장 마감 | 장 마감 직전 가격을 종가로 보고 판정 |
| 장 시작 | 시가로 판정 |
| 하루 한 번 | 재무·수급·공시처럼 하루 단위로 바뀌는 값 |

**조건의 종류**

| 조건 | 값의 출처 |
|---|---|
| 가격이 범위 안 / 이상 / 이하 | 토스 현재가 |
| 종가가 이상 / 미만 | 토스 일봉 |
| 종가가 N거래일 연속 이상 | 토스 일봉 |
| 거래량이 이상 | 토스 일봉 |
| 지표(이동평균, RSI, ATR)가 이상 / 이하, 특정일의 값 | 토스 일봉으로 계산 |
| 재무 수치가 이상 / 미만 | DART |
| 외국인·기관 순매도가 N거래일 연속 | 네이버 증권 |
| 공시 발생 (최대주주 지분 변동 등) | DART |
| 승인일로부터 N거래일 경과 | 달력 |

**행동의 종류**

| 행동 | 뜻 |
|---|---|
| 누적 비중까지 매수 | 투입 금액의 X% 가 될 때까지 지정가 매수 |
| 증액분 매도 | 진입 이후 더 산 수량만 매도. 조건 가격의 지정가 |
| 일부 매도 | 보유의 X% 매도. 조건 가격의 지정가 |
| 전량 매도 | 전부 매도. 목표 매도는 조건 가격의 지정가, 손절은 시장가 |
| 손절선 변경 | 손절 규칙의 기준 가격을 바꿈 |
| 알림 | 주문 없이 알림만 |

AI 는 이 구조의 JSON 으로 전략을 내고, 서버가 스키마로 검증한다. 검증에 실패하면 한 번 다시 요청하고, 또 실패하면 "작성 불가: 전략을 구조화하지 못함"으로 끝낸다. 사람이 읽는 전략 원문은 같은 JSON 에서 만들어 낸다.

### 예시 전략을 이 구조로 옮긴 결과

| 예시의 줄 | 판정 시점 | 조건 | 행동 | 옮겨지는가 |
|---|---|---|---|---|
| 전제: 영업이익률 30% 이상, 매출채권·현금 전환율 | 작성 때, 하루 한 번 | 재무 수치 | 작성 가능 판정에 쓰고, 이후 어긋나면 알림 | 됨 |
| 1 진입: 205,000~208,000원, 1/3 | 장중 | 가격이 범위 안 | 누적 33% 까지 매수 | 됨. "지지 확인 후"는 범위 조건으로 대체 |
| 2 손절: 종가 201,500원 하회 | 장 마감 | 종가가 미만 | 전량 매도 | 됨 |
| 2 손절: 시가가 그 아래에서 열리면 | 장 시작 | 가격이 이하 | 전량 매도 | 됨 |
| 3 증액: 216,000원 종가 돌파 + 거래량 100만 주 | 장 마감 | 종가가 이상, 거래량이 이상 | 누적 75% 까지 매수 | 됨 |
| 3 증액: 3거래일 안착 + 돌파일 RSI 76.7 초과 | 장 마감 | 종가가 3거래일 연속 이상, 특정일의 RSI | 누적 100% 까지 매수 | 됨 |
| 3 150% 이상 금지 | - | - | 누적 비중의 상한이 투입 금액 | 됨. 투입 금액이 곧 상한. 두 증액 규칙은 1차 목표 규칙이 실행되면 막힌다 |
| 4 1차 목표 224,000원: 추가분 회수 | 장중 | 가격이 이상 | 증액분 매도 | 됨 |
| 5 2차 목표 226,000~233,000원: 분할 정리 | 장중 | 가격이 이상 (두 단계) | 일부 매도, 전량 매도 | 됨. AI 가 구간을 두 가격으로 나눠 적는다 |
| 6 손절선 상향: 직전 지지 이탈 종가로 | 증액 규칙 실행 뒤 | 선행 규칙 실행 | 손절선 변경 | **일부만.** "직전 지지"를 매번 다시 찾지는 못한다. AI 가 작성 때 단계별 값을 미리 적는다 |
| 7 청산 검토: 영업이익률 하향, 블록딜, 외국인 순매도 | 하루 한 번 | 재무 수치, 공시 발생, 순매도 연속 | 알림 | 됨. 블록딜은 공시로 잡히는 것만 |
| 7 청산 검토: 돌파 후 박스 재진입 | 장 마감 | 선행 규칙 실행, 종가가 미만 | 알림 | 됨 |
| 8 기간: 1~4주 후 재점검 | 하루 한 번 | N거래일 경과 | 알림 | 됨 |

옮겨지지 않는 줄은 없다. 6번만 뜻이 좁아진다.

## 6. 실행

### 하루의 흐름

1. 거래일 08:30: 보유한 채 멈춤인 전략의 계정에 알림을 보낸다.
2. 사용자가 실행을 누른다 (08:30~15:30): 비밀번호로 토스 키를 풀어 메모리에 두고, IP 와 텔레그램을 확인한 뒤 켠다. 매수 가능 금액이 남은 매수 예정액보다 적으면 막지 않고 알린다.
3. 켜진 직후: 장 시작 규칙과, 실행하지 않은 날 놓친 장 마감 규칙을 판정한다.
4. 장중: 매분 현재가를 조회해 장중 규칙을 판정하고, 결과를 `minute_checks` 에 쓴다.
5. 15:19: 그때의 현재가를 종가로 보고 장 마감 규칙을 판정하고 주문한다.
6. 장 마감: 미체결 주문을 취소하고, 전략을 멈춤으로 바꾸고, 메모리의 토스 키를 지운다.

### 한 번의 확인

```
값 수집 → 규칙 판정(순수 함수) → 낼 주문 결정 → 기록 → 주문 → 체결 확인 → 기록 → 알림
```

- 같은 분에 매수 규칙과 매도·손절 규칙이 함께 맞으면 매도·손절만 낸다.
- 주문을 내기 전에 그 주문을 `orders` 에 먼저 쓴다. 프로세스가 죽었다 살아나면 켜짐이던 전략을 멈춤으로 바꾸고 알린다. 사용자가 다시 실행하면 `orders` 와 토스의 주문 조회를 맞춰 본 뒤 이어 간다.
- 매수 지정가는 주문 순간의 현재가로 낸다. 다음 분에 미체결이면 조건이 맞을 때는 정정, 아니면 취소한다.
- 매도 수량은 `positions` 의 전략 보유와 토스의 판매 가능 수량 중 작은 쪽이다. 판매 가능 수량이 0이면 전략을 중단한다.
- 조회가 실패하면(IP 거부, 네트워크, 토스 오류) 주문하지 않고 알림을 보낸다. 다음 분에 다시 시도한다.
- 매수 주문이 같은 사유로 3번 거부되면 그날은 그 규칙을 더 시도하지 않는다. 손절 주문은 팔릴 때까지 매분 다시 낸다. 목표 매도 주문은 지정가로 걸어 둔 채 기다리고, 거부되면 다음 분에 다시 낸다.

### 시험 모드

`broker/` 의 가짜 구현을 쓴다. 시세는 실제 토스에서 받고, 주문은 내지 않으며, 그 순간의 현재가로 체결된 것으로 기록한다. 계정 설정이 아니라 서버 설정이다.

## 7. 계정과 비밀 정보

- 비밀번호는 Argon2id 해시로만 저장한다.
- 토스 키는 계정마다 무작위 열쇠로 암호화하고, 그 열쇠를 비밀번호에서 계산한 열쇠로 다시 암호화해 저장한다. 비밀번호를 바꾸면 바깥 열쇠만 다시 암호화한다.
- 텔레그램 정보는 서버 열쇠(환경변수)로 암호화한다. 08:30 알림과 재시작 알림처럼 사용자가 비밀번호를 넣지 않은 때에도 보내야 하기 때문이다.
- 텔레그램 정보 암호화 (#7 에서 정함): 열쇠는 `KRX_TELEGRAM_KEY`(32자 이상)의 SHA-256 이고, AES-GCM 으로 `{bot_token, chat_id}` JSON 을 암호화해 nonce 12바이트 + 암호문으로 둔다. 덧붙인 자료로 계정 id 를 묶어 다른 계정의 행으로 옮긴 암호문은 풀리지 않는다. 열쇠가 없으면 서버가 뜨지 않는다. 저장은 시험 메시지가 전송된 뒤에만 한다. 텔레그램 응답 401·404 는 `invalid_token`, 400·403 은 `chat_not_found`, 연결 실패와 그 밖의 상태는 `unreachable` 이다.
- 토스 키 암호화 (#8 에서 정함): `{client_id, client_secret}` JSON 을 계정마다 새로 만든 32바이트 데이터 열쇠로 AES-GCM 암호화하고, 데이터 열쇠를 Argon2id(비밀번호, 계정마다 16바이트 소금. time 3, memory 64MiB, parallelism 4)로 계산한 열쇠로 AES-GCM 으로 감싼다. 둘 다 nonce 12바이트 + 암호문이고, 덧붙인 자료로 계정 id 를 묶는다. 저장은 비밀번호를 확인하고 토스에서 계좌 목록을 받은 뒤에만 한다. 가리지 않은 계좌번호는 저장하지 않고, 뒤 4자리만 남긴 번호와 `accountSeq` 만 둔다. 풀기는 `accounts/toss_key.py` 의 `unlock_toss_key` 하나로 한다. 토스 응답은 토큰 발급의 `access_denied`·계좌 목록의 403 `ip-not-allowed` 를 `ip_not_allowed`, 토큰 발급의 400·401 을 `invalid_key`, 빈 계좌 목록을 `no_account`, 연결 실패와 그 밖의 상태를 `unreachable` 로 읽는다. 계좌 목록은 초당 1회 한도라 목록을 보여 준 직후 저장하면 429 를 받으므로, 429 면 1초 기다려 한 번 더 부른다.
- IP 허용 확인 (#9 에서 정함): 비밀번호로 토스 키를 풀어 토큰 발급과 계좌 목록을 부른다. 토큰의 `access_denied`·계좌 목록의 403 `ip-not-allowed` 는 거부됨, 계좌가 없어도 허용됨, 키 거부는 422 `invalid_key`, 닿지 못함은 502 `unreachable` 이고 실패하면 전의 결과를 그대로 둔다. 공인 IP 는 바깥 서비스 `https://api.ipify.org`(평문 본문, `KRX_PUBLIC_IP_URL` 로 바꿈)에 물어 알아낸다. 이 서비스를 부르는 것은 사용자가 정했다 (2026-12-10). 알아내지 못하면 주소 없이 허용 여부만 둔다. 이 서비스는 IPv4 주소만 돌려주므로, 이 PC 가 토스에 IPv6 로 나간다면 보여 주는 주소가 토스가 보는 주소와 다를 수 있다 (허용 여부는 토스의 실제 응답이라 맞다). 결과는 `account_secrets` 의 `ip_address`, `ip_allowed`, `ip_checked_at` 에 둔다. M5·M6 은 `broker/toss.py` 의 `check_ip_allowed` 를 쓰고, 실패는 `TossRefused`(`invalid_key`, `unreachable`)로 받는다.
- 바깥 호출과 실패 응답 (#55 에서 정함): 바깥 서비스로 가는 요청은 모두 `outbound.call` 로 보낸다. 시간 제한 10초, httpx 요청 로그 끄기를 그 안에서 하고, 닿지 못하면 원래 예외를 담지 않은 `Unreachable` 을 던진다 (`except` 블록 밖에서 던져 `__context__` 에도 주소가 남지 않는다). 실패를 HTTP 응답으로 바꾸는 일은 앱의 예외 처리기가 한다: `TelegramRefused`·`TossRefused` 는 이유가 `unreachable` 이면 502, 그 밖은 422 이고 `{ reason }` 은 그 이유다. `Unreachable` 502 `unreachable`, `WrongPassword` 403 `wrong_password`, `TossKeyMissing` 409 `no_toss_key`, `AccountLocked` 423. API 경로는 이 예외들을 잡지 않는다. 바깥 서비스 주소 설정은 검사기 하나가 정리한다 (공백 빼기, 비면 실제 주소, 바탕 주소만 끝의 `/` 떼기).
- 승인과 실행 때 비밀번호를 받아 토스 키를 풀고, 풀린 값은 켜져 있는 동안만 메모리에 둔다.
- 비밀번호를 잊으면 관리자가 비밀번호를 새로 정해 줄 수 있지만, 그 계정의 토스 키는 지워지고 본인이 다시 넣어야 한다.
- 정지된 계정은 로그인할 수 없다. 정지 때 켜져 있던 전략은 그날 장 마감까지 돈다.
- 서버는 이 PC 의 내부 IP 에서 HTTPS 로만 듣는다. 요청을 보낸 주소가 사설 IP 대역(또는 이 PC 자신)이 아니면 거절한다. 세션 쿠키는 Secure, HttpOnly, SameSite=Strict 로 낸다.
- 로그인을 5번 연속 틀리면 그 계정은 10분 동안 로그인할 수 없다.
- 로그인 잠금 (#6 에서 정함): 로그인과 현재 비밀번호(`verify_account_password`)의 틀린 시도를 계정마다 한 횟수(`accounts.failed_logins`)로 센다. 5번째에 `locked_until` 을 10분 뒤로 두고 횟수를 0 으로 돌린다. 맞히면 횟수는 0 이다. 잠긴 동안의 시도는 비밀번호를 비교하지도 세지도 않고 풀리는 시각도 밀지 않는다. 없는 아이디는 세지 않는다. 확인은 행을 `FOR UPDATE` 로 잡고 해 동시에 온 시도가 횟수를 덮어쓰지 않는다. 잠긴 계정은 로그인과 현재 비밀번호를 받는 모든 경로에서 423 `{ "reason": "locked", "retry_after_seconds": <남은 초, 올림> }` 이고(앱의 예외 처리기 하나가 바꾼다), 화면은 남은 시간을 분으로 올려 보인다. 이미 로그인한 세션은 끊지 않는다.
- 로그인 세션 (#5 에서 정함): 쿠키 `krx_session` 에는 무작위 토큰을 담고, `sessions` 에는 `KRX_SESSION_SECRET` 으로 만든 그 토큰의 HMAC-SHA256 값만 둔다. 세션은 로그인한 때부터 12시간 뒤에 끝나고, 로그아웃하면 바로 끝나며, 서버를 다시 시작해도 남는다. `KRX_SESSION_SECRET` 은 32자 이상이어야 서버가 뜨고, 바꾸면 모든 세션이 끝난다. 로그인한 뒤 정지된 계정은 다음 요청부터 403 이다.
- 거절한 요청의 본문은 `{ "reason": "<사유>" }` 이다. 화면은 사유로 안내 문구를 고른다.
- 로그인 없이 부를 수 있는 API 는 `/api/health`, `/api/auth/login`, `/api/auth/logout` 뿐이다. 그 밖의 `/api` 경로가 로그인을 요구하지 않으면 테스트가 실패한다.
- 관리자가 읽을 수 있는 것: 계정 목록, 연결 여부(넣었는지 아닌지), 진행 중인 전략의 상태, 문제 알림이 나고 있는지.
- 막지 못하는 것: 켜져 있는 동안 이 PC 의 관리자 권한이나 코드 변경으로 메모리를 들여다보는 것.

## 8. 바깥 연동

| 대상 | 쓰는 것 | 실패했을 때 |
|---|---|---|
| 토스증권 Open API | 토큰 발급, 계좌 목록, 매수 가능 금액, 보유, 현재가, 일봉·분봉, 주문, 주문 조회, 체결 통지(웹소켓) | 주문하지 않고 알림, 다음 분에 다시 |
| DART | 분기 재무, 공시 목록 | 전략 작성: 작성 불가(자료 없음). 실행 중: 해당 규칙을 "확인 못 함"으로 기록 |
| 네이버 증권 | 외국인·기관 순매수 | 위와 같음 |
| Claude Code CLI | 작성 가능 판정, 전략 작성 | 작성 불가(작성 실패) |
| 텔레그램 | 알림 전송 | 승인·실행 때 실패하면 켜지지 않음. 실행 중 실패하면 화면에 표시하고 계속 실행 |

- 토스 토큰은 클라이언트당 하나만 유효하므로, 같은 키로 다른 프로그램을 동시에 돌리면 서로 끊는다.
- 호출 한도는 초당 단위(시세 15회, 주문 10회)이고, 계정마다 키가 달라 한도도 따로다. IP 는 모든 계정이 같으므로 각자 토스에 이 PC 의 IP 를 등록해야 한다.

## 9. 테스트

| 대상 | 방법 |
|---|---|
| 규칙 판정, 실행 계획 계산, 지표 | 순수 함수 단위 테스트. 예시 전략의 모든 줄을 경우로 넣는다 |
| 상태 전이 | workflow.md 의 전이 표 14행과 `prototype/workflow-PROTOTYPE.html` 의 시나리오 7개를 그대로 테스트로 옮긴다 |
| 확인기 | 가짜 토스 서버와 시간 조작으로 하루를 통째로 돌린다 (장 시작, 1분 확인, 장 마감, 다음 날) |
| 장애 | IP 거부, 주문 거부, 일부 체결, 장중 재시작 |
| 계정 분리 | 다른 계정의 전략·기록·키에 접근하는 모든 경로가 막히는지 |
| 접속 제한 | 사설 대역 밖의 주소에서 온 요청이 거절되는지, 로그인 5번 실패 뒤 잠기는지 |
| 실제 토스 | 조회만 먼저 확인하고, 주문은 시험 모드를 충분히 돌린 뒤 1주로 확인 |

## 10. 실행 방법 (예정)

```bash
docker compose up -d                      # PostgreSQL
cd frontend && npm ci && npm run build    # 화면 → frontend/dist
cd ../backend
uv sync && uv run alembic upgrade head    # 설치와 스키마
mkcert -install && mkcert <이 PC 의 내부 IP>  # 인증서 (처음 한 번)
uv run krx-trade-scenario serve           # https://<이 PC 의 내부 IP>:8200
uv run krx-trade-scenario create-admin    # 첫 관리자 계정
```

환경변수(공통 설정): 저장소 주소, DART 키, 세션 서명 열쇠, 텔레그램 정보 암호화 열쇠, 인증서 경로, 듣는 주소, 시험 모드 여부.

## 11. 미확인

| 항목 | 영향받는 곳 |
|---|---|
| 토스 API 의 요청·응답 필드 (토큰 발급, 계좌 목록, 오류 모양은 [toss-api.md](toss-api.md) 에서 확인함. 시세·매수 가능 금액·주문은 남음) | `broker/`, `collect/` |
| 장 마감 직전 주문이 종가에 체결되는 방식과 주문 가능 시각 | 장 마감 규칙의 판정 시각 |
| 일봉 200개로 필요한 지표가 모두 계산되는지 | `collect/` |
| DART 에서 분기 영업이익률, 매출채권, 현금흐름, 최대주주 지분 변동을 받는 방법 | `collect/`, 규칙의 조건 종류 |
| Claude Code CLI 를 서버 프로세스에서 호출할 때의 동시 실행과 소요 시간 | `writer/` |
| 종목의 상태(거래정지, 관리종목, 투자경고 등)와 구분(ETF, 스팩 등)을 받는 곳 | `writability/` |
| 휴장일과 개장 시각이 바뀌는 날을 받는 곳 | `runner/` |
| 토스 체결 내역에 수수료와 세금이 들어 있는지 | 손익 계산 |
| 계정이 여러 사람일 때 토스 이용 정책과 맞는지 (API 정보는 본인 매매 목적에만 사용) | 여러 사람에게 계정을 주기 전에 확인 |

## 12. 구현 순서

| 순서 | 내용 | 주문 |
|---|---|---|
| 1 | 저장소 뼈대, 계정과 로그인, 토스 키·텔레그램 보관, 연결 설정 화면 | 없음 |
| 2 | 토스 조회(시세, 매수 가능 금액), 지표 계산, DART·수급 수집 | 없음 |
| 3 | 전략 모델과 규칙 판정 (순수 함수), 예시 전략 테스트 | 없음 |
| 4 | 작성 가능 판정, 전략 작성기, 전략 화면 | 없음 |
| 5 | 투입 금액, 실행 계획, 승인, 상태 전이, 실행 기록 | 없음 |
| 6 | 확인기와 시험 모드, 실행 화면, 알림 | 가짜 |
| 7 | 실제 주문, 체결 통지, 재시작 복구 | 실제 |
| 8 | 관리자 화면 | - |
