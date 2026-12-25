"""The page on which the owner looks at what goes in and on a van (task 0887f): every choice as a picture, ten whole vans by day and at dusk.

    ~/venv/bin/python tools/van_fit_page.py jobs jobs.json [a-part-of-a-name …]        (what to draw; then tools/van_fit_sheet.py --jobs jobs.json --part 0/3 …)
    ~/venv/bin/python tools/van_fit_page.py page                                       (tasks/0887_page/f/index.html from the pictures that are there; a file name behind it: as one file, too)
"""
from __future__ import annotations

import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
OUT = os.path.join(ROOT, "tasks", "0887_page", "f")
e = html.escape
OPEN = ["rear"]


def T(name, said, field, thing, shot, dusk=False, **kw):
    """A tile: one thing on the van. ``field`` "" = ``thing`` is a whole set."""
    return {"name": name, "said": said, "set": thing if not field else {field: thing if isinstance(thing, list) else [thing]}, "shot": shot, "both": dusk, **kw}


BLUE = "RAL 5010"                                                   # a lamp that is not lit is hard to see on white


def th(i, **own):
    return [i, own] if own else i


FRONT = [
    T("bar_low", "Low tube, polished", "at_front", "bar_low", "front"), T("bar_low_two", "Low tube, black, two lamps", "at_front", [th("bar_low", finish="black", lamps="two")], "front"),
    T("bar_none", "Tube before the grille, polished", "at_front", [th("bar", lamps="none")], "front"), T("bar_two", "… with two lamps", "at_front", [th("bar", lamps="two")], "front"),
    T("bar_four", "… with four lamps", "at_front", [th("bar", lamps="four")], "front"), T("bar_black", "… black, four LED lamps", "at_front", [th("bar", lamps="four", finish="black", shape="led")], "front"),
    T("bar_body", "… in the body's colour", "at_front", [th("bar", lamps="two", finish="body")], "front", colour="RAL 3000"), T("guard", "Full guard with winch, black, two lamps", "", {"drive": "four", "at_front": ["guard"]}, "front"),
    T("guard_led", "Full guard, four LED lamps", "", {"drive": "four", "at_front": [th("guard", lamps="four", shape="led")]}, "front"), T("guard_body", "Full guard, body colour, no lamps", "", {"drive": "four", "at_front": [th("guard", lamps="none", finish="body")]}, "front", colour="RAL 3000"),
]
LIGHTS = [
    T("lb_led", "Light bar, one long LED", "on_roof", "light_bar", "roof_front", True, state="HIGH"), T("lb_round", "Light bar, four round lamps", "on_roof", [th("light_bar", style="round")], "roof_front", True, state="HIGH"),
    T("spots", "Driving lamps in the grille", "at_front", "spots", "front", True, state="HIGH"), T("bar_lit", "Four lamps on the front bar", "at_front", [th("bar", lamps="four")], "front", True, state="HIGH"),
    T("beacon", "Beacon, dome", "on_roof", "beacon", "roof_front", True), T("beacon_low", "Two flat LED beacons", "on_roof", [th("beacon", style="low", count="two")], "roof_front", True),
    T("amber", "Long amber bar", "on_roof", "amber_bar", "roof_front", True), T("amber_rear", "Long amber bar at the rear", "on_roof", "amber_bar_rear", "roof_rear", True),
    T("flash_front", "Flashing lamps in the grille", "at_front", "flash_front", "front", True), T("flash_rear", "Flashing lamps at the rear", "at_rear", "flash_rear", "rear", True),
    T("mark_white", "Marker lamps on the roof, two white", "on_roof", "markers", "roof_front", True, state="DRIVING"), T("mark_amber", "Marker lamps, five amber", "on_roof", [th("markers", style="amber")], "roof_front", True, state="DRIVING"),
    T("work_rear", "Work lamp over the rear doors", "at_rear", "work_rear", "rear", True), T("work_rear2", "Two work lamps over the rear doors", "at_rear", [th("work_rear", count="two")], "rear", True),
    T("side_lamps", "Work lamps along the sides", "outside", "side_lamps", "right_near", True), T("door_lamp", "Work lamp over the sliding door", "outside", "door_lamp", "right_near", True),
    T("side_step", "Lit step at the sliding door", "outside", "side_step", "side", True), T("load_light", "Light in the load space", "inside", [th("lining", kind="plastic"), "load_light"], "rear", True, open=["rear"]),
]
ROOF = [
    T("rack", "Roof rack", "on_roof", "rack", "roof"), T("rack_black", "Roof rack, black", "on_roof", [th("rack", metal="black")], "roof"), T("bars", "Roof bars", "on_roof", "roof_bars", "roof"),
    T("ladder", "Ladder, 3 m", "on_roof", ["roof_bars", th("ladder", metres=3.0)], "roof"), T("tube", "Tube for pipes", "on_roof", ["roof_bars", "pipe_tube"], "roof"), T("walkway", "Walkway on the rack", "on_roof", ["rack", th("walkway", metres=2.5)], "roof"),
    T("cooling", "Cooling unit", "on_roof", "cooling", "roof"), T("vent", "Ventilator", "on_roof", "vent", "roof"), T("solar", "Solar panel", "on_roof", "solar", "roof_rear"), T("aerials", "Aerials", "on_roof", "aerials", "roof_rear"),
]
LINED = {"inside": ["lining"]}


