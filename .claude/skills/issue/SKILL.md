---
name: issue
description: GitHub 이슈 하나를 이슈 처리 워크플로우(before → 분기 → after)로 처리한다. 번호가 없으면 지금 시작할 수 있는 이슈를 모두 동시에 띄운다. 사용법 /issue [이슈 번호], 멈춘 곳에 답할 때는 /issue <이슈 번호> <답>
disable-model-invocation: true
allowed-tools:
  - Bash(git fetch origin)
  - Bash(git worktree list)
  - Bash(git worktree add --no-track -b issue/*)
  - Bash(git worktree add --detach ../krx-trade-scenario-*)
  - Bash(git switch main)
  - Bash(git switch --detach origin/main)
  - Bash(git pull --ff-only)
  - Bash(git merge origin/main)
  - Bash(git rebase origin/main)
  - Bash(git add -A)
  - Bash(git commit *)
  - Bash(git push -u origin HEAD)
  - Bash(git push origin HEAD:main)
  - Bash(gh issue view *)
  - Bash(gh issue list *)
  - Bash(gh issue edit *)
  - Bash(gh issue close *)
  - Bash(gh pr create *)
  - Bash(gh pr view *)
  - Bash(gh pr edit *)
  - Bash(gh pr merge --squash)
  - Bash(python3 scripts/work_history.py *)
  - Bash(scripts/project-status.sh *)
  - Bash(scripts/issue-graph.sh *)
  - Bash(scripts/dev-servers.sh status)
  - Bash(uv sync)
  - Bash(npm ci)
  - Bash(uv run pytest)
  - Bash(uv run ruff check .)
  - Bash(uv run ruff format --check .)
  - Bash(uv run python scripts/check_function_length.py)
  - Bash(npm test)
  - Bash(npm run lint)
  - Bash(npm run build)
  - Bash(npm run gen:api)
  - Bash(npm run check:api)
  - Bash(bash scripts/tests/issue-graph.test.sh)
  - Bash(awk 'END { print NR "줄"; exit NR > 200 }' CLAUDE.md)
---

인자로 받은 이슈 번호를 이슈 처리 워크플로우로 처리한다. 인자가 없거나 에픽 번호면 `docs/issue-workflow/README.md` 의 "여러 이슈를 동시에 처리하기"대로 하고, 아래 순서는 하지 않는다. 번호 뒤에 글이 있으면 멈춘 지점에 대한 사용자의 답이다 (예: `/issue 12 머지해`). 그 답이 승인인지는 대화로 답한 것과 똑같이 문서대로 읽는다. 번호만 부른 것은 승인이 아니다.

1. `docs/issue-workflow/README.md` 와 `work_history/README.md` 를 읽는다.
2. 워크플로우 문서의 "이어서 하기"대로 먼저 한 작업을 찾는다. `git fetch origin` 뒤 그 이슈의 작업 폴더, `origin/main` 의 기록, 이슈의 브랜치 차례다. 지금 폴더의 `work_history/` 만 보고 없다고 하지 않는다.
   - 어디에도 없으면 before 1단계부터 시작한다.
   - 브랜치만 있고 작업 폴더가 없으면 그 브랜치로 작업 폴더를 만들고 준비한 뒤 잇는다.
   - 기록이 있으면 작업 폴더에서 그 파일의 마지막 이력과 중단 표를 읽고, 재개 시간을 채운 뒤 멈춘 단계부터 잇는다. PR 확인을 기다리던 이슈면 재개 시간을 채우기 전에 워크플로우 문서의 "PR 상태와 답"대로 한다. 번호만 불렀고 PR 이 열려 있으면 머지하지 않고 계속 기다린다. 되돌릴 수 없는 작업의 승인을 기다리던 이슈도 번호만 불렀으면 재개 시간을 비워 둔 채 계속 기다린다.
3. 워크플로우 문서의 순서대로, before 4단계부터는 작업 폴더 안에서 진행한다. 각 단계의 "끝난 상태"가 되면 이력을 덧붙이고 다음 단계로 간다.
4. 문서가 정한 멈추는 지점에서는 중단 표를 적고, 무엇을 기다리는지 한 줄로 알린 뒤 멈춘다. 답하는 법은 워크플로우 문서의 "명령 허용 목록"대로 안내한다.
