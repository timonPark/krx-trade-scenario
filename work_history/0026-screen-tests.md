# #26 화면 테스트 도구 넣기와 로그인 화면 테스트

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/26 |
| 브랜치 | issue/26-screen-tests |
| 이슈 카테고리 | CHORE |
| 시작 시간 | 2026-12-09 15:06 |
| 완료 시간 | 2026-12-09 15:10 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/29 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-09 15:09 | after 3. PR 확인 대기 (사용자가 PR 을 확인하고 의견을 주기를 기다림) | 2026-12-09 15:10 |

## 이력

### 2026-12-09 15:06 before 1. 이슈 식별자 받기

사용자가 "26번 부터 진행해"라고 했다. 26번.

### 2026-12-09 15:06 before 2. 이슈 읽기

제목 "화면 테스트 도구 넣기와 로그인 화면 테스트", 라벨 `CHORE`, 마일스톤 없음, 부모 에픽 #21. 막는 이슈 없음. 댓글 없음.

### 2026-12-09 15:06 before 3. 브랜치 생성

작업 폴더가 깨끗했다. 원래 브랜치는 `main`. `main` 의 최신에서 `issue/26-screen-tests` 를 만들었다.

### 2026-12-09 15:06 before 4. 체크아웃

`git branch --show-current` → `issue/26-screen-tests`

### 2026-12-09 15:06 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. `scripts/project-status.sh 26 in-progress` → "#26 → In Progress", `scripts/project-status.sh 21 in-progress` → "#21 → In Progress".

### 2026-12-09 15:10 before 6. 브레인스토밍

읽은 것: `frontend/src` 의 `App.tsx`(로그인 확인 → 로그인 화면 / 메뉴 화면 / 오류), `LoginScreen.tsx`, `AppShell.tsx`, `auth.ts`, `menu.ts`, `tests/` 의 함수 테스트, `vite.config.ts` 의 `test.include`(이미 `.test.tsx` 포함), `docs/TRD.md` 2장 34줄 "테스트 | ... 화면은 vitest", `categories.md` 의 FEAT.

되짚기: #5 의 화면 동작은 브라우저로 한 번 본 것뿐이라, 뒤 이슈(#6~#9)가 화면을 고치다 깨뜨려도 알 수 없다. 화면을 사용자가 보는 글자로 확인하는 테스트 도구를 넣고 #5 의 여섯 동작을 테스트로 옮긴다.

어긋남: 없음. 화면 코드는 고치지 않아도 된다(버튼, 입력에 이름이 붙어 있어 글자로 찾을 수 있다).

여쭐 것: 없음.

구현 방법: `App` 을 통째로 그리고 `fetch` 를 경로별 응답표로 바꿔 끼운다. 컴포넌트를 하나씩 그리는 방법은 버렸다(로그인 → 메뉴 → 로그아웃 → 로그인 화면의 이어짐은 `App` 에만 있다). vitest 의 `environment` 를 전체 `jsdom` 으로 바꾸지 않고 화면 테스트 파일 머리에 `// @vitest-environment jsdom` 을 단다(함수 테스트는 node 그대로, 바뀌는 줄이 적다).

- 만들 것: 개발 의존성 셋, `tests/App.test.tsx` 의 여섯 테스트, TRD 2장 테스트 줄과 categories.md FEAT 의 한 줄
- 만들지 않을 것: 브라우저를 띄우는 끝에서 끝까지 테스트, 화면 코드 변경
- 완료 기준: 여섯 테스트가 `npm test` 에서 통과한다 / 로그아웃 버튼을 지우면 테스트가 실패한다(확인 뒤 되돌림) / TRD 와 categories.md 에 화면 테스트 방법이 있다
- 이슈 카테고리: `CHORE`. 기능을 더하지 않고 테스트 도구와 테스트를 넣는 환경 작업이다.

### 2026-12-09 15:10 before 7. 이슈 카테고리 확정

`CHORE` (이슈에 붙은 것과 같다).

### 2026-12-09 15:10 before 8. 과거 기록 확인

`0005-login.md`: 이 테스트가 옮기는 화면을 만든 기록. 화면 동작은 브라우저 자동화로 확인했다. `0002-api-types.md`: 화면 쪽 도구를 넣은 기록(`npm` 의존성, 검사 명령). 겹치는 절차는 없다.

### 2026-12-09 15:10 before 9. 플랜 작성

1. 개발 의존성 셋을 넣는다 → 확인: `npm ls` 에 셋이 있다
2. `tests/App.test.tsx` 에 여섯 테스트를 쓴다 → 확인: `npm test` 통과
3. 로그아웃 버튼을 지우고 `npm test` → 확인: 실패 출력, 그 뒤 되돌림
4. TRD 2장, categories.md FEAT 에 한 줄씩 → 확인: `grep Testing Library`

### 2026-12-09 15:09 CHORE 1. 환경설정