WALL = (("r", -2.0, -.85, 1.80), ("r", 1.05, .52, 1.18), 27, .74)


def I(name, said, field, thing, shot="inside", **kw):                                         # noqa: E743
    """At the left wall by the rear doors."""
    return T(name, said, "", {**LINED, field: thing if isinstance(thing, list) else [thing]}, shot, open=OPEN, near=True, **{"cam": WALL, **kw})


INSIDE = [
    T("lining_ply", "Lining, wood", "inside", "lining", "inside", open=OPEN), T("lining_plastic", "Lining, plastic", "inside", [th("lining", kind="plastic")], "inside", open=OPEN), T("lining_cooled", "Lining for cooled goods, with cooler", "inside", [th("lining", kind="cooled")], "inside", open=OPEN),
    T("rails", "Lashing rails, a strap", "inside", ["lining", "lashing_rails"], "inside", open=OPEN), T("wall", "Wall behind the seats left out", "", {"wall": "none", **LINED}, "inside", open=OPEN),
    I("shelves", "Shelves: drawers, bins, cases", "left", [th("shelves", height=1.25)]), I("shelves_half", "… half full", "left", [th("shelves", height=1.25, fill="half")]), I("shelves_empty", "… empty", "left", [th("shelves", height=1.25, fill="empty")]),
    I("shelves_bins", "Shelves with bins only", "left", [th("shelves", height=1.25, kind="bins")]), I("shelves_open", "Open shelves", "left", [th("shelves", height=1.25, kind="open")]),
    I("parcels", "Shelves for parcels, full", "left", "parcel_shelves"), I("parcels_half", "… half full", "left", [th("parcel_shelves", fill="half")]), I("parcels_empty", "… empty", "left", [th("parcel_shelves", fill="empty")]),
    I("bench", "Work bench with vice and drawers", "left", "bench", cam=(("r", -1.7, -.80, 1.75), ("r", 1.0, .55, 1.02), 28, .74)), I("bottles", "Gas bottles in their holder", "left", "bottles", cam=(("r", -1.7, -.80, 1.75), ("r", .6, .75, 1.25), 30, .74)),
    I("board", "Board with hand tools", "left", "tool_board", cam=(("r", -1.5, -.75, 1.85), ("r", .8, .80, 1.62), 34, .74)), I("reels", "Cable reels on bars", "left", "reels", cam=(("r", -1.7, -.80, 1.75), ("r", .6, .70, 1.25), 30, .74)),
    I("reels_half", "… half used", "left", [th("reels", fill="half")], cam=(("r", -1.7, -.80, 1.75), ("r", .6, .70, 1.25), 30, .74)), I("hooks", "Harnesses, ropes, helmets", "left", "hooks", cam=(("r", -1.5, -.75, 1.85), ("r", .8, .80, 1.62), 34, .74)),
]
NEAR = (("r", -2.0, -.62, 1.85), ("r", 1.0, .02, .98), 27, .74)


