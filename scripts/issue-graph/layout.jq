# 상자와 화살표의 자리를 정한다. 열은 왼쪽부터 순서대로 시작하는 묶음이다.
# 화살표는 상자가 없는 곳만 지난다: 열 사이의 틈, 그리고 제목과 상자 사이의 길(한 열을 건너뛸 때).

def sizes: {width: 240, gap: 96, padding: 12, line: 19, between: 16, side: 64, top: 44, lane: 12};

# 글자 폭을 넉넉히 잡는다: 한글 13.5, 영문 대문자 10, 나머지 8 (글자 크기 13)
def text_width: [explode[] | if . >= 128 then 13.5 elif . >= 65 and . <= 90 then 10 else 8 end] | add // 0;

def break_long_word($max):
  reduce (explode[] | [.] | implode) as $char ([""];
    if (.[-1] + $char | text_width) <= $max then .[-1] += $char else . + [$char] end);

def wrap:
  (sizes | .width - 2 * .padding) as $max
  | [splits("\\s+") | select(. != "") | break_long_word($max)[]]
  | reduce .[] as $word ([];
      if . != [] and (.[-1] + " " + $word | text_width) <= $max then .[-1] += " " + $word else . + [$word] end);

def state_name: if .state == "OPEN" then "열림" else "닫힘" end;

def box:
  ([.label, state_name, (if .outside then "에픽 밖" else empty end)] | join(" · ") | wrap) as $head
  | (.title | wrap) as $title
  | {url, title, label, state, outside, lines: ([$head[] | {class: "head", text: .}] + [$title[] | {class: "title", text: .}]),
     height: (sizes as $s | ($head + $title | length) * $s.line + 2 * $s.padding)};

# 화살표가 있는 상자를 위에 모은다
def connected_first($arrows):
  [$arrows[] | .from_url, .to_url] as $connected | sort_by(.url | IN($connected[]) | not);

def columns:
  .arrows as $arrows
  | [{name: "에픽 밖", issues: ([.nodes[].blockers[] | select(.outside)] | unique_by(.url))},
     {name: "닫힘", issues: [.nodes[] | select(.state != "OPEN")]},
     (.groups[] | {name, issues})]
  | map(select(.issues != []) | {name, boxes: (.issues | connected_first($arrows) | map(box))});

# 바로 옆 열로 가지 않고 다른 열로 가는 화살표는 막히는 이슈마다 길 하나를 쓴다
def lanes($column_of):
  [.arrows[] | ($column_of[.to_url] - $column_of[.from_url]) as $step | select($step != 0 and $step != 1) | .to_url]
  | unique | to_entries | map({key: .value, value: .key}) | from_entries;

def place_boxes($top):
  sizes as $s
  | [to_entries[] | ($s.side + .key * ($s.width + $s.gap)) as $x
    | .value | .x = $x
    | .boxes |= (reduce .[] as $box ({y: $top, placed: []};
        .placed += [$box + {x: $x, y: .y}] | .y += $box.height + $s.between) | .placed)];

# 같은 열: 아래로 갈 때는 왼쪽 틈, 위로 갈 때는 오른쪽 틈으로 휜다
def path_in_column($from; $to):
  (if $to.middle >= $from.middle then {x: $from.x, bend: -52} else {x: $from.right, bend: 52} end) as $side
  | (if $from.url == $to.url then 14 else 0 end) as $loop
  | "M\($side.x) \($from.middle - $loop) C\($side.x + $side.bend) \($from.middle - $loop), \($side.x + $side.bend) \($to.middle + $loop), \($side.x) \($to.middle + $loop)";

def path_to_next_column($from; $to):
  "M\($from.right) \($from.middle) C\($from.right + 48) \($from.middle), \($to.x - 48) \($to.middle), \($to.x) \($to.middle)";

# 옆 열로 가는 화살표와 만나도 구분되게 상자의 더 아래쪽에서 나간다
def path_through_lane($from; $to; $lane):
  sizes as $s
  | ($lane % 4 * 8) as $shift
  | "M\($from.right) \($from.middle + 16) H\($from.right + 20 + $shift) V\($s.top + $lane * $s.lane) H\($to.x - 20 - $shift) V\($to.middle) H\($to.x)";

def arrow_path($boxes; $column_of; $lanes):
  $boxes[.from_url] as $from | $boxes[.to_url] as $to
  | ($column_of[.to_url] - $column_of[.from_url]) as $step
  | if $step == 0 then path_in_column($from; $to)
    elif $step == 1 then path_to_next_column($from; $to)
    else path_through_lane($from; $to; $lanes[.to_url]) end;

# 입력: graph_model 의 출력. 출력: {width, height, columns, arrows}
def graph_layout:
  sizes as $s
  | columns as $columns
  | ([$columns | to_entries[] | .key as $index | .value.boxes[] | {key: .url, value: $index}] | from_entries) as $column_of
  | lanes($column_of) as $lanes
  | ($columns | place_boxes($s.top + ($lanes | length) * $s.lane)) as $placed
  | ([$placed[].boxes[] | {key: .url, value: (. + {right: (.x + $s.width), middle: (.y + .height / 2)})}] | from_entries) as $boxes
  | {width: (2 * $s.side + ($placed | length) * ($s.width + $s.gap) - $s.gap),
     height: ([$placed[].boxes[] | .y + .height] | max + 24),
     columns: $placed,
     arrows: [.arrows[] | .path = arrow_path($boxes; $column_of; $lanes)]};
