# #4 접속 보호: HTTPS 와 같은 네트워크 제한

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/4 |
| 브랜치 | issue/4-lan-https |
| 이슈 카테고리 | FEAT |
| 시작 시간 | 2026-12-08 17:06 |
| 완료 시간 | 2026-12-08 17:21 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/19 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-08 17:17 | after 3. PR 확인 대기 (사용자가 PR 을 확인하고 의견을 주기를 기다림) | 2026-12-08 17:21 |

## 이력

### 2026-12-08 17:06 before 1. 이슈 식별자 받기

사용자가 "다음 이슈"라고 했다. #3 다음 순서인 4번.

### 2026-12-08 17:06 before 2. 이슈 읽기

제목 "접속 보호: HTTPS 와 같은 네트워크 제한", 라벨 `FEAT`, 마일스톤 `M1 계정과 연결 설정`, 부모 에픽 #1. 막는 이슈 없음. 댓글 없음.

### 2026-12-08 17:06 before 3. 브랜치 생성

작업 폴더가 깨끗했다. 원래 브랜치는 `main`. `origin/main` 의 최신에서 `issue/4-lan-https` 를 만들었다.

### 2026-12-08 17:06 before 4. 체크아웃

`git branch --show-current` → `issue/4-lan-https`

### 2026-12-08 17:06 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. `scripts/project-status.sh 4 in-progress` → "#4 → In Progress".

### 2026-12-08 17:08 before 6. 브레인스토밍

읽은 것: 이슈 본문, 에픽 #1, `docs/TRD.md` 2장과 7장, `backend/src/krx_trade_scenario/config.py`, `cli.py`, `api/app.py`, `backend/tests/test_health.py`, `.env.example`.

되짚기: 같은 네트워크의 다른 기기(휴대폰 등)에서 이 PC 의 화면을 HTTPS 로 열 수 있게 하고, 같은 네트워크 밖에서 온 요청은 모두 막는다. 암호화 없이 네트워크에 열리는 실수를 서버가 시작할 때 막는다. 지금은 `127.0.0.1` 에서 HTTP 로만 듣는다.

어긋남과 놓친 경우:

- 접속 주소 제한을 넣으면 지금의 테스트(`TestClient`)는 보낸 주소가 `testclient` 라는 글자라 403 을 받는다. 테스트가 보낸 주소를 `127.0.0.1` 등으로 지정한다 (Starlette 1.10 의 `TestClient(client=...)`).
- 이슈가 말하지 않은 경우를 정한다 (구현 쪽이 정함):
  - 인증서 둘 중 하나만 설정됐으면 서버가 뜨지 않고 둘 다 필요하다고 알린다.
  - 설정한 인증서 파일이 없으면 서버가 뜨지 않고 어느 파일이 없는지 알린다.
  - 보낸 주소가 IP 가 아니거나 알 수 없으면 거절한다.
  - IPv4 주소를 IPv6 형식으로 감싼 주소(`::ffff:192.168.0.5`)는 안의 IPv4 로 판단한다.
  - "이 PC 자신"은 `127.0.0.0/8`, `::1`, 그리고 듣는 주소 `localhost` 를 포함한다.
- 문서와 충돌하는 곳은 없다.

사용자만 정할 수 있는 것: 없음.

구현 방법 (구현 쪽이 정함):

- 설정에 `tls_cert_file`, `tls_key_file` 을 더하고, 둘 다 있으면 참인 `tls_enabled` 를 둔다. #5 가 쿠키의 Secure 를 정할 때 이 값을 쓴다.
- 서버를 띄우기 전에 설정을 검사하는 함수 하나가 거절 사유를 돌려주고, `serve` 는 사유가 있으면 그 한 줄을 알리고 종료 코드 1 로 끝난다.
- 접속 주소 제한은 앱 전체에 거는 미들웨어로 둔다. 빌드한 화면을 내주는 경로에도 걸린다.
- 버린 대안: uvicorn 의 `--forwarded-allow-ips` 같은 설정에 맡기는 방법 (보낸 주소를 막는 기능이 아니다). 운영체제 방화벽에 맡기는 방법 (사용자가 따로 설정해야 하고 테스트할 수 없다).

