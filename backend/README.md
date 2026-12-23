# backend

krx-trade-scenario 의 서버. 설계는 [../docs/TRD.md](../docs/TRD.md) 를 따른다.

```bash
uv sync
uv run alembic upgrade head          # 저장소가 떠 있어야 한다 (루트에서 docker compose up -d)
uv run krx-trade-scenario create-admin  # 처음 한 번: 관리자 계정을 만든다 (아이디와 비밀번호를 묻는다)
uv run krx-trade-scenario serve --reload
uv run pytest                        # 넷으로 나눠 동시에 돈다. 나누지 않으려면 uv run pytest -n 0
uv run ruff check . && uv run ruff format --check .   # 타입 표기(ANN) 포함
uv run python scripts/check_function_length.py         # 함수 하나 20줄 이내 (빈 줄, 주석, docstring 제외)
```

서버를 띄우려면 `.env` 에 `KRX_SESSION_SECRET` 과 `KRX_TELEGRAM_KEY` 가 각각 32자 이상으로 있어야 한다 (만드는 방법은 `.env.example`). 테스트는 같은 PostgreSQL 에 테스트 전용 데이터베이스를 만들어 쓰고, 개발용 데이터베이스는 건드리지 않는다. 이름은 작업 폴더마다 다르다: 본 작업 폴더는 `krx_trade_scenario_test`, git worktree 로 만든 작업 폴더는 `krx_trade_scenario_test_<8글자>` 다. 그래서 두 작업 폴더에서 테스트를 동시에 돌려도 서로 기다리지 않는다 (#156).

테스트는 워커 넷(pytest-xdist)에 나뉘어 돌고, 워커마다 이름 끝에 `_gw0`~`_gw3` 이 붙은 테스트 데이터베이스를 따로 쓴다 (#231). 워커의 것은 테스트가 끝나면 지워진다. 도중에 강제로 끄면 남는데, 다음에 돌릴 때 다시 쓰고 지운다. `print` 나 디버거(`breakpoint()`)로 원인을 찾을 때, 테스트를 적힌 차례대로 돌릴 때는 `-n 0` 을 붙인다. 같은 작업 폴더에서 테스트 명령 둘을 동시에 돌리지 않는다. 같은 데이터베이스를 써서 서로 깨뜨린다.

지운 작업 폴더의 테스트 데이터베이스는 남는다. 저장소 루트에서 목록을 보고 지운다 (지금 쓰는 작업 폴더의 것을 지워도 다음 테스트 때 다시 만들어진다):

```bash
docker compose exec db psql -U krx -d postgres -Atc "SELECT datname FROM pg_database WHERE datname LIKE 'krx\_trade\_scenario\_test\_%'"
docker compose exec db psql -U krx -d postgres -c 'DROP DATABASE "krx_trade_scenario_test_<8글자>"'
```

## 화면용 API 타입

화면은 API 의 요청·응답 타입을 손으로 적지 않고, 이 서버의 OpenAPI 문서에서 만들어 낸 `frontend/src/api-types.gen.ts` 를 쓴다. 서버와 저장소를 띄우지 않고도 돈다.

```bash
uv run krx-trade-scenario openapi     # OpenAPI 문서를 JSON 으로 출력한다
cd ../frontend
npm run gen:api                      # API 를 더하거나 고친 뒤: 타입 파일을 다시 만든다
npm run check:api                    # 타입 파일이 지금의 서버와 같은지 본다 (다르면 실패)
```

`frontend/scripts/api-types/` 는 타입을 만드는 도구(openapi-typescript)를 따로 설치하는 곳이다. 이 도구가 TypeScript 5 의 API 를 쓰는데 화면은 TypeScript 7 을 쓰므로 의존성을 나눴다. `frontend` 에서 `npm ci` 를 하면 함께 설치된다.


## 같은 네트워크에서 접속하기 (HTTPS)

휴대폰 같은 다른 기기에서 `https://<이 PC 의 내부 IP>:8200` 으로 화면을 열기 위한 준비다. 처음 한 번 사용자가 직접 한다. 같은 네트워크(사설 IP 대역 `10.x`, `172.16~31.x`, `192.168.x`) 밖에서 온 요청은 서버가 모두 403 으로 거절한다.

**1. 이 PC 의 내부 IP 를 고정한다.** 공유기 관리 화면의 "DHCP 고정 할당"(이름은 공유기마다 다르다)에서 이 PC 에 지금의 내부 IP 를 고정해 둔다. IP 가 바뀌면 인증서를 다시 만들어야 한다. 지금의 내부 IP 는 이렇게 본다:

```bash
ipconfig getifaddr en0      # 유선이면 en1 등 다른 이름일 수 있다
```

**2. mkcert 로 인증서를 만든다.**

```bash
brew install mkcert
mkcert -install                                   # 이 PC 에 로컬 인증 기관(CA)을 등록한다. 비밀번호를 묻는다
mkdir -p ~/.krx-trade-scenario && cd ~/.krx-trade-scenario
mkcert <이 PC 의 내부 IP> localhost 127.0.0.1     # <내부 IP>+2.pem 과 <내부 IP>+2-key.pem 이 생긴다
```

인증서는 저장소 밖에 둔다 (`*.pem` 은 커밋되지 않게 막아 두었다).

**3. `.env` 에 값을 넣는다.** 저장소 루트의 `.env` 에:

```bash
KRX_HOST=<이 PC 의 내부 IP>
KRX_TLS_CERT_FILE=/Users/<사용자>/.krx-trade-scenario/<내부 IP>+2.pem
KRX_TLS_KEY_FILE=/Users/<사용자>/.krx-trade-scenario/<내부 IP>+2-key.pem
```

화면을 빌드하고(`cd frontend && npm run build`) 서버를 띄우면(`uv run krx-trade-scenario serve`) `https://<내부 IP>:8200` 에서 화면이 열린다. `KRX_HOST` 가 `127.0.0.1` 이 아닌데 인증서가 없으면, 서버는 암호화 없이 네트워크에 열리지 않도록 뜨지 않고 이유를 알린다.

**4. 접속하는 기기마다 로컬 CA 를 한 번 신뢰 등록한다.** 이 PC 에서 CA 파일의 위치를 본다:

```bash
mkcert -CAROOT              # 이 폴더의 rootCA.pem 이 CA 파일이다. rootCA-key.pem 은 절대 옮기지 않는다
```

- **iPhone, iPad**: `rootCA.pem` 을 AirDrop 이나 메일로 기기에 보낸다 → 설정 > 일반 > VPN 및 기기 관리에서 받은 프로파일을 설치한다 → 설정 > 일반 > 정보 > 인증서 신뢰 설정에서 그 인증서의 "완전한 신뢰"를 켠다.
- **Android**: `rootCA.pem` 을 기기로 옮긴다 → 설정 > 보안 > 암호화 및 사용자 인증 정보 > 인증서 설치 > CA 인증서에서 그 파일을 고른다 (메뉴 이름은 제조사마다 다르다).
- **다른 Mac**: `rootCA.pem` 을 열어 키체인에 추가하고, 그 인증서의 "신뢰"를 "항상 신뢰"로 바꾼다.

등록한 기기의 브라우저에서 `https://<이 PC 의 내부 IP>:8200` 을 열면 경고 없이 화면이 보인다.

## 5년치 과거 자료 모으기 (과거 자료 검증)

```bash
cd ~/Project/krx-trade-scenario && docker compose up -d
cd ~/Project/krx-trade-scenario/backend && caffeinate -i uv run krx-backtest collect
```

- 아이디와 비밀번호를 묻는다. 그 계정에 넣은 토스 키를 풀어 일봉을 받는다 (주문 API 는 부르지 않는다). DART 키는 `.env` 의 `KRX_DART_KEY`.
- 받는 것: 지금 상장된 보통주·우선주(스팩 제외) 가운데 최근 20거래일 평균 거래대금 10억 원 이상인 종목의 일봉(토스, 수정주가), 분기 재무와 접수일·공시(DART), 외국인·기관 순매수(네이버). 판정 첫날(오늘의 5년 전)에도 판정할 수 있게 그 앞 자료까지 받는다.
- 쌓이는 곳: `backend/.cache/backtest/` (git 에 넣지 않는다). 종목마다 `<종목코드>/{candles,financials,disclosures,flows}.json`, 맨 위에 `stocks.json`(고른 종목)과 `failures.json`(받지 못한 것과 이유).
- **오래 걸린다.** 토스 약 10~20분, 네이버 약 3~4시간. 맥이 잠들면 멈추므로 `caffeinate -i` 로 돌린다.
- **며칠에 나눠 돈다.** DART 는 요청 제한(약 2만 건, docs/dart-api.md 7절)에 걸리면 그 실행의 DART 받기만 멈추고 나머지는 계속한다. 다음 날 같은 명령을 다시 돌리면 이어 받는다.
- **끊겨도 다시 실행하면 된다.** 종목 × 자료 종류마다 끝까지 받은 파일만 남고, 있는 파일은 다시 부르지 않는다. 거래대금 미달로 뺀 종목은 파일이 없어 다시 실행할 때마다 첫 일봉 한 번(종목당 1회, 약 2분)만 다시 부른다. 판정 첫날은 처음 실행한 날로 `period.json` 에 고정된다. 처음부터 다시 받으려면 그 폴더를 지운다.
