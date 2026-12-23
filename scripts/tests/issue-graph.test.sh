#!/usr/bin/env bash
# scripts/issue-graph.sh 의 테스트. PATH 의 가짜 gh 가 임시 폴더의 고정된 응답을 돌려준다.
# 실행: bash scripts/tests/issue-graph.test.sh
set -u

SCRIPT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/issue-graph.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
PASSED=0
FAILED=0

check() {
  if eval "$2"; then PASSED=$((PASSED + 1)); else FAILED=$((FAILED + 1)); echo "실패: $1" >&2; fi
}

# 가짜 gh: `gh api graphql ... -F number=<번호>` 에만 <번호>.json 으로 답한다. 없는 번호면 실제 gh 처럼 1 로 끝난다.
make_fake_gh() {
  mkdir -p "$TMP/bin" "$TMP/tmpdir"
  cat >"$TMP/bin/gh" <<'GH'
#!/usr/bin/env bash
[[ "$1 $2" == "api graphql" ]] || { echo "가짜 gh: 모르는 호출: $*" >&2; exit 1; }
for argument in "$@"; do
  if [[ "$argument" == number=* ]]; then number="${argument#number=}"; fi
  if [[ "$argument" == query=* ]]; then query="$argument"; fi
done
# 빠지면 관계가 사라지는데 고정된 응답으로는 보이지 않는 것
for needed in "subIssues(first: 100)" "blockedBy(first: 50)" state; do
  [[ "$query" == *"$needed"* ]] || { echo "가짜 gh: 쿼리에 $needed 가 없다" >&2; exit 1; }
done
cat "$FAKE_GH_DIR/$number.json" 2>/dev/null || { echo "gh: Could not resolve to an Issue" >&2; exit 1; }
GH
  chmod +x "$TMP/bin/gh"
}

# sub <번호 또는 주소> <OPEN|CLOSED> <제목> [<막는 이슈>=<OPEN|CLOSED>]... : 하위 이슈 하나의 JSON
sub() {
  jq -n --arg ref "$1" --arg state "$2" --arg title "$3" '
    def issue($ref; $state; $title):
      (if $ref | test("^[0-9]+$") then "https://github.com/o/r/issues/\($ref)" else $ref end) as $url
      | {number: ($url | split("/") | last | tonumber), title: $title, state: $state, url: $url};
    issue($ref; $state; $title) + {blockedBy: {nodes:
      [$ARGS.positional[] | split("=") as [$blocker, $blocker_state] | issue($blocker; $blocker_state; "막는 \($blocker)")]}}
  ' --args "${@:4}"
}

# epic <번호> [<에픽을 막는 이슈 번호>=<OPEN|CLOSED>] : 표준 입력의 하위 이슈들로 GitHub 의 응답을 만든다
epic() {
  jq -s --argjson number "$1" --argjson blockers "$(sub "$1" OPEN '' "${@:2}" | jq .blockedBy)" '{data: {repository: {issue: {number: $number, title: "에픽 \($number)",
    url: "https://github.com/o/r/issues/\($number)", blockedBy: $blockers, subIssues: {nodes: .}}}}}' >"$TMP/$1.json"
}

# run <인자>...: OUT, ERR, CODE 를 채운다
run() {
  OUT="$(PATH="$TMP/bin:$PATH" FAKE_GH_DIR="$TMP" TMPDIR="$TMP/tmpdir" "$SCRIPT" "$@" 2>"$TMP/err")"
  CODE=$?
  ERR="$(cat "$TMP/err")"
}

# draw <에픽 번호>: 그 에픽을 그리고 HTML 을 PAGE 에 둔다
draw() {
  PAGE="$TMP/$1.html"
  run "$1" "$PAGE"
}