만들 것: 위 설정, 시작 검사, 미들웨어, `.env.example` 의 두 변수, `backend/README.md` 의 네 절차.

만들지 않을 것: 인증서를 만들어 주는 기능, 프록시 뒤의 구성, IPv6 사설 대역(`fc00::/7`) 허용 (이슈가 정한 대역만 연다).

완료 기준: 이슈의 일곱 가지 그대로.

판단한 이슈 카테고리: `FEAT`. 사용자가 다른 기기에서 접속하는 동작이 새로 생긴다.

### 2026-12-08 17:08 before 7. 이슈 카테고리 확정

`FEAT`. 이슈에 붙은 라벨과 같다.

### 2026-12-08 17:08 before 8. 과거 기록 확인

`work_history/0002-api-types.md`(CHORE), `0003-toss-api-spec.md`(RESEARCH). 겹치는 작업: 없음. #2 의 회고에서 확인용 서버를 끄는 명령이 권한에 막혔던 일이 있어, 이번에 띄운 서버는 프로세스 번호로 끈다.

### 2026-12-08 17:09 before 9. 플랜 작성

1. 접속 주소 제한의 테스트를 쓰고 실패를 본다: 사설 대역 세 가지와 `127.0.0.1`, `::1` 은 통과, 공인 주소와 `::ffff:` 로 감싼 공인 주소, IP 가 아닌 주소는 403 → 확인: 새 테스트가 실패한다
2. 미들웨어를 만든다 → 확인: 1 의 테스트와 기존 `test_health.py`(보낸 주소를 지정하도록 고침)가 통과한다
3. 시작 검사의 테스트를 쓰고 실패를 본다: 내부 IP + 인증서 없음, 인증서 하나만, 인증서 파일 없음은 종료 코드 1 과 한 줄 사유. `127.0.0.1` + 인증서 없음은 HTTP 로 뜬다. 인증서 둘이 있으면 HTTPS 로 뜬다 → 확인: 새 테스트가 실패한다
4. 설정과 시작 검사를 만든다 → 확인: 3 의 테스트가 통과한다
5. `.env.example`, `backend/README.md` 를 쓴다 → 확인: 두 변수와 네 절차가 있다
6. 실제로 띄워 본다: 임시 폴더에 openssl 로 만든 인증서로 이 PC 의 내부 IP(10.1.203.224)에서 HTTPS 로 띄우고, 화면을 빌드해 둔 채 `/api/health` 와 `/` 를 부른다 → 확인: 둘 다 200. 인증서를 빼고 내부 IP 로 띄우면 종료 코드 1
7. 테스트·검사 통과, 코드 리뷰, 리뷰 검증, 반영

### 2026-12-08 17:12 FEAT 1. TDD

플랜의 동작마다 테스트를 먼저 쓰고 실패를 본 뒤 구현했다.