def L(name, said, *things):
    """On the floor by the rear doors: something invisible keeps the front free, so the camera sees it."""
    return T(name, said, "", {**LINED, "floor": list(things), "side_door": "none"}, "inside", open=OPEN, near=True, cam=NEAR)


FLOOR = [
    L("pallet", "Pallet with cartons", "pallet"), L("pallet_half", "… half full", th("pallet", fill="half")), L("pallet_empty", "… empty", th("pallet", fill="empty")), L("pallet_sacks", "Pallet with sacks", th("pallet", kind="sacks")), L("pallet_blocks", "Pallet with stones", th("pallet", kind="blocks")),
    L("cage", "Roll cage, full", "roll_cage"), L("cage_half", "… half full", th("roll_cage", fill="half")), L("cage_empty", "… empty", th("roll_cage", fill="empty")), L("sacks", "Post sacks", "sacks"), L("crates", "Crates with food", "crates"), L("crates_empty", "… empty", th("crates", fill="empty")),
    L("cases", "Tool cases on a trolley", "cases"), L("drum", "Cable drum", "cable_drum"), L("drum_half", "… half used", th("cable_drum", fill="half")), L("welder", "Welding machine", "welder"), L("paint", "Buckets of paint", "paint"), L("mower", "Lawn mower", "mower"),
    L("tank", "Water tank and pressure washer", "water_tank"), L("cones", "Traffic cones and road signs", "cones"), L("generator", "Generator", "generator"),
]
OUTSIDE = [
    T("step", "Step, two tread plates", "at_rear", "step", "tail"), T("step_tube", "Step, bent tube", "at_rear", [th("step", style="tube")], "tail"), T("step_wide", "Step, as wide as the van", "at_rear", [th("step", style="wide")], "tail"), T("towbar", "Tow bar with socket", "at_rear", "towbar", "tail"),
    T("lift", "Lift under the floor", "at_rear", "lift", "tail"), T("sensors", "Parking sensors in the step (and a camera over the doors)", "at_rear", "sensors", "tail", cam=(("r", -2.4, .9, .95), ("r", .1, .1, .52), 45, .60)), T("rear_ladder", "Ladder on the rear door", "at_rear", "rear_ladder", "rear_r"), T("rear_ladder_b", "… black", "at_rear", [th("rear_ladder", metal="black")], "rear_r"),
    T("grilles", "Bars before the rear windows", "", {"rear_doors": "glass", "at_rear": ["grilles"]}, "rear"), T("side_bars", "Side bars, polished", "outside", "side_bars", "low_side"), T("side_bars_b", "Side bars, black", "outside", [th("side_bars", finish="black")], "low_side"),
    T("flaps", "Mud flaps", "outside", "mud_flaps", "low_side"),
]
MARKS = [
    T("rm_chevron", "Rear: red and yellow", "at_rear", "rear_marks", "rear"), T("rm_low", "… the lower part", "at_rear", [th("rear_marks", how="low")], "rear"), T("rm_rw", "Rear: red and white boards", "at_rear", [th("rear_marks", style="red_white")], "rear"),
    T("rm_orange", "Rear: orange and white band", "at_rear", [th("rear_marks", style="orange")], "rear"), T("sm_road", "Sides: red and yellow", "outside", "side_marks", "right_near"), T("sm_orange", "Sides: orange band", "outside", [th("side_marks", style="orange")], "right_near"),
    T("sm_line", "Sides: yellow line", "outside", [th("side_marks", style="line")], "right_near"), T("sm_white", "Sides: white line", "outside", [th("side_marks", style="white")], "right_near", colour="RAL 5010"),
    T("op_front", "Orange plate, front", "at_front", "orange_front", "front"), T("op_rear", "Orange plate, rear", "at_rear", "orange_rear", "rear"), T("op_numbers", "Orange plate with numbers", "at_rear", [th("orange_rear", text="numbers")], "rear"),
]
GREY = [("grey_front", "Front bar, light bar, side bars", {"at_front": [th("bar", lamps="four")], "on_roof": [th("light_bar", style="round"), "rack"], "outside": ["side_bars"]}, "corner", []),
        ("grey_rear", "Rear step, tow bar, ladder, rack with a tube", {"at_rear": ["towbar", "step", "rear_ladder", "work_rear"], "on_roof": ["rack", "pipe_tube"]}, "back", []),
        ("grey_inside", "Shelves, bench, parcels", {"left": ["bench", "shelves"], "right": ["parcel_shelves"], "inside": ["lining", "lashing_rails"]}, "inside", ["rear"])]
