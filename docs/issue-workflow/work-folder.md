# 작업 폴더

이슈마다 저장소 옆의 자기 폴더에서 작업한다 (git worktree). 여러 세션이 동시에 이슈를 처리해도 서로의 브랜치와 파일이 바뀌지 않게 하기 위해서다.

- **원래 폴더**: 이슈를 시작한 저장소 폴더. `git worktree list` 의 첫 줄이다. `main` 에 그대로 두고 건드리지 않는다. 거기에 커밋하지 않은 변경이 있어도 이슈를 시작한다.
- **작업 폴더**: `../krx-trade-scenario-<번호>-<영문 이름>`. before 3단계에서 만들고 after 9단계에서 지운다.

## 어느 폴더에서 도는가

| 단계 | 폴더 |
|---|---|
| before 1~3 | 원래 폴더 (읽기와 작업 폴더 만들기만 한다) |
| before 4 ~ after 7 | 작업 폴더. 파일 편집, 검사, 커밋, 기록, 회고, 최종 기록, 이슈 닫기까지 모두 |
| after 8~9 | 원래 폴더 |

- 셸이 명령마다 원래 폴더로 되돌아갈 수 있다. 명령을 `cd <작업 폴더의 전체 경로> &&` 로 시작하고, 파일은 작업 폴더의 전체 경로로 고친다.
- 명령마다 권한을 묻는 모드(auto 모드가 아닐 때)에서는 `cd` 로 시작하는 git 명령이 [허용 목록](README.md#명령-허용-목록)에 있어도 매번 묻는다. 이때는 before 4단계에서 `EnterWorktree` 도구에 작업 폴더의 전체 경로를 `path` 로 주어 세션을 옮기고(승인을 한 번 받는다), 앞의 `cd <작업 폴더> &&` 없이 돌린다. 그 안의 하위 폴더로 가는 `cd backend && uv sync` 같은 명령은 그대로 쓴다. after 8단계에서 `ExitWorktree` 를 `action: "keep"` 으로 불러 돌아온다. auto 모드에서는 옮기지 않는다. 없던 승인이 한 번 는다.
- 스크립트는 작업 폴더의 것을 부른다. `scripts/work_history.py` 는 자기가 있는 폴더의 기록을 만들고 고친다.

## 만들기

before 3단계. 원래 폴더에서 돌린다.

```bash
git fetch origin
git worktree add --no-track -b issue/<번호>-<영문 이름> ../krx-trade-scenario-<번호>-<영문 이름> origin/main
```

그 이름의 폴더가 이미 있는데 이 이슈의 작업 폴더가 아니면 멈추고 알린다.

## 준비

before 4단계. 새 폴더에는 git 에 올린 파일만 있어서 설정과 패키지를 갖춘다. 두 번 돌려도 된다. 뒤의 두 줄은 서로 기다리지 않으므로 동시에 돌려도 된다.

```bash
cd <작업 폴더> && { [ -f .env ] || cp <원래 폴더>/.env .env; }
cd <작업 폴더>/backend && uv sync
cd <작업 폴더>/frontend && npm ci
```

- `.env` 의 내용은 출력하지 않는다.
- 끝나면 작업 폴더에서 `git status --short` 에 아무것도 나오지 않는지 본다.
- 하나라도 실패하거나 `git status --short` 에 무엇이 나오면 멈추고 알린다.

## 과거 자료

5년치 과거 자료(`backend/.cache/backtest/`)는 새 폴더에 없다. 그 자료가 필요한 이슈에서만 아래 가운데 하나를 돌린다.

자료를 읽기만 하는 이슈는 원래 폴더의 자료를 가리키는 링크를 만든다. `krx-backtest report` 는 읽기만 하지 않는다: 보고서 파일을 자료 폴더에 쓴다. 이 명령을 돌리면 복사본을 쓴다.

```bash
cd <작업 폴더>/backend && mkdir -p .cache && { [ -e .cache/backtest ] || ln -s <원래 폴더>/backend/.cache/backtest .cache/backtest; }
```

자료 모으기(`krx-backtest collect`)를 돌리거나 고치는 이슈는 복사본을 쓴다. 링크로 돌리면 원래 자료를 덮어쓴다. 원래 자료를 지우거나 덮어써야 하면 [되돌릴 수 없는 작업](README.md#되돌릴-수-없는-작업)이다.

```bash
cd <작업 폴더>/backend && mkdir -p .cache && { [ -e .cache/backtest ] || cp -R <원래 폴더>/backend/.cache/backtest .cache/backtest; }
```

링크를 만들었다가 복사본이 필요해지면 링크만 지우고(`rm .cache/backtest`, 끝에 `/` 를 붙이지 않는다) 복사한다. 작업 폴더를 지우면 링크만 없어지고 원래 자료는 남는다. 복사본은 함께 지워지므로, 남길 자료가 있으면 지우기 전에 사용자에게 알린다.

## 개발 서버

포트가 고정이라(8200, 8201) 한 번에 한 폴더에서만 띄운다.

1. 띄우기 전에 `scripts/dev-servers.sh status` 를 본다.
2. 하나라도 응답하면 다른 폴더의 화면일 수 있다. `start` 로 이어 가지 않고, 꺼도 되는지 사용자에게 여쭙고 기다린다.
3. 둘 다 응답이 없으면 작업 폴더에서 `scripts/dev-servers.sh start` 로 띄운다.
4. `stop` 은 이 이슈에서 직접 띄웠을 때만 쓴다. 이 명령은 어느 폴더에서 돌려도 마지막에 띄운 서버를 끈다.

## 저장소

- PostgreSQL(Docker)은 원래 폴더에서만 띄운다. 작업 폴더에서 `docker compose` 를 돌리지 않는다. 폴더 이름이 달라 다른 저장소로 본다.
- 테스트용 데이터베이스는 폴더마다 저절로 나뉜다 (#156). 개발용 데이터베이스는 모든 폴더가 함께 쓴다.

**마이그레이션을 더하는 이슈**는 화면을 확인할 때 따로 만든 데이터베이스를 쓴다. `dev-servers.sh start` 가 데이터베이스를 최신으로 올리므로, 함께 쓰는 것을 올리면 그 마이그레이션이 없는 다른 폴더에서 서버를 띄우지 못한다.

```bash
cd <원래 폴더> && docker compose exec -T db createdb -U krx krx_trade_scenario_<번호>
cd <작업 폴더> && KRX_DATABASE_URL=<주소> scripts/dev-servers.sh start
```

`<주소>` 는 `.env` 의 `KRX_DATABASE_URL`(없으면 `postgresql+psycopg://krx:krx@127.0.0.1:54320/krx_trade_scenario`)에서 끝의 이름만 `krx_trade_scenario_<번호>` 로 바꾼 것이다. 새 데이터베이스에는 계정이 없다. 화면을 다 봤으면 서버를 끄고 지운다: `cd <원래 폴더> && docker compose exec -T db dropdb -U krx krx_trade_scenario_<번호>`

**자료까지 복사한 저장소**는 [되돌릴 수 없는 작업](README.md#되돌릴-수-없는-작업)을 시험할 때 쓴다. 위의 새 데이터베이스는 비어 있어 바뀌는 건수를 볼 수 없다. 원래 저장소는 읽기만 한다.

```bash
cd <원래 폴더> && docker compose exec -T db createdb -U krx krx_trade_scenario_<번호>_copy
cd <원래 폴더> && docker compose exec -T db sh -c 'pg_dump -U krx krx_trade_scenario | psql -q -v ON_ERROR_STOP=1 -U krx -d krx_trade_scenario_<번호>_copy'
cd <작업 폴더>/backend && KRX_DATABASE_URL=<주소> uv run alembic upgrade head   # 마이그레이션을 시험할 때만
```

`<주소>` 는 위와 같되 끝의 이름이 `krx_trade_scenario_<번호>_copy` 다. 돌리기 전과 뒤에 바뀔 표의 건수를 센다. 복사본에는 계정과 암호화된 키도 들어 있으므로 다 봤으면 지운다: `cd <원래 폴더> && docker compose exec -T db dropdb -U krx krx_trade_scenario_<번호>_copy`

**두 이슈가 함께 마이그레이션을 더하면** 끝이 둘로 갈라진다. 마이그레이션을 더한 이슈는 PR 을 만들기 전(after 2단계)과 머지 직전(after 4단계)에 본다.

1. 작업 폴더에서 `git fetch origin` 뒤 `git merge origin/main` 으로 최신을 병합한다.
2. `cd <작업 폴더>/backend && uv run alembic heads` 에 한 줄만 나오는지 본다.
3. 두 줄이면 이 이슈의 마이그레이션이 `main` 의 마지막 마이그레이션 뒤에 오게 `down_revision` 을 고친다. 고쳤으면 after 1단계부터 다시 하고 PR 확인도 다시 받는다.

## 지우기

after 9단계. 원래 폴더에서 돌린다.

```bash
git worktree remove ../krx-trade-scenario-<번호>-<영문 이름>
git branch -D issue/<번호>-<영문 이름>
git push origin --delete issue/<번호>-<영문 이름>
```

`git worktree remove` 가 커밋하지 않은 파일이 있다고 거절하면 `--force` 로 지우지 않는다. 무엇이 남았는지 보고, 남길 것이면 사용자에게 알린다.
