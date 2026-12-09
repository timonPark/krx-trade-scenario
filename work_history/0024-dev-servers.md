# #24 확인용 서버를 띄우고 끄는 스크립트

| 항목 | 값 |
|---|---|
| 이슈 | https://github.com/timonPark/krx-trade-scenario/issues/24 |
| 브랜치 | issue/24-dev-servers |
| 이슈 카테고리 | CHORE |
| 시작 시간 | 2026-12-09 17:58 |
| 완료 시간 | 2026-12-09 18:03 |
| PR | https://github.com/timonPark/krx-trade-scenario/pull/35 |

## 중단

| 중단 시간 | 중단 사유 | 재개 시간 |
|---|---|---|
| 2026-12-09 18:02 | after 3. PR 확인 대기 (사용자가 PR 을 확인하고 의견을 주기를 기다림) | 2026-12-09 18:03 |

## 이력

### 2026-12-09 17:58 before 1. 이슈 식별자 받기

#23 머지 뒤 사용자와 정한 순서(#23 → #24 → #27 → #25)의 다음. 24번.

### 2026-12-09 17:58 before 2. 이슈 읽기

`gh issue view 24 --json title,body,labels,milestone,blockedBy,comments`. 라벨 `CHORE`, 마일스톤 없음, 부모 에픽 #21, 막는 이슈 없음, 댓글 없음.

### 2026-12-09 17:58 before 3. 브랜치 생성

작업 폴더가 깨끗했다. 원래 브랜치는 `main`. `main` 의 최신에서 `issue/24-dev-servers` 를 만들었다.

### 2026-12-09 17:58 before 4. 체크아웃

`git branch --show-current` → `issue/24-dev-servers`

### 2026-12-09 17:58 before 5. 이슈 기록 생성 · 진행 표시

이 파일을 만들었다. `scripts/project-status.sh 24 in-progress` → "#24 → In Progress". 에픽 #21 은 이미 In Progress.

### 2026-12-09 18:00 before 6. 브레인스토밍

읽은 것: `cli.py` 의 `serve`(세션 열쇠가 없거나, 인증서 없이 이 PC 밖 주소면 뜨지 않음), `config.py`(`KRX_` 환경변수가 `.env` 보다 앞섬, 빈 인증서 값은 설정 안 함), `vite.config.ts`(8201, `/api` 를 `http://127.0.0.1:8200` 으로 넘김), `.env` 에 어떤 키가 채워져 있는지(값은 보지 않음).

되짚기: 화면을 확인할 때마다 서버 둘을 손으로 띄우고 포트로 찾아 껐다. 띄우고 끄는 일을 스크립트 하나로 하고, 끌 때는 스크립트가 띄운 것만 끈다.

구현 쪽이 정한 것:
- 백엔드의 `KRX_HOST=127.0.0.1`, `KRX_PORT=8200`, 빈 인증서 두 값은 스크립트가 정한다. 개발 화면이 `http://127.0.0.1:8200` 으로 넘기기 때문이다. 그 밖의 환경변수는 그대로 넘어간다.
- 각 서버를 자기 프로세스 그룹으로 띄우고(`set -m`), `stop` 은 그 그룹에 TERM 을 보낸다. `--reload` 가 만드는 자식 프로세스까지 함께 꺼진다. 버린 대안: 프로세스 번호 하나만 끄기 — reload 자식이 남는다.
- 프로세스 번호와 로그는 `${TMPDIR}/krx-trade-scenario-dev-servers/` 에 둔다 (저장소 밖. 다시 켜면 사라지는데, 서버도 함께 사라지므로 맞다).
- "이미 떠 있다"는 두 포트 가운데 하나라도 응답하면이다. 다른 곳에서 띄운 서버와 겹쳐 띄우지 않는다.

- 만들 것: `scripts/dev-servers.sh` (start, stop, status), categories.md FEAT 의 한 줄
- 만들지 않을 것: HTTPS 로 띄우기
- 완료 기준: 이슈의 네 기준 그대로
- 이슈 카테고리: `CHORE`.

### 2026-12-09 18:00 before 7. 이슈 카테고리 확정

`CHORE` (이슈에 붙은 것과 같다).

### 2026-12-09 18:00 before 8. 과거 기록 확인

`0002-api-types.md`, `0004-lan-https.md`, `0005-login.md`: 서버를 손으로 띄우고 포트로 끈 기록. #2 에서 이름으로 끄는 명령이 막혔다. 그래서 이름이 아니라 띄울 때 남긴 번호로 끈다.

