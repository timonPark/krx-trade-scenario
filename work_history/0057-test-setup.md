# #57 테스트 준비 한 곳으로 모으기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/57 |
| 브랜치 | issue/57-test-setup |
| 이슈 카테고리 | REFACTOR |
| 시작 시간 | 2026-12-10 15:12 |
| 완료 시간 | 2026-12-10 15:23 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/60 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-10 15:22 | PR 확인 대기 | 2026-12-10 15:23 |

## 이력

### 2026-12-10 15:12 before 1~4. 이슈 식별자 받기 · 이슈 읽기 · 브랜치 생성 · 체크아웃

- 사용자가 #57 진행을 말했다. 라벨 REFACTOR, 마일스톤 없음, 부모 에픽 #54, 막는 이슈 #55 CLOSED, 댓글 없음.
- 원래 브랜치 main. main 최신에서 issue/57-test-setup 를 만들고 옮겼다.

### 2026-12-10 15:12 before 5. 이슈 기록 생성 · 진행 표시

기록을 만들고 #57 을 In Progress 로 표시했다. 에픽 #54 는 이미 In Progress.

### 2026-12-10 15:12 before 6~9. 브레인스토밍 · 이슈 카테고리 확정 · 과거 기록 확인 · 플랜 작성

- 되짚기: 테스트의 공통 준비 세 가지(설정 바꾸기, 가짜 바깥 서버 띄우기, 토스 키를 넣은 계정 준비)를 각각 한 곳에 모은다. 제품 코드와 테스트가 확인하는 내용은 바뀌지 않는다.
- 작업 전 테스트 수: `uv run pytest --collect-only -q` → 227 tests collected.
- 어긋남·여쭐 것: 없음.
- 구현 결정 (내가 정함):
  - 가짜 서버 뼈대는 `tests/fake_server.py`: 응답 함수(`FakeRequest` → `FakeReply`)를 받아 띄우는 `start_fake_server`, 끄는 `FakeServer.close`, `closed_port_url`, `json_reply`·`text_reply`.
  - 토스 키 저장 요청은 `conftest` 의 `save_toss_key(client, account_ref, password, secret) -> Response` 하나. `test_toss_connection.py` 의 `save_toss` 는 저장 자체를 시험하는 요청이지만 같은 본문을 만드는 같은 지식이라 이것으로 바꾼다.
  - 주문이 아닌 경로 목록은 가짜 토스 쪽(`TOSS_READ_PATHS`, `PUBLIC_IP_PATH`)에 둔다. 두 테스트의 목록이 달랐으므로(`/ip` 포함 여부) 합집합을 쓰는 쪽은 그대로 합친다.
- 카테고리: REFACTOR (라벨과 같다).
- 과거 기록: `0007`, `0008`, `0009` (가짜 서버와 fixture 를 만든 이슈), `0055-outbound-calls.md` (같은 에픽, `closed_port_url` 을 쓰는 설정 이름).
- 플랜:
  1. 가짜 서버 뼈대와 두 가짜 서버·fixture 옮기기 → 확인: 전체 pytest, `ThreadingHTTPServer(` 한 곳
  2. `use_settings` fixture 와 아홉 곳 바꾸기 → 확인: `get_settings.cache_clear` 가 `conftest.py` 에만
  3. 토스 준비 옮기기 → 확인: 정의가 한 곳씩
  4. 테스트 수 227 그대로, `backend/src` 변경 없음, 검사 전체

### 2026-12-10 15:16 REFACTOR 1. 리팩토링

