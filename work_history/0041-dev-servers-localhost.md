# #41 이 PC 에서 dev-servers.sh 가 개발 화면을 찾지 못함

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/41 |
| 브랜치 | issue/41-dev-servers-localhost |
| 이슈 카테고리 | FIX |
| 시작 시간 | 2026-12-10 11:10 |
| 완료 시간 | 2026-12-10 11:25 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/44 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-10 11:11 | 버그 재현 대기 | 2026-12-10 11:13 |
| 2026-12-10 11:24 | PR 확인 대기 | 2026-12-10 11:25 |

## 이력

### 2026-12-10 11:10 before 1~4. 이슈 식별자 받기 · 이슈 읽기 · 브랜치 생성 · 체크아웃

- 사용자가 #41 진행을 말했다. 라벨 FIX, 마일스톤 없음, 부모 에픽 #39, 막는 이슈 없음, 댓글 없음.
- 원래 브랜치 main. main 최신에서 issue/41-dev-servers-localhost 를 만들고 옮겼다.

### 2026-12-10 11:11 before 5. 이슈 기록 생성 · 진행 표시

기록을 만들고 #41 을 In Progress 로 표시했다 (에픽 #39 는 이미 In Progress).

### 2026-12-10 11:11 before 6. 브레인스토밍

**되짚기**: 화면을 브라우저로 확인할 때 쓰는 `scripts/dev-servers.sh start` 가 이 PC 에서 개발 화면을 띄우고도 실패로 끈다. 스크립트는 `127.0.0.1:8201` 로 확인하는데 Vite 는 `localhost` 첫 결과인 `::1` 에만 듣는 것으로 보인다.
**어긋남**: 없음. 고치는 곳은 이슈가 정한 대로 `vite.config.ts` 하나.
**사용자에게 여쭐 것**: 없음.
**구현 방법**: `server`·`preview` 에 `host: '127.0.0.1'`. 버린 대안: 스크립트가 `localhost` 로 확인 — 이슈가 범위 밖으로 정했다.
**만들 것/만들지 않을 것/완료 기준**: 이슈 그대로.
**이슈 카테고리**: FIX.

### 2026-12-10 11:11 before 7~9. 이슈 카테고리 확정 · 과거 기록 확인 · 플랜 작성

- 카테고리: FIX. 라벨과 같다.
- 과거 기록: `0024-dev-servers.md` (스크립트를 만든 기록, 그때는 통과), `0007-telegram-alerts.md` FEAT 1 (실패를 겪음).
- 플랜: 1. 사용자 재현 + `lsof` 로 듣는 주소 기록 → 2. `vite.config.ts` 수정 → 확인: `start` 둘 다 응답함, `curl 127.0.0.1:8201/api/health`, 브라우저 `localhost:8201`, preview 8202 → 3. 검사 → 4~6. 리뷰

### 2026-12-10 11:13 FIX 1. 버그 재현 대기

- 사용자 실행(11:11): 실패. 다만 원인은 이 버그보다 앞에 있었다 — `.env` 의 `KRX_SESSION_SECRET` 이 비어 백엔드가 뜨지 못했다 (`backend.log`: "KRX_SESSION_SECRET 을 32자 이상으로 설정하세요"). 개발 화면 로그는 `Local: http://localhost:8201/`.
- Claude 가 categories.md 대로 가짜 열쇠를 환경변수로 넘겨 다시 재현: "띄우지 못해 띄운 것을 모두 껐다". 그 사이 `lsof` → `node ... TCP [::1]:8201 (LISTEN)`. Node `dns.lookup('localhost',{all:true})` → `[::1, 127.0.0.1]`. 이슈의 원인 서술과 같다.

### 2026-12-10 11:13 FIX 2. 코드 수정

- `frontend/vite.config.ts`: `server`·`preview` 에 `host: '127.0.0.1'` (상수 `HOST`, 이유 주석).
- 확인: `start` → "백엔드: 응답함", "개발 화면: 응답함". `curl 127.0.0.1:8201/api/health` → `{"status":"ok","dry_run":true}`. 브라우저 `http://localhost:8201` → 로그인 화면. `stop` → 둘 다 응답 없음. `npm run build` 뒤 `npm run preview` → `curl 127.0.0.1:8202/` 200, 끈 뒤 8202 에서 듣는 프로세스 0.
- 놓친 테스트: 없었다. `frontend/tests/vite-config.test.ts` 를 더해 두 host 를 지킨다. `HOST` 를 'localhost' 로 바꾸면 `expected 'localhost' to be '127.0.0.1'` 로 실패, scratchpad 복사본으로 되돌리고 cmp 같음.

### 2026-12-10 11:14 FIX 3. 테스트·검사 통과

- `uv run pytest` → 138 passed, ruff·format·함수 길이 통과
- `npm test` → 32 passed, lint 오류 없음, build 성공, check:api 같음

### 2026-12-10 11:24 FIX 4. 코드 리뷰

| 도구 | 모델 | 걸린 시간 |
|---|---|---|
| Claude Code (새 서브에이전트) | Opus 5.5 | 약 29초 |
| Codex | gpt-6-astra | 34초 (첫 실행은 백그라운드에서 표준 입력을 기다리며 멈춰 꺼서 `< /dev/null` 로 다시 돌렸다) |
| agy | Gemini 4 Neon (Medium) | 73초. 실행 앞뒤 `git status` 같음 |

