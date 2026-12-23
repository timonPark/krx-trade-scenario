---
name: issue-new
description: 상황 설명이나 마크다운 파일을 에픽 하나와 하위 이슈들로 GitHub 에 등록한다. 사용법 /issue-new <상황 또는 파일 경로>, 멈춘 곳에 답할 때는 /issue-new <답>
disable-model-invocation: true
allowed-tools:
  - Bash(git fetch origin)
  - Bash(git worktree list)
  - Bash(git worktree add --detach ../krx-trade-scenario-registration origin/main)
  - Bash(git worktree remove ../krx-trade-scenario-registration)
  - Bash(git add -A)
  - Bash(git commit *)
  - Bash(git push origin HEAD:main)
  - Bash(git rebase origin/main)
  - Bash(git rebase --abort)
  - Bash(gh repo view *)
  - Bash(gh issue view *)
  - Bash(gh issue list *)
  - Bash(gh issue create *)
  - Bash(gh issue edit *)
  - Bash(gh label list *)
  - Bash(gh label create *)
  - Bash(scripts/project-status.sh *)
  - Bash(scripts/issue-graph.sh *)
---

인자로 받은 상황 설명 또는 마크다운 파일을 에픽과 하위 이슈로 등록한다. 인자가 없으면 지금까지의 대화를 입력으로 쓴다. 이 대화의 등록이 멈춰서 답을 기다리고 있으면 인자는 그 답이다. 처음부터 다시 하지 않고 멈춘 단계부터 잇는다. 인자 없이 다시 부른 것은 승인이 아니다.

멈출 때는 답하는 법을 `docs/issue-workflow/README.md` 의 "명령 허용 목록"대로 안내한다.

1. `docs/issue-workflow/registration.md` 를 읽는다.
2. 그 문서의 순서대로 진행한다. 각 단계의 "끝난 상태"가 되면 다음 단계로 간다.
3. 5단계에서 하위 이슈가 둘 이상이면 본문을 쓰기 전에 그 문서의 "목록 확인"대로 목록을 보여 주고 멈춘다.
4. 7단계에서 에픽 요약과 하위 이슈 목록, 등록하며 고친 문서가 있으면 그 바뀐 내용을 보여 주고 멈춘다. 사용자가 등록해도 된다고 한 뒤에, 고친 문서를 그 문서의 "고친 문서를 먼저 올리기"대로 `main` 에 올리고 발행한다. 올리지 못하면 발행하지 않는다. 5단계에서 발행까지 승인받았으면 "목록 확인"이 멈추라고 한 때만 멈춘다.
5. 10단계에서 하위 이슈가 둘 이상이면 그 문서의 "순서 확인"대로 그림을 보여 주고 멈춘다. 사용자가 순서를 확인한 뒤에 지금 시작할 수 있는 이슈를 알린다. 둘 이상이면 "시작해"라고만 하면 모두 동시에 시작한다고 알린다.
6. 입력이 사용자가 이미 받아들인 회고 제안이면 5, 7, 10단계에서 멈추지 않고 문서의 "받아들인 회고 제안"대로 한다. 사용자만 정할 수 있는 것이 남았거나 등록하며 고친 문서가 있을 때만 멈춘다.