- 접속 주소 제한: `tests/test_access.py`. 사설 대역 세 가지, `127.0.0.1`, `::1`, `::ffff:192.168.0.10` 은 200. `8.8.8.8`, `172.32.0.1`, `100.64.0.1`, `::ffff:8.8.8.8`, 공인 IPv6, IP 가 아닌 `testclient` 는 403. 없는 경로와 화면(`/`)도 403. 구현: `api/access.py` 의 `SameNetworkOnly` 미들웨어 (HTTP 와 웹소켓 모두). 기존 `test_health.py` 는 보낸 주소를 `127.0.0.1` 로 지정하도록 고쳤다.
- 시작 검사: `tests/test_serve.py`. `127.0.0.1` + 인증서 없음 → HTTP 로 뜬다. 내부 IP + 인증서 둘 → HTTPS 로 뜬다. 내부 IP + 인증서 없음, 인증서 하나만, 인증서 파일 없음 → 종료 코드 1 과 한 줄 사유, uvicorn 은 불리지 않는다. 구현: `config.py` 의 `tls_cert_file`, `tls_key_file`, `tls_enabled`, `cli.py` 의 `certificate_problem`.
- 처음 테스트 실행: 12 failed, 11 passed (통과한 것은 원래부터 되던 경우: 허용 주소에서의 200, HTTP 로 뜨기). 구현 뒤 모두 통과.
- 찾은 버그 하나: `.env.example` 을 그대로 복사하면 `KRX_TLS_CERT_FILE=` 처럼 빈 값이 되는데, 이것이 `Path('.')` 로 읽혀 "HTTPS 켜짐"이 되었다. 빈 값을 설정하지 않은 것으로 읽는 테스트를 먼저 쓰고(실패 확인) `config.py` 에 빈 값을 None 으로 바꾸는 검사를 더했다.
- `.env.example` 에 두 변수를 설명과 함께 넣었다. `backend/README.md` 에 "같은 네트워크에서 접속하기 (HTTPS)" 절로 네 절차(내부 IP 고정, mkcert 로 인증서 만들기, `.env` 값, 기기마다 CA 신뢰 등록)를 적었다.

실제로 띄워 본 것 (임시 폴더에 openssl 로 이 PC 의 내부 IP 용 인증서를 하루짜리로 만들어 씀. mkcert 는 이 PC 에 없고, 설치는 사용자의 몫이라 하지 않았다):

- 인증서 없이 `KRX_HOST=10.1.203.224` 로 `serve` → 종료 코드 1, "10.1.203.224 에서 들으려면 HTTPS 인증서가 필요합니다. ..."
- 인증서를 넣고 띄움 → 로그에 `Uvicorn running on https://10.1.203.224:8200`. `https://10.1.203.224:8200/api/health` → 200 `{"status":"ok","dry_run":true}`, `https://10.1.203.224:8200/` → 200, 빌드한 화면의 `<title>krx-trade-scenario</title>`. `http://` 로 부르면 응답 없음. 확인한 뒤 프로세스 번호로 서버를 껐다.
- 같은 네트워크 밖의 기기에서 실제로 막히는지는 그런 기기가 없어 테스트(보낸 주소를 바꾼 요청)로만 확인했다.

### 2026-12-08 17:12 FEAT 2. 테스트·검사 통과

`uv run pytest` → 24 passed, `ruff check` · `ruff format --check` 통과, `npm test` → 2 passed, `npm run lint` → 0 warnings 0 errors, `npm run build` 통과, `npm run check:api` → 같다.

### 2026-12-08 17:16 FEAT 3. 코드 리뷰

세 도구가 서로의 결과를 모른 채 동시에 리뷰했다. 같은 리뷰 지시를 썼다.

- Claude Code: 새 서브에이전트. 약 1분 8초. `uv run pytest` 를 돌려 24 passed 를 확인했다.
- Codex: `codex exec --sandbox read-only --ephemeral`. `gh issue view 4` 는 네트워크 오류로 읽지 못해, 완료 기준 충족은 확정하지 못했다고 적었다.
- agy: `agy --sandbox --output-format json --print`. 약 4분 14초 (모델은 agy 의 기본값으로 "Gemini 4 Neon (High)" 가 쓰였다. 처음 시험 때의 1~2분보다 오래 걸렸다). 실행 앞뒤의 `git status` 가 같았다.

### 2026-12-08 17:16 FEAT 4. 리뷰 검증

