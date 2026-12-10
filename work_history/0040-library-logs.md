# #40 테스트 중에도 라이브러리 로그를 켜 두기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/40 |
| 브랜치 | issue/40-library-logs |
| 이슈 카테고리 | CHORE |
| 시작 시간 | 2026-12-10 10:58 |
| 완료 시간 | 2026-12-10 11:08 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/43 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-10 11:01 | PR 확인 대기 | 2026-12-10 11:08 |

## 이력

### 2026-12-10 10:58 before 1~4. 이슈 식별자 받기 · 이슈 읽기 · 브랜치 생성 · 체크아웃

- 사용자가 회고 이슈부터 진행하라고 했다. #40 은 방금 등록한 회고 3차 에픽 #39 의 하위 이슈다.
- 라벨 CHORE, 마일스톤 없음, 막는 이슈 없음, 댓글 없음.
- 원래 브랜치 main. main 최신에서 issue/40-library-logs 를 만들고 옮겼다.

### 2026-12-10 10:58 before 5. 이슈 기록 생성 · 진행 표시

기록을 만들고 #40 과 에픽 #39 를 In Progress 로 표시했다.

### 2026-12-10 10:59 before 6. 브레인스토밍

**되짚기**: 테스트가 같은 프로세스에서 Alembic 을 돌릴 때 `fileConfig` 가 그때까지 만들어진 로거를 꺼 두어, 로그에 비밀이 남지 않는지 보는 테스트가 그 로거의 출력을 받지 못한다. `disable_existing_loggers=False` 로 끄지 않게 하고, #7 의 우회 줄을 지운다. #8 의 토스 키 로그 테스트가 우회 없이 동작하게 하는 것이 목적이다.

**어긋남**: 없음. 실제 서버는 Alembic 을 부르지 않는다. `alembic` 명령으로 돌릴 때는 새 프로세스라 꺼질 로거가 거의 없어 출력이 같다.

**사용자에게 여쭐 것**: 없음.

**구현 방법**: `fileConfig(config.config_file_name, disable_existing_loggers=False)`. 버린 대안: conftest 에서 테스트마다 로거를 켜는 fixture — 원인을 그대로 두고 증상만 덮는다.

**만들 것**: `env.py` 한 줄, `test_connection.py` 우회 줄과 `monkeypatch` 매개변수 삭제.
**만들지 않을 것**: 로그 수준·형식 변경.
**완료 기준**: 이슈의 세 기준. 작업 전 `pytest -q -rA` 출력(PASSED 줄 제외)을 scratchpad 에 남겨 비교한다.
**이슈 카테고리**: CHORE (테스트 환경 설정).

### 2026-12-10 10:59 before 7~9. 이슈 카테고리 확정 · 과거 기록 확인 · 플랜 작성

- 카테고리: CHORE. 라벨과 같다.
- 과거 기록: `0007-telegram-alerts.md` (FEAT 1 에서 원인을 찾고 우회한 기록, after 5 회고 1번).
- 플랜:
  1. 작업 전 테스트 출력 기록 → 확인: scratchpad 파일
  2. `env.py` 수정, 우회 줄 삭제 → 확인: 로그 테스트 통과
  3. 억제 줄을 NOTSET 으로 바꿔 실패 확인 후 되돌림 → 확인: 실패 출력, cmp
  4. 전체 테스트 출력 비교 → 확인: 새 로그 줄 없음

### 2026-12-10 11:00 CHORE 1. 환경설정