group_of() { grep -o "data-group=\"[^\"]*\" data-issue=\"$1\"" "$PAGE" | cut -d'"' -f2; }
has_box() { grep -q "class=\"box $2\" data-issue=\"$1\"" "$PAGE"; }
has_arrow() { grep -q "class=\"arrow $3\" data-from=\"$1\" data-to=\"$2\"" "$PAGE"; }
arrow_count() { grep -c 'class="arrow ' "$PAGE"; }
path_of() { grep -o "data-from=\"$1\" data-to=\"$2\" d=\"[^\"]*\"" "$PAGE" | cut -d'"' -f6; }
# 상자들의 가장 위 y, 그리고 "M.. .. H.. V<길> H.." 꼴 화살표가 지나는 길의 y
top_of_boxes() { grep -o '<rect[^>]*' "$PAGE" | sed 's/.* y="\([0-9.]*\)".*/\1/' | sort -n | head -1; }
lane_of() { path_of "$1" "$2" | sed -n 's/^M[^HC]*H[0-9.]* V\([0-9.]*\) H.*/\1/p'; }
is_above_boxes() { [[ -n "$1" ]] && awk "BEGIN { exit !($1 < $(top_of_boxes)) }"; }
line_of() { grep -n -m1 "$1" "$PAGE" | cut -d: -f1; }

test_no_blockers() {
  { sub 2 OPEN '제목에 <b> & "따옴표"'; sub 3 OPEN '셋'; } | epic 1
  draw 1
  check "막는 이슈 없음: 0 으로 끝나고 경로만 출력한다" '[[ $CODE -eq 0 && "$OUT" == "$PAGE" ]]'
  check "막는 이슈 없음: 모두 시작 묶음 1 이다" '[[ "$(group_of "#2") $(group_of "#3")" == "start-1 start-1" ]]'
  check "막는 이슈 없음: 상자는 있고 화살표는 없다" 'has_box "#2" open && has_box "#3" open && [[ "$(arrow_count)" == 0 ]]'
  check "제목의 HTML 문자는 글자로 보인다" 'grep -q "&lt;b&gt; &amp; &quot;따옴표&quot;" "$PAGE" && ! grep -q "제목에 <b>" "$PAGE"'
  check "지금 시작할 이슈가 그림보다 먼저 나온다" '[[ "$(line_of "지금 시작할 이슈")" -lt "$(line_of "<svg")" ]]'
  run 1
  check "출력 파일을 주지 않으면 임시 폴더에 쓴다" '[[ "$OUT" == "$TMP/tmpdir/issue-graph-1.html" && -s "$OUT" ]]'
}

test_closed_issues() {
  { sub 11 CLOSED '열하나'; sub 12 OPEN '열둘' 11=CLOSED; sub 13 OPEN '열셋' 12=OPEN
    sub 14 OPEN '열넷' 99=CLOSED; sub 15 OPEN '열다섯' 12=OPEN 13=OPEN; } | epic 10
  draw 10
  check "닫힌 하위 이슈: 닫힌 상자이고 어느 묶음에도 없다" 'has_box "#11" closed && [[ -z "$(group_of "#11")" ]]'
  check "닫힌 막는 이슈: 막지 않는다" '[[ "$(group_of "#12") $(group_of "#14")" == "start-1 start-1" ]]'
  check "닫힌 막는 이슈: 끝난 화살표로 그린다" 'has_arrow "#11" "#12" "done"'
  check "에픽 밖의 닫힌 막는 이슈: 밖이라고 표시한다" 'has_box "#99" "closed outside" && grep -q "#99 · 닫힘 · 에픽 밖" "$PAGE"'
  check "열린 막는 이슈: 가장 늦은 막는 이슈의 다음 묶음이다" '[[ "$(group_of "#13") $(group_of "#15")" == "start-2 start-3" ]]'
  check "막는 관계마다 화살표가 하나다" 'has_arrow "#12" "#15" "waiting" && [[ "$(arrow_count)" == 5 ]]'
  check "열을 건너뛰는 화살표: 상자들 위로 지난다" 'is_above_boxes "$(lane_of "#12" "#15")"'
  check "시작 묶음을 글로도 알린다" '[[ "$ERR" == *"시작 묶음 1"*"#12 #14"*"시작 묶음 2"*"#13"* ]]'
}

test_all_closed() {
  { sub 16 CLOSED '열여섯'; sub 17 CLOSED '열일곱' 16=CLOSED; } | epic 18
  draw 18
  check "모두 닫힘: 시작할 이슈가 없는 까닭을 알린다" '[[ $CODE -eq 0 ]] && grep -q "하위 이슈가 모두 닫혔다" "$PAGE"'
}