지적마다 코드에서 직접 확인했다. 같은 지적은 하나로 합쳤다.

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 |
|---|---|---|---|---|
| Codex, Claude Code, agy | `cli.py:55` | `uvicorn.run` 에 `proxy_headers=False` 가 없어 `X-Forwarded-For` 를 믿을 수 있다. `FORWARDED_ALLOW_IPS=*` 이면 같은 네트워크 제한을 우회한다 | 적합 | uvicorn 0.56 의 `proxy_headers` 기본값은 True, `FORWARDED_ALLOW_IPS` 를 읽는다 |
| Codex, agy | `tests/test_serve.py:20` | 테스트가 저장소 루트의 `.env` 를 읽어, 사용자가 인증서를 설정하면 결과가 바뀐다 | 적합 | `Settings` 의 `env_file` 이 `REPO_ROOT/.env` 다 |
| agy | `config.py:32` | 공백만 넣은 값이 `Path("   ")` 로 읽혀 HTTPS 가 켜진 것으로 된다 | 적합 | `KRX_TLS_CERT_FILE="   "` → `PosixPath('   ')` |
| Claude Code, agy | `config.py`, `cli.py:38` | `~` 가 펼쳐지지 않아 `.env.example` 이 안내한 `~/.krx-trade-scenario/` 경로가 "파일 없음"이 된다 | 적합 | `.env.example` 이 `~` 경로를 안내한다 |
| Codex, Claude Code, agy | `cli.py:35`, `tests/test_serve.py:58`, `tests/test_health.py:7` | 변수 타입이 빠졌다 (코드 규칙 3) | 적합 | 세 곳 모두 타입 없이 받았다. `test_health.py` 는 이번에 고친 7줄만 고친다 |
| Codex, Claude Code, agy | `tests/test_serve.py:37`, `cli.py:33` | `use`, `certificate_problem` 이 하는 일을 드러내지 않는다 (코드 규칙 1) | 적합 | 두 이름 모두 동작이 드러나지 않는다 |
| agy | `tests/test_serve.py:15` | `lambda` 라 매개변수와 반환 타입을 적을 수 없다 (코드 규칙 3) | 적합 | |
| Claude Code, agy | `tests/test_access.py` | 웹소켓 거절 경로를 테스트하지 않는다 | 적합 | 동작은 맞았다 (바깥 주소의 웹소켓이 코드 1008 로 닫힘). 테스트만 없었다 |
| agy | `tests/test_access.py` | 보낸 주소를 알 수 없는 요청, `X-Forwarded-For` 를 붙인 바깥 요청, 빌드한 화면을 내줄 때의 허용·거절, `172.15.255.255`·`fc00::1`·`fe80::1` 거절의 테스트가 없다 | 적합 | |
| Claude Code, agy | `tests/test_serve.py` | `0.0.0.0`, `::` 의 거절, `localhost`, `::1` 의 HTTP, 키만 설정, 키 파일 없음, 경로가 폴더, `127.0.0.1` + 인증서의 테스트가 없다 | 적합 | |
| Claude Code | `api/access.py:11` | 허용 대역이 이슈 그대로이고 IPv6 사설 대역은 거절된다 (참고) | 부적합 | 지적이 아니라 확인이다. 브레인스토밍에서 범위 밖으로 정했다 |

### 2026-12-08 17:16 FEAT 5. 반영

적합으로 판정한 것을 모두 반영했다.

- `cli.py`: `uvicorn.run(..., proxy_headers=False)`. `certificate_problem` → `find_reason_not_to_serve`, `cert`, `key` 에 `Path | None` 타입.
- `config.py`: 빈 값과 공백만 넣은 값은 설정하지 않은 것으로, `~` 는 홈 폴더로 읽는다 (`read_certificate_path`).
- `tests/conftest.py`: 모든 테스트가 저장소 루트의 `.env` 를 읽지 않는다.
- `tests/test_serve.py`: `use` → `set_env_and_reload_settings`, `lambda` → 타입을 붙인 `record_uvicorn_run`. 빠진 경우를 모두 더했다.
- `tests/test_access.py`: 웹소켓, 보낸 주소 없음, `X-Forwarded-For`, 빌드한 화면, 대역 경계의 테스트를 더했다.
- `tests/test_health.py:7`: `client: TestClient`.

반영 뒤: `uv run pytest` → 42 passed, `ruff check` · `ruff format --check` 통과, `npm test` → 2 passed, `npm run lint` → 0 warnings 0 errors, `npm run build` 통과, `npm run check:api` → 같다. 리뷰는 한 번만 하므로 다시 돌리지 않았다.

### 2026-12-08 17:17 after 1. 테스트·검사 통과

