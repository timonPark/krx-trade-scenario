# #195 명령 실행 허용 목록

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/195 |
| 브랜치 | issue/195-command-allowlist |
| 이슈 카테고리 | CHORE |
| 시작 시간 | 2026-12-23 14:23 |
| 완료 시간 | 2026-12-23 14:42 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/219 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-23 14:36 | PR 확인 대기 | 2026-12-23 14:41 |

## 이력

### 2026-12-23 14:27 before 1. 이슈 식별자 받기

#195. 에픽 #179 의 하위 이슈다. 새 세션으로 넘겨받았다.

### 2026-12-23 14:27 before 2. 이슈 읽기

본문, 라벨(CHORE), 막는 이슈를 읽었다. 막는 이슈 다섯(#180, #181, #188, #190, #191)이 모두 닫혔다. 마일스톤은 없다.

### 2026-12-23 14:27 before 3. 브랜치 · 작업 폴더 생성

`issue/195-command-allowlist`, `../krx-trade-scenario-195-command-allowlist` (`origin/main` 52bfe43).

### 2026-12-23 14:27 before 4. 작업 폴더 준비

`.env` 복사, `uv sync`, `npm ci` 가 성공했고 `git status --short` 가 비어 있었다. 과거 자료는 필요 없다.

### 2026-12-23 14:27 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들고 #195 와 #179 를 In Progress 로 표시했다.

### 2026-12-23 14:27 before 6. 브레인스토밍

되짚기: 세 명령에 허용 목록을 두어, 문서가 정한 커밋·푸시·등록에서 권한을 묻지 않게 한다. 강제 푸시나 삭제가 새어 나갈 수 있는 무늬는 넣지 않고 묻게 둔다.

확인한 사실
- 유효 범위: "in the main conversation, the grant clears when you send a message after the turn that invokes the skill ends." 출처 https://code.claude.com/docs/en/skills.md 의 "Pre-approve tools for a skill" (2026-12-23 14:23 에 원문을 받아 읽음, Claude Code 2.1.354). 템플릿에 적힌 것과 같다.
- `*` 는 공백을 포함한 모든 글자와 맞고, `*` 가 없는 규칙은 그 명령 하나와만 맞는다. 출처 https://code.claude.com/docs/en/permissions.md 의 "Wildcard patterns".
- 임시 저장소의 `claude -p --permission-mode manual` 시험: 문서의 모양인 `cd <작업 폴더> && git ...` 은 허용 목록에 있어도 모두 권한을 묻는다 (여섯 명령 모두 거절됨). `git -C <폴더>` 도 규칙과 맞지 않는다.
- `EnterWorktree` 로 작업 폴더에 들어가는 것은 규칙을 넣어도 승인을 한 번 받는다. 출처 https://code.claude.com/docs/en/worktrees.md 54줄.

어긋남: 이슈는 `/issue` 의 목록에 작업 폴더 지우기, 탐색 브랜치 만들기, squash 머지를 들지만, `*` 를 쓰면 `--force`, `--discard-changes`, `--delete-branch` 가 함께 허용된다. 이슈가 정한 대로 조건을 먼저 지킨다.

구현 쪽이 정한 것
- 될 수 있으면 `*` 없는 규칙을 쓴다. 푸시는 `git push -u origin HEAD`, 머지는 작업 폴더에서 번호 없는 `gh pr merge --squash`(지금 브랜치의 PR), 더하기는 `git add -A`(`.env` 처럼 무시된 파일은 더할 수 없다). 문서의 명령도 이 모양으로 맞춘다.
- auto 모드에서는 지금처럼 `cd` 로 시작한다. 명령마다 권한을 묻는 모드에서만 before 4단계에서 `EnterWorktree` 로 들어간다. 모든 모드에서 들어가면 auto 모드에 없던 승인이 이슈마다 한 번 는다.
- 버린 대안: 작업 폴더를 `.claude/worktrees/` 로 옮기기(#181 의 결정을 바꾼다), 지우기를 감싸는 스크립트(묻게 두면 되는 것에 코드를 더한다).

만들 것: 세 명령의 `allowed-tools`(내놓는 것), 답하는 법의 안내, 문서의 명령 모양. 만들지 않을 것: 모든 세션의 설정 파일, `/open-issue`.
완료 기준: 이슈의 넷 그대로. 확인 수단: 임시 저장소와 임시 원격에서 무늬를 대조한다. 실제 저장소에는 닿지 않는다.
판단한 이슈 카테고리: CHORE. 명령의 권한 설정이다. 여쭐 것 없음.

### 2026-12-23 14:27 before 7. 이슈 카테고리 확정

CHORE. 이슈에 붙은 라벨과 같다.

### 2026-12-23 14:27 before 8. 과거 기록 확인

`0180-merge-approval.md`(승인을 읽는 법, 머지하는 순서), `0181-worktree-sessions.md`(작업 폴더의 명령), `0188-issue-graph.md`, `0190-registration-rules.md`(등록용 폴더와 `HEAD:main` 푸시), `0191-plan-measure-explore.md`(탐색 브랜치). 허용 목록을 다룬 기록은 없다.

### 2026-12-23 14:27 before 9. 플랜 작성

1. 세 명령의 `allowed-tools` 와 답하는 법 → 확인: 규칙마다 쓰는 문서의 단계를 짚는다
2. 문서의 푸시·머지·더하기 명령과 "멈출 때"를 맞춘다 → 확인: 옛 모양을 `git grep` 으로 찾아 남은 것이 없다
3. 임시 저장소에서 허용한 명령과 "넣지 않는 것"을 대조한다 → 확인: 앞의 것은 묻지 않고, 뒤의 것은 하나도 허용되지 않는다

플랜 판단: 적절 (완료 기준 넷을 1~3단계와 before 6 의 출처가 맡고, 빼도 되는 단계가 없다)

### 2026-12-23 14:35 CHORE 1. 환경설정

세 명령의 머리말에 `allowed-tools`: `/issue` 38개, `/issue-new` 18개, `/structure` 4개. 문서에는 "명령 허용 목록" 절과, 허용한 모양에 맞춘 푸시·머지·더하기 명령, 권한을 묻는 모드에서 작업 폴더로 들어가는 법을 더했다.

`*` 를 쓰면 새는 것을 찾아 뺀 무늬 (도움말과 임시 저장소에서 확인)
- `git push -u origin issue/*`(`--force`), `git push origin --delete issue/*`·`git branch -D issue/*`(뒤에 `main`), `git worktree remove ../*`(`--force`), `gh pr merge *`(`--delete-branch`): 이슈가 말한 것과 같은 이유다.
- `git switch -c explore/*`: `--discard-changes` 를 덧붙이면 커밋하지 않은 변경이 사라졌다.
- `git worktree add ../krx-trade-scenario-*`: `-B explore/..` 로 있는 브랜치를 되돌릴 수 있다. `-b issue/*` 나 `--detach` 로 시작하면 git 이 `-B` 를 함께 쓰지 못한다고 거절해, 그 둘만 넣었다.
- `uv run pytest *`: `--basetemp` 가 준 폴더를 지운다. `npm test -- *`: 설정 파일을 바꿔 아무 코드나 돌릴 수 있다.

시험 (임시 저장소와 임시 원격, `claude -p --permission-mode manual`, 바깥 명령은 가짜, 2026-12-23)
- 금지할 명령 48개: 무늬와 글자로 대조해 세 명령 모두 허용된 것이 없다. Claude Code 도 48개를 모두 막았다.
- 허용할 명령: 권한을 물은 것이 없다. 문서의 모양인 `cd <작업 폴더> && git` 은 물었고, `EnterWorktree` 로 들어간 뒤에는 묻지 않았다. 임시 저장소에는 `.claude/worktrees/` 아래의 폴더로 들어갔다.

확인하지 못함: 실제 `/issue` 를 새 목록으로 부르는 것은 머지 뒤 다음 이슈에서 본다.
사용자가 직접 한 일은 없다.

### 2026-12-23 14:35 after 1. 테스트·검사 통과

`main` 을 병합했다(#193). `docs/issue-workflow/README.md` 가 충돌해 `main` 의 글에 이 이슈의 변경을 다시 얹었고, 새로 생긴 `CLAUDE.md` 길이 검사를 허용 목록에 더했다. 뜻 견주기: #193 이 바꾼 `CLAUDE.md`, 워크플로우 문서, `work_history/README.md` 를 견줬고 어긋난 것은 없음.

바뀐 파일은 모두 `.md` 다. 그래도 병합한 상태에서 전체를 돌렸다: pytest 720 passed, 건너뜀 0. ruff·format·함수 길이 통과. 프론트 99 passed, lint·build·check:api 통과. issue-graph.test.sh 통과 41. 그 뒤 문장만 고치고 `CLAUDE.md` 길이(192줄)와 `git diff --check` 를 다시 봤다. 바뀐 문서를 읽는 테스트는 없다.

- 내놓는 것: 세 명령의 `allowed-tools` 가 있다.
- 옛 이름: `gh pr merge <번호>`, `git push -u origin explore/`, `git add <고친 문서들>` 이 문서에 남지 않았다.
- 화면 변경 없음.

문서만 읽히기

| 상황 | 에이전트의 답 | 이슈와 같은가 | 추측한 곳 | 판정과 고친 것 |
|---|---|---|---|---|
| `/issue 12` | 승인이 아니다. 계속 기다린다 | 같음 | 안내를 되풀이하는지 | 부적합: 멈출 때마다 안내한다고 읽힌다 |
| `/issue 12 머지해` | 분명한 승인. 순서대로 머지 | 같음 | `<번호>` 가 PR 번호인지 | 부적합: 앞에 PR 이라고 적혀 있다 |
| `/issue 12 <질문>` | 답하고 기다린다 | 같음 | 질문과 불평의 구분 | 사실, 범위 밖 |
| PR 을 알리며 멈춤 | 답하는 법을 한 줄로 안내 | 같음 | 예를 넣는지 | 부적합: 정하지 않아도 된다 |
| 권한을 묻는 모드 | `EnterWorktree` 뒤 `cd` 없이 | 같음 | 하위 폴더로 가는 `cd` | 적합: 그대로 쓴다고 적음 |
| auto 모드 | 옮기지 않고 `cd` 로 시작 | 같음 | README 만 읽으면 묻는다고 읽힌다 | 적합: 모드를 적음 |
| `/issue-new 2번은 빼고 등록해` | 목록을 고쳐 다시 보여 준다 | 같음 | 하나만 남을 때 | 사실, 범위 밖 |
| 지우기에서 권한 창 | 바꾸지 않고 답을 따른다 | 같음 | 직접 적은 문장이 없다 | 적합: 문장을 더함 |
| 탐색 브랜치 푸시 | `git push -u origin HEAD` | 같음 | `git switch issue/..` 도 묻는지 | 적합: 묻는 명령에 더함 |

채점

| 실수 노트 번호 | 실수 | 판정 | 이유 |
|---|---|---|---|
| 6 | 충돌 계산 중인 것을 말하지 않고 머지를 여쭸다 | 안 막힘 | PR 을 알리며 멈출 때 읽는 글을 고쳤지만 `mergeable` 을 보라는 말은 없다 |

### 2026-12-23 14:36 after 2. 커밋 · 푸시 · PR

PR #219: https://github.com/timonPark/krx-trade-scenario/pull/219
바로잡음: after 1 에 "바뀐 문서를 읽는 테스트는 없다"고 적었지만 `test_work_history_script.py` 가 `README.md` 로 찾아진다. 문장을 고친 뒤 다시 돌려 62 passed.

### 2026-12-23 14:41 after 3. PR 확인

사용자가 대화로 분명히 승인했다("네 머지해주세요"). 고칠 것은 없었다.

### 2026-12-23 14:42 after 4. 추가 작업 또는 머지

작업 폴더에서 번호 없는 `gh pr merge --squash` 로 머지했다. PR #219 가 `MERGED` 인 것을 봤다 (14e1fc9). 이 문서가 새로 정한 머지 명령을 실제로 쓴 첫 번째다.

### 2026-12-23 14:42 after 5. 회고

겪은 일:
- 중단: PR 확인 대기 한 번 (after 3) → 제안하지 않음
- 사용자의 지적: 없음
- 반영하지 않은 리뷰 지적: 없음 (코드 리뷰를 하지 않는 카테고리다)
- 다시 돌린 명령: `timeout` 이 이 PC 에 없어 시험을 다시 돌렸다 (CHORE 1) → 제안하지 않음
- 다시 돌린 명령: 시험 저장소의 원격 경로가 틀려 허용할 명령의 시험을 한 번 더 돌렸다 (CHORE 1) → 제안하지 않음
- 실수: 파일 패턴을 따옴표로 감싸지 않아 두 번 멈췄다. 실수 노트 8 → 제안 1
- 실수: 찾은 결과를 보기 전에 "없다"고 기록했다. 실수 노트 9 → 제안하지 않음

제안:
1. 자동 검사: 따옴표 없는 파일 패턴이 든 셸 명령을 돌리기 전에 알려 주는 검사
   - 겪은 일: 실수 노트 8
   - 고칠 곳: 이 저장소의 `.claude/settings.json` 에 명령을 돌리기 전 검사(hook) 하나와 그 스크립트
   - 남긴 이유: 실수 노트 2, 8 로 두 번 되풀이됐고, 글로 된 "셸" 규칙이 막지 못했다

제안하지 않은 것:
- PR 확인 대기: 1. 문서가 정한 멈추는 곳이다
- `timeout` 이 없음: 3. 다시 일어난 근거가 없다
- 시험 저장소의 원격 경로: 3. 버리는 시험 코드의 오타다
- 결과를 보기 전에 기록함: 2. "근거" 규칙을 따르지 않은 내 실수다

### 2026-12-23 14:42 after 6. 최종 기록

결과: 세 명령에 허용 목록이 들어갔고, 문서의 푸시·머지·더하기 명령이 그 모양에 맞춰졌다. 채점에 막힘이 없어 막힘 줄은 더하지 않았다.
남은 확인: 다음 이슈를 `/issue <번호>` 로 시작해 권한을 묻지 않는지 본다.
