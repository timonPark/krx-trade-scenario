#!/usr/bin/env bash
# 에픽의 하위 이슈와 막는 관계를 GitHub 에서 읽어 HTML 파일 하나로 그린다. 시작하기 전에 순서를 확인하는 데 쓴다.
# 사용: scripts/issue-graph.sh <에픽 번호> [출력 파일]
#   출력 파일을 주지 않으면 임시 폴더의 issue-graph-<에픽 번호>.html 에 쓴다.
#   표준 출력에는 파일 경로만, 표준 오류에는 시작 묶음과 순환을 글로 낸다.
# 종료 코드: 0 그렸다 / 1 그렸는데 막는 관계가 순환한다 / 2 그리지 못했다 (파일을 만들지 않는다)
# 에픽 밖의 이슈가 무엇에 막혔는지는 읽지 않는다. 밖을 거쳐 돌아오는 순환은 "밖을 기다림"으로만 보인다.
# 계산은 scripts/issue-graph/ 에 있다: model.jq(묶음과 화살표) → layout.jq(자리) → page.jq(HTML)
set -euo pipefail

JQ_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/issue-graph"

fail() {
  echo "$1" >&2
  exit 2
}

# GitHub 은 하위 이슈를 100개, 막는 이슈를 50개까지 받으므로 한 번에 모두 읽힌다.
read_epic() {
  gh api graphql -F owner='{owner}' -F repo='{repo}' -F number="$1" -f query='
    query($owner: String!, $repo: String!, $number: Int!) { repository(owner: $owner, name: $repo) {
      issue(number: $number) { number title url blockedBy(first: 50) { nodes { number title state url } }
        subIssues(first: 100) { nodes {
        number title state url blockedBy(first: 50) { nodes { number title state url } } } } } } }'
}

main() {
  local epic="$1" output="$2" response model page cycle
  response="$(read_epic "$epic")" || fail "이슈 #$epic 을 GitHub 에서 읽지 못했다"
  model="$(jq -L "$JQ_DIR" 'include "model"; .data.repository.issue | graph_model' <<<"$response")" || fail "이슈 #$epic 의 관계를 계산하지 못했다"
  [[ "$(jq '.nodes | length' <<<"$model")" != 0 ]] || fail "이슈 #$epic 에 하위 이슈가 없다"
  page="$(jq -r -L "$JQ_DIR" 'include "layout"; include "page"; graph_layout as $layout | html_page($layout)' <<<"$model")" || fail "이슈 #$epic 의 그림을 만들지 못했다"
  printf '%s\n' "$page" >"$output" || fail "파일을 쓰지 못했다: $output"
  echo "$output"
  jq -r '.groups[] | "\(.name): \([.issues[].label] | join(" "))"' <<<"$model" >&2
  jq -r '.epic.waits | select(. != []) | "에픽이 열린 이슈를 기다린다: \(map(.label) | join(" "))"' <<<"$model" >&2
  cycle="$(jq -r '.cycle | join(" ")' <<<"$model")"
  if [[ -n "$cycle" ]]; then echo "막는 관계가 순환한다: $cycle" >&2; exit 1; fi
}

if [[ $# -lt 1 || $# -gt 2 ]]; then fail "사용: scripts/issue-graph.sh <에픽 번호> [출력 파일]"; fi
if [[ ! "$1" =~ ^[0-9]+$ ]]; then fail "에픽 번호는 숫자다: $1"; fi
TEMP_DIR="${TMPDIR:-/tmp}"
main "$1" "${2:-${TEMP_DIR%/}/issue-graph-$1.html}"