`uv run pytest` → 42 passed, `ruff check` · `ruff format --check` 통과, `npm test` → 2 passed, `npm run lint` → 0 warnings 0 errors, `npm run build` 통과, `npm run check:api` → 같다.

### 2026-12-08 17:17 after 2. 커밋 · 푸시 · PR

`issue/4-lan-https` 에 커밋해 푸시했다. PR: https://github.com/timonPark/krx-trade-scenario/pull/19

### 2026-12-08 17:17 after 3. PR 확인

PR 주소를 사용자에게 알리고 멈췄다.

사용자가 PR 본문을 보고 "변경에 대한 요약, 작동한다는 증거, 머지 위험이 본문에 나와야 하는데 왜 기록 파일로 넘기나"라고 지적했다. PR 본문을 세 절(바뀐 내용, 작동한다는 증거, 지금 머지하면 생기는 위험)로 다시 썼고, `docs/issue-workflow/README.md` 의 PR 본문 규칙을 "세 절을 본문에 직접 적고 다른 곳으로 넘기지 않는다"로 고쳐 이 브랜치에 커밋했다. 이어서 사용자가 "머지하세요"라고 했다.

### 2026-12-08 17:21 after 4. 추가 작업 또는 머지

추가 작업(PR 본문, 규칙 문서)을 마쳤다. 검사는 문서만 바뀌어 다시 돌리지 않았다. `gh pr merge --squash` 로 머지한다.

PR #19 를 squash 머지했다. `main` 의 커밋 `78b7a13`.

### 2026-12-08 17:21 after 5. 회고

1. 도구: `work_history` 기록을 고치는 작은 명령을 둔다
   - 겪은 일: 이력 덧붙이기, 중단 줄 더하기, 재개 시간 채우기를 매번 일회용 파이썬으로 했다. 리뷰 판정 표의 구분선(`|---|---|---|---|---|`)이 중단 표의 구분선과 겹쳐 한 번 실패하고 다시 돌렸다 (after 2).
   - 고칠 곳: `scripts/work-history.py` 에 `append`(이력 항목), `pause`(중단 줄), `resume`(재개 시간), `set`(머리말 칸) 네 동작을 두고, `docs/issue-workflow/README.md` 의 "기록" 규칙에서 이 명령을 쓰게 한다.
2. 도구: 확인용 서버를 띄우고 끄는 스크립트 (#2 회고 3번과 같다)
   - 겪은 일: 이번에도 HTTPS 서버를 띄운 뒤 포트로 프로세스 번호를 찾아 하나씩 껐다 (FEAT 1). 두 번째로 겪었다.
   - 고칠 곳: #2 회고 3번과 같다. 우선순위를 올린다.
3. 워크플로우: 리뷰 도구의 모델을 기록에 남긴다
   - 겪은 일: agy 가 모델을 지정하지 않아 설정의 기본값(Gemini 4 Neon High)으로 돌았고 4분 넘게 걸렸다. 사용자가 모델을 묻고 agy 설정을 직접 바꿨다 (FEAT 3).
   - 고칠 곳: `docs/issue-workflow/code-review.md` 의 "기록"에 "도구마다 쓰인 모델과 걸린 시간"을 더한다. 모델을 정해 두고 싶으면 두 명령에 `--model` 을 적는다.

이번 이슈에서 받은 지적 가운데 PR 본문 규칙은 사용자의 지시로 이미 고쳤다 (after 3).

### 2026-12-08 17:21 after 6. 최종 기록

결과: 이슈의 완료 기준 일곱 가지를 채웠고 PR #19 로 `main` 에 들어갔다. 서버는 인증서가 있으면 HTTPS 로 뜨고 같은 네트워크 밖의 요청을 막는다. #5(로그인)는 `Settings.tls_enabled` 로 쿠키의 Secure 를 정한다. 휴대폰에서 실제로 여는 확인은 사용자가 `backend/README.md` 의 네 절차를 마친 뒤에 할 수 있다. 이 항목이 이 기록의 마지막이다.
