"""The owner's page for the concrete pump with its long arm (task 0894h): the pictures (tools/truck_special_sheet.py, tools/body_paint_sheet.py) and tasks/0894_page/h/index.html.

    ~/venv/bin/python tasks/0894/make_page_h.py --pictures [--jobs 4] [--only after_rear,at_work]
    ~/venv/bin/python tasks/0894/make_page_h.py
"""
import argparse
import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
OUT = ROOT / "tasks" / "0894_page" / "h"
GREY = "cabpaint=.75,.75,.73 paint=.05,.055,.06 zone4=.05,.055,.06 zone5=.80,.36,.01 zone6=.80,.36,.01"
BASE = f"concrete_pump cab=day guards=metal {GREY} level=close !colour"
WORK = "@cam=34,-44,13,3,-13,10,30"

# file name: (the truck and what is different from BASE, caption); ``paint:`` = a picture of tools/body_paint_sheet.py
PICTURES = {
    "after_rear": ("size=42 axles=8x4 @rear", "New, rear corner"),
    "after_work": ("size=42 axles=8x4 pose=work @cam=30,40,12,6,-10.6,5.6,46", "New, at work"),
    "front": ("size=42 axles=8x4 @front", "Front corner"),
    "side": ("size=42 axles=8x4 @side", "Side, folded for the road"),
    "hopper": ("size=42 axles=8x4 @cam=13,-3.2,3.4,9.2,0,.5,40", "Hopper with its lid, walkway, control stand, steps"),
    "hopper_open": ("size=42 axles=8x4 pose=work @cam=11.6,-2.0,3.6,9.3,0,.5,45", "Lid open: the grid and the paddles under it"),
    "turret": ("size=42 axles=8x4 @cam=4.6,6.2,4.2,1.2,0,1.5,45", "Turret, lifting cylinder and the pipe up into the arm"),
    "joint": ("size=42 axles=8x4 pose=work @cam=6.5,-7.5,14.5,1.4,-2.0,11.2,60", "A joint at work: cylinder, rocker and link, the pipe through its middle"),
    "legs": ("size=42 axles=8x4 pose=legs @cam=13,-10,5,4.2,0,1.0,38", "On its legs, the arm still folded"),
    "foot": ("size=42 axles=8x4 pose=legs @cam=2.6,-6.6,1.2,.6,-3.7,-.2,45", "A foot on timber, with its own switch"),
    "p_unfold": (f"size=42 axles=8x4 pose=unfold {WORK}", "Unfolding: A up, then B"),
    "p_work": (f"size=42 axles=8x4 pose=work +site {WORK}", "Over a wall"),
    "p_low": ("size=42 axles=8x4 pose=low +site @cam=34,-34,8,3,-14,4.5,30", "Low, under a roof"),
    "p_far": ("size=42 axles=8x4 pose=far @cam=40,-58,16,3,-17,7,30", "As far as it goes"),
    "s_24": ("size=24 axles=6x4 @side", "24 m, four sections, three axles"),
    "s_28": ("size=28 axles=6x4 @side", "28 m, four sections, three axles"),
    "s_36": ("size=36 axles=8x4 @side", "36 m, four sections, four axles"),
    "s_42": ("size=42 axles=8x4 @side", "42 m, five sections, four axles"),
    "s_52": ("size=52 axles=10x4 @side", "52 m, five sections, five axles"),
    "s_60": ("size=60 axles=12x4 fold=z @side", "60 m, six sections, six axles"),
    "s_60work": ("size=60 axles=12x4 fold=z pose=work @cam=46,-62,18,3,-19,14,30", "60 m at work"),
    "s_drum": ("size=24 axles=8x4_three drum=yes @side", "24 m with its own 4 m³ mixer drum"),
    "s_drum2": ("size=24 axles=8x4_three drum=yes pose=legs @cam=13,-7,5,4.2,0,1.0,38", "The same on its legs: they come straight out"),
    "grey_rear": ("size=42 axles=8x4 !grey @rear", "Grey, rear"),
    "grey_front": ("size=42 axles=8x4 !grey @front", "Grey, front"),
    "grey_normal": ("size=42 axles=8x4 !grey @rear level=near", "Grey, the lighter model for 5 m and further"),
    "o_roll": ("size=42 axles=8x4 fold=roll @side", "The arm rolled in"),
    "o_z": ("size=42 axles=8x4 fold=z @side", "The arm in a zigzag"),
    "o_curve": ("size=42 axles=8x4 legs=curve pose=legs @cam=13,-10,5,4.2,0,1.0,38", "Front legs that slide out in a bow"),
    "o_narrow": ("size=42 axles=8x4 support=right pose=legs @cam=-9,-9,5,3.6,0,1.0,34", "Narrow: only one side out, the arm then stays on that side"),
    "o_plain": ("size=42 axles=8x4 panel=plain pipe=steel @side", "Legs without a field, bare steel pipe"),
    "o_pipe": ("size=42 axles=8x4 panel=pipe pipe=galv hose=4 pose=work @cam=30,-40,12,3,-13,9,32", "Galvanised pipe, end hose of 4 m"),
    "o_lights": ("size=42 axles=8x4 lights=no @rear", "No beacon and no work light"),
    "o_new": ("size=42 axles=8x4 used=new pose=work @cam=12.4,-2.6,3.0,9.3,0,.4,45", "Dried concrete: none, a new one"),
    "o_worked": ("size=42 axles=8x4 used=worked pose=work @cam=12.4,-2.6,3.0,9.3,0,.4,45", "Dried concrete: some, the usual"),
    "o_caked": ("size=42 axles=8x4 used=caked pose=work @cam=12.4,-2.6,3.0,9.3,0,.4,45", "Dried concrete: much"),
    "logo_side": ("paint:ready=blue_white kit=Halmerick at=side,boom,hopper @side", "Your logo (here a made-up name) on legs, arm and hopper"),
    "logo_rear": ("paint:ready=red_white kit=Halmerick at=side,boom,hopper @rear", "The same from behind"),
    "logo_hopper": ("paint:ready=red_white kit=Halmerick at=side,boom,hopper @tail", "On the hopper’s rubber lip"),
    **{f"r_{k}": (f"paint:ready={k} @front", w) for k, w in (("white_all", "White, all of it"), ("grey_yellow", "White cab, dark grey arm, yellow pipe and legs"), ("red_white", "Red, the arm white"),
                                                             ("blue_white", "Blue cab, white arm, blue pipe"), ("green_grey", "Green and light grey"), ("orange_black", "Orange, the arm black"),
                                                             ("yellow_grey", "Yellow, grey legs and pipe"), ("lime_graphite", "Graphite with a lime pipe"))},
}
of = lambda *starts: [k for k in PICTURES if k.startswith(starts)]                                      # noqa: E731
BLOCKS = [
    ("The clip", "10 seconds: it drives up, puts its legs out, unfolds the way a real one does (A up, then B, C, D, E) and brings its hose over a wall; a mixer backs to its hopper.", []),
    ("Before and after", "The first pump (0883i) and the new one.", ["before_rear", "after_rear", "before_work", "after_work"]),
    ("The whole machine", "42 m reach. The arm lies behind the cab, as on the real ones of this size; it stays under 4.00 m.", ["side", "front"]),
    ("Close at the working parts", "", ["turret", "joint", "hopper", "hopper_open", "legs", "foot"]),
    ("At work", "Each pose comes from a number or a place, never from a fixed picture: you give the place and every joint follows. In the app the button “Reach there” brings the hose to the 3D cursor. "
     "If it cannot get there, the app says why in a sentence.", of("p_")),
    ("Six sizes", "Choosing a size also brings the axles it needs. The small one can carry its own mixer drum.", of("s_")),
    ("Grey", "Without colour one sees whether the shape is right.", of("grey_")),
    ("Colours and your logo", "Eight ready paints; arm, pipe and legs can each have any colour of their own.", [*of("logo_"), *of("r_")]),
    ("All other choices", "", of("o_")),
]
BEFORE = {"before_rear": "Before, rear corner", "before_work": "Before, at work"}
LINKS = [("Liebherr truck-mounted concrete pumps", "https://assets-cdn.liebherr.com/assets/api/3d0d5b44-5258-4669-9f28-efabb4ddaa34/Original"),
         ("Schwing, all sizes with their numbers", "https://schwing-stetter.com/fileadmin/productFilter/assets/truck-mounted-concrete-pumps/document/10310183_Produktuebersicht_Autobetonpumpe-de-2025.pdf"),
         ("Schwing S 56 SX", "https://schwing-stetter.com/fileadmin/productFilter/assets/truck-mounted-concrete-pumps/document/S_56_SX_Brochure__EN_NMO__RZ_SCREEN.pdf")]
