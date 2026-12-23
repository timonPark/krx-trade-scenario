# GitHub 이 돌려준 에픽에서 묶음, 화살표, 순환을 계산한다. 이슈는 주소(url)로 구분한다: 다른 저장소의 번호와 겹칠 수 있다.

def repository_of: split("/issues/")[0];

# 에픽과 같은 저장소면 "#12", 다른 저장소면 "o/r#12"
def label_from($home):
  if (.url | repository_of) == $home then "#\(.number)"
  else "\(.url | repository_of | split("/")[-2:] | join("/"))#\(.number)" end;

def sub_issue_nodes:
  (.url | repository_of) as $home
  | [.subIssues.nodes[].url] as $inside
  | [.subIssues.nodes[] | {url, title, state, label: label_from($home), outside: false,
      blockers: [.blockedBy.nodes[]
        | {url, title, state, label: label_from($home), outside: (.url | IN($inside[]) | not)}]}];

# 에픽을 막는 열린 이슈. 이것이 끝나기 전에는 어느 하위 이슈도 시작할 수 없다
def epic_waits:
  (.url | repository_of) as $home | [.subIssues.nodes[].url] as $inside
  | [.blockedBy.nodes[] | select(.state == "OPEN" and (.url | IN($inside[]) | not)) | {url, title, label: label_from($home)}];

def open_blockers: .blockers | map(select(.state == "OPEN"));

# {이슈: [그 이슈를 막는, 에픽 안의 열린 이슈]}
def open_blockers_inside:
  map(select(.state == "OPEN") | {key: .url, value: [open_blockers[] | select(.outside | not) | .url]}) | from_entries;

# 막는 이슈를 거슬러 올라가 닿는 모든 이슈
def upstream_of($blocked_by; $url):
  {seen: [], todo: $blocked_by[$url]}
  | until(.todo == []; .seen = (.seen + .todo | unique) | .seen as $seen
      | .todo = ([.todo[] | $blocked_by[.][]] | unique - $seen))
  | .seen;

# {이슈: 자리}. 자리는 시작 묶음의 번호, 또는 "waiting", "cycle", "behind-cycle"
def place_of($places; $cycle):
  open_blockers as $blockers
  | [$blockers[] | select(.outside | not) | $places[.url]] as $before
  | if .url | IN($cycle[]) then "cycle"
    elif any($blockers[]; .outside) or any($before[]; . == "waiting") then "waiting"
    elif any($before[]; . == null) then null
    elif any($before[]; type == "string") then "behind-cycle"
    else ($before | max // 0) + 1 end;

def places($cycle):
  map(select(.state == "OPEN")) as $open
  | def settle: . as $places
      | (reduce $open[] as $node ({}; .[$node.url] = ($node | place_of($places; $cycle)))) as $next
      | if $next == $places then . else $next | settle end;
  {} | settle;

def groups($places):
  def group($place; $id; $name):
    {id: $id, name: $name, issues: map(select($places[.url] == $place))};
  ([$places[] | numbers] | max // 0) as $last
  | [group(range(1; $last + 1); null; null)] as $starts
  | [($starts | to_entries[] | .value + {id: "start-\(.key + 1)", name: "시작 묶음 \(.key + 1)"}),
     group("waiting"; "waiting"; "밖을 기다림"),
     group("cycle"; "cycle"; "막는 관계의 순환"),
     group("behind-cycle"; "behind-cycle"; "순환에 막힘")]
  | map(select(.issues != []));

def arrow_kind($node; $upstream):
  if .state != "OPEN" or $node.state != "OPEN" then "done"
  elif .outside then "outside"
  elif $node.url | IN($upstream[]) then "cycle"
  else "waiting" end;

def arrows($blocked_by):
  [.[] as $node | $node.blockers[]
    | (if .outside or .state != "OPEN" then [] else upstream_of($blocked_by; .url) end) as $upstream
    | {from: .label, to: $node.label, from_url: .url, to_url: $node.url, kind: arrow_kind($node; $upstream)}];

# 입력: GitHub 의 에픽. 출력: {epic, nodes, groups, arrows, cycle}
def graph_model:
  sub_issue_nodes as $nodes
  | ($nodes | open_blockers_inside) as $blocked_by
  | [$blocked_by | keys_unsorted[] | select(. as $url | upstream_of($blocked_by; $url) | index([$url]))] as $cycle
  | {epic: {label: "#\(.number)", title, url, waits: epic_waits}, nodes: $nodes,
     groups: ($nodes | places($cycle) as $places | groups($places)),
     arrows: ($nodes | arrows($blocked_by)),
     cycle: [$nodes[] | select(.url | IN($cycle[])) | .label]};