- `npm i -D @testing-library/react @testing-library/user-event @testing-library/dom jsdom`. `@testing-library/dom` 은 이슈에 없던 것으로 내가 더했다: `@testing-library/react` 16 이 피어 의존성으로 요구하고 스스로 설치하지 않는다.
- `frontend/tests/App.test.tsx`: `App` 을 그리고 `fetch` 를 "메서드 경로 → 응답" 표로 바꿔 끼운다. 표에 없는 요청은 오류로 던져 테스트가 모르는 API 호출을 숨기지 못하게 했다. 파일 머리의 `// @vitest-environment jsdom` 으로 이 파일만 jsdom 에서 돈다.
- `npm test` → 3 files, 18 passed (새 화면 테스트 6개 포함).
- 로그아웃 버튼 줄을 지우고 `npm test` → "로그아웃하면 로그인 화면으로 간다", "로그아웃이 실패하면 안내가 보이고 메뉴 화면에 남는다" 2개가 `Unable to find role="button" and name "로그아웃"` 으로 실패. `git checkout src/AppShell.tsx` 로 되돌렸다.
- `docs/TRD.md` 2장 테스트 줄, `docs/issue-workflow/categories.md` FEAT 1-1 에 Testing Library 로 화면을 테스트한다고 적었다.
- 알게 된 것(고치지 않음): `npm run build` 의 `tsc -b` 는 `tsconfig.app.json` 의 `include: ["src"]` 만 보므로 `tests/` 는 타입 검사를 받지 않는다. 기존 테스트도 같다.

### 2026-12-09 15:09 CHORE 2. 완료 확인

사용자가 직접 한 일이 없어 멈추지 않는다. 결과는 PR 확인에서 본다.

### 2026-12-09 15:09 after 1. 테스트·검사 통과

처음 돌렸을 때 백엔드 26개가 저장소 연결 거부(54320)로 오류였다. Docker 가 꺼져 있었다. Docker 를 켜고 `docker compose up -d` 뒤 다시 돌렸다.

- backend: `uv run pytest` → 75 passed / `ruff check` → All checks passed / `ruff format --check` → 33 files already formatted
- frontend: `npm test` → 18 passed / `npm run lint` → 통과 / `npm run build` → built / `npm run check:api` → 백엔드와 같다

### 2026-12-09 15:09 after 2. 커밋 · 푸시 · PR

커밋 `8b835e3` 를 푸시하고 PR https://github.com/timonPark/krx-trade-scenario/pull/29 를 만들었다.

### 2026-12-09 15:09 after 3. PR 확인

PR 주소를 사용자에게 알리고 멈췄다.

### 2026-12-09 15:10 after 4. 추가 작업 또는 머지

사용자가 "머지해"라고 했다. 추가 의견 없음. squash 머지한다.

### 2026-12-09 15:10 after 5. 회고

1. 정보: "실행과 검사" 명령 앞에 저장소(Docker)를 띄우는 줄이 없다
   - 겪은 일: after 1 에서 `uv run pytest` 가 26 errors 를 냈다. 원인은 Docker 가 꺼져 54320 에 연결하지 못한 것이었고, 출력의 오류 줄을 따로 찾아 확인했다.
   - 고칠 곳: `CLAUDE.md` "실행과 검사" 의 명령 블록 맨 앞에 `docker compose up -d` (Docker 가 꺼져 있으면 먼저 켠다)를 적는다.
2. 자동 검사: 화면 테스트 파일이 타입 검사를 받지 않는다
   - 겪은 일: CHORE 1 에서 `npm run build` 의 `tsc -b` 가 `tsconfig.app.json` 의 `include: ["src"]` 만 보는 것을 알았다. `tests/` 의 타입 오류는 어느 검사도 잡지 않는다.
   - 고칠 곳: `frontend/tsconfig` 에 `tests/` 를 포함하는 설정을 더하거나 `npm test` 에 `vitest --typecheck` 를 건다.
3. 안내 문서: PR 본문의 절 이름이 두 곳에서 다르다
   - 겪은 일: after 2 에서 `pr` 스킬의 양식(Summary, Evidence, Merge Danger)과 워크플로우 README 의 절(바뀐 내용, 작동한다는 증거, 지금 머지하면 생기는 위험)이 달라, 워크플로우의 절 이름에 스킬의 내용 모양을 넣어 합쳤다.
   - 고칠 곳: `docs/issue-workflow/README.md` after 의 PR 본문 설명에 "pr 스킬의 모양(그림, 이전/이후, 되돌릴 수 있는가·영향 범위)을 이 세 절 안에 쓴다"를 적는다.
4. 도구: `gh issue view <번호> --comments` 가 아무것도 출력하지 않았다
   - 겪은 일: before 2 에서 위 명령이 빈 출력이었고 `--json title,body,labels,milestone,comments` 로 다시 읽었다.
   - 고칠 곳: `docs/issue-workflow/README.md` before 2 의 명령을 `gh issue view <번호> --json title,body,labels,milestone,comments` 로 바꾼다.

### 2026-12-09 15:10 after 6. 최종 기록

결과: 화면 테스트 도구(Testing Library, jsdom)를 넣고 #5 의 로그인 화면 여섯 동작을 `frontend/tests/App.test.tsx` 로 옮겼다. TRD 2장과 categories.md FEAT 에 방법을 적었다. PR #29 squash 머지(`cc6336b`). 완료 기준 셋 모두 채움.