test_open_issue_before_closed_issue() {
  { sub 61 OPEN '예순하나'; sub 62 CLOSED '예순둘' 63=OPEN; sub 63 OPEN '예순셋' 61=OPEN; } | epic 60
  draw 60
  check "열린 이슈가 닫힌 이슈를 막았음: 왼쪽으로 가는 화살표도 상자들 위로 지난다" 'has_arrow "#63" "#62" "done" && is_above_boxes "$(lane_of "#63" "#62")"'
}

test_same_number_in_other_repository() {
  { sub 81 OPEN '여든하나'; sub 82 OPEN '여든둘' https://github.com/x/y/issues/81=OPEN; } | epic 80
  draw 80
  check "번호가 같은 다른 저장소의 이슈: 다른 이슈로 본다" 'has_box "#81" open && has_box "x/y#81" "open outside" && [[ "$(group_of "#81") $(group_of "#82")" == "start-1 waiting" ]]'
}

test_blocked_epic() {
  { sub 91 OPEN '아흔하나'; sub 92 OPEN '아흔둘' 91=OPEN; } | epic 90 12=OPEN
  draw 90
  check "에픽이 막힘: 지금 시작할 수 없다고 먼저 알린다" '[[ $CODE -eq 0 ]] && grep -q "아직 시작할 수 없다: 에픽이 #12" "$PAGE" && ! grep -q "지금 시작할 이슈" "$PAGE"'
  check "에픽이 막힘: 순서는 그대로 보인다" '[[ "$(group_of "#91") $(group_of "#92")" == "start-1 start-2" ]]'
  check "에픽이 막힘: 글로도 알린다" '[[ "$ERR" == *"에픽이 열린 이슈를 기다린다: #12"* ]]'
  sub 91 OPEN '아흔하나' | epic 90 12=CLOSED
  draw 90
  check "에픽을 막던 이슈가 닫힘: 지금 시작한다" 'grep -q "지금 시작할 이슈" "$PAGE" && [[ "$ERR" != *"기다린다"* ]]'
  sub 91 OPEN '아흔하나' | epic 90 91=OPEN
  draw 90
  check "에픽이 자기 하위 이슈를 기다림: 하위 이슈는 시작한다" 'grep -q "지금 시작할 이슈" "$PAGE"'
}

test_outside_blockers() {
  { sub 21 OPEN '스물하나' https://github.com/x/y/issues/5=OPEN; sub 22 OPEN '스물둘' 21=OPEN
    sub 23 OPEN '스물셋'; sub 24 OPEN '스물넷' 23=OPEN 22=OPEN; } | epic 20
  draw 20
  check "에픽 밖의 열린 이슈: 저장소 이름과 함께 밖이라고 표시한다" 'has_box "x/y#5" "open outside" && has_arrow "x/y#5" "#21" "outside"'
  check "밖을 기다리는 이슈와 그 뒤의 이슈: 밖을 기다림 묶음이다" '[[ "$(group_of "#21") $(group_of "#22") $(group_of "#24")" == "waiting waiting waiting" ]]'
  check "밖을 기다리는 이슈: 무엇을 기다리는지 적는다" 'grep -q "data-issue=\"#21\".*기다리는 이슈: x/y#5" "$PAGE"'
  check "막히지 않은 이슈는 시작한다" '[[ $CODE -eq 0 && "$(group_of "#23")" == start-1 ]]'
}

test_only_waiting() {
  sub 26 OPEN '스물여섯' 98=OPEN | epic 25
  draw 25
  check "모두 밖을 기다림: 지금 시작할 이슈가 없는 까닭을 알린다" '[[ $CODE -eq 0 ]] && grep -q "에픽 밖의 이슈가 끝나야" "$PAGE"'
}

test_cycle() {
  { sub 31 OPEN '서른하나' 32=OPEN 98=OPEN; sub 32 OPEN '서른둘' 31=OPEN
    sub 33 OPEN '서른셋' 32=OPEN; sub 34 OPEN '서른넷'; } | epic 30
  draw 30
  check "순환: 파일을 쓰고 경로를 출력하고 1 로 끝난다" '[[ $CODE -eq 1 && -s "$PAGE" && "$OUT" == "$PAGE" ]]'
  check "순환: 순환에 든 이슈만 알린다" 'grep -q "순환한다: #31 #32$" <<<"$ERR"'
  check "순환: 순환에 든 이슈와 화살표를 표시한다" '[[ "$(group_of "#31") $(group_of "#32")" == "cycle cycle" ]] && has_arrow "#32" "#31" "cycle" && has_arrow "#31" "#32" "cycle"'
  check "순환: 순환에 막힌 이슈는 따로 둔다" '[[ "$(group_of "#33") $(group_of "#34")" == "behind-cycle start-1" ]] && has_arrow "#32" "#33" "waiting"'
}

test_joined_cycles() {
  { sub 71 OPEN '일흔하나' 72=OPEN; sub 72 OPEN '일흔둘' 71=OPEN
    sub 73 OPEN '일흔셋' 72=OPEN 74=OPEN; sub 74 OPEN '일흔넷' 73=OPEN; } | epic 70
  draw 70
  check "이어진 두 순환: 잇는 화살표는 순환이 아니다" '[[ $CODE -eq 1 ]] && has_arrow "#74" "#73" "cycle" && has_arrow "#72" "#73" "waiting"'
  sub 75 OPEN '자기를 막는 이슈' 75=OPEN | epic 76
  draw 76
  check "자기가 자기를 막음: 순환이다" '[[ $CODE -eq 1 && "$(group_of "#75")" == cycle ]]'
  check "순환만 있음: 지금 시작할 이슈가 없는 까닭을 알린다" 'grep -q "순환을 먼저 풀어야 한다" "$PAGE"'
}

test_long_title() {
  local title='등록에서 발행까지 미리 승인받았어도 순서 확인에서는 멈추고 사용자가 확인한 뒤에만 다음 이슈를 시작한다 띄어쓰기없이아주길게이어지는제목도잘리지않고모두보인다'
  sub 51 OPEN "$title" | epic 50
  draw 50
  local drawn
  drawn="$(grep -o '<tspan class="title"[^>]*>[^<]*' "$PAGE" | sed 's/.*>//' | tr -d ' \n')"
  check "긴 제목: 여러 줄로 나눠 한 글자도 빠지지 않는다" '[[ "$drawn" == "${title// /}" ]]'
  check "긴 제목: 한 줄은 상자에 들어가는 16자를 넘지 않는다" '! grep -o "<tspan class=\"title\"[^>]*>[^<]*" "$PAGE" | sed "s/.*>//" | grep -Eq ".{17}"'
}

test_refusals() {
  epic 40 </dev/null
  draw 40
  check "하위 이슈 없음: 파일 없이 2 로 끝난다" '[[ $CODE -eq 2 && "$ERR" == *"하위 이슈가 없다"* && ! -e "$PAGE" ]]'
  draw abc
  check "숫자가 아닌 번호: 파일 없이 2 로 끝난다" '[[ $CODE -eq 2 && "$ERR" == *"숫자"* && ! -e "$PAGE" && -z "$OUT" ]]'
  draw 404
  check "없는 이슈: 순환과 구분되게 2 로 끝난다" '[[ $CODE -eq 2 && "$ERR" == *"읽지 못했다"* && ! -e "$PAGE" ]]'
  run
  check "인자 없음: 사용법을 알리고 2 로 끝난다" '[[ $CODE -eq 2 && "$ERR" == *"사용:"* ]]'
  run 1 "$TMP/no-such-folder/a.html"
  check "쓸 수 없는 출력 파일: 2 로 끝난다" '[[ $CODE -eq 2 && -z "$OUT" ]]'
}

make_fake_gh
test_no_blockers
test_closed_issues
test_all_closed
test_open_issue_before_closed_issue
test_same_number_in_other_repository
test_blocked_epic
test_outside_blockers
test_only_waiting
test_cycle
test_joined_cycles
test_long_title
test_refusals
echo "통과 $PASSED, 실패 $FAILED"
((FAILED == 0))
