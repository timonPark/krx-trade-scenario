# #2 API 타입 만들어 내기

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/2 |
| 브랜치 | issue/2-api-타입-만들어-내기 |
| 이슈 카테고리 | CHORE |
| 시작 시간 | 2026-12-08 16:37 |
| 완료 시간 | 2026-12-08 16:49 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/17 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-08 16:43 | CHORE 2. 완료 확인 대기 (사용자가 환경설정 완료를 말해 주기를 기다림) | 2026-12-08 16:47 |
| 2026-12-08 16:47 | after 3. PR 확인 대기 (사용자가 PR 을 확인하고 의견을 주기를 기다림) | 2026-12-08 16:48 |

## 이력

### 2026-12-08 16:37 before 1. 이슈 식별자 받기

사용자가 2번을 주었다. (같은 날 앞서 다른 모델로 시작했다가, 사용자가 모델을 바꾸고 다시 하라고 해서 커밋 전의 브랜치와 변경을 지우고 처음부터 다시 시작했다.)

### 2026-12-08 16:37 before 2. 이슈 읽기

제목 "API 타입 만들어 내기", 라벨 `CHORE`, 마일스톤 `M1 계정과 연결 설정`, 부모 에픽 #1. 막는 이슈 없음. 댓글 없음.

### 2026-12-08 16:37 before 3. 브랜치 생성

작업 폴더가 깨끗했다. 원래 브랜치는 `main`. `origin/main` 의 최신에서 `issue/2-api-타입-만들어-내기` 를 만들었다.

### 2026-12-08 16:37 before 4. 체크아웃

`git branch --show-current` → `issue/2-api-타입-만들어-내기`

### 2026-12-08 16:38 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. `scripts/project-status.sh 2 in-progress` → "#2 → In Progress", `scripts/project-status.sh 1 in-progress` → "#1 → In Progress".

### 2026-12-08 16:40 before 6. 브레인스토밍

읽은 것: 이슈 본문, 에픽 #1, `docs/TRD.md` 3장, `frontend/src/api.ts`, `frontend/src/App.tsx`, `frontend/tests/api.test.ts`, `frontend/package.json`, `frontend/tsconfig.app.json`, `backend/src/krx_trade_scenario/api/app.py`, `backend/src/krx_trade_scenario/cli.py`, `backend/tests/test_health.py`.

되짚기: 화면이 쓰는 API 타입을 손으로 적지 않고 백엔드의 OpenAPI 문서에서 만들어 내게 한다. 뒤의 이슈들이 API 를 더할 때마다 이 명령으로 타입을 만든다. 지금 `Health` 는 `frontend/src/api.ts` 에 손으로 적혀 있다.

어긋남과 놓친 경우:

- 백엔드의 `/api/health` 는 반환 타입이 `dict[str, str | bool]` 이라 OpenAPI 문서에 필드 이름이 나오지 않는다. 이대로 타입을 만들면 `status`, `dry_run` 이 없는 타입이 나와 완료 기준 1 을 채울 수 없다. `/api/health` 에 응답 모델 `Health` 를 붙인다. 응답 내용은 바뀌지 않는다.
- 문서와 충돌하는 곳은 없다.

사용자만 정할 수 있는 것: 없음.

구현 방법 (구현 쪽이 정함):

- 백엔드에 `uv run krx-trade-scenario openapi` 명령을 더한다. 앱을 조립해 OpenAPI 문서를 표준 출력으로 낸다. 서버를 띄우지 않고 저장소에 닿지 않는다.
- 프론트엔드에 `scripts/api-types.mjs` 를 두고, 그 명령의 출력을 `openapi-typescript` 의 Node API 로 넘겨 `src/api-types.gen.ts` 를 만든다. `npm run gen:api` 는 파일을 쓰고, `npm run check:api` 는 만들어 본 내용과 커밋된 파일이 다르면 실패한다.
- 버린 대안: 서버를 띄워 `/openapi.json` 을 받는 방법 (서버가 떠 있어야 해서 이슈의 조건에 어긋난다). 중간 JSON 파일을 저장소에 두는 방법 (같은 정보를 두 번 커밋하게 된다). API 호출 코드까지 만들어 내는 도구 (지금 필요한 것은 타입뿐이다).