# up, sideways, sections, legs front and rear between the feet: what the makers' sheets say for the nearest real one
REAL = {24: ("S 24", 23.5, 19.5, 4, 4.69, 2.24), 28: ("S 28", 27.8, 23.7, 4, 5.96, 3.60), 36: ("S 36", 35.2, 31.25, 4, 6.21, 5.70), 42: ("42 M5", 41.2, 37.2, 5, 7.8, 7.8), 52: ("S 51", 50.1, 44.9, 5, 8.95, 9.95),
        60: ("S 61", 60.1, 56.15, 4, 8.90, 12.50)}


def text(name):
    own = PICTURES[name][0]
    return f"{BASE.replace('!colour', '') if '!grey' in own else BASE} {own} as={name}" if not own.startswith("paint:") else f"concrete_pump size=42 axles=8x4 {own[6:]} as={name}"


def tables():
    """The sizes, from the model itself, beside the makers' sheets."""
    import bpy  # noqa: F401
    from fresing_render.core.vehicles.bodies import pump_arm as PA, pump_stand as PS
    rows = ""
    for s, (name, up, far, n, front, rear) in REAL.items():
        fold = "z" if s == 60 else "both"
        a = PA.arm(s, fold)
        cell = lambda x, y: f"<td>{x:.1f} <small>({y:.1f})</small></td>"                                    # noqa: E731
        rows += (f"<tr><td>{s} m</td><td>{a.n} <small>({n})</small></td>{cell(a.up(), up)}{cell(a.reach, far)}{cell(PS.WIDTH[s][0], front)}{cell(PS.WIDTH[s][1], rear)}<td>{PS.length(s, fold):.2f}</td><td>{html.escape(name)}</td></tr>")
    return ('<div class="wide"><table><tr><th>Size</th><th>Sections</th><th>Up, m</th><th>Sideways, m</th><th>Front feet, m</th><th>Rear feet, m</th><th>Pump, m long</th><th>Real one</th></tr>' + rows
            + "</table></div><p>In brackets: the maker's sheet of the real one beside it.</p>")


