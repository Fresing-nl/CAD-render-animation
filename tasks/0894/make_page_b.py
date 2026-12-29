"""The owner's page for the concrete mixer (task 0894b): the pictures (tools/truck_special_sheet.py) and tasks/0894_page/b/index.html.

    ~/venv/bin/python tasks/0894/make_page_b.py --pictures [--jobs 4] [--only after_rear,at_work]
    ~/venv/bin/python tasks/0894/make_page_b.py
"""
import argparse
import html
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
OUT = ROOT / "tasks" / "0894_page" / "b"
BASE = "mixer cab=day guards=metal paint=.78,.78,.76 cabpaint=.03,.12,.30 level=close !colour axles=8x4"
OPTION = "@cam=9.0,3.6,2.3,5.6,.2,1.25,40"

# file name: (what is different from BASE, caption)
PICTURES = {
    "after_rear": ("@rear", "New, rear corner"),
    "after_front": ("@front", "New, front corner"),
    "side": ("@side", "Side"),
    "rear_close": ("@cam=9.6,2.2,1.9,5.8,0,1.2,45", "Hopper, discharge hood, platform and ladder"),
    "hopper_above": ("@cam=8.9,1.0,3.6,5.9,0,2.2,48", "Into the hopper and the drum's mouth, with its spirals"),
    "chute_close": ("pose=work @cam=9.4,-1.8,1.9,6.3,0,.8,42", "The chute: arm, cross pin, hinged end"),
    "chute_road": ("@cam=9.0,-4.6,1.3,6.0,-.2,1.2,42", "The chute folded away for the road, its end piece laid in it"),
    "drive_close": ("@cam=-1.6,4.2,1.9,.7,.3,.9,42", "Water tank with its gauge, meter and taps, stand and gearbox"),
    "rollers_close": ("@cam=3.6,3.6,1.2,4.7,.7,.5,45", "Running ring on its rollers, controls, loose chutes in their rack"),
    "at_work": ("pose=work @rear", "At work: chute swung out and lowered, a loose chute hung on"),
    "washing": ("pose=work hopper=tips @cam=9.2,-1.6,3.4,5.9,0,2.0,42", "Hopper tipped up to be washed"),
    "length_6": ("axles=6x4 length=5.75 @side", "6 m³ on three axles"),
    "length_8": ("axles=8x4 length=6.4 @side", "8 m³ on four axles: the usual one"),
    "length_9": ("axles=8x4 length=6.8 @side", "9 m³ on four axles"),
    "length_12": ("axles=10x4 length=7.25 @side", "12 m³ on five axles"),
    "grey_rear": ("!grey @rear", "Grey, rear"),
    "grey_front": ("!grey @front", "Grey, front"),
    "grey_normal": ("!grey @rear level=near", "Grey, the lighter model for 5 m and further"),
    "o_bands": ("drum_look=bands @side", "Drum: slanting bands in the cab's colour"),
    "o_ring": ("drum_look=ring @side", "Drum: two rings"),
    "o_fields": ("drum_look=fields @side", "Drum: lengthwise fields"),
    "o_upright": ("style=side tank_look=white @side", "Water tank upright beside the drive; white plastic"),
    "o_tank": ("tank=small tank_look=alu @front", "Water tank of 450 litres, aluminium"),
    "o_stand": ("stand=grey ladder_look=galv @rear", "Stand grey, ladder galvanised"),
    "o_stand2": ("stand=chassis steps=both @rear", "Stand in the chassis' colour, ladder on both sides"),
    "o_additive": ("additive=yes camera=yes lid=yes @cam=9.0,2.6,3.5,5.9,.35,1.75,42", "Plasticiser tank, camera, door on the drum's mouth"),
    "o_crank": ("drive=crank pose=work @cam=7.6,-3.0,.5,6.3,0,.65,40", "Chute tipped by a crank instead of a cylinder"),
    "o_steel": ("chute_look=steel rack=right @rearright", "Loose chutes of steel, on the right"),
    "o_new": ("used=new pose=work @cam=9.4,-1.8,2.3,6.3,0,1.0,40", "Dried concrete: none, a new one"),
    "o_caked": ("used=caked pose=work @cam=9.4,-1.8,2.3,6.3,0,1.0,40", "Dried concrete: much"),
    "o_lights": (f"lights=none loose=one {OPTION}", "No lights; one loose chute"),
}
BLOCKS = [
    ("Before and after", "The first mixer (0883i) and the new one, both on the building-site cab.", ["before_rear", "after_rear", "before_front", "after_front"]),
    ("The whole machine from the side", "9 m³, 6.80 m long. The last 1.10 m reach behind the frame, as on a real one.", ["side"]),
    ("Close at the working part", "", ["rear_close", "chute_road", "chute_close", "hopper_above"]),
    ("Close at the drive and the rollers", "", ["drive_close", "rollers_close"]),
    ("At work", "Drum, rollers, chute (sideways and up and down), its end piece, the hopper and the mouth's door can each move, with their own limits.", ["at_work", "washing"]),
    ("Lengths", "The drum goes in real steps from 6 to 12 m³; it gets longer and lies flatter, the hopper stays as it is.", ["length_6", "length_8", "length_9", "length_12"]),
    ("Grey", "Without colour one sees whether the shape is right.", ["grey_rear", "grey_front", "grey_normal"]),
    ("All choices", "", [k for k in PICTURES if k.startswith("o_")]),
]
BEFORE = {"before_rear": "Before, rear corner", "before_front": "Before, front corner"}
LINKS = [("Stetter Light Line", "https://schwing-stetter.com/fileadmin/user_upload/10312273_Prospekt_Light_Line__EN__RZ_07.2026_SCREEN.pdf"),
         ("Stetter Heavy Duty Line", "https://schwing-stetter.com/fileadmin/user_upload/10312276_Brosch%C3%BCre_Fahrmischer_Heavy_Duty_Line__EN__RZ_SCREEN.pdf"),
         ("Liebherr HTM 04", "https://assets-cdn.liebherr.com/assets/api/a3240cce-f77f-4552-a0c5-101c0ad7da88/Original")]


