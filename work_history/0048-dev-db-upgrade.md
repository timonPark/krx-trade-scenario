# #48 개발 서버를 띄울 때 저장소를 최신으로 올리기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/48 |
| 브랜치 | issue/48-dev-db-upgrade |
| 이슈 카테고리 | CHORE |
| 시작 시간 | 2026-12-10 13:48 |
| 완료 시간 | 2026-12-10 13:51 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/49 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-10 13:50 | PR 확인 대기 | 2026-12-10 13:51 |

## 이력

### 2026-12-10 13:48 before 1~4. 이슈 식별자 받기 · 이슈 읽기 · 브랜치 생성 · 체크아웃

- 사용자가 #8 회고 제안의 적용분을 등록하고 바로 진행하라고 했다. 라벨 CHORE, 마일스톤 없음, 부모 에픽 #47, 막는 이슈 없음, 댓글 없음.
- 원래 브랜치 main. main 최신에서 issue/48-dev-db-upgrade 를 만들고 옮겼다.

### 2026-12-10 13:48 before 5. 이슈 기록 생성 · 진행 표시

기록을 만들고 #48 과 에픽 #47 을 In Progress 로 표시했다.

### 2026-12-10 13:48 before 6~9. 브레인스토밍 · 이슈 카테고리 확정 · 과거 기록 확인 · 플랜 작성

- 되짚기: `dev-servers.sh start` 가 백엔드를 띄우기 전에 `uv run alembic upgrade head` 를 돌려, 개발 저장소가 뒤처져 화면 확인이 실패하는 일을 없앤다. 지금 개발 저장소는 `aa127daeb49c`(#6), 최신은 `5b3e9f1c2a47`(#8).
- 어긋남·여쭐 것: 없음. 확인할 때 개발 저장소가 실제로 최신으로 올라간다 (이슈의 목적이 그것이고, 내리는 일은 없다).
- 구현: `upgrade_database` 함수를 더해 `start` 의 "이미 떠 있음" 확인 뒤, `launch` 앞에서 부른다. 출력은 `$STATE_DIR/migrate.log`.
- 만들지 않을 것: downgrade, 필수 환경변수 미리 검사.
- 카테고리: CHORE (라벨과 같다). 사용자가 직접 할 일은 없다.
- 과거 기록: `0024-dev-servers.md`, `0041-dev-servers-localhost.md` (같은 스크립트).
- 플랜:
  1. `upgrade_database` 추가 → 확인: 개발 저장소로 `start` 후 `alembic current` 가 `(head)`, `stop`
  2. 닿지 못하는 저장소 → 확인: `KRX_DATABASE_URL=postgresql+psycopg://krx:krx@127.0.0.1:1/x scripts/dev-servers.sh start` 가 0 이 아니고 `status` 둘 다 응답 없음
  3. 이미 떠 있을 때 → 확인: `start` 두 번째가 "이미 떠 있어" 를 출력
  4. 머리 주석과 `categories.md` 안내 → 확인: 읽어 보기

### 2026-12-10 13:49 CHORE 1. 환경설정

- `scripts/dev-servers.sh` 에 `upgrade_database` 를 더해 `start` 가 띄우기 전에 `uv run alembic upgrade head` 를 돌린다. 머리 주석과 `categories.md` 의 화면 확인 안내에 적었다.
- 완료 기준 확인 (실제로 돌림):
  1. 개발 저장소 `aa127daeb49c` 에서 `start` → exit 0, 두 서버 응답함, 뒤의 `alembic current` → `5b3e9f1c2a47 (head)`
  2. `KRX_DATABASE_URL=...127.0.0.1:1/x` 로 `start` → "저장소를 최신으로 올리지 못해 띄우지 않았다" 와 로그 끝, exit 1, `status` 둘 다 응답 없음
  3. 떠 있을 때 `start` → "이미 떠 있어 띄우지 않았다", exit 0
- 확인 뒤 `stop` 으로 껐다. 개발 저장소는 최신(#8)으로 올라간 채다.

### 2026-12-10 13:49 CHORE 2. 완료 확인

사용자가 직접 한 일이 없어 멈추지 않고 after 로 간다. 결과는 PR 확인에서 본다.

### 2026-12-10 13:50 after 1. 테스트·검사 통과

- `uv run pytest` 185 passed, ruff·format·함수 길이 통과
- `npm test` 47 passed, lint 오류 없음, build 성공, check:api 같음

### 2026-12-10 13:50 after 2. 커밋 · 푸시 · PR

PR: https://github.com/timonPark/krx-trade-scenario/pull/49

### 2026-12-10 13:51 after 3. PR 확인

사용자가 추가 의견 없이 머지하라고 했다.

### 2026-12-10 13:51 after 4. 추가 작업 또는 머지

추가 의견 없음. `mergeable` 이 MERGEABLE 인 것을 확인한 뒤 PR #49 를 squash 머지했다 (상태 MERGED 확인).

### 2026-12-10 13:51 after 5. 회고

없음. 이슈가 만들 것과 완료 기준을 명령 단위로 정해 두어 막힌 곳이 없었다.

### 2026-12-10 13:51 after 6. 최종 기록

결과: `dev-servers.sh start` 가 띄우기 전에 저장소를 최신으로 올린다. PR #49 머지. 에픽 #47 의 마지막 하위 이슈다.