def reach_picture() -> str:
    """All six at work, drawn to one scale from the solver's own numbers."""
    import numpy as np
    from fresing_render.core.vehicles.bodies import pump_reach as R, pump_stand as PS
    lines = ""
    for i, s in enumerate(REAL):
        fold = "z" if s == 60 else "both"
        site = R.Site(s, fold, "swing", tuple(g.node for g in PS.legs(s, fold)), hose=3.0)
        a = site.arm
        for j, (d, z, word) in enumerate(((a.reach - .3, 1.0, ""), (.55 * a.reach, 1.0, str(s)))):
            p = R.reach(site, (0.0, -d, z))
            J = a.at(np.array(p.q))
            end = R.hose_end(site, p)
            q = [*(f"{40 + 10 * u:.0f},{470 - 10 * (h + site.frame_z):.0f}" for u, h in J), f"{40 + 10 * J[-1][0]:.0f},{470 - 10 * end[2]:.0f}"]
            lines += f'<polyline points="{" ".join(q)}" fill="none" stroke="hsl({205 - 32 * i} 70% {58 - 3 * i}%)" stroke-width="{4 - 2 * (j == 0)}" stroke-linejoin="round" {"stroke-dasharray=\'7 6\'" if j == 0 else ""}/>'
            if word:
                lines += f'<text x="{45 + 10 * J[-1][0]:.0f}" y="458" font-size="15" fill="currentColor">{word}</text>'
    ticks = "".join(f'<path d="M{40 + 100 * k} 470v8" stroke="currentColor"/><text x="{40 + 100 * k}" y="497" font-size="15" text-anchor="middle" fill="currentColor">{10 * k} m</text>' for k in range(7))
    return (f'<div class="wide"><svg viewBox="0 215 680 290" width="680" role="img" aria-label="The six arms at work, side view to one scale">{lines}<path d="M20 470H660" stroke="currentColor"/>{ticks}</svg></div>'
            "<p>To one scale, each with its size in metres: thick = the hose set down half way out, dashed = as far as it goes.</p>")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pictures", action="store_true")
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--only", default="")
    a.add_argument("--missing", action="store_true", help="only those that are not there")
    o = a.parse_args()
    if o.pictures:
        todo = [n for n in PICTURES if (not o.only or n in o.only.split(",")) and not (o.missing and (OUT / "img" / f"{n}.jpg").is_file())]
        painted = lambda n: PICTURES[n][0].startswith("paint:")                                           # noqa: E731
        small = lambda n: n[:2] in ("o_", "s_", "r_")                                                     # noqa: E731
        for tool, wide, samples, names in (("truck_special_sheet.py", "1100", "18", [n for n in todo if not small(n) and not painted(n)]), ("truck_special_sheet.py", "760", "16", [n for n in todo if small(n) and not painted(n)]),
                                           ("body_paint_sheet.py", "1000", "14", [n for n in todo if painted(n) and not small(n)]), ("body_paint_sheet.py", "700", "12", [n for n in todo if painted(n) and small(n)])):
            if names:
                subprocess.check_call([sys.executable, str(ROOT / "tools" / tool), "--out", str(OUT / "img"), "--width", wide, "--samples", samples, "--jobs", str(o.jobs), *map(text, names)])
        return 0
    from vehicle_sheet import SCRIPT, STYLE
    e = html.escape
    cap = {**BEFORE, **{k: c for k, (_t, c) in PICTURES.items()}}
    pic = lambda n: f'<figure><a href="img/{n}.jpg"><img src="img/{n}.jpg" loading="lazy" alt="{e(cap[n])}"></a><figcaption>{e(cap[n])}</figcaption></figure>'  # noqa: E731
    each = ""
    for n, (title, about, names) in enumerate(BLOCKS, 1):
        film = '<p id="film"><a href="https://github.com/Fresing-nl/fresing-render-clips/blob/main/0894h/clip.mp4">The clip (private, 10 seconds)</a></p>' if title == "The clip" else ""     # (a clip that waits for a look is never kept here: tasks/CLIP-REVIEW.md)
        each += (f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label>' + (f"<p>{e(about)}</p>" if about else "") + film
                 + (f'<div class="six{" two" if len(names) in (2, 4) else ""}">{"".join(map(pic, names))}</div>' if names else "") + (tables() + reach_picture() if title == "Six sizes" else "")
                 + f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>')
    links = " · ".join(f'<a href="{e(u)}">{e(t)}</a>' for t, u in LINKS)
    css = STYLE + ("table{border-collapse:collapse;margin:0 0 14px;font-size:15px}td,th{text-align:left;padding:4px 18px 4px 0;border-bottom:1px solid var(--line);white-space:nowrap}"
                   ".wide{overflow-x:auto}svg{max-width:100%;height:auto}video{width:100%;height:auto;display:block;margin:0 0 12px}figure img{height:auto}small{opacity:.7}.top a{color:#9fd0ff}@media(min-width:700px){.six.two{grid-template-columns:1fr 1fr}}")
    (OUT / "index.html").write_text(
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Concrete pump with its long arm (0894h)</title><meta name="claude:search" content="Pictures and a clip of a 3D model of a truck-mounted concrete pump: before and after, close-ups, at work, six sizes, colours, all choices">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<style>{css}</style></head><body><header class="band top"><div class="in"><h1>Concrete pump with its long arm</h1><p>Tick what is good, write a remark where it is not, then press Copy my picks and paste the line in the chat.</p>'
        '<p>Only the pump is for your OK here: the cab is not the final one (0883b).</p>'
        f'<p>Real ones to compare with: {links}</p></div></header><main class="band"><div class="in">{each}</div></main>'
        '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="What is missing? (optional)" aria-label="What is missing">'
        f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0894h"))}</script></body></html>\n', encoding="utf-8")
    gone = [n for _t, _a, names in BLOCKS for n in names if not (OUT / "img" / f"{n}.jpg").is_file()]
    print("missing pictures:", gone)
    return 1 if gone else 0


if __name__ == "__main__":
    sys.exit(main())