META = "Pictures of a 3D model of a truck-mounted concrete mixer: before and after, close-ups, at work, lengths, grey views and all choices. One ticks what is good, writes remarks and copies the picks as one line."
INTRO = 'The refuse collector and all the other special bodies are then built this way.</p><p>Only the mixer is for your OK here: the cab is not the final one (0883b).'


def text(name):
    own = PICTURES[name][0]
    return f"{BASE.replace('!colour', '') if '!grey' in own else BASE} {own} as={name}"


def tables():
    """The sizes, from the model itself, beside the makers' sheets."""
    import bpy  # noqa: F401
    from types import SimpleNamespace
    from fresing_render.core.vehicles.bodies import mixer as M
    real = {6: (2300, 12.45, 2429, 1029), 7: (2300, 12.45, 2426, 1027), 8: (2300, 12.45, 2503, 1101), 9: (2300, 11.2, 2534, 1089), 10: (2300, 11.2, 2592, 1147), 12: (2400, 10.0, 2633, 1169)}
    rows = ""
    for m3, L in M.SIZES.items():
        g = M.shape(SimpleNamespace(length=L))
        ours = (2000 * g.R, math.degrees(g.t), 1000 * max(g.on(s, r)[2] for s, r in g.prof), 1000 * (g.zm - 1.806 + 1.086))
        cell = lambda k, f: f"<td>{ours[k]:{f}} <small>({real[m3][k]:{f}})</small></td>"                     # noqa: E731, B023
        rows += f"<tr><td>{m3} m³</td><td>{L:.2f} m</td>{cell(0, '.0f')}{cell(1, '.1f')}{cell(2, '.0f')}{cell(3, '.0f')}</tr>"
    return ('<div class="wide"><table><tr><th>Concrete</th><th>Body</th><th>Drum Ø, mm</th><th>Leans, °</th><th>Top above frame, mm</th><th>Chute above frame, mm</th></tr>' + rows
            + "</table></div><p>In brackets: the maker's sheet (Stetter AM 6 – AM 12).</p>")


def write(out, name, meta, intro, blocks, cap, links, extra):
    """The page: blocks to tick, a remark under each, the copy bar."""
    from vehicle_sheet import SCRIPT, STYLE
    e = html.escape
    pic = lambda n: f'<figure><a href="img/{n}.jpg"><img src="img/{n}.jpg" width="1100" height="616" loading="lazy" alt="{e(cap[n])}"></a><figcaption>{e(cap[n])}</figcaption></figure>'  # noqa: E731
    each = ""
    for n, (title, about, names) in enumerate(blocks, 1):
        each += (f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label>' + (f"<p>{e(about)}</p>" if about else "")
                 + f'<div class="six{" one" if len(names) == 1 else " two" if len(names) in (2, 4) else ""}">{"".join(map(pic, names))}</div>' + (extra[title]() if title in extra else "")
                 + f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>')
    links = " · ".join(f'<a href="{e(u)}">{e(t)}</a>' for t, u in links)
    css = STYLE + ("table{border-collapse:collapse;margin:0 0 14px;font-size:15px}td,th{text-align:left;padding:4px 18px 4px 0;border-bottom:1px solid var(--line);white-space:nowrap}"
                   ".wide{overflow-x:auto}.six.one{grid-template-columns:1fr}small{opacity:.7}.top a{color:#9fd0ff}@media(min-width:700px){.six.two{grid-template-columns:1fr 1fr}}")
    (out / "index.html").write_text(
        f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(name)} (0894b)</title><meta name="claude:search" content="{e(meta)}"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<style>{css}</style></head><body><header class="band top"><div class="in"><h1>{e(name)}</h1><p>Tick what is good, write a remark where it is not, then press Copy my picks and paste the line in the chat. '
        f'{intro}</p>'
        f'<p>Real ones to compare with: {links}</p></div></header><main class="band"><div class="in">{each}</div></main>'
        '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="What is missing? (optional)" aria-label="What is missing">'
        f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0894b"))}</script></body></html>\n', encoding="utf-8")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pictures", action="store_true")
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--only", default="")
    o = a.parse_args()
    if o.pictures:
        todo = [n for n in PICTURES if not o.only or n in o.only.split(",")]
        for wide, names in (("1100", [n for n in todo if n[:2] != "o_"]), ("760", [n for n in todo if n[:2] == "o_"])):
            if names:
                subprocess.check_call([sys.executable, str(ROOT / "tools" / "truck_special_sheet.py"), "--out", str(OUT / "img"), "--width", wide, "--samples", "20", "--jobs", str(o.jobs), *map(text, names)])
        return 0
    write(OUT, "Concrete mixer, made again", META, INTRO, BLOCKS, {**BEFORE, **{k: c for k, (_t, c) in PICTURES.items()}}, LINKS, {"Lengths": tables})
    gone = [n for _t, _a, names in BLOCKS for n in names if not (OUT / "img" / f"{n}.jpg").is_file()]
    print("missing pictures:", gone)
    return 1 if gone else 0


if __name__ == "__main__":
    sys.exit(main())