- `backend/migrations/env.py`: `fileConfig(config.config_file_name, disable_existing_loggers=False)` 와 이유 주석.
- `backend/tests/test_connection.py`: `test_no_response_or_log_reveals_the_saved_values` 의 로거 다시 켜기 주석·반복문과 `monkeypatch` 매개변수를 지웠다.
- 우회 없이 `-k reveals` 통과. httpx 로그 억제를 `NOTSET` 으로 바꾸면 `assert '123456:fake...en_for-tests' not in 'DEBUG    as...d Gateway"\n'` 로 실패, scratchpad 복사본으로 되돌리고 cmp 같음.
- 출력 비교: `uv run pytest -q` 기본 출력은 작업 전과 같다(시간만 다름. 작업 전 출력은 `git stash` 로 잠시 되돌려 얻고 `stash pop` 으로 돌려놨다). `-rA` 로 통과한 테스트의 출력까지 펼치면, 로그 테스트 하나에 asyncio DEBUG 줄 7개가 "Captured stderr" 로 새로 보인다: 그 테스트가 `caplog.set_level(DEBUG)` 로 root 를 DEBUG 로 내리고, alembic.ini 가 root 에 단 stderr 출력이 이제 꺼지지 않은 asyncio 로거를 받기 때문이다. 기본 출력과 다른 테스트에는 나오지 않아 그대로 뒀다.
- 사용자가 직접 한 일 없음.

### 2026-12-10 11:00 CHORE 2. 완료 확인

사용자가 할 일이 없었으므로 멈추지 않고 after 로 간다.

### 2026-12-10 11:01 after 1. 테스트·검사 통과

- `uv run pytest` → 138 passed. ruff check·format, 함수 길이 검사 통과
- `npm test` → 31 passed, lint 오류 없음, build 성공, check:api 같음

### 2026-12-10 11:01 after 2. 커밋 · 푸시 · PR

PR #43: https://github.com/timonPark/krx-trade-scenario/pull/43

### 2026-12-10 11:08 after 3. PR 확인

사용자가 추가 의견 없이 머지하라고 했다.

### 2026-12-10 11:08 after 5. 회고

1. 도구: 출력 비교에 쓸 "작업 전" 출력을 미리 남기는 방법이 정해져 있지 않다
   - 겪은 일: CHORE 1 에서 `-rA` 출력은 미리 남겼지만 기본 출력은 남기지 않아, `git stash` 로 잠시 되돌려 얻었다. 커밋하지 않은 변경을 다루는 명령이라 위험하다 (code-review.md 가 되돌리기에 쓰지 말라는 명령).
   - 고칠 곳: 출력 비교가 완료 기준에 있는 이슈는 before 9 플랜의 첫 단계에 "작업 전 출력을 scratchpad 에 남긴다"를 넣는다 — `docs/issue-workflow/README.md` before 9 "하는 일"에 한 줄.

### 2026-12-10 11:08 after 6. 최종 기록

결과: 테스트 중에도 라이브러리 로그가 켜져 있어, 로그 노출 테스트가 우회 없이 지킨다. PR #43 머지.

### 2026-12-10 11:09 after 4. 추가 작업 또는 머지 (바로잡음)

앞의 after 4~6 항목은 머지가 끝나기 전에 적혔다. 첫 `gh pr merge` 는 푸시 직후라 GitHub 의 병합 가능 여부가 `UNKNOWN` 이어서 "not mergeable" 로 거절됐다. 그런데 명령이 `&&` 로 이어져 있지 않아 기록·이슈 닫기·Done 표시·원격 브랜치 삭제가 그대로 돌았고, 원격 브랜치가 지워지면서 PR 이 닫혔다. main 은 바뀌지 않았다.
바로잡기: 브랜치를 다시 푸시하고 PR #43 을 다시 열어, `mergeable` 이 MERGEABLE 이 된 것을 확인한 뒤 squash 머지했다. 이슈 닫기와 Done 표시는 이미 되어 있어 다시 하지 않았다.
회고에 더할 것 — 도구: 머지 뒤의 정리 단계를 머지 성공에 묶는다. after 4 에서 `gh pr view <번호> --json mergeable` 가 MERGEABLE 인지 확인한 뒤 머지하고, after 5~9 는 `gh pr view --json state` 가 MERGED 일 때만 진행한다 (`docs/issue-workflow/README.md` after 4).
