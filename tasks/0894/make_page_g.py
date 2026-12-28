"""The owner's page for the mobile winch, the cable-drum truck and the workshop (task 0894g): pictures and tasks/0894_page/g/index.html.

    ~/venv/bin/python tasks/0894/make_page_g.py --pictures [--jobs 4] [--only w_rear,c_work]
    ~/venv/bin/python tasks/0894/make_page_g.py
"""
import argparse
import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
OUT = ROOT / "tasks" / "0894_page" / "g"
W, C, S = "winch guards=metal", "cable_drums guards=metal", "workshop guards=metal"
WO, CO, SO = "@cam=8.6,3.6,1.7,3.0,0,.35,34", "@cam=9.4,5.0,1.6,4.0,0,.75,32", "@cam=8.4,4.6,1.6,2.6,0,1.1,34"

# name: (what is drawn, caption)
PICTURES = {
    # ---- the winch
    "w_rear": (f"{W} @rear", "New, rear corner"), "w_front": (f"{W} @front", "New, front corner"), "w_side": (f"{W} @side", "Side"),
    "w_rope": (f"{W} guard=no @cam=2.9,2.9,1.9,3.8,0,.45,40", "Two capstans, seven turns of rope, each groove used once"),
    "w_store": (f"{W} @cam=3.4,-2.7,1.6,2.3,0,.6,36", "The drum that stores the rope, its guide on a crossed screw, the brake"),
    "w_panel": (f"{W} @cam=5.7,-3.0,.75,4.4,-.8,.40,40", "The operator stands on the ground beside the truck, out of the rope's line: pull, metres, emergency stop"),
    "w_head": (f"{W} @cam=7.0,-1.5,1.1,4.9,0,.40,38", "Rope head at the rear, swings 45° to each side"),
    "w_work": (f"{W} pose=work @cam=9.6,4.6,1.2,4.2,0,-.05,32", "At work: spade in the ground, rope hooked to the cable by swivel and grip"),
    "w_canopy_work": (f"{W} canopy=yes pose=work @cam=11.0,6.6,2.0,3.4,0,.55,32", "With a cover, its sides folded up for work"),
    "w_l47": (f"{W} axles=4x2 length=4.7 pull=50 rope=300 @side", "50 kN, 300 m on two axles: body 4.70 m"),
    "w_l54": (f"{W} axles=4x4 length=5.4 @side", "100 kN, 500 m: body 5.40 m"),
    "w_l64": (f"{W} axles=6x4 length=6.4 pull=200 rope=1000 stores=two @side", "200 kN, 1,000 m on three axles, two rope drums: body 6.40 m"),
    "w_grey": (f"{W} !grey @rear", "Grey"), "w_grey_near": (f"{W} !grey level=near @rear", "Grey, the lighter model for 5 m and further"),
    "wo_canopy": (f"{W} canopy=yes @front", "Cover over it, shut"), "wo_two": (f"{W} stores=two length=5.4 @top", "Two rope drums: steel rope and pilot rope"),
    "wo_truck": (f"{W} drive=truck {WO}", "Driven by the truck's engine: no hood"), "wo_legs": (f"{W} hold=legs pose=work {WO}", "Two legs with feet instead of the spade"),
    "wo_guard": (f"{W} guard=no rollers=no {WO}", "No guard, no cable rollers aboard"), "wo_body": (f"{W} machine=body {WO}", "Machine as the truck"),
    "wo_blue": (f"{W} machine=blue {WO}", "Machine blue"), "wo_yellow": (f"{W} machine=yellow paint=.66,.67,.67 {WO}", "Machine yellow"),
    "wo_orange": (f"{W} machine=orange paint=.66,.67,.67 {WO}", "Machine orange"), "wo_new": (f"{W} used=new {WO}", "New"), "wo_dirty": (f"{W} used=dirty {WO}", "Much oil and mud"),
    # ---- the drums
    "c_rear": (f"{C} @rear", "New, rear corner"), "c_front": (f"{C} @front", "New, front corner"), "c_side": (f"{C} @side", "Side"),
    "c_fetch": (f"{C} pose=lift @cam=10.6,5.2,1.0,5.2,0,.2,30", "The arms down: they take the drum by its shaft"),
    "c_work": (f"{C} pose=work carries=one sheath=red @cam=10.5,5.8,1.2,5.0,0,.5,30", "Paying out, held by the arms, free of its rests"),
    "c_arm": (f"{C} @cam=7.2,3.2,1.3,5.0,.8,.8,40", "Arm, ram, the shaft in its cup with the catch"),
    "c_drum": (f"{C} @cam=2.4,3.6,1.3,2.4,.3,1.0,36", "Boards, nails, wedges, chains with tensioners"),
    "c_stands": (f"{C} holds=stands pose=work cable=heavy sheath=red @cam=10.0,5.4,1.3,4.6,0,.6,30", "Working truck: shaft in stands, motor and brake, roller window at the tail"),
    "c_l46": (f"{C} axles=4x2 length=4.4 carries=one @side", "One drum on two axles: body 4.40 m"),
    "c_l60": (f"{C} axles=6x4 length=6.4 drum=2.4 @side", "Drums of 2.40 m on three axles: body 6.40 m"),
    "c_l80": (f"{C} axles=8x4 length=8.0 drum=2.0 holds=chocks @side", "Three drums of 2.00 m on four axles: body 8.00 m"),
    "c_grey": (f"{C} !grey @rear", "Grey"), "c_grey_near": (f"{C} !grey level=near @rear", "Grey, the lighter model for 5 m and further"),
    "co_rollers": (f"{C} holds=rollers {CO}", "Drums on driven rollers"), "co_chocks": (f"{C} holds=chocks {CO}", "Wedges and chains, only carried"),
    "co_stands": (f"{C} holds=stands {CO}", "Shaft in two stands"), "co_one": (f"{C} carries=one {CO}", "One drum"), "co_empty": (f"{C} carries=empty {CO}", "Empty"),
    "co_steel": (f"{C} flange=steel {CO}", "Steel drums"), "co_bare": (f"{C} wound=bare {CO}", "Bare drums"), "co_closed": (f"{C} wound=closed {CO}", "Boards nailed round"),
    "co_thin": (f"{C} cable=thin sheath=orange {CO}", "Cable 32 mm, orange"), "co_heavy": (f"{C} cable=heavy sheath=grey {CO}", "Cable 95 mm, grey"), "co_red": (f"{C} sheath=red {CO}", "Cable red"),
    "co_bottom": (f"{C} holds=rollers pose=work off=bottom {CO}", "Cable from the drum's underside"), "co_big": (f"{C} drum=2.6 {CO}", "Drums of 2.60 m. 2.80 m makes this truck higher than 4.00 m: the app says so and asks for a permit"),
    "co_body": (f"{C} machine=body {CO}", "Arms as the truck"), "co_yellow": (f"{C} machine=yellow {CO}", "Arms yellow"), "co_orange": (f"{C} machine=orange paint=.66,.67,.67 {CO}", "Arms orange"),
    "co_blue": (f"{C} machine=blue paint=.66,.67,.67 {CO}", "Arms blue"), "co_new": (f"{C} used=new {CO}", "New"), "co_dirty": (f"{C} used=dirty {CO}", "Much mud, old boards"),
    # ---- the workshop
    "s_rear": (f"{S} style=lockers @rear", "New, lockers: rear corner"), "s_front": (f"{S} style=lockers @front", "New, lockers: front corner"), "s_side": (f"{S} style=flaps @side", "Side, flaps shut"),
    "s_flaps": (f"{S} style=flaps doors=open @cam=9.8,6.2,1.5,2.5,.4,.95,36", "Repairs: flaps up, steps down, ladder hung on"),
    "s_oil": (f"{S} style=flaps doors=open fitted=oil @cam=9.8,6.2,1.5,2.5,.4,.95,36", "Oil and grease: barrels, tank, hose reels at the rear"),
    "s_tyres": (f"{S} style=flaps doors=open fitted=tyres @cam=9.8,6.2,1.5,2.5,.4,.95,36", "Tyres: changer, rack with spare tyres, jack"),
    "s_bench": (f"{S} style=flaps doors=open @cam=2.0,3.6,1.7,1.7,.4,1.0,34", "Bench with vice, drawers and tool board"),
    "s_press": (f"{S} style=flaps doors=open fitted=tyres @cam=2.2,3.6,1.7,1.7,.4,1.0,34", "The tyre changer and its bench"),
    "s_reels": (f"{S} style=flaps doors=open fitted=oil @cam=7.6,1.2,1.7,4.6,0,1.2,34", "Oil reels with guns and meters"),
    "s_lockers": (f"{S} style=lockers doors=open @cam=6.4,4.2,1.7,2.4,.6,1.1,32", "Lockers open"),
    "s_l38": (f"{S} style=lockers axles=4x2 length=3.8 @side", "Body 3.80 m"), "s_l56": (f"{S} style=shutters axles=4x2 length=5.6 @side", "Body 5.60 m"), "s_l70": (f"{S} style=flaps axles=6x4 length=7.0 @side", "Body 7.00 m on three axles"),
    "s_grey": (f"{S} style=lockers !grey @rear", "Grey"), "s_grey_near": (f"{S} style=lockers !grey level=near @rear", "Grey, the lighter model for 5 m and further"),
    "so_room": (f"{S} style=room @rear", "Workshop to stand in"), "so_room_open": (f"{S} style=room doors=open {SO}", "The same, open"),
    "so_shutters": (f"{S} style=shutters @rear", "Lockers with shutters"), "so_shutters_open": (f"{S} style=shutters doors=open @rearright", "Shutters up"),
    "so_mast": (f"{S} style=flaps doors=open mast=yes @rear", "Light mast up"), "so_awning": (f"{S} style=room awning=yes doors=open @cam=9.0,7.6,1.3,2.4,.8,.9,36", "Awning over the door"),
    "so_hoist": (f"{S} style=room hoist=yes doors=open @cam=8.6,2.0,1.6,4.6,-.5,1.35,30", "Swinging hoist, 500 kg"), "so_bare": (f"{S} style=lockers roof=bare @front", "Nothing on the roof"),
    "so_body": (f"{S} style=lockers frame=body @rear", "Frame in the body's colour"), "so_chassis": (f"{S} style=lockers frame=chassis @rear", "Frame in the truck frame's colour"),
    "so_smooth": (f"{S} style=flaps panels=smooth @rear", "Flaps of smooth panels"), "so_new": (f"{S} style=flaps used=new doors=open {SO}", "New"), "so_dirty": (f"{S} style=flaps used=dirty doors=open {SO}", "Much oil and mud"),
}
KINDS = [
    ("w", "Mobile winch", "A pulling winch for cables, 30 – 200 kN. Capstans, rope, turns and the drum are worked out from the pull and the metres of rope.",
     [("Before and after", ["before_w_rear", "w_rear", "before_w_front", "w_front"]), ("Side", ["w_side"]), ("Close by", ["w_rope", "w_store", "w_panel", "w_head"]), ("At work", ["w_work", "w_canopy_work"]),
      ("Three truck lengths", ["w_l47", "w_l54", "w_l64"]), ("Grey", ["w_grey", "w_grey_near"]), ("All choices", None)]),
    ("c", "Cable-drum truck", "One to three drums. The usual one backs up to a drum, takes it by its shaft and swings it in; as long as that needs, the arms are made.",
     [("Before and after", ["before_c_rear", "c_rear", "before_c_front", "c_front"]), ("Side", ["c_side"]), ("Close by", ["c_arm", "c_drum"]), ("At work", ["c_fetch", "c_work", "c_stands"]),
      ("Three truck lengths", ["c_l46", "c_l60", "c_l80"]), ("Grey", ["c_grey", "c_grey_near"]), ("All choices", None)]),
    ("s", "Workshop and service", "Four ways to build it, three ways to fit it out: repairs, oil and grease, tyres.",
     [("Before and after", ["before_s_rear", "s_rear", "before_s_front", "s_front"]), ("Side", ["s_side"]), ("Open: its three fittings", ["s_flaps", "s_oil", "s_tyres"]), ("Close by", ["s_bench", "s_press", "s_reels", "s_lockers"]),
      ("Three truck lengths", ["s_l38", "s_l56", "s_l70"]), ("Grey", ["s_grey", "s_grey_near"]), ("All choices", None)]),
]
BEFORE = {f"before_{k}_{s}": f"Before, {s} corner" for k in "wcs" for s in ("rear", "front")}
LINKS = [("Service truck, sheet", "https://d1d8ii8cvb88ki.cloudfront.net/pktrucks/product-specsheets/iv4410-service-truck-specification.pdf"),
         ("Self-loading drum truck", "https://www.machines4u.com.au/view/advert/RG-Cable-Drum-Transporter/326051/")]