만들 것: `openapi` 명령, `/api/health` 의 응답 모델, `gen:api` 와 `check:api`, 만들어 낸 타입 파일, 그 타입을 쓰는 `getHealth`, 안내 문서의 명령.

만들지 않을 것: 새 API, 화면 모양의 변경, API 호출 코드의 자동 생성.

완료 기준: 이슈의 여섯 가지 그대로.

판단한 이슈 카테고리: `CHORE`. 사용자에게 보이는 동작은 바뀌지 않고 개발 도구와 검사를 더하는 일이다.

### 2026-12-08 16:40 before 7. 이슈 카테고리 확정

`CHORE`. 이슈에 붙은 라벨과 같다.

### 2026-12-08 16:40 before 8. 과거 기록 확인

`work_history/` 에 다른 이슈의 기록이 없다. 겹치는 작업: 없음.

### 2026-12-08 16:41 before 9. 플랜 작성

`CHORE` 의 단계(환경설정 → 완료 확인)에 맞춘다. 코드가 들어가므로 테스트를 먼저 쓴다.

1. `openapi` 명령의 테스트를 먼저 쓰고 실패를 본다 → 확인: 새 테스트가 실패한다
2. `/api/health` 에 응답 모델을 붙이고 `openapi` 명령을 더한다 → 확인: 새 테스트와 기존 `test_health.py` 가 통과한다. 저장소 주소를 닿을 수 없는 곳으로 바꿔도 명령이 성공한다
3. `openapi-typescript` 를 넣고 `gen:api`, `check:api` 를 만든다 → 확인: `npm run gen:api` 가 `src/api-types.gen.ts` 를 만들고 그 안에 `Health` 의 `status`, `dry_run` 이 있다. 이어서 `npm run check:api` 가 통과한다
4. `getHealth` 가 만들어 낸 타입을 쓰게 한다 → 확인: 손으로 적은 `Health` 선언이 없다. `npm test`, `npm run lint`, `npm run build` 통과
5. 어긋남을 잡는지 본다 → 확인: 백엔드 응답 모델에 필드를 하나 더하고 타입을 다시 만들지 않은 채 `npm run check:api` 를 돌리면 실패한다. 확인한 뒤 되돌린다
6. 저장소(PostgreSQL)를 내린 채로 `npm run gen:api` 를 돌린다 → 확인: 성공한다
7. `backend/README.md`, `CLAUDE.md` 에 명령을 적는다 → 확인: 두 파일에 명령이 있다
8. 서버와 화면을 띄워 본다 → 확인: 8201 에서 "서버에 연결되었습니다. 시험 모드입니다."

### 2026-12-08 16:42 CHORE 1. 환경설정

플랜대로 진행했다. 바뀐 것:

- 백엔드: `/api/health` 에 응답 모델 `Health(status: str, dry_run: bool)` 를 붙였다. 응답 내용은 그대로다. `uv run krx-trade-scenario openapi` 명령을 더했다. `cli.main` 이 인자 목록을 받게 해 테스트에서 부를 수 있게 했다.
- 백엔드 테스트: `tests/test_openapi.py` 에 세 가지(경로가 있다, `Health` 의 필드와 타입, 저장소 주소가 닿지 않아도 성공). 구현 전에 세 개 모두 실패하는 것을 확인했다.
- 프론트엔드: `scripts/api-types/generate.ts` 와 그 도구만의 `package.json`(openapi-typescript 7.13.0, typescript 5.9.3). `npm run gen:api`, `npm run check:api`, 그리고 `npm ci` 때 이 도구도 설치하는 `postinstall`. 만들어 낸 `src/api-types.gen.ts`. `src/api.ts` 의 `Health` 는 이제 만들어 낸 타입을 가리킨다.
- 문서: `CLAUDE.md` 와 `README.md` 의 검사 명령에 `npm run check:api`, `CLAUDE.md` 의 "역할의 경계"에 `gen:api` 를 돌리는 때, `backend/README.md` 에 "화면용 API 타입" 절.

