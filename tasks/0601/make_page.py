"""Study 0601 – writes the pick page tasks/0601_page/index.html (one file, pictures inside).

    python3 tasks/0601/make_page.py <folder with the pictures>

The pictures are real-app screenshots made by the study's harness (drive.py + p4.py) – they are not in the
repository as files, only inside the page. The big-model numbers are read from tasks/0601/big_*.json."""
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = sys.argv[1]
OUT = os.path.join(os.path.dirname(HERE), "0601_page", "index.html")


def img(name, alt):
    path = os.path.join(IMG, name)
    kind = "png" if name.endswith(".png") else "jpeg"
    data = base64.b64encode(open(path, "rb").read()).decode()
    return '<img alt="%s" src="data:image/%s;base64,%s">' % (alt, kind, data)


def big(name):
    p = os.path.join(HERE, "big_%s.json" % name)
    return json.load(open(p)) if os.path.exists(p) else None


def big_rows():
    rows = []
    for key, label in (("stress", "Stress model"), ("ship25k", "Ship, 25,000 parts"), ("ship100k", "Ship, 100,000 parts")):
        d = big(key)
        if d is None:
            rows.append("<tr><td>%s</td><td colspan=6>not measured (see the report)</td></tr>" % label)
            continue
        drops = d["drop_ms__write_then_update"]
        own = max(x[0] for x in drops)
        upd = sorted(x[1] for x in drops)[len(drops) // 2]
        grow = d["build_s_by_number_of_keys"]
        rows.append(
            "<tr><td>%s</td><td class=n>%s</td><td class=n>%.1f ms</td><td class=n>%.2f s</td><td class=n>%.1f–%.1f s</td>"
            "<td class=n>%.1f–%.1f s</td><td class=n>%.0f ms</td><td class=n>%.0f ms</td></tr>" % (
                label, format(d["objects"], ","), own, upd / 1000.0,
                min(d["build_first_s"], d["build_again_s"], d["build_after_one_more_drop_s"]),
                max(d["build_first_s"], d["build_again_s"], d["build_after_one_more_drop_s"]),
                min(grow.values()), max(grow.values()), d["scrub_built_ms"], d["scrub_without_build_ms"]))
    return "\n".join(rows)


PICKS = [
    ("1", "How do things get onto the time line?", "Today: Add step ▾, pick the kind, pick the thing, type the times.", [
        ("A", "Both: a button first, the drag on top", True,
         "Every thing gets <b>Add at the playhead</b> (one click) and the time line gets a right-click <b>Add here ▸</b>. "
         "That is built first – it works in every window and at 200 % scale. Then the same list can be <b>dragged</b> "
         "onto the time line, with a ghost bar that shows the length before you let go."),
        ("B", "Only the button and the right-click menu", False, "No drag. The least work, no risk – but you do not see the bar before it is there."),
        ("C", "Only the drag", False, "Does not work at 200 % UI scale (no bars to aim at) and not from the function windows yet."),
    ]),
    ("2", "Where is the list you take things from?", "", [
        ("A", "One list in the left panel: “Add to the animation”", True,
         "Poses, cameras, exploded views, lead motions and their stops, weather, the selected part – all kinds in one "
         "list with a search box, right above the time line's left end (the shortest way for the mouse). "
         "The lists where you <i>make</i> the things stay where they are."),
        ("B", "On every existing list", False, "A grip on each row of Poses (4 Motion), Cameras (5 Scene), … You drag from where the thing lives – but they are in four places, and a long way from the time line."),
        ("C", "A drop-down in the time line's header", False, "“Add ▾” right at the bars; you drag out of the open drop-down (tried, works). Small, and it covers part of the view while open."),
    ]),
    ("3", "What does the place of a drop mean?", "A pose is a state you <i>arrive</i> at. A G-code program is something that <i>starts</i>.", [
        ("A", "States arrive at the drop, things that play start at the drop", True,
         "Pose, camera, exploded view at a %, a lead motion's stop, weather: you drop them where they must be "
         "<b>reached</b>. A whole lead motion, a G-code program, an assembly sequence, a picture card: where they "
         "<b>start</b>. The ghost bar shows which (it grows to the left for a state, to the right for a thing that plays)."),
        ("B", "Everything starts at the drop", False, "As steps are added today. A pose dropped at 6 s is reached at 8 s – “pose to pose” then needs sums in the head again."),
    ]),
    ("4", "Two poses dropped after each other – how long is the move between them?", "", [
        ("A", "The move fills the gap", True, "Lifted at 3 s, Reached at 6 s: it moves from 3 s to 6 s. Drop them closer and it moves faster. This is “from one pose to the next and it plays”."),
        ("B", "Its own time, right before the key", False, "The move takes 2 s and ends at the drop; before that the pose before is held."),
        ("C", "Real speed, held before", False, "As long as the slowest joint needs at its real speed (pick 8). The most true to the machine – needs the speeds set per joint first."),
    ]),
    ("5", "Snapping while you drag", "", [
        ("A", "Half seconds, bar ends and the playhead; Shift = free", True, "Tried in the prototype (half seconds, Shift)."),
        ("B", "Whole frames only", False, "Exact, but two keys rarely end up on the same moment."),
    ]),
    ("6", "A drop on a key that is already there", "", [
        ("A", "That key takes the new state", True, "Drop “Reached” on the key “Lifted”: it is now Reached, nothing else moves. One Ctrl+Z puts it back."),
        ("B", "It goes in beside it", False, "A second key half a second later."),
    ]),
    ("7", "Dragging a key along the time line", "", [
        ("A", "It stops at its neighbours", True, "The move before it gets longer or shorter, the move after it starts where it now ends. Nothing else shifts."),
        ("B", "It pushes everything after it", False, "Later keys keep their distance (the film gets longer or shorter)."),
        ("C", "It may pass a neighbour", False, "The two swap places."),
    ]),
    ("8", "Real speed", "Joints store no speed today.", [
        ("A", "Build it: a speed per joint, moves that take as long as the machine needs", True,
         "A new setting on each joint (°/s or mm/s; 20 °/s and 250 mm/s until you set it). A move can then last “at "
         "real speed”, and a bar that is squeezed says “faster than real”. Prototype on the crane: boom 0.5 rad at "
         "20 °/s = 1.4 s; with 0.5 s free it said “needs 1.4 s at real speed, only 0.5 s free”."),
        ("B", "Only the warning", False, "The speeds are set, bars say “faster than real”, but lengths stay as you make them."),
        ("C", "Not now", False, ""),
    ]),
    ("9", "A fifth kind of motion: “Machine”", "Smooth's top speed is 1.5 × its average and it never runs steady. A servo axis ramps up, runs at one speed and ramps down.", [
        ("A", "Add it, and new joint moves start with it", True, "Existing steps keep their motion. (Numbers worked out from the curves, not measured: Smooth 1.50 ×, Machine with 15 % ramps 1.18 ×.)"),
        ("B", "Add it, Smooth stays the start value", False, ""),
        ("C", "No", False, ""),
    ]),
    ("10", "From the function windows (Exploded views, Cameras, the lead motion's edit window)", "Measured: a drag out of a second window works only when it is made the right way; 0600's fault is the wrong way.", [
        ("A", "A button “Add at the playhead” there now; the drag later", True, "The drag out of those windows comes after 0600's fix is proven on your PC (two monitors, other scale: only your PC can show it)."),
        ("B", "The drag from those windows right away", False, "Worked on the web machine (one screen). Not checked on Windows."),
    ]),
    ("11", "More room on the time line", "Today 98 px: two named rows + one. At 200 % UI scale: no bars at all.", [
        ("A", "A “More rows” button in the time line's header", True, "98 ↔ about 280 px, one row per track (motion, camera, each exploded view …). Tried: 1.2 s, no crash. Remembered per user."),
        ("B", "It grows by itself while you drag", False, "Nothing to press – but the 3D view jumps while you aim."),
        ("C", "Leave it", False, ""),
    ]),
    ("12", "A saved scene dropped on the time line", "A saved scene holds a pose, a camera, an exploded view, what is shown, a look.", [
        ("A", "Its states arrive together", True, "Pose, camera, exploded view and visibility become keys at that moment; the look and the surroundings <b>switch</b> there (materials cannot blend). One Ctrl+Z takes it all back."),
        ("B", "Not now", False, ""),
    ]),
    ("13", "The order of building", "Seven pieces – table below.", [
        ("A", "As ranked: the rules first, then the button, the bars, the drag, real speed, more rows, more kinds", True, "The first two pieces already give “pose to pose” in one release."),
        ("B", "The drag first", False, "The most visible part first; the button and the menu after it."),
    ]),
]


def picks_html():
    out = []
    for num, title, intro, opts in PICKS:
        out.append('<section class="choice" id="pick-%s"><h3>%s · %s</h3>' % (num, num, title))
        if intro:
            out.append('<p class="intro">%s</p>' % intro)
        extra = EXTRA.get(num, "")
        if extra:
            out.append(extra)
        for letter, text, star, more in opts:
            out.append(
                '<div class="opt"><label><input type="radio" name="q%s" id="q%s%s" value="%s"%s> %s%s — %s</label>%s</div>' % (
                    num, num, letter, letter, " checked" if star else "", letter,
                    ' <span class="star">★</span>' if star else "", text, "<p>%s</p>" % more if more else ""))
        out.append("</section>")
    return "\n".join(out)


SVG_STATES = """
<svg viewBox="0 0 1000 250" role="img" aria-label="The same film drawn as moves and as states" class="draw">
 <style>.t{font:13px Arial,sans-serif;fill:#ddd}.s{font:12px Arial,sans-serif;fill:#9a9a9a}.h{font:bold 13px Arial,sans-serif;fill:#fff}</style>
 <rect width="1000" height="250" fill="#2b2b2b" rx="6"/>
 <text x="14" y="24" class="h">Moves (today's bars)</text>
 <g transform="translate(120,0)">
  <rect x="0" y="36" width="240" height="20" fill="#4a8a3a" rx="3"/><text x="6" y="51" class="t">To pose Lifted</text>
  <rect x="240" y="36" width="240" height="20" fill="#5a5a5a" rx="3"/><text x="246" y="51" class="t">To pose Reached</text>
  <rect x="560" y="36" width="160" height="20" fill="#5a5a5a" rx="3"/><text x="566" y="51" class="t">To pose Home</text>
  <text x="486" y="51" class="s">(hold)</text>
  <rect x="0" y="62" width="480" height="20" fill="#5a5a5a" rx="3"/><text x="6" y="77" class="t">Camera to 3/4 hero, high</text>
 </g>
 <text x="14" y="51" class="s">motion</text><text x="14" y="77" class="s">camera</text>
 <text x="14" y="140" class="h">States (the same steps, drawn as what is reached)</text>
 <g transform="translate(120,0)">
  <path d="M0 162 L240 162" stroke="#777" stroke-width="2" stroke-dasharray="5 4"/>
  <path d="M240 162 L480 162" stroke="#777" stroke-width="2" stroke-dasharray="5 4"/>
  <rect x="480" y="152" width="80" height="20" fill="#39608f" rx="3"/>
  <path d="M560 162 L720 162" stroke="#777" stroke-width="2" stroke-dasharray="5 4"/>
  <rect x="720" y="152" width="100" height="20" fill="#39608f" rx="3"/>
  <g fill="#fff"><path d="M240 152 l9 10 -9 10 -9 -10z"/><path d="M480 152 l9 10 -9 10 -9 -10z"/><path d="M720 152 l9 10 -9 10 -9 -10z"/><path d="M0 152 l9 10 -9 10 -9 -10z"/></g>
  <text x="252" y="146" class="t">Lifted</text><text x="492" y="146" class="t">Reached</text><text x="732" y="146" class="t">Home</text><text x="12" y="182" class="s">CAD position</text>
  <path d="M0 196 L480 196" stroke="#777" stroke-width="2" stroke-dasharray="5 4"/>
  <rect x="480" y="186" width="340" height="20" fill="#39608f" rx="3"/>
  <g fill="#fff"><path d="M0 186 l9 10 -9 10 -9 -10z"/><path d="M480 186 l9 10 -9 10 -9 -10z"/></g>
  <text x="12" y="222" class="s">Iso front-right (cut)</text><text x="492" y="222" class="t">3/4 hero, high</text>
  <g class="s"><text x="-4" y="240">0 s</text><text x="232" y="240">3 s</text><text x="472" y="240">6 s</text><text x="552" y="240">7 s</text><text x="712" y="240">9 s</text></g>
 </g>
 <text x="14" y="166" class="s">motion</text><text x="14" y="200" class="s">camera</text>
</svg>"""

SVG_EASE = """
<svg viewBox="0 0 1000 230" role="img" aria-label="Speed over a move: Smooth against Machine" class="draw">
 <style>.lt{font:13px Arial,sans-serif;fill:#1c2430}.ls{font:12px Arial,sans-serif;fill:#4a5566}</style>
 <rect width="1000" height="230" fill="#f3f5f9" rx="6"/>
 <text x="20" y="24" class="lt">Speed during one move (same distance, same time). 1.0 = the average speed.</text>
 <g transform="translate(70,40)">
  <path d="M0 160 H860" stroke="#9aa3b2"/><path d="M0 160 V0" stroke="#9aa3b2"/>
  <path d="M0 53.3 H860" stroke="#c5ccd8" stroke-dasharray="4 4"/><text x="-52" y="57" class="ls">1.0 ×</text>
  <path d="M0 0 H860" stroke="#c5ccd8" stroke-dasharray="4 4"/><text x="-52" y="4" class="ls">1.5 ×</text>
  <text x="-52" y="164" class="ls">0</text>
  <path d="M0 160 C143 53, 287 0, 430 0 C573 0, 717 53, 860 160" fill="none" stroke="#b06f00" stroke-width="3"/>
  <path d="M0 160 L129 34.5 L731 34.5 L860 160" fill="none" stroke="#2a6fb0" stroke-width="3"/>
  <text x="330" y="-8" class="lt" style="fill:#8a5600">Smooth: top 1.50 ×, never steady</text>
  <text x="300" y="52" class="lt">Machine: ramps 15 %, runs steady at 1.18 ×</text>
  <text x="0" y="178" class="ls">start</text><text x="832" y="178" class="ls">end</text>
 </g>
</svg>"""

SVG_GHOST = """
<svg viewBox="0 0 1000 150" role="img" aria-label="Ghost bars: a state grows to the left, a thing that plays to the right" class="draw">
 <style>.t{font:13px Arial,sans-serif;fill:#ddd}.s{font:12px Arial,sans-serif;fill:#9a9a9a}</style>
 <rect width="1000" height="150" fill="#2b2b2b" rx="6"/>
 <rect x="40" y="30" width="260" height="20" fill="#5a5a5a" rx="3"/><text x="46" y="45" class="t">To pose Lifted</text>
 <rect x="300" y="30" width="200" height="20" fill="#59b159" opacity=".5" rx="3"/>
 <path d="M500 14 V70" stroke="#fff"/><path d="M500 30 l9 10 -9 10 -9 -10z" fill="#fff"/>
 <text x="514" y="45" class="t">Reached at 6.0 s · the move takes 2.5 s</text>
 <text x="40" y="20" class="s">A state: the ghost reaches back to the state before – you drop where it must be reached</text>
 <rect x="500" y="100" width="300" height="20" fill="#59b159" opacity=".5" rx="3"/>
 <path d="M500 84 V140" stroke="#fff"/>
 <text x="506" y="115" class="t">Run G-code “bracket.nc” from 6.0 s · 3.8 s</text>
 <text x="40" y="92" class="s">A thing that plays: the ghost runs forward for its own length – you drop where it starts</text>
</svg>"""

MOCK_LIST = """
<div class="mock"><div class="win">
 <div class="ttl"><b>Add to the animation</b><span>⌕</span></div>
 <div class="grp">Poses</div>
 <div class="row"><span>⠿</span> CAD position <span class="s">＋</span></div>
 <div class="row on"><span>⠿</span> Lifted <span class="s">＋</span></div>
 <div class="row"><span>⠿</span> Reached <span class="s">＋</span></div>
 <div class="grp">Cameras</div>
 <div class="row"><span>⠿</span> Iso front-right <span class="s">＋</span></div>
 <div class="row"><span>⠿</span> 3/4 hero, high <span class="s">＋</span></div>
 <div class="grp">Exploded views</div>
 <div class="row"><span>⠿</span> Trolley apart <span class="s">100 % ▾ ＋</span></div>
 <div class="grp">Lead motions</div>
 <div class="row"><span>⠿</span> Lift <span class="s">whole ▾ ＋</span></div>
 <div class="row sub"><span>⠿</span> stop “Half way” <span class="s">＋</span></div>
 <div class="grp">Weather · The selected part · Pictures</div>
 <div class="hint">⠿ drag onto the time line · ＋ adds at the playhead</div>
</div>
<div class="say"><b>Mock-up of pick 2 A</b> (drawn, not the app). One list for every kind, in the left panel right above
the time line. The lists where you make poses, cameras and views stay where they are; this one only puts them in the film.
In the Client view the list is not there.</div></div>"""

EXTRA = {
    "1": '<div class="grid2"><figure>%(rmb)s<figcaption>Real app, prototype: Blender\'s own right-click menu on the time line takes an entry “Add here ▸”. Outside “Show all of Blender” its own entries (Copy, Keyframe Type …) would be taken out.</figcaption></figure>'
         '<figure>%(today)s<figcaption>Today, real app: the step list in 6 Animation. Each step: Add step ▾, the kind, the pose, Starts, Lasts.</figcaption></figure></div>',
    "2": MOCK_LIST + '<div class="grid2"><figure>%(list)s<figcaption>Real app, prototype: the list in the left panel while “Lifted” is dragged (its grip shows an arrow).</figcaption></figure>'
         '<figure>%(pop)s<figcaption>Real app, prototype of C: a drop-down with grips; a drag out of it was dropped on the time line.</figcaption></figure></div>',
    "3": SVG_GHOST,
    "4": SVG_STATES + '<p class="intro">The lower half is a drawing of how the same steps could be shown as states (rank 10 in the list below) – the data is the same.</p>',
    "9": SVG_EASE,
    "10": '<figure>%(two)s<figcaption>Real app, prototype: a drag started in a second window (right) and dropped on the main window\'s time line – no mouse grab; the handler sits in the window that was pressed.</figcaption></figure>',
    "11": '<figure>%(rows)s<figcaption>Real app, prototype: the time line made taller by script (281 px) – the bars the app already draws get a row each.</figcaption></figure>'
          '<figure>%(s200)s<figcaption>Real app at 200 % UI scale: the time line is 39 px, ruler only. The app says “Drag the time line\'s top edge up to see all 6 steps”.</figcaption></figure>',
}

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>0601 – Drag onto the time line</title>
<meta name="claude:search" content="A study pick page for a 3D render and animation app: dragging poses, cameras and exploded views from a list onto the time line, pose to pose animation as key states, and a ranked list of animation improvements. Real screenshots of a working prototype on a small invented crane, drawings of the proposed views, measured numbers, and thirteen choices with a recommended answer and a bar that copies the picks as one line.">
<style>
/* VOICE: a calm study sheet – findings first, then the choices
   IDEA: the app's dark time line beside plain white explanation
   COLOUR and TYPE: white page, the app's dark grey for mock-ups, its green, an amber star; system sans
   LAYOUT: one column up to 1120 px; grids stack on a phone */
:root{color-scheme:light;--ink:#1c2430;--soft:#3d4757;--line:#d6dbe4;--wash:#f3f5f9;--star:#b06f00;--green:#4a8a3a}
html,body{background:#fff;color:var(--ink)}
*{box-sizing:border-box;min-width:0}
body{font-family:"IBM Plex Sans",Arial,sans-serif;max-width:1120px;margin:0 auto;padding:24px 24px 170px;line-height:1.5;overflow-x:clip}
h1{font-size:30px;line-height:1.1;margin:0 0 6px;text-wrap:balance}h2{margin-top:38px;font-size:21px;border-bottom:2px solid #e3e7ee;padding-bottom:4px;text-wrap:balance}
h3{font-size:17px}
.lead{color:var(--soft);max-width:820px}
img{max-width:100%%;height:auto;display:block;border-radius:4px;background:#222}
figure{margin:10px 0}figcaption{font-size:13px;color:#4a5566;margin:4px 0 12px}
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:start}
.choice{border:1px solid var(--line);border-radius:6px;padding:12px 16px;margin:14px 0}
.choice h3{margin:0 0 6px}.opt{margin:8px 0 8px 4px}.opt label{font-weight:600;cursor:pointer}
.opt p{margin:2px 0 0 26px;font-size:14px;color:var(--soft)}.intro{font-size:14px;color:var(--soft);margin:0 0 6px}
.star{color:var(--star)}
input[type=radio]{width:18px;height:18px;vertical-align:-3px}
input:focus-visible,button:focus-visible{outline:3px solid #2a6fb0;outline-offset:2px}
#bar{position:fixed;left:0;right:0;bottom:0;background:#1c2430;color:#fff;padding:10px 20px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;z-index:5}
#out{flex:1 1 300px;background:#2c3646;color:#fff;padding:6px 10px;border-radius:4px;font:13px/1.4 monospace;overflow-x:auto;white-space:nowrap;user-select:all}
#note{flex:1 1 200px;max-width:340px;padding:7px;font-size:16px;background:#fff;color:#1c2430;border:0;border-radius:4px}
#copy{padding:9px 18px;font-weight:600;font-size:15px;cursor:pointer;background:#fff;color:#1c2430;border:0;border-radius:4px}
#copied{color:#9fe0b3;font-size:13px;min-width:60px}
table{border-collapse:collapse;font-size:14px;margin:8px 0}td,th{border:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}
th{background:var(--wash)}td.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.scroll{overflow-x:auto}
.short li{margin:4px 0}
.draw{width:100%%;height:auto;display:block;margin:8px 0;border-radius:6px}
.mock{display:flex;gap:14px;flex-wrap:wrap;background:#1d1d1d;border-radius:8px;padding:10px;margin:8px 0}
.win{flex:0 1 300px;background:#2b2b2b;color:#ddd;font:13px/1.35 Arial,sans-serif;border-radius:6px;padding:8px;border:1px solid #444}
.win .ttl{display:flex;justify-content:space-between;color:#eee;padding:2px 2px 6px}
.win .grp{color:#aaa;font-size:12px;margin:8px 2px 3px}
.row{display:flex;gap:8px;align-items:center;background:#545454;border-radius:3px;margin:2px 0;padding:5px 8px;color:#eee;min-height:28px}
.row.on{background:var(--green)}.row .s{margin-left:auto;color:#ddd;font-size:12px;white-space:nowrap}.row.sub{margin-left:18px;background:#4a4a4a}
.hint{color:#9a9a9a;font-size:12px;margin:6px 2px 2px}
.say{flex:1 1 300px;color:#ddd;font-size:14px;align-self:center}
.where{font-size:13px;color:#4a5566}
@media (max-width:700px){body{padding:14px 12px 200px}h1{font-size:25px}.grid2{grid-template-columns:minmax(0,1fr)}.win{flex-basis:100%%}}
</style>
</head>
<body>
<h1>0601 – Drag things onto the time line</h1>
<p class="lead">Take a pose, a camera or an exploded view from a list, drop it on the time line, drop the next one later –
and it plays from one to the next. This page shows what was tried in the real app on the invented test crane, what it
would look like, and 13 choices. ★ = recommended; the bar at the bottom copies your picks. Nothing here is in the app yet.</p>
<p class="where">Numbers: measured on the web machine (4 cores, no graphics card) unless a line says “worked out” or
“expected”. Pictures marked “real app” are the real app with a prototype on top; “drawing” and “mock-up” are drawn.</p>

<h2>In short</h2>
<ul class="short">
<li><b>Pose to pose works with the steps the app already has.</b> A dropped pose becomes an ordinary “Go to pose” step
that <i>ends</i> where you dropped it. Nothing new is saved, nothing saved changes its meaning, old projects are untouched.
Tried in the real app: four poses and two cameras dragged onto the time line, Build – the joints stood exactly on each
pose at its time.</li>
<li><b>A real press-and-drag from a list onto the time line works and is safe</b> – the mouse is never held, Esc and a
right-click end it, every other button keeps working. One Ctrl+Z takes back one drop.</li>
<li><b>Why the Exploded views drag trapped your mouse (0600), measured:</b> a drag that is handed to <i>another</i>
window gets no mouse events at all while the button is down. Kept in the window you pressed, a drag from a second
window onto the main time line worked.</li>
<li><b>Today</b> the three test films took 60, 67 and 37 actions; putting the ready things into the film and timing them
is 33, 31 and 11 of those – that is the part a drop replaces (about 8 for the crane film, nothing typed: expected,
not walked).</li>
<li><b>At 200 % UI scale the time line shows no bars</b> (39 px). So the button “Add at the playhead” is built first,
and the time line gets a “More rows” button.</li>
<li><b>After a Build the time line ends exactly where the film ends</b> – four of my first six drops had no place to
land. A drop needs room after the last step.</li>
</ul>

<h2>What it looks like – real app, prototype</h2>
<figure>%(ghost)s<figcaption>Real app (test crane, 2560 × 1440): “Lifted” dragged from the list on the left onto the
time line. The green ghost bar runs from the last state (Home at 10 s) to the mouse: “Lifted at 11.5 s · the move takes
1.5 s”. The bars already on the time line were made the same way: Lifted at 3 s, Reached at 6 s, Low reach at 8 s
(dropped between two others), Home at 10 s, and two cameras.</figcaption></figure>
<figure>%(strip)s<figcaption>The time line of that picture at full size.</figcaption></figure>

<h2>Today, counted</h2>
<div class="scroll"><table>
<tr><th></th><th>Crane film</th><th>Mill film</th><th>Lead-motion film</th></tr>
<tr><td>Actions in total (clicks, typed fields, list picks)</td><td class=n>60</td><td class=n>67</td><td class=n>37</td></tr>
<tr><td>… of those: putting the things in the film and timing them</td><td class=n>33</td><td class=n>31</td><td class=n>11</td></tr>
<tr><td>… typed fields while timing</td><td class=n>8</td><td class=n>9</td><td class=n>2</td></tr>
<tr><td>Time (an estimate from a keystroke model, not a person)</td><td class=n>172 s</td><td class=n>205 s</td><td class=n>108 s</td></tr>
</table></div>
<p class="intro">Where a new user gets lost today: the camera “moved” from a camera to itself and Build said nothing ·
a hold is a sum in your head (read 12–17 s, add 3, type 20) · every step comes 2 s long · the things of one film live in
four places (4 Motion, 5 Scene &amp; Render, the top bar, 6 Animation).</p>

<h2>Your picks</h2>
%(picks)s

<h2>What would make the animations better – ranked</h2>
<div class="scroll"><table>
<tr><th>#</th><th>What</th><th>Why</th><th>Number or picture</th></tr>
<tr><td>1</td><td><b>Pose to pose</b> (picks 3, 4, 6, 7)</td><td>the film is made from things you already saved</td><td>6 drags → a built 10 s film; joints on the poses exactly; drop 1 ms + Build 20–38 ms on the crane</td></tr>
<tr><td>2</td><td><b>Add at the playhead / Add here ▸</b> (pick 1)</td><td>one click instead of 3–5 actions and a typed time</td><td>works at 200 % and in every window</td></tr>
<tr><td>3</td><td><b>Drag with a ghost bar</b> (picks 1, 2, 5)</td><td>you see the length before you let go</td><td>0.06–0.08 ms of our own per mouse move</td></tr>
<tr><td>4</td><td><b>Real speed</b> (pick 8)</td><td>right-looking films without typing seconds</td><td>crane boom: 1.4 s for 0.5 rad at 20 °/s (worked out by the prototype)</td></tr>
<tr><td>5</td><td><b>“Machine” motion</b> (pick 9)</td><td>axes that run steady instead of swinging</td><td>top speed 1.18 × instead of 1.50 × (worked out)</td></tr>
<tr><td>6</td><td><b>Room after the end + scrolling at the edge</b></td><td>“after the last step” is the most common drop</td><td>measured: the view ends 1.7 frames after the film</td></tr>
<tr><td>7</td><td><b>More rows</b> (pick 11)</td><td>no bars at 200 %; 3 rows at 100 %</td><td>98 → 281 px in 1.2 s</td></tr>
<tr><td>8</td><td><b>Ctrl + drag a key = the same state again later</b></td><td>“and back to the start” in one drag</td><td>–</td></tr>
<tr><td>9</td><td><b>A saved scene = its states together</b> (pick 12)</td><td>“the next shot” in one drop</td><td>3–4 drops in one</td></tr>
<tr><td>10</td><td><b>Bars drawn as states</b> (a switch Moves / States)</td><td>you read “Lifted … Reached … Home”; holds show</td><td>drawing under pick 4</td></tr>
<tr><td>11</td><td><b>See a state when you point at its bar</b></td><td>“which pose was that?” without a Build</td><td>only under 20,000 objects (table below, last column)</td></tr>
<tr><td>12</td><td><b>Cut on the action</b></td><td>a camera dropped on a pose's moment offers a cut there</td><td>–</td></tr>
</table></div>

<h2>Big models</h2>
<p class="intro">Blender without a window on the web machine; invented models (the stress model; the ship test models of
study 0465). Two joints moving 216 and 262–283 parts, poses dropped as key states. Your PC will be faster – these show
what grows with the model.</p>
<div class="scroll"><table>
<tr><th>Model</th><th>Objects</th><th>The drop itself</th><th>Blender's update after it</th><th>Build (3–4 keys)</th><th>Build with 1 / 2 / 4 / 8 keys</th><th>Playhead move, built film</th><th>Playhead move with no Build (prototype)</th></tr>
%(bigrows)s
</table></div>
<ul class="short">
<li><b>The drop is not what you wait for</b> – it is Blender's own update of the scene after any typed field (the same
as typing a step's Start today), and the Build.</li>
<li><b>A Build costs about the same for 1 key as for 8</b> – so “Build only what the drop changed” would save little;
the cost is Blender's own passes over the model.</li>
<li><b>Showing a state without a Build is slower than a playhead move on the built film</b> – so the app keeps building
by itself under 20,000 objects (as the bars do today) and shows “Out of date – Build again” above that.</li>
</ul>

<h2>The pieces to build</h2>
<div class="scroll"><table>
<tr><th>#</th><th>Piece</th><th>What you get</th><th>Waits for</th></tr>
<tr><td>K1</td><td>The rules (no buttons yet)</td><td>drop, move and remove a key state, written and tested on the crane's numbers</td><td>nothing – can start</td></tr>
<tr><td>D1</td><td>Add at the playhead + Add here ▸</td><td>the list in the left panel, one click per thing; <b>pose to pose works from here on</b></td><td>K1</td></tr>
<tr><td>K2</td><td>Keys on the bars</td><td>drag a key, drop on a key, Ctrl + drag, remove; the Moves / States switch</td><td>K1</td></tr>
<tr><td>D2</td><td>The drag with the ghost bar</td><td>the picture at the top of this page, for real; an independent review</td><td>D1, K2, 0600 merged</td></tr>
<tr><td>K3</td><td>Real speed + Machine motion</td><td>picks 8 and 9 (new settings: only additions)</td><td>K1</td></tr>
<tr><td>D3</td><td>More rows</td><td>pick 11</td><td>D2</td></tr>
<tr><td>D4</td><td>More kinds</td><td>saved scene, visibility set, a label on a bar, picture cards and music as rows</td><td>K1, the step-kinds registry (0585g)</td></tr>
</table></div>
<p class="intro">The Cameras window (0580), the lead motion's edit window (0572c) and the Exploded views window each get
the button “Add at the playhead” through K1 – one line in their briefs. Screens (0579d) and Drive (0598) add themselves
as droppable when they are built.</p>

<h2>What only your PC can show</h2>
<p class="intro">Nothing to test now – there is no build. When the drag (D2) comes it brings a PC-check line and three
things for you to try by hand: a drag that leaves the Blender window, a drag on a second monitor with another scale,
and a pen or touch screen if you use one.</p>

<div id="bar"><div id="out"></div><input id="note" type="text" placeholder="A note for the lead (optional)" aria-label="A note for the lead">
<button id="copy" type="button">Copy</button><span id="copied" role="status"></span></div>
<script>
(function(){
 var qs=%(qs)s;
 function line(){
  var p=qs.map(function(q){var r=document.querySelector('input[name="q'+q+'"]:checked');return q+(r?r.value:'?');}).join(' ');
  var n=document.getElementById('note').value.trim();
  return '0601 pick: '+p+(n?' | '+n:'');
 }
 function show(){document.getElementById('out').textContent=line();}
 document.addEventListener('change',show);document.getElementById('note').addEventListener('input',show);
 document.getElementById('copy').addEventListener('click',function(){
  var t=line(),done=function(){document.getElementById('copied').textContent='Copied';setTimeout(function(){document.getElementById('copied').textContent='';},1500);};
  try{navigator.clipboard.writeText(t).then(done,function(){sel();});}catch(e){sel();}
  function sel(){var r=document.createRange();r.selectNodeContents(document.getElementById('out'));var s=getSelection();s.removeAllRanges();s.addRange(r);document.getElementById('copied').textContent='Select + Ctrl+C';}
 });
 show();
})();
</script>
</body>
</html>
"""

pics = {
    "ghost": img("ghost.jpg", "The real app: a pose dragged from the left panel onto the time line, with a green ghost bar"),
    "strip": img("ghost_strip.jpg", "The time line with the bars made by drops and the ghost bar"),
    "list": img("ghost_list.jpg", "The prototype's list of poses and cameras in the left panel"),
    "today": img("today_panel.jpg", "Today's step list in 6 Animation"),
    "rows": img("rows.jpg", "A taller time line with a row per bar"),
    "s200": img("s200.jpg", "The time line at 200 percent UI scale: only the ruler"),
    "rmb": img("rmb.jpg", "Blender's right-click menu on the time line with an entry Add here"),
    "pop": img("popover.jpg", "A drop-down with grips"),
    "two": img("two_windows.jpg", "A drag from a second window onto the main time line"),
}
for k in list(EXTRA):
    for name, tag in pics.items():
        EXTRA[k] = EXTRA[k].replace("%(" + name + ")s", tag)
html = PAGE.replace("%%", "%")
for name, value in dict(pics, picks=picks_html(), bigrows=big_rows(), qs=json.dumps([p[0] for p in PICKS])).items():
    html = html.replace("%(" + name + ")s", value)
assert "%(" not in html.split("<script>")[0].replace("base64", ""), "a token was left in the page"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(html)
print(OUT, round(len(html) / 1e6, 2), "MB")