### 2026-12-10 11:24 FIX 5. 리뷰 검증

| 지적한 도구 | 파일:줄 | 내용 | 판정 | 확인한 것 / 부적합 이유 |
|---|---|---|---|---|
| Codex, agy | frontend/vite.config.ts:8 | 새 상수 `HOST` 에 타입 없음 | 적합 | 코드 규칙 3. 바로 위 `BACKEND` 도 없지만 이번 변경이 아니라 그대로 둔다 |
| Claude | work_history/0041-dev-servers-localhost.md:46 | 고치기 전 실패 출력이 요약뿐, 원문이 없다 | 적합 | 완료 기준 1 이 출력을 요구한다. 원문을 이력과 PR 에 붙인다 |
| Claude | frontend/tests/vite-config.test.ts:6-9 | 테스트가 host 값만 보고 스크립트의 확인 주소와 맞는지는 보지 않는다 | 적합 | 버그의 본질은 두 주소가 같아야 한다는 것이다 |
| Claude | frontend/tsconfig | `tests/` 가 `tsc -b` 타입 검사를 받지 않는다 | 부적합 | 사실이나 원래 상태이고 이 이슈 범위 밖. 사용자에게 알린다 |

### 2026-12-10 11:24 FIX 6. 반영

- `const HOST: string`.
- `vite-config.test.ts`: `scripts/dev-servers.sh` 의 `FRONTEND_URL` 호스트를 읽어 `server.host` 와 같은지 본다. 미리보기는 따로. 스크립트의 주소를 `localhost` 로 바꾸면 `expected 'localhost' to be '127.0.0.1'` 로 실패, scratchpad 복사본으로 되돌리고 cmp 같음.
- 고치기 전 출력 원문 (FIX 1 의 재현, 가짜 열쇠 환경변수):
  ```
  LISTEN: node 58300 ... IPv6 ... TCP [::1]:8201 (LISTEN)
    ➜  Local:   http://localhost:8201/
    ➜  Network: use --host to expose
  띄우지 못해 띄운 것을 모두 껐다.
  백엔드: 응답 없음 (http://127.0.0.1:8200/api/health)
  개발 화면: 응답 없음 (http://127.0.0.1:8201/)
  ```
  고친 뒤:
  ```
  백엔드: 응답함 (http://127.0.0.1:8200/api/health)
  개발 화면: 응답함 (http://127.0.0.1:8201/)
  $ curl http://127.0.0.1:8201/api/health → {"status":"ok","dry_run":true}
  $ stop → 백엔드: 응답 없음, 개발 화면: 응답 없음
  ```
- 검사: `npm test` 33 passed, lint 오류 없음, build 성공, check:api 같음. 백엔드는 바뀐 것 없음 (FIX 3 에서 138 passed).

### 2026-12-10 11:24 after 1. 테스트·검사 통과

- `uv run pytest` 138 passed, ruff·format·함수 길이 통과 (FIX 3, 백엔드 변경 없음)
- `npm test` 33 passed, lint 오류 없음, build 성공, check:api 같음

### 2026-12-10 11:24 after 2. 커밋 · 푸시 · PR

PR #44: https://github.com/timonPark/krx-trade-scenario/pull/44

### 2026-12-10 11:25 after 3. PR 확인

사용자가 추가 의견 없이 머지하라고 했다.

### 2026-12-10 11:25 after 4. 추가 작업 또는 머지

추가 의견 없음. `mergeable` 이 MERGEABLE 인 것을 확인한 뒤 PR #44 를 squash 머지했다 (상태 MERGED 확인).

### 2026-12-10 11:25 after 5. 회고

1. 도구: Codex 를 백그라운드로 돌리면 표준 입력을 기다리며 멈춘다
   - 겪은 일: FIX 4 에서 Codex 가 "Reading additional input from stdin..." 에서 멈춰 다른 두 리뷰가 끝난 뒤에도 결과가 없었다. 사용자가 "아직도 검토중이냐"고 물은 뒤에야 알았다. `< /dev/null` 로 다시 돌려 34초에 끝났다.
   - 고칠 곳: `docs/issue-workflow/code-review.md` 의 Codex 명령 끝에 `< /dev/null` 을 붙인다.
2. 정보: 개발용 `.env` 의 필수 값이 비어 있는 것을 이슈를 시작하기 전에 알 수 없다
   - 겪은 일: FIX 1 의 사용자 재현이 이 버그가 아니라 빈 `KRX_SESSION_SECRET` 때문에 먼저 실패했다.
   - 고칠 곳: `scripts/dev-servers.sh start` 가 백엔드를 띄우기 전에 `KRX_SESSION_SECRET`·`KRX_TELEGRAM_KEY` 가 비었는지 보고, 비었으면 무엇을 넣어야 하는지 한 줄로 알리고 멈춘다.

### 2026-12-10 11:25 after 6. 최종 기록

결과: 개발 화면과 미리보기가 127.0.0.1 에서 들어 `dev-servers.sh start` 가 이 PC 에서 통과한다. PR #44 머지.
