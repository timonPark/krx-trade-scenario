# 모델과 자리를 HTML 한 장으로 만든다. 색과 카드는 앱 화면(frontend/src/index.css)과 같은 값이다.

def escaped: tostring | @html;

def style: "
:root { --bg: #f4f5f7; --card: #fff; --ink: #1c2230; --muted: #6b7385; --line: #e3e6ec; --brand: #2456d6; --brand-tint: #eaf0fd; --ok: #1f8a5b; --ok-tint: #e6f5ee; --warn: #b26a00; --warn-tint: #fff4dc; --danger: #c62f2f; --danger-tint: #fdecec; }
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font: 14px/1.55 Pretendard, \"Apple SD Gothic Neo\", \"Malgun Gothic\", \"Noto Sans KR\", system-ui, sans-serif; background: var(--bg); color: var(--ink); padding: 24px; overflow-wrap: anywhere; }
h1 { font-size: 20px; } h2 { font-size: 15px; margin-bottom: 8px; } h3 { font-size: 13px; margin: 12px 0 4px; }
a { color: inherit; } .sub { color: var(--muted); margin-top: 2px; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 18px; margin-top: 16px; }
.now { border: 2px solid var(--ok); background: var(--ok-tint); } .now h2 { font-size: 17px; }
.stop { border: 2px solid var(--danger); background: var(--danger-tint); }
ul { list-style: none; } li { padding: 3px 0; } li b { display: inline-block; min-width: 44px; }
.diagram { overflow-x: auto; } svg { display: block; } svg a { text-decoration: none; }
svg text { font-size: 13px; fill: var(--ink); } .column, .head { font-weight: 700; } svg .column { fill: var(--muted); }
.box rect { fill: #fff; stroke: var(--brand); stroke-width: 1.5; }
.box rect.start { fill: var(--ok-tint); stroke: var(--ok); stroke-width: 2; }
.box.closed rect { fill: var(--bg); stroke: var(--muted); stroke-dasharray: 5 3; } .box.closed text { fill: var(--muted); }
.box.outside rect { stroke: var(--warn); } .box.open.outside rect { fill: var(--warn-tint); }
.arrow { fill: none; stroke: var(--muted); stroke-width: 1.6; stroke-linejoin: round; }
.arrow.done { stroke-dasharray: 5 3; opacity: .6; } .arrow.outside { stroke: var(--warn); } .arrow.cycle { stroke: var(--danger); stroke-width: 2.4; }
";

def issue_line($group):
  (if $group == "start-1" then [] else [.blockers[] | select(.state == "OPEN") | .label] end) as $waits
  | "<li data-group=\"\($group)\" data-issue=\"\(.label | escaped)\"><b>\(.label | escaped)</b> <a href=\"\(.url | escaped)\">\(.title | escaped)</a>"
    + (if $waits == [] then "" else " <span class=\"sub\">기다리는 이슈: \($waits | join(", ") | escaped)</span>" end) + "</li>";

def issue_list: .id as $id | "<ul>\n\([.issues[] | issue_line($id)] | join("\n"))\n</ul>";

def cycle_card:
  if .cycle == [] then "" else
  "<section class=\"card stop\"><h2>막는 관계가 순환한다: \(.cycle | join(", ") | escaped)</h2><p>서로를 기다려 어느 것도 시작할 수 없다. 그림의 빨간 화살표 가운데 하나를 지워야 한다.</p></section>" end;

def epic_waits_card:
  .epic.waits | if . == [] then "" else
  "<section class=\"card stop\"><h2>아직 시작할 수 없다: 에픽이 \(map(.label) | join(", ") | escaped) 를 기다린다</h2><ul>\(map("<li><b>\(.label | escaped)</b> <a href=\"\(.url | escaped)\">\(.title | escaped)</a></li>") | join(""))</ul><p>이것이 끝나면 아래 순서로 시작한다.</p></section>" end;

def why_nothing_starts:
  if all(.nodes[]; .state != "OPEN") then "하위 이슈가 모두 닫혔다."
  elif any(.groups[]; .id == "waiting") then "에픽 밖의 이슈가 끝나야 시작할 수 있다. 무엇을 기다리는지는 아래에 있다."
  else "막는 관계의 순환을 먼저 풀어야 한다." end;

