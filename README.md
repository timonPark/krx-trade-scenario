# krx-trade-scenario

국내 주식 한 종목의 매수·매도 전략을 AI 가 쓰고, 사용자가 승인하면 토스증권 Open API 로 그 전략대로 주문하는 프로그램이다. 전략이 실행된 과정은 전부 남겨 나중에 다시 볼 수 있다.

**실제 돈이 움직이는 프로그램이다.** 시험 모드(`KRX_DRY_RUN=true`)가 기본이고, 이 모드에서는 주문이 나가지 않는다.

## 지금 상태

뼈대만 있다. 서버가 살아 있는지 알려 주는 화면 하나가 뜨고, 기능은 아직 없다. 구현은 아래 아홉 단계로 나아간다.

| 마일스톤 | 끝나면 되는 것 | 주문 |
|---|---|---|
| M1 계정과 연결 설정 | 로그인, 토스 키와 텔레그램 보관, 연결 설정 화면 | 없음 |
| M2 조회와 수집 | 시세, 매수 가능 금액, 지표, 재무·공시, 수급 | 없음 |
| M3 전략 모델과 규칙 판정 | 전략의 규칙을 코드가 판정, 기본 안으로 전략의 숫자 계산 | 없음 |
| M3.5 과거 자료 검증 | 기본 안을 과거 5년 일봉에 적용해 비용을 뺀 손익을 잼 | 없음 |
| M4 전략 작성 | 작성 가능 판정, 코드의 계산과 AI 의 설명으로 전략 작성, 전략 화면 | 없음 |
| M5 승인과 상태 전이 | 투입 금액, 실행 계획, 승인, 실행 기록 | 없음 |
| M6 시험 모드 실행 | 1분 확인, 실행 화면, 알림 | 가짜 |
| M7 실제 주문 | 실제 주문, 체결 통지, 재시작 복구 (M3.5 검증 통과 뒤) | 실제 |
| M8 관리자 화면 | 계정 만들기와 정지, 계정별 상태 | - |