LONG = ("offshore", "parcel", "port")


def trades():
    from fresing_render.core.vehicles.van_fit._trades import TRADES
    return list(TRADES.values())


for _q in (*LIGHTS, *ROOF):
    _q.setdefault("colour", BLUE)


def jobs():
    out = []
    for q in FRONT + LIGHTS + ROOF + INSIDE + FLOOR + OUTSIDE + MARKS:
        j = {k: v for k, v in q.items() if k in ("set", "shot", "open", "cam", "colour", "near")}
        out.append({**j, "out": os.path.join(OUT, "img", q["name"] + ".jpg"), "width": 520})
        if q["both"]:
            out.append({**j, "out": os.path.join(OUT, "img", q["name"] + "_dusk.jpg"), "width": 520, "dusk": True, **({"state": q["state"]} if "state" in q else {})})
    for i, _s, sets, shot, op in GREY:
        out.append({"set": sets, "shot": shot, "open": op, "grey": True, "out": os.path.join(OUT, "img", i + ".jpg"), "width": 900, "samples": 16})
    for t in trades():
        base = {"trade": t.id, "set": {"length": "l4"} if t.id in LONG else {}, "width": 900, "samples": 16}
        for end, more in (("", {"shot": "corner"}), ("_open", {"shot": "back", "open": ["rear", "slide"]}), ("_dusk", {"shot": "corner", "dusk": True}), ("_inside", {"shot": "inside", "open": ["rear"], "width": 700})):
            out.append({**base, **more, "out": os.path.join(OUT, "img", f"t_{t.id}{end}.jpg")})
    return out


GROUPS = (("front", "Front bars", "Low tube, tube before the grille, full guard. Each polished, black or in the body's colour, with 0, 2 or 4 lamps. The full guard only goes on a van with four-wheel drive.", FRONT),
          ("lights", "Lights all round", "By day and at dusk, switched on. They are real lamps: they light the road. Under a lamp stands what European rules for the road (UN R48) say against it; the van still gets it, you only read the sentence.", LIGHTS),
          ("roof", "On the roof", "Ladder and tube are chosen by length. The walkway needs the rack.", ROOF),
          ("walls", "Load space: walls and shelves", "Seen through the open rear doors. Shelves are longer, higher or deeper by a number, and full, half full or empty.", INSIDE),
          ("floor", "Load space: on the floor", "Drawn just inside the rear doors, so you see it. In the app you choose what goes in and it finds its place.", FLOOR),
          ("outside", "Outside", "", OUTSIDE), ("marks", "Marks and plates", "The marks lie on the doors and sides and follow their curve; the number plate stays free.", MARKS))