def text(name):
    own = PICTURES[name][0]
    return own + ("" if "!grey" in own else " !colour") + ("" if "level=" in own else " level=close") + f" as={name}"


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pictures", action="store_true")
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--only", default="", help="names or beginnings, by commas")
    a.add_argument("--missing", action="store_true")
    o = a.parse_args()
    if o.pictures:
        (OUT / "img").mkdir(parents=True, exist_ok=True)
        todo = [n for n in PICTURES if (not o.only or any(n.startswith(q) for q in o.only.split(","))) and not (o.missing and (OUT / "img" / f"{n}.jpg").is_file())]
        for wide, names in (("1000", [n for n in todo if n[1] != "o"]), ("720", [n for n in todo if n[1] == "o"])):
            if names:
                subprocess.check_call([sys.executable, str(ROOT / "tools" / "truck_special_sheet.py"), "--out", str(OUT / "img"), "--width", wide, "--samples", "16", "--jobs", str(o.jobs), *map(text, names)])
        return 0
    from vehicle_sheet import SCRIPT, STYLE
    e = html.escape
    cap = {**BEFORE, **{k: c for k, (_t, c) in PICTURES.items()}}
    pic = lambda n: f'<figure><a href="img/{n}.jpg"><img src="img/{n}.jpg" width="1000" height="560" loading="lazy" alt="{e(cap[n])}"></a><figcaption>{e(cap[n])}</figcaption></figure>'  # noqa: E731
    each, n, shown = "", 0, []
    for key, title, about, blocks in KINDS:
        each += f'<h1 id="{key}">{e(title)}</h1><p>{e(about)}</p>'
        for what, names in blocks:
            n += 1
            names = names or [k for k in PICTURES if k.startswith(key + "o_")]
            shown += names
            how = " one" if len(names) == 1 else " two" if len(names) in (2, 4) else ""
            each += (f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" id="t{n}" value="{n}" data-id="{e(title)}: {e(what)}"><h2>{n} · {e(what)}</h2></label>'
                     f'<div class="six{how}">{"".join(map(pic, names))}</div><input type="text" id="r{n}" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>')
    links = " · ".join(f'<a href="{e(u)}">{e(t)}</a>' for t, u in LINKS)
    css = STYLE + ".six.one{grid-template-columns:1fr}.top a{color:#9fd0ff}main h1{margin:34px 0 4px}@media(min-width:700px){.six.two{grid-template-columns:1fr 1fr}}"
    clip = '<section><h2>What moves</h2><video controls muted playsinline preload="metadata" src="clip.mp4" style="width:100%;max-width:960px"></video><p>A quick draft in low resolution, 29 seconds.</p></section>' if (OUT / "clip.mp4").is_file() else ""
    (OUT / "index.html").write_text(
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Winch, cable drums and workshop (0894g)</title><meta name="claude:search" content="Pictures of 3D models of three truck bodies: mobile cable winch, cable-drum truck, workshop truck. '
        'Before and after, close-ups, at work, lengths, grey views and all choices. One ticks what is good, writes remarks and copies the picks as one line."><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<style>{css}</style></head><body><header class="band top"><div class="in"><h1>Winch, cable drums and workshop, made again</h1><p>Tick what is good, write a remark where it is not, then press Copy my picks and paste the line in the chat.</p>'
        f'<p>Only the bodies are for your OK here: the cab is not the final one (0883b).</p><p><a href="#w">Winch</a> · <a href="#c">Cable drums</a> · <a href="#s">Workshop</a></p><p>Real ones to compare with: {links}</p></div></header>'
        f'<main class="band"><div class="in">{clip}{each}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="What is missing? (optional)" aria-label="What is missing">'
        f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0894g"))}</script></body></html>\n', encoding="utf-8")
    left = [k for k in PICTURES if k not in shown]
    gone = [k for k in shown if not (OUT / "img" / f"{k}.jpg").is_file()]
    print("blocks:", n, "pictures:", len(shown), "not shown:", left, "missing:", gone)
    return 1 if gone or left else 0


if __name__ == "__main__":
    sys.exit(main())
