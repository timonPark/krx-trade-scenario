---
name: structure
description: 코드 전체를 훑어 깊게 만들 후보를 찾아 보고서로 보여 주는 구조 점검을 한다. 사용법 /structure
disable-model-invocation: true
allowed-tools:
  - Bash(git fetch origin)
  - Bash(git log --stat)
  - Bash(gh issue list *)
  - Bash(gh issue view *)
---

구조 점검 프로세스를 돌린다. 코드는 고치지 않는다.

1. `docs/issue-workflow/structure-review.md` 를 읽는다.
2. 그 문서의 순서대로 진행한다. 각 단계의 "끝난 상태"가 되면 다음 단계로 간다.
3. 4단계에서 보고서를 보여 주고 끝에 추천(할 것과 순서, 하지 않을 것)을 붙인다. 5단계에서 이대로 진행할지 여쭙고 멈춘다. 후보가 없으면 추천 없이 끝낸다.
4. 할 후보가 정해지면 6단계에서 모양을 대화로 정하고, 7단계에서 이슈 등록(`docs/issue-workflow/registration.md`)으로 넘긴다. 이 명령의 허용 목록에는 등록 명령이 없으므로, 모양이 정해지면 `/issue-new` 로 불러 주면 권한을 덜 묻는다고 안내한다. 그냥 답해도 등록으로 이어 간다.