MORE = """.k{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:18px 14px;margin:0 0 16px}.k.two{grid-template-columns:repeat(auto-fill,minmax(min(100%,420px),1fr))}.k.pair figure{display:grid;grid-template-columns:1fr 1fr;gap:4px}.k.pair figcaption{grid-column:1/-1}
.k figcaption{font-size:15px;color:var(--ink)}.k figcaption small{display:block;font-size:14px;color:var(--soft)}.k label{display:inline-flex;gap:8px;align-items:center;min-height:36px;cursor:pointer;color:var(--soft);font-size:15px}.d .k input[type=checkbox]{width:20px;height:20px;accent-color:#b3541e}
.d:has(input[type=checkbox]:checked){border-color:var(--line);background:none}.d:has(label.h input:checked){border-color:var(--green);background:var(--fill)}.k figure:has(input:checked){outline:3px solid #b3541e;outline-offset:3px;border-radius:4px}nav{display:flex;flex-wrap:wrap;gap:8px 18px;margin:0 0 22px}nav a{color:var(--ink)}
.road{border-left:3px solid #b3541e;padding-left:8px;margin-top:4px}.top p{color:#e9edf0}#big{border:0;padding:0;background:none;max-width:96vw;max-height:96vh}#big img{width:min(96vw,1300px);max-height:94vh;object-fit:contain}#big::backdrop{background:#000c}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}"""
SCRIPT = """const $=s=>[...document.querySelectorAll(s)],K='pick-0887f',out=document.getElementById('out'),note=document.getElementById('note'),btn=document.getElementById('copy'),ins=$('input');
function line(){const good=$('label.h input').filter(i=>i.checked).map(i=>i.dataset.n),bad=$('.k input').filter(i=>i.checked).map(i=>i.value+' ('+i.dataset.n+')');
const say=$('.d input[type=text]').filter(i=>i.value.trim()).map(i=>i.dataset.n+': '+i.value.trim()),n=note.value.trim();
return '0887f pick: good: '+(good.join(', ')||'none')+(bad.length?' \u00b7 change: '+bad.join(', '):'')+(say.length?' \u00b7 '+say.join(' \u00b7 '):'')+(n?' \u00b7 note: '+n:'')}
function save(){out.textContent=line();try{localStorage.setItem(K,JSON.stringify(ins.map(i=>i.type=='checkbox'?i.checked:i.value)))}catch(_){}}
try{const s=JSON.parse(localStorage.getItem(K));if(s&&s.length==ins.length)ins.forEach((i,k)=>{if(i.type=='checkbox')i.checked=s[k];else i.value=s[k]})}catch(_){}
const big=document.getElementById('big');document.querySelectorAll('.k a').forEach(a=>a.onclick=v=>{v.preventDefault();const i=a.firstChild,o=big.querySelector('img');o.src=i.src;o.alt=i.alt;big.showModal()});big.onclick=()=>big.close();
document.addEventListener('input',save);out.textContent=line();
btn.onclick=()=>{const ok=()=>{btn.textContent='Copied';setTimeout(()=>btn.textContent='Copy my picks',1800)};
const sel=()=>{const r=document.createRange();r.selectNodeContents(out);const s=getSelection();s.removeAllRanges();s.addRange(r);btn.textContent='Now press Ctrl+C'};
try{navigator.clipboard.writeText(line()).then(ok,sel)}catch(_){sel()}};"""


def img(name, alt):
    f = os.path.join(OUT, "img", name)
    if not os.path.isfile(f):
        print("missing", name)
        return ""
    import struct
    b, i = open(f, "rb").read(), 2
    while b[i + 1] not in (0xC0, 0xC1, 0xC2):                        # a JPEG's size stands in its frame header
        i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    h, w = struct.unpack(">HH", b[i + 5:i + 9])
    return f'<a href="img/{e(name)}"><img src="img/{e(name)}" width="{w}" height="{h}" loading="lazy" alt="{e(alt)}"></a>'


def tile(n, name, pics, small="", road=()):
    mind = "".join(f'<small class="road">{e(q)}</small>' for q in road)
    return (f'<figure>{"".join(pics)}<figcaption><b>{n} · {e(name)}</b>{f"<small>{e(small)}</small>" if small else ""}{mind}</figcaption>'
            f'<label><input type="checkbox" value="{n}" data-n="{e(name)}">change this</label></figure>')


def section(i, name, said, body):
    return (f'<section class="d" id="{i}"><label class="h"><input type="checkbox" value="{i}" data-n="{e(name)}"><h2>{e(name)}: good</h2></label>{f"<p>{e(said)}</p>" if said else ""}{body}'
            f'<input type="text" data-n="{e(name)}" placeholder="Remark on {e(name.lower())} (optional)" aria-label="Remark on {e(name)}"></section>')