플랜과 달라진 것:

- openapi-typescript 7 은 TypeScript 5 의 JS API(`ts.factory`)를 쓰는데, 화면은 TypeScript 7.0.2 를 쓰고 7 에는 그 API 가 없다. 같은 `node_modules` 에 넣으면 설치가 peer 의존성 충돌로 실패하고, 억지로 넣으면 실행 중에 `ts.factory` 가 없다는 오류가 난다 (임시 폴더에서 확인).
- 시험한 대안: (a) openapi-typescript 6.7.6 은 TypeScript 가 필요 없지만 `npm audit` 에 high 2건이 나온다. (b) TS 5 를 다른 이름으로 깔고 모듈 해석을 가로채는 방법은 동작했지만 설치에 `--legacy-peer-deps` 가 늘 필요하다. (c) 화면의 TypeScript 를 5 로 내리는 방법은 이 이슈의 범위를 넘는다.
- 고른 것: 도구를 `frontend/scripts/api-types/` 에 따로 설치한다. 그 안에서는 TypeScript 5.9.3 을 쓰고, 화면은 TypeScript 7 그대로다. `npm audit` 0건.

확인한 것:

- `uv run pytest` → 4 passed. `ruff check`, `ruff format --check` 통과 (처음에 한 줄이 100자를 넘어 고쳤다)
- `npm test` → 2 passed. `npm run lint` → 0 warnings, 0 errors. `npm run build` 통과
- `npm run gen:api` → `src/api-types.gen.ts` 가 생기고 `Health` 에 `status: string`, `dry_run: boolean` 이 있다
- `npm run check:api` → 종료 코드 0
- 백엔드 `Health` 에 `version` 필드를 임시로 더하고 타입을 다시 만들지 않은 채 `npm run check:api` → 종료 코드 1, "다르다" 안내. 되돌린 뒤 → 종료 코드 0
- 저장소 컨테이너를 멈추고 서버도 띄우지 않은 채 `npm run gen:api` → 종료 코드 0. 저장소는 다시 켰다
- 프론트엔드를 임시 폴더에 복사해 `npm ci` → `postinstall` 이 도구의 TypeScript 5.9.3 을 따로 설치했다. 화면 쪽은 7.0.2 그대로다
- 서버(8200)와 개발 화면(8201)을 띄워 화면에 "서버에 연결되었습니다. 시험 모드입니다. 주문은 나가지 않습니다." 가 보였다. `/api/health` 는 두 주소 모두 `{"status":"ok","dry_run":true}`. 확인한 뒤 두 서버를 껐다
- 손으로 적은 `Health` 의 필드 선언(`{ status: string; dry_run: boolean }`)은 `src/` 에 없다

확인하지 못함: 없음.

그 밖에 본 것: `uv run pytest` 에 원래부터 있던 경고 하나 (`starlette.testclient` 가 `httpx` 대신 `httpx2` 를 쓰라고 함). 이 이슈와 관계없어 고치지 않았다.

### 2026-12-08 16:43 CHORE 2. 완료 확인

결과를 사용자에게 알리고 멈췄다. 사용자가 환경설정이 완료되었다고 말하기를 기다린다.

사용자가 "CHORE 는 정확히 무엇인가", "설정해 주어야 하는 부분이 있는가"를 묻고, 직접 할 설정이 없다는 답을 들은 뒤 "넘어가세요"라고 했다 (16:47). 환경설정 완료로 받아들였다.

### 2026-12-08 16:48 after 1. 테스트·검사 통과

- `uv run pytest` → 4 passed (경고 1건은 원래부터 있던 것)
- `uv run ruff check .` → All checks passed. `uv run ruff format --check .` → 19 files already formatted
- `npm test` → 2 passed. `npm run lint` → 0 warnings, 0 errors. `npm run build` → 통과. `npm run check:api` → 같다