### 2026-12-09 18:00 before 9. 플랜 작성

1. 스크립트 → 확인: start 뒤 두 포트 응답, start 두 번째는 알림, stop 뒤 둘 다 응답 없음, 상관없는 프로세스는 살아 있음
2. FEAT 한 줄 → 확인: 문장이 있다

### 2026-12-09 18:01 CHORE 1. 환경설정

- 처음 돌렸을 때 백엔드가 뜨지 않았다. 로그에 "KRX_SESSION_SECRET 을 32자 이상으로 설정하세요". 이 PC 의 `.env` 에 세션 열쇠가 비어 있다(길이만 봤다). 서버가 맞게 거절한 것이다. 그런데 스크립트가 60초를 기다리고도 exit 0 으로 끝나 개발 화면만 떠 있었다. 고쳤다: 기다리는 동안 프로세스가 끝나면 바로 멈추고 로그 끝 다섯 줄을 보여 준 뒤, 띄운 것을 모두 끄고 exit 1.
- bash 의 "Terminated" 작업 알림이 섞여 나와 띄운 뒤 `disown` 했다.
- 확인 (가짜 세션 열쇠를 환경변수로 넘김, 상관없는 `sleep 300` 을 하나 띄워 둠):
  - `start` → "백엔드: 응답함", "개발 화면: 응답함", exit 0. `curl 8201/api/health` → `{"status":"ok","dry_run":true}` (개발 화면의 넘김도 동작)
  - `start` 다시 → "이미 떠 있어 띄우지 않았다.", exit 0
  - `stop` → "backend: 껐다 (프로세스 그룹 …)", "frontend: 껐다 …", 둘 다 "응답 없음". 8200·8201 에서 듣는 프로세스 0, 두 그룹에 남은 프로세스 0, `sleep 300` 은 살아 있음
  - `stop` 다시 → "start 로 띄운 기록이 없다"
  - 세션 열쇠 없이 `start` → 로그 끝을 보여 주고 "띄우지 못해 띄운 것을 모두 껐다.", exit 1, 둘 다 응답 없음
- categories.md FEAT 끝에 사용법 한 줄 (`.env` 에 세션 열쇠가 없으면 환경변수로 넘긴다는 것 포함).

### 2026-12-09 18:01 CHORE 2. 완료 확인

사용자가 직접 한 일이 없어 멈추지 않는다. 결과는 PR 확인에서 본다.

### 2026-12-09 18:02 after 1. 테스트·검사 통과

backend: `uv run pytest` → 90 passed / `ruff check` → All checks passed / `ruff format --check` → 36 files already formatted / `check_function_length.py` → 통과. frontend: `npm test` → 21 passed / `npm run lint` 통과 / `npm run build` → built / `npm run check:api` → 백엔드와 같다. `bash -n scripts/dev-servers.sh` → 문법 통과.

### 2026-12-09 18:02 after 2. 커밋 · 푸시 · PR

커밋 `39ae4bc` 를 푸시하고 PR https://github.com/timonPark/krx-trade-scenario/pull/35 를 만들었다.

### 2026-12-09 18:02 after 3. PR 확인

PR 주소를 사용자에게 알리고 멈췄다.

### 2026-12-09 18:03 after 4. 추가 작업 또는 머지

사용자가 "네 머지해주세요"라고 했다. 추가 의견 없음. squash 머지한다.

### 2026-12-09 18:03 after 5. 회고

없음. 겪은 일 둘을 살폈으나 환경에서 고칠 점이 아니다.

- 이 PC 의 `.env` 에 `KRX_SESSION_SECRET` 이 비어 있어 백엔드가 뜨지 않았다. 필요하다는 것은 `backend/README.md` 에 있고, 이번에 FEAT 사용법 줄에 환경변수로 넘기는 법을 적었다. 값을 넣는 것은 사용자의 일이라 PR 확인 때 알렸다.
- 스크립트가 실패를 성공으로 끝낸 것은 내 구현의 버그였고, 첫 실행에서 잡아 고쳤다.

### 2026-12-09 18:03 after 6. 최종 기록

결과: `scripts/dev-servers.sh` (start, stop, status). 자기 프로세스 그룹으로 띄우고 그 그룹만 끈다. 뜨지 못하면 로그 끝을 보이고 모두 끈 뒤 exit 1. FEAT 에 사용법. PR #35 squash 머지(`eb0bc80`). 완료 기준 네 개 모두 채움.