진행 상황은 [이슈](https://github.com/timonPark/krx-trade-scenario/issues)와 [마일스톤](https://github.com/timonPark/krx-trade-scenario/milestones)에서 본다.

## 어떻게 동작하는가

1. 종목코드를 넣고 전략을 요청한다.
2. 전략을 쓸 수 있는 종목인지 판정한다. 쓸 수 없으면 사유를 보여 주고 끝난다.
3. 코드가 [전략 기본 안](docs/strategy/strategy-basis-v2.md)의 공식으로 진입 범위, 손절가, 목표가를 계산하고, AI 가 그 근거를 설명한다. 매수 규모는 금액이 아니라 비율로 적힌다.
4. 사용자가 투입 금액을 넣으면 단계별 금액과 주식 수로 풀어 쓴 실행 계획이 보인다.
5. 사용자가 승인하면 전략이 켜지고, 장중에 1분마다 조건을 확인해 주문한다.
6. 장이 끝나면 전략은 멈춘다. 다음 날 사용자가 실행을 눌러야 다시 켜진다.
7. 최종 매도나 손절이 체결되면 전략은 완료된다.

AI 는 매수 근거 판단과 전략의 설명까지만 한다. 전략의 숫자, 조건 판정, 금액과 수량 계산, 주문은 코드가 한다.

## 구성

```
backend/     Python 3.13, FastAPI, SQLAlchemy, Alembic      서버와 1분 확인
frontend/    React, Vite, TypeScript                        화면
docker-compose.yml                                          PostgreSQL 16
docs/        설계 문서, 이슈 워크플로우, 그림
prototype/   화면과 상태 전이의 시안
scripts/     GitHub 프로젝트 상태를 바꾸는 스크립트
work_history/  이슈를 처리한 과정의 기록
```

포트는 고정이다: 저장소 54320, 백엔드 8200, 화면 개발 8201, 빌드 미리보기 8202.

## 저장 구조 (ERD)

테이블 열 개와 그 관계다. `accounts`, `account_secrets`, `sessions`, `strategy_requests`, `events` 는 만들어졌고("만들어짐" 표시), **나머지는 아직 설계도다.** 열 이름과 타입은 각 테이블을 만드는 이슈에서 확정한다. "(M1)" 은 M1 에서 더하기로 한 것이다. 원본은 [docs/TRD.md](docs/TRD.md) 4장이고, 바뀌면 두 곳을 함께 고친다.

```mermaid
erDiagram
    accounts ||--o| account_secrets : "비밀 정보 (계정마다 한 줄)"
    accounts ||--o{ sessions : "로그인한 세션"
    accounts ||--o{ strategy_requests : "전략 요청"
    accounts ||--o{ strategies : "전략"
    accounts ||--o{ events : "실행 기록"
    accounts ||--o{ notifications : "알림"
    strategies ||--o| positions : "보유"
    strategies ||--o{ orders : "주문"
    strategy_requests |o--o{ events : "요청과 판정의 기록"
    strategies |o--o{ events : "전략의 기록"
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
    strategy_requests {
        bigint id PK "만들어짐 (#166)"
        bigint account_id FK
        varchar6 stock_code "종목코드 6자리"
        text stock_name "종목 이름. 토스에서 받지 못했거나 없는 종목이면 빈 값"
        jsonb stock_themes "네이버 증권의 테마 이름들. 받지 못했으면 빈 값, 어느 테마에도 없으면 []"
        text status "judging 판정중, rejected 작성 불가, written 작성됨"
        text stage "판정중일 때만. waiting_turn 차례 대기, 진행 중인 단계 이름, waiting_next 다음 단계 대기"
        text reason "작성 불가일 때만. 사유"
        timestamptz requested_at "요청 시각"
        timestamptz decided_at "판정이 끝난 시각"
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
        bigint id PK "만들어짐 (#166)"
        bigint account_id FK "필수"
        bigint request_id FK "전략 요청에서 생긴 일이면 그 요청"
        bigint strategy_id "비울 수 있다. 외래 키는 strategies 를 만드는 #171 이 건다"
        timestamptz occurred_at "시각"
        text kind "종류. strategy_requested, step_judged, request_rejected"
        text actor "주체. user 사용자, checker 확인기"
        jsonb content "내용. step_judged 는 판정 표의 한 줄"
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

- `events`, `minute_checks`, `notifications` 는 추가만 한다. 실행 기록은 지우지도 고치지도 않는다.
- 한 계정에서 진행 중(켜짐·멈춤)인 전략은 하나다. 저장소가 보장한다.
- 토스 키는 계정의 비밀번호로만 풀 수 있게 암호화된 형태로 `account_secrets` 에 있다.

## 실행

Docker, [uv](https://docs.astral.sh/uv/), Node.js 가 필요하다.

```bash
cp .env.example .env
docker compose up -d                          # PostgreSQL

cd backend
uv sync
uv run alembic upgrade head
uv run krx-trade-scenario serve --reload      # http://127.0.0.1:8200

cd ../frontend
npm ci
npm run dev                                   # http://127.0.0.1:8201
```

## 검사

```bash
cd backend  && uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run python scripts/check_function_length.py
cd frontend && npm test && npm run lint && npm run build && npm run check:api
```

## 문서

| 문서 | 내용 |
|---|---|
| [REQUIREMENTS.md](REQUIREMENTS.md) | 무엇을 만드는지, 어떤 값으로 정해졌는지 |
| [GLOSSARY.md](GLOSSARY.md) | 용어 |
| [docs/workflow.md](docs/workflow.md) | 전략과 주문의 상태, 전이, 실패했을 때의 행동 |
| [docs/TRD.md](docs/TRD.md) | 기술 설계, 저장 구조와 ERD(4장), 구현 순서 |
| [CLAUDE.md](CLAUDE.md) | 이 저장소에서 일하는 규칙 |

## 일하는 방식

구현은 GitHub 이슈 단위로 한다. 큰 일은 에픽과 하위 이슈로 등록하고, 하위 이슈 하나를 정해진 순서로 처리한다. 마일스톤을 마칠 때는 코드 전체의 구조를 점검한다. 사용자는 코드를 쓰지 않고, 아래 그림에서 색이 칠해진 곳에서만 확인하고 결정한다.

### 이슈 등록

상황 설명이나 문서를 에픽 하나와 하위 이슈들로 나눠 GitHub 에 올린다. 순서와 양식은 [docs/issue-workflow/registration.md](docs/issue-workflow/registration.md) 에 있다.

```mermaid
flowchart LR
    subgraph U["1 이해한다"]
        A[입력 읽기] --> B[살피기<br/>겹치는 이슈 확인] --> C[되짚기<br/>무엇을, 누구를 위해, 왜]
    end
    subgraph D["2 초안을 쓴다"]
        E[에픽 초안<br/>마일스톤 지정] --> F[하위 이슈 초안<br/>목록 확인] --> G[초안 점검] --> H[처음 보는 눈<br/>새 서브에이전트]
    end
    subgraph P["3 등록한다"]
        I[사용자 확인] --> J[발행<br/>고친 문서 먼저] --> K[프로젝트 등록<br/>Todo, 시작일, 마감일] --> L[순서 확인 · 알림<br/>앞뒤 관계 그림]
    end
    C --> E
    H --> I
    I -. 의견 있음 .-> E
    H -. 받아들인 회고 제안 .-> J
    classDef wait fill:#fbe9e3,stroke:#bf4520
    class C,F,I,L wait
```

- **에픽**은 문제와 해결, 이미 내려진 결정을 적은 기록이고 하위 이슈들의 부모다.
- **하위 이슈**는 저장소, API, 화면, 테스트를 모두 지나는 좁지만 완전한 한 조각이다. 이슈 카테고리 하나를 가진다.
- 하위 이슈가 둘 이상이면 본문을 쓰기 전에 목록을 먼저 사용자가 확인한다. 이때 발행까지 맡길 수도 있다.
- 발행하기 전에 에픽 요약과 하위 이슈 목록을 사용자가 확인한다. 사용자가 이미 받아들인 회고 제안은 다시 확인받지 않고 등록한다. 사용자만 정할 수 있는 것이 남았거나 등록하며 고친 문서가 있으면 확인받는다. 고친 문서는 확인받은 뒤 이슈보다 먼저 `main` 에 올린다.
- 시작하기 전에 하위 이슈의 앞뒤 관계를 그림(`scripts/issue-graph.sh <에픽 번호>`)으로 확인한다.

### 이슈 처리

이슈 번호를 주면 모든 이슈가 **before → 분기 → after** 를 지난다. before 와 after 는 모든 이슈에 똑같이 걸리고, 분기는 이슈 카테고리 하나만 지난다. 순서는 [docs/issue-workflow/README.md](docs/issue-workflow/README.md) 에 있다.

```mermaid
flowchart TB
    subgraph BEFORE["before (공통)"]
        direction LR
        b1[이슈 읽기] --> b2[브랜치 · 작업 폴더<br/>생성과 준비] --> b3[기록 생성<br/>진행 표시] --> b4[브레인스토밍] --> b5[카테고리 확정] --> b6[과거 기록 확인] --> b7[플랜 작성]
    end
    subgraph BRANCH["분기 (이슈 카테고리 하나)"]
        direction LR
        FEAT["FEAT 기능개발<br/>TDD → 실제 확인 → 리뷰 → 반영"]
        FIX["FIX 에러수정<br/>버그 재현 (테스트로 안 되면 대기) → 수정 → 실제 확인 → 리뷰 → 반영"]
        REFACTOR["REFACTOR 리팩토링<br/>리팩토링 (전후 테스트 수 비교) → 실제 확인 → 리뷰 → 반영"]
        DATA["DATA 데이터패치<br/>수행 (되돌릴 수 없으면 시험 → 승인 → 실제) → 완료 확인"]
        DOCS["DOCS 문서작성<br/>문서 작성"]
        CHORE["CHORE 환경·설정<br/>설정 → (사용자 할 일이 있으면) 완료 확인"]
        RESEARCH["RESEARCH 조사<br/>조사 → 완료 확인"]
    end
    subgraph AFTER["after (공통)"]
        direction LR
        a1[테스트·검사 통과] --> a2[커밋 · 푸시 · PR] --> a3[PR 확인] -->|분명한 승인| a4[머지] --> a5[회고] --> a6[최종 기록] --> a7[이슈 닫기<br/>완료 표시] --> a8[작업 폴더 ·<br/>브랜치 정리]
    end
    BEFORE --> BRANCH --> AFTER
    a3 -. 고칠 것 .-> a1
    a4 -. 충돌을 풀면 .-> a1
    classDef wait fill:#fbe9e3,stroke:#bf4520
    class FEAT,FIX,REFACTOR,DATA,RESEARCH,a3,b4 wait
```

- **작업 폴더**: 이슈마다 저장소 옆의 `../krx-trade-scenario-<번호>-<영문 이름>` 폴더에서 처리한다. 원래 폴더는 `main` 그대로다.
- **동시에 처리하기**: 번호 없이 시작하라고 하면 지금 시작할 수 있는 이슈마다 새 세션을 띄워 모두 동시에 처리한다. 번호를 주면 그 이슈만 처리한다.
- **멈추고 사용자를 기다리는 곳**은 여섯이다: 브레인스토밍에서 사용자만 정하거나 줄 수 있는 것이 나왔을 때, `FIX` 의 버그 재현(테스트로 재현할 수 있으면 멈추지 않는다), 실제 확인을 사용자와 함께 해야 하거나(비밀번호·키가 필요한 토스 조회, 메시지가 가는 텔레그램) 지금 할 수 없을 때, 되돌릴 수 없는 작업을 실제 대상에 돌리기 전, `DATA`·`RESEARCH` 의 완료 확인(사용자가 직접 한 일이 있었던 `CHORE` 도), PR 확인.
- **실제 확인**: AI, 토스 조회, DART 같은 바깥 서비스를 쓰는 기능은 리뷰 전에 진짜 서비스로 한 번 돌려 결과가 맞는지 본다. 실제 주문은 하지 않는다.
- **머지**는 사용자가 대화로 분명히 승인한 뒤에만 한다. 질문하거나 번호만 다시 부르면 머지하지 않고 기다린다. 이슈 닫기와 작업 폴더·브랜치 정리는 머지된 것을 확인한 뒤에 한다.
- **코드 리뷰**는 Claude Code, Codex, agy 세 도구가 각각 한 번 하고, 지적이 적합한지 검증한 뒤 적합한 것과 범위 밖의 작은 것만 반영한다. 고치지 않은 범위 밖 지적은 PR 확인 때 알린다.
- **커밋 메시지**에는 바뀐 내용, 작동 증거, 지금 머지하면 생기는 위험을 적는다.
- **회고**는 코드가 아니라 일하는 환경(안내 문서, 규칙, 검사, 도구)에서 고칠 점을 제안한다. 겪은 일을 모두 적고, 이미 막혀 있거나 다시 일어날 근거가 없는 것은 거른다. 실수는 `work_history/mistakes.md` 에 쌓아 되풀이되는지 본다.
- **기록**: 단계가 끝날 때마다 `work_history/` 의 이슈 기록에 이력을 덧붙인다.

### 구조 점검

코드 전체를 훑어 깊게 만들 후보(쓰는 쪽이 알아야 할 것은 적고 뒤에서 하는 일은 많아지도록 고칠 곳)를 찾아 보고서로 보여 준다. 코드는 고치지 않는다. 마일스톤의 마지막 이슈를 닫아 "마일스톤을 닫을 수 있게 됐다"고 알릴 때 함께 돌린다. 그리고 사용자가 원할 때 `/structure` 로 부른다. 순서와 기준은 [docs/issue-workflow/structure-review.md](docs/issue-workflow/structure-review.md) 에 있다.

```mermaid
flowchart LR
    A[읽기<br/>코드 전체와 git log] --> B[후보 찾기] --> C[걸러내기<br/>삭제 시험, 추천 강도] --> D[보고서<br/>할 것과 순서 추천] --> E[추천 확인]
    E -- 받아들이거나 바꿈 --> F[모양 정하기<br/>대화] --> G[이슈 등록<br/>REFACTOR]
    E -. 하지 않음 .-> H[끝]
    classDef wait fill:#fbe9e3,stroke:#bf4520
    class E,F wait
```

- 등록한 `REFACTOR` 이슈는 다음 마일스톤을 시작하기 전에 처리한다.

### 진행 상황을 보는 곳

이슈의 상태는 GitHub 프로젝트의 세 화면(칸반보드, WBS, 대시보드)에서 본다. 세 화면은 같은 값을 읽어 그려지고, 값은 `scripts/project-status.sh` 가 세 번 넣는다.

| 때 | 바뀌는 값 |
|---|---|
| 이슈를 등록했을 때 | Todo, 계획한 시작일과 마감일 |
| 처리를 시작했을 때 | In Progress, 실제 시작일 |
| 이슈를 닫았을 때 | Done, 실제 완료일 |

마일스톤은 위 "지금 상태"의 아홉 단계다. `M7 실제 주문` 의 이슈는 `M6 시험 모드 실행` 을 닫고 `M3.5 과거 자료 검증` 을 통과한 뒤에 시작하고, 마일스톤을 닫는 것은 사용자가 확인한 뒤다.

자세한 그림은 저장소를 내려받아 브라우저로 연다: `docs/diagrams/issue-registration.html`, `docs/diagrams/issue-workflow.html`

## 지켜야 하는 것

- 토스 키와 텔레그램 정보는 계정마다 화면에서 직접 넣는다. 환경변수, 로그, 커밋에 두지 않는다.
- 토스 키는 계정의 비밀번호로 암호화된 형태로만 저장한다.
- 화면은 같은 네트워크의 기기에서만 열고, 인터넷 쪽으로 열지 않는다.
- 테스트는 가짜 토스 서버를 상대로 돈다.
