---
name: issue
description: GitHub 이슈 하나를 이슈 처리 워크플로우(before → 분기 → after)로 처리한다. 사용법 /issue <이슈 번호>
disable-model-invocation: true
---

인자로 받은 이슈 번호를 이슈 처리 워크플로우로 처리한다. 인자가 없으면 번호를 여쭌다.

1. `docs/issue-workflow/README.md` 와 `work_history/README.md` 를 읽는다.
2. `work_history/` 에 이 이슈 번호의 기록 파일이 있는지 확인한다.
   - 없으면 before 1단계부터 시작한다.
   - 있으면 그 파일의 마지막 이력과 중단 표를 읽고, 재개 시간을 채운 뒤 멈춘 단계부터 잇는다.
3. 워크플로우 문서의 순서대로 진행한다. 각 단계의 "끝난 상태"가 되면 이력을 덧붙이고 다음 단계로 간다.
4. 문서가 정한 멈추는 지점에서는 중단 표를 적고, 무엇을 기다리는지 한 줄로 알린 뒤 멈춘다.