def start_card:
  (if .epic.waits == [] then {class: "card now", title: "지금 시작할 이슈"} else {class: "card", title: "그때 먼저 시작할 이슈"} end) as $card
  | (.groups[] | select(.id == "start-1")
    | "<section class=\"\($card.class)\"><h2>\($card.title) \(.issues | length)개\(if .issues | length > 1 then " · 함께 시작할 수 있다" else "" end)</h2>\(issue_list)</section>")
  // "<section class=\"card\"><h2>지금 시작할 이슈가 없다</h2><p>\(why_nothing_starts)</p></section>";

def later_card:
  [.groups[] | select(.id != "start-1") | "<h3>\(.name)</h3>\n\(issue_list)"]
  | if . == [] then "" else "<section class=\"card\"><h2>그다음 순서</h2>\n\(join("\n"))\n</section>" end;

def box_svg($first):
  (.x + 12) as $x
  | "<a href=\"\(.url | escaped)\"><g class=\"box \(if .state == "OPEN" then "open" else "closed" end)\(if .outside then " outside" else "" end)\" data-issue=\"\(.label | escaped)\">"
    + "<rect\(if .url | IN($first[]) then " class=\"start\"" else "" end) x=\"\(.x)\" y=\"\(.y)\" width=\"240\" height=\"\(.height)\" rx=\"8\"/><text y=\"\(.y + 7)\">"
    + ([.lines[] | "<tspan class=\"\(.class)\" x=\"\($x)\" dy=\"19\">\(.text | escaped)</tspan>"] | join("")) + "</text></g></a>";

def arrow_svg:
  "<path class=\"arrow \(.kind)\" data-from=\"\(.from | escaped)\" data-to=\"\(.to | escaped)\" d=\"\(.path)\" marker-end=\"url(#head-\(.kind))\"/>";

def arrow_heads:
  {waiting: "#6b7385", done: "#6b7385", outside: "#b26a00", cycle: "#c62f2f"} | to_entries
  | map("<marker id=\"head-\(.key)\" viewBox=\"0 0 10 10\" refX=\"9\" refY=\"5\" markerWidth=\"9\" markerHeight=\"9\" markerUnits=\"userSpaceOnUse\" orient=\"auto\"><path fill=\"\(.value)\" d=\"M0 0 L10 5 L0 10 z\"/></marker>")
  | "<defs>\(join(""))</defs>";

def diagram($layout; $first):
  "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"\($layout.width)\" height=\"\($layout.height)\" role=\"img\" aria-label=\"하위 이슈와 막는 관계\">\n\(arrow_heads)\n"
  + ([$layout.columns[] | "<text class=\"column\" x=\"\(.x)\" y=\"24\">\(.name)</text>"]
     + [$layout.arrows[] | arrow_svg] + [$layout.columns[].boxes[] | box_svg($first)] | join("\n")) + "\n</svg>";

# 입력: graph_model 의 출력
def html_page($layout):
  [.groups[] | select(.id == "start-1") | .issues[].url] as $first
  | "<!doctype html>\n<html lang=\"ko\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n<title>이슈 순서 \(.epic.label)</title>\n<style>\(style)</style>\n</head>\n<body>\n"
  + "<h1>이슈 순서</h1>\n<p class=\"sub\"><a href=\"\(.epic.url | escaped)\">\(.epic.label)</a> \(.epic.title | escaped)</p>\n"
  + "\(cycle_card)\n\(epic_waits_card)\n\(start_card)\n"
  + "<section class=\"card\"><h2>앞뒤 관계</h2>\n<p class=\"sub\">왼쪽 열부터 차례로 시작한다. 화살표는 먼저 끝나야 하는 이슈에서 기다리는 이슈로 간다. 점선은 이미 닫힌 이슈다.</p>\n<div class=\"diagram\">\(diagram($layout; $first))</div></section>\n"
  + "\(later_card)\n</body>\n</html>";
