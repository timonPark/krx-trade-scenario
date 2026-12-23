# #195 명령 실행 허용 목록

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/195 |
| 브랜치 | issue/195-command-allowlist |
| 이슈 카테고리 | CHORE |
| 시작 시간 | 2026-12-23 14:23 |
| 완료 시간 | |
| PR | |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|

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
