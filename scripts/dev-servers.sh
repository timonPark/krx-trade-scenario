#!/usr/bin/env bash
# 화면을 확인할 때 백엔드(8200)와 개발 화면(8201)을 띄우고 끈다.
# 사용: scripts/dev-servers.sh start | stop | status
#   start   저장소를 최신 마이그레이션으로 올린 뒤 두 서버를 띄우고 응답할 때까지 기다린다.
#           이미 떠 있으면 올리지도 띄우지도 않고 알린다. 올리지 못하면 띄우지 않는다
#   stop    start 가 띄운 프로세스(와 그 자식)만 끈다. 이름으로 찾지 않는다
#   status  두 포트가 응답하는지 보여 준다
# 그 밖의 환경변수(KRX_DATABASE_URL 등)는 그대로 백엔드에 넘어간다. 개발 화면이 http://127.0.0.1:8200 으로
# 넘기므로 백엔드의 주소, 포트, 인증서만 여기서 정한다. 프로세스 번호와 로그는 저장소 밖 STATE_DIR 에 둔다.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STATE_DIR="${TMPDIR:-/tmp}/krx-trade-scenario-dev-servers"
BACKEND_URL="http://127.0.0.1:8200/api/health"
FRONTEND_URL="http://127.0.0.1:8201/"
WAIT_SECONDS=60

responds() { curl -s -o /dev/null --max-time 2 "$1"; }

describe() {
  if responds "$2"; then echo "$1: 응답함 ($2)"; else echo "$1: 응답 없음 ($2)"; fi
}

status() {
  describe "백엔드" "$BACKEND_URL"
  describe "개발 화면" "$FRONTEND_URL"
}

# 자기 프로세스 그룹으로 띄워(set -m) stop 이 그룹째 끌 수 있게 한다. 그룹 번호 = 프로세스 번호.
launch() {
  local name="$1" dir="$2"
  shift 2
  set -m
  (cd "$dir" && exec "$@") >"$STATE_DIR/$name.log" 2>&1 &
  echo $! >"$STATE_DIR/$name.pid"
  disown
  set +m
}

# 응답할 때까지 기다린다. 그 사이 프로세스가 끝나면 기다리지 않고 로그 끝을 보여 준다.
wait_until_responds() {
  local name="$1" url="$2" waited=0 pid
  pid="$(cat "$STATE_DIR/$name.pid")"
  until responds "$url"; do
    if ! kill -0 "$pid" 2>/dev/null || [ "$waited" -ge "$WAIT_SECONDS" ]; then
      echo "$name 이 응답하지 않았다. 로그 끝 ($STATE_DIR/$name.log):" >&2
      tail -5 "$STATE_DIR/$name.log" >&2
      return 1
    fi
    sleep 1
    waited=$((waited + 1))
  done
}

# 백엔드와 같은 환경변수로 저장소를 최신 마이그레이션으로 올린다. 실패하면 로그 끝을 보여 준다.
upgrade_database() {
  if ! (cd "$ROOT/backend" && uv run alembic upgrade head) >"$STATE_DIR/migrate.log" 2>&1; then
    echo "저장소를 최신으로 올리지 못해 띄우지 않았다. 로그 끝 ($STATE_DIR/migrate.log):" >&2
    tail -5 "$STATE_DIR/migrate.log" >&2
    return 1
  fi
}

start() {
  if responds "$BACKEND_URL" || responds "$FRONTEND_URL"; then
    echo "이미 떠 있어 띄우지 않았다." && status && return 0
  fi
  mkdir -p "$STATE_DIR"
  upgrade_database || return 1
  launch backend "$ROOT/backend" env KRX_HOST=127.0.0.1 KRX_PORT=8200 KRX_TLS_CERT_FILE= KRX_TLS_KEY_FILE= \
    uv run krx-trade-scenario serve --reload
  launch frontend "$ROOT/frontend" npm run dev
  if ! wait_until_responds backend "$BACKEND_URL" || ! wait_until_responds frontend "$FRONTEND_URL"; then
    stop >/dev/null
    echo "띄우지 못해 띄운 것을 모두 껐다." >&2
    return 1
  fi
  status
  echo "로그: $STATE_DIR/backend.log, $STATE_DIR/frontend.log"
}

stop_one() {
  local name="$1" file="$STATE_DIR/$1.pid"
  if [ ! -f "$file" ]; then echo "$name: start 로 띄운 기록이 없다"; return 0; fi
  local pid
  pid="$(cat "$file")"
  if kill -TERM -- "-$pid" 2>/dev/null; then echo "$name: 껐다 (프로세스 그룹 $pid)"; else echo "$name: 이미 꺼져 있었다"; fi
  rm -f "$file"
}

stop() {
  stop_one backend
  stop_one frontend
  sleep 1
  status
}

case "${1:-}" in
  start) start ;;
  stop) stop ;;
  status) status ;;
  *) echo "사용: $0 start | stop | status" >&2; exit 2 ;;
esac