- 시작 전 `uv run pytest` 227 passed (#56 머지 뒤 main), 테스트 수 227.
- `tests/fake_server.py`: `start_fake_server(answer) -> FakeServer`, `FakeRequest`·`FakeReply`, `json_reply`·`text_reply`, `closed_port_url`. 가짜 텔레그램·토스는 응답 함수 `reply(request)` 만 가진다. 서버 띄우기·끄기와 `make_handler`·`start_fake_*` 를 지웠다.
- `conftest`: `use_settings(**env)` fixture (환경변수 + 설정·저장소 연결 캐시 비우기). 가짜 서버 fixture 둘이 이것을 쓴다. 설정을 바꾸던 아홉 곳(test_auth 2, test_create_admin, test_connection 2, test_account_password, test_telegram_secret 2, test_access)과 test_serve 의 자체 도우미를 이것으로 바꿨다.
- 토스 준비: `conftest` 의 `WRONG_PASSWORD`, `find_account`, `lock_account`, `save_toss_key`, `toss_connected` fixture. 가짜 토스의 `refuse_key()`·`stop_answering()`, `TOSS_READ_PATHS`·`PUBLIC_IP_PATH`. `test_toss_connection.py`·`test_ip_check.py`·`test_connection.py`·`test_login_lock.py` 의 같은 정의를 지웠다.
- 일회용 스크립트로 import 줄을 넣다가 `test_connection.py` 의 여러 줄 import 안에 넣어 문법 오류가 났다. ruff 가 잡아 손으로 고쳤다.
- 완료 기준 grep: `cache_clear` 는 `conftest.py` 에만, `ThreadingHTTPServer(` 는 `fake_server.py` 에만, 토스 준비·`WRONG_PASSWORD`·경로 목록은 한 곳씩 (`test_ip_check.py` 의 `READ_ONLY_PATHS` 는 공용 목록 둘의 합), `backend/src` 변경 없음.

### 2026-12-10 15:16 REFACTOR 2. 테스트·검사 통과

- `uv run pytest` 227 passed, `--collect-only` 227 (작업 전과 같음), ruff·format·함수 길이 통과
- `npm test` 61 passed, lint 오류 없음, build 성공, check:api 같음

### 2026-12-10 15:22 REFACTOR 3. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code | 새 서브에이전트 (general-purpose) | 약 95초 |
| Codex | gpt-6-astra | 68초 |
| agy | Gemini 4 Neon (Medium) | 205초 |

세 도구 모두 테스트를 돌리지 않았다. agy 실행 앞뒤 `git status` 같음.

### 2026-12-10 15:22 REFACTOR 4. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Codex, Claude, agy | tests/test_ip_check.py:160 | 미나의 키 저장이 성공했는지 확인이 빠졌다 (전에는 도우미 안에서 확인) | 적합 | 사실 |
| Codex, agy | tests/fake_server.py:53 | 머리말을 일반 dict 로 바꿔 대소문자 무시가 사라졌다 | 적합 | 머리말 이름을 소문자로 둔다 |
| Claude, agy | tests/test_openapi.py:31 | 설정을 바꾸는데 `use_settings` 를 쓰지 않는다 | 적합 | `monkeypatch.setenv` 만 하고 캐시를 비우지 않는다. 내 grep 이 `cache_clear` 만 찾아 놓쳤다 |
| Claude | tests/conftest.py | 설정을 바꿀 때마다 저장소 연결도 버려 연결이 두 벌이 될 수 있다 | 부적합 | 이슈가 정한 동작("함께 비운다"). 버리는 엔진은 dispose 된다 |
| Claude | tests/conftest.py:185 | `find_account` 의 expire_all 이 커밋하지 않은 변경을 버린다 | 적합 | 문서 주석에 적음 |
| Claude | fake_server.py:30, fake_toss.py:24 | 같은 이름 `Answer` 가 다른 타입 | 적합 | `AnswerFunction`, `TossAnswer` |
| Claude | tests/conftest.py:27 | `UseSettings = Callable[..., None]` 은 값 타입을 잡지 못한다 | 적합 | `**env: str` Protocol |
| Claude | tests/test_serve.py:175,192 | 비밀 값도 `use_settings` 로 합칠 수 있다 | 부적합 | delenv 쪽과 짝을 맞춘 모양이고, 뒤의 `use_settings` 가 캐시를 비워 동작이 맞다 |
| Claude | tests/fake_server.py:59-63 | 가짜 텔레그램도 GET 에 답한다 | 부적합 | 지금 테스트와 동작에 영향 없음 |
| agy | tests/test_ip_check.py:190, conftest.py:179 | `"/ip"` 를 상수 대신 글자로 씀 | 적합 | `PUBLIC_IP_PATH` |

### 2026-12-10 15:22 REFACTOR 5. 반영

- 위 적합 7건을 반영했다. 새 테스트 함수는 없다 (기존 테스트의 확인을 되살리고 준비 코드를 다듬은 것). 테스트 수 227 그대로.
- 머리말 대소문자 정규화는 테스트 도구 안의 동작이라 그것만 보는 테스트는 더하지 않았다. 가짜 토스는 `authorization` 으로 찾는다.
- 다시 확인한 완료 기준: `KRX_` 환경변수를 `monkeypatch.setenv` 로 넣는 곳은 `conftest.py` 와, `delenv` 와 짝을 이룬 `test_serve.py` 두 곳뿐이고 둘 다 바로 뒤 `use_settings` 가 캐시를 비운다.

### 2026-12-10 15:22 after 1. 테스트·검사 통과

- `uv run pytest` 227 passed, `--collect-only` 227, ruff·format·함수 길이 통과, `backend/src` 변경 없음
- `npm test` 61 passed, lint 오류 없음, build 성공, check:api 같음

### 2026-12-10 15:22 after 2. 커밋 · 푸시 · PR

PR: https://github.com/timonPark/krx-trade-scenario/pull/60

### 2026-12-10 15:23 after 3. PR 확인

사용자가 추가 의견 없이 머지하라고 했다.

### 2026-12-10 15:23 after 4. 추가 작업 또는 머지

추가 의견 없음. `mergeable` 이 MERGEABLE 인 것을 확인한 뒤 PR #60 을 squash 머지했다 (상태 MERGED 확인).

### 2026-12-10 15:23 after 5. 회고

없음. 겪은 문제 둘은 이미 있는 장치가 잡았다.
- 일회용 스크립트가 여러 줄 import 안에 줄을 넣어 문법 오류가 난 것은 ruff 가 잡았다 (REFACTOR 1).
- 완료 기준 grep(`cache_clear`)이 "캐시를 비우지 않고 설정만 바꾼 곳"을 놓친 것은 코드 리뷰 둘이 잡았다 (REFACTOR 4). 기준을 등록할 때 내가 증상 하나만 세게 적은 실수다.

### 2026-12-10 15:23 after 6. 최종 기록

결과: 테스트의 설정 바꾸기는 `use_settings`, 가짜 바깥 서버는 `fake_server.py`, 토스 연결 준비는 `conftest` 의 공용 준비 하나를 지난다. 테스트 수 227 그대로. PR #60 머지. 에픽 #54 의 마지막 하위 이슈다.