def page():
    from vehicle_sheet import STYLE
    from fresing_render.core.vehicles import van_frame as F
    from van_fit_sheet import spec
    n, out, nav = 0, [], []
    tiles = []
    for t in trades():
        n += 1
        tiles.append(tile(n, t.label, [img(f"t_{t.id}{end}.jpg", f"{t.label}, {w}") for end, w in (("", "by day"), ("_open", "doors open"), ("_dusk", "at dusk"), ("_inside", "the load space"))], t.about))
    out.append(section("trades", "Ten trades, one click each", "Each made only of the things below: by day, doors open, at dusk, the load space. No real company; lettering comes later (task 0883k).", f'<div class="k two pair">{"".join(tiles)}</div>'))
    nav.append(("trades", "Ten trades"))
    for i, name, said, items in GROUPS:
        tiles = []
        for q in items:
            n += 1
            road = F.FRAME.layout(spec(q["set"], "RAL 9016")).road()
            tiles.append(tile(n, q["said"], [img(q["name"] + ".jpg", q["said"])] + ([img(q["name"] + "_dusk.jpg", q["said"] + ", at dusk")] if q["both"] else []), "", road))
        out.append(section(i, name, said, f'<div class="k{" two pair" if i == "lights" else ""}">{"".join(tiles)}</div>'))
        nav.append((i, name))
    n += 1
    out.append(section("grey", "The grey picture", "One grey, a low sun: only the shape speaks.", f'<div class="k two">{"".join(tile(n + k, s, [img(i + ".jpg", s)]) for k, (i, s, *_r) in enumerate(GREY))}</div>'))
    nav.append(("grey", "Grey"))
    intro = ("<p>Shown on the new large van. The van is the one of task 0887b; here you judge what is in, on and round it.</p>"
             "<p>Tick a heading when that group is good. Tick <b>change this</b> under a picture that is not, and write in the remark what is wrong. Then <b>Copy my picks</b> and paste the line in the chat. Click a picture to see it large.</p>")
    doc = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>In and on the van</title><meta name="claude:search" content="Picture page of what goes in, on and round a large van: front bars, lamps by day and at dusk, roof racks, shelves and loads, marks, and ten vans fitted out per trade. Tick what is good, mark what to change, copy the line of picks."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{MORE}</style></head><body>'
           f'<header class="band top"><div class="in"><h1>In and on the van</h1>{intro}</div></header><main class="band"><div class="in"><nav>{"".join(f"""<a href="#{i}">{e(t)}</a>""" for i, t in nav)}</nav>{"".join(out)}</div></main>'
           '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
           f'<button id="copy" type="button">Copy my picks</button></div></div><dialog id="big" aria-label="The picture, large"><img alt=""></dialog><script>{SCRIPT}</script></body></html>\n')
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(doc)
    print(n + len(GREY) - 1, "things on the page")


def one(file):
    """The same page as a single file with its pictures inside, for a place that takes one file."""
    import base64
    import re
    with open(os.path.join(OUT, "index.html"), encoding="utf-8") as f:
        doc = f.read()
    data = lambda n: "data:image/jpeg;base64," + base64.b64encode(open(os.path.join(OUT, "img", n), "rb").read()).decode()         # noqa: E731
    doc = re.sub(r'<a href="img/[^"]+">', '<a href="#big">', doc)
    with open(file, "w", encoding="utf-8") as f:
        f.write(re.sub(r'src="img/([^"]+)"', lambda m: f'src="{data(m[1])}"', doc))


def main(argv):
    if argv[:1] == ["jobs"]:
        got = [j for j in jobs() if len(argv) < 3 or any(a in os.path.basename(j["out"]) for a in argv[2:])]
        json.dump(got, open(argv[1], "w"))
        print(len(got), "pictures")
        return 0
    page()
    if len(argv) > 1:
        one(argv[1])
    return 0


if __name__ == "__main__":
    import bpy  # noqa: F401
    sys.exit(main(sys.argv[1:]))