### 2026-12-08 16:47 after 2. 커밋 · 푸시 · PR

커밋 `62b8596` "chore: 백엔드 OpenAPI 에서 화면용 API 타입 만들어 내기 (#2)" 를 `issue/2-api-타입-만들어-내기` 에 푸시했다. PR: https://github.com/timonPark/krx-trade-scenario/pull/17

### 2026-12-08 16:47 after 3. PR 확인

PR 주소를 사용자에게 알리고 멈췄다.

사용자가 "머지하세요"라고 했다. 추가 의견 없음.

### 2026-12-08 16:48 after 4. 추가 작업 또는 머지

추가 의견이 없어 `gh pr merge --squash` 로 머지한다.

PR #17 을 squash 머지했다. `main` 의 커밋 `1043ac4`.

### 2026-12-08 16:49 after 5. 회고

1. 워크플로우: `CHORE` 의 "완료 확인"은 사용자 손이 필요한 설정이 있을 때만 멈추게 한다
   - 겪은 일: 이 이슈는 도구 설치와 검사 추가뿐이라 사용자가 할 일이 없었는데, CHORE 2 에서 멈췄다. 사용자가 "왜 PR 까지 안 넘어갔나", "설정해 주어야 하는 부분이 있나"를 물었고, 바로 뒤의 PR 확인과 같은 확인을 두 번 받게 됐다 (CHORE 2 이력).
   - 고칠 곳: `docs/issue-workflow/categories.md` 의 CHORE 절. "환경설정에 사용자가 직접 해야 하는 일(인증서 신뢰 등록, 외부 서비스의 키 발급 등)이 있으면 완료 확인에서 멈춘다. 없으면 결과를 기록하고 after 로 간다"로 고치고, `docs/issue-workflow/README.md` 의 멈추는 지점 목록과 그림도 맞춘다.
2. 찾아가기: TypeScript 7 은 JS 컴파일러 API 가 없다는 것을 `docs/TRD.md` 2장에 적는다
   - 겪은 일: openapi-typescript 7 이 TypeScript 5 의 `ts.factory` 를 써서 화면의 TypeScript 7 과 함께 설치되지 않았다. 원인을 찾고 대안 세 가지를 임시 폴더에서 시험하는 데 시간을 썼다 (CHORE 1 이력의 "플랜과 달라진 것").
   - 고칠 곳: `docs/TRD.md` 2장 기술 구성의 화면 줄에 "TypeScript 7 은 JS 컴파일러 API 가 없다. TypeScript API 를 쓰는 도구는 `frontend/scripts/` 아래에 따로 설치한다 (본보기: `scripts/api-types/`)"를 더한다. 뒤의 이슈가 같은 종류의 도구를 넣을 때 바로 이 길을 고른다.
3. 도구: 확인용으로 서버와 개발 화면을 띄우고 끄는 명령을 정해 둔다
   - 겪은 일: 화면을 확인하려고 백엔드와 Vite 를 백그라운드로 띄웠다가, 끌 때 넓은 이름으로 프로세스를 끄는 명령이 권한 설정에 막혔다. 포트로 프로세스 번호를 찾아 하나씩 껐다 (CHORE 1 이력의 마지막 확인).
   - 고칠 곳: `backend/README.md` 또는 `scripts/` 에, 두 서버를 띄우고 그 프로세스 번호를 파일에 남겨 그 번호로만 끄는 짧은 스크립트를 둔다. 뒤의 FEAT 이슈들도 화면 확인 때 쓰게 된다.

### 2026-12-08 16:49 after 6. 최종 기록

결과: 이슈의 완료 기준 여섯 가지를 모두 채웠고 PR #17 로 `main` 에 들어갔다. 이후 API 를 더하는 이슈는 `npm run gen:api` 로 타입을 만들고, `npm run check:api` 가 검사에 들어 있다. 이 항목이 이 기록의 마지막이다.
