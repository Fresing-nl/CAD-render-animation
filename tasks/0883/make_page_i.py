"""The owner's page for the special truck bodies (task 0883i): the pictures (tools/truck_special_sheet.py) and tasks/0883_page/i/index.html.

    ~/venv/bin/python tasks/0883/make_page_i.py --pictures [--jobs 2] [--only tank_fuel,winch]
    ~/venv/bin/python tasks/0883/make_page_i.py
"""
import argparse
import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "tasks" / "0883_page" / "i"

# id: title, what it is and what one can choose, [(picture text after the id, caption)], [(piece, against what, real mm, ours mm)]
BODIES = {
    "tank_fuel": ("Tank for fuel", "4.60 – 8.80 m. Flat or oval tank; painted or bright; one compartment per 1.35 m, each with its lid; hose tubes; a cabinet with the valves on the frame.",
                  [("lids=open left=battery,fuel_cabinet:open @top !colour", "Lids open"), ("length=4.6 @side !colour", "4.60 m long"), ("length=6.6 @side !colour", "6.60 m long"), ("length=8.8 @side !colour", "8.80 m long")],
                  [("Hoops round the tank", "in front of its skin", 12), ("Lids", "above the tank", 100), ("Valve cabinet behind its shutter", "deep", 370)]),
    "tank_milk": ("Tank for milk", "4.60 – 8.80 m. Round or oval, stainless or painted; the pump cabinet at the rear opens.", [("lids=open @rear !colour", "Cabinet open: pump, reel, meter")],
                  [("Pump cabinet at the rear", "deep", 715), ("Gap between its two doors", "wide", 8), ("Hoops round the tank", "in front of its skin", 12)]),
    "tank_water": ("Tank for water", "3.60 – 7.60 m. Round or oval; spray bar, water gun on the roof, pump, hose reel.", [], [("Hoops round the tank", "in front of its skin", 12), ("Spray bar", "below the frame's upper edge", 195)]),
    "silo": ("Silo for powder", "5.40 – 8.80 m. With cones below, or tipping; blower and filter on the frame's side.", [("style=tipping pose=tipped @rear !colour", "Tipped to empty")], [("Cones", "below the tank", 600), ("Hoops round the tank", "in front of its skin", 12)]),
    "mixer": ("Concrete mixer", "5.20 – 6.95 m = 7 to 12 m³. The drum turns on its slanting axis; water tank on top or at the side; blades inside.", [("pose=work @rear !colour", "Chute out, at work")], [("Hopper", "deep", 580), ("Weld seams of the drum", "in front of it", 6)]),
    "concrete_pump": ("Concrete pump", "8.20 – 9.40 m. Boom in four sections, folded; four legs that swing out; hopper with its grid, pump cylinders, water and oil tank.", [("pose=work @rear !colour", "Boom up, on its legs")], [("Pipe beside the boom", "gap between them", 34), ("Links at the hinges", "thick", 20), ("Hopper", "deep", 610)]),
    "refuse": ("Refuse collector", "6.60 – 7.80 m. Round sides with creases, or square with deep ribs; steps or none.", [("style=square @front !colour", "Square with ribs"), ("pose=lift @rear !colour", "Lifting two bins"), ("pose=tipped @rear !colour", "Tailgate up")],
               [("Ribs, square body", "in front of the side", 62), ("Ribs, round body", "in front of the side", 30), ("Loading opening behind its sill", "deep", 1420)]),
    "vacuum": ("Vacuum and sewer truck", "5.60 – 7.60 m. Sewer (with water tanks and a high-pressure reel) or suction only; hose on its boom.", [("doors=open pose=work @rear !colour", "Rear door open, tank tipped")], [("Rings round the tank", "in front of its skin", 45), ("Pump room behind its door", "deep", 435)]),
    "sweeper": ("Road sweeper", "4.20 – 6.00 m. Hopper with sloping or upright rear; brush and nozzle left, right or both; wide brush across.", [("pose=tipped @rear !colour", "Hopper tipped")], [("Frame round the hopper's side", "in front of the panel", 40), ("Ribs on it", "in front of the panel", 35)]),
    "road_works": ("Road works", "3.60 – 6.60 m. Lockers or one large board carrier; arrow board folded, left, right; cones and signs.", [("board=left @rear !colour", "Arrow board up, to the left"), ("board=right rear=lamps,crash_cushion:down @rear !colour", "With crash cushion, on the road"), ("doors=open @rear !colour", "Lockers open")],
                   [("Lamps on the arrow board", "in front of the board", 22), ("Cabinet behind the cab", "deep", 950)]),
    "gritter": ("Gritter with plough", "3.40 – 5.60 m. Open grid or cover; brine tanks yellow, grey or none; the plough is a thing on the front: left, right, straight, 2.60 – 3.40 m.", [("carries=empty @top !colour", "Empty: the grid and the belt"), ("top=cover @rear !colour", "With its cover")],
                [("Ribs of the hopper", "in front of the plate", 55), ("Rim along the top", "in front of the plate", 35)]),
    "slide_bed": ("Recovery, sliding bed", "5.00 – 7.00 m. Aluminium or steel; a covered car, a crate or empty. The user's own machine can stand on it.", [("pose=down carries=none @rear !colour", "Down to the road"), ("carries=crate @front !colour", "A machine in its crate")], [("Slot along the bed's edge", "deep", 35), ("Ribs in the bed", "above the floor", 6), ("Bearers under it", "high", 63)]),
    "heavy_recovery": ("Recovery, boom and underlift", "5.60 – 7.40 m. Lockers all along, boom in two sections, two winches, underlift, stabilisers.", [("pose=work doors=open @rear !colour", "At work, lockers open")], [("Doors", "gap round them", 6), ("Lockers", "deep", 585)]),
    "car_transporter": ("Car transporter", "6.60 – 9.40 m. Two decks, the upper one over a low cab; cars under their transport covers (no make).", [("pose=loading carries=upper @rear !colour", "Upper deck down, ramps out"), ("carries=none @front !colour", "Empty")], [("Edges of the wheel tracks", "above the plate", 28), ("Posts", "outside the upper deck's beams", 155)]),
    "cherry_picker": ("Cherry picker", "4.40 – 6.60 m. Turret, boom in three sections, jib and basket; four outriggers.", [("pose=work @rear !colour", "Up, on its feet")], [("Sections in each other", "step from one to the next", 30), ("Turret cover", "outside the cheek", 135)]),
    "workshop": ("Workshop and service", "3.40 – 7.00 m, 1.90 – 2.40 m high inside. Lockers with doors, lockers with shutters, or a room to stand in.", [("doors=open @rear !colour", "Lockers open"), ("style=room doors=open @rearright !colour", "Workshop to stand in, open"), ("style=shutters @rear !colour", "With shutters")],
                 [("Doors", "gap round them", 6), ("Field pressed into a door", "behind the edge", 8), ("Lockers", "deep", 485)]),
    "cable_drums": ("Cable-drum carrier", "3.20 – 8.00 m = 1 to 3 drums. Arms that lift them or rollers that turn them; wood or steel; thick or thin cable; black or red.", [("flange=steel cable=thin @rear !colour", "Steel drums, thin cable"), ("holds=rollers @rear !colour", "On rollers"), ("pose=work @rear !colour", "At work")],
                    [("Cable", "below the flange's rim", 138), ("Boards of a wooden drum", "thick", 35)]),
    "winch": ("Mobile winch", "4.70 – 6.40 m, 50 – 100 kN. Two grooved capstans, rope store with its guide, engine, pull panel; cover or none.", [("pose=work canopy=yes @rear !colour", "Anchor plate in the ground, rope out")], [("Grooves in the capstans", "deep", 30), ("Louvres on the hood", "in front of the hood", 19)]),
}
FIXED = [("@front !colour level=close", "colour, front"), ("@rear !colour level=close", "colour, rear"), ("@front !grey level=close", "grey, Close-up, front"), ("@rear !grey level=close", "grey, Close-up, rear"), ("@rear !grey level=near", "grey, Normal, rear")]
TOP = [("lineup @front !colour", "All 18 on trucks that suit them (Normal)"), ("heavy_recovery doors=open @rear !dusk level=close", "Dusk, lamps on: recovery"), ("road_works board=left @rear !dusk level=close", "Dusk: arrow board"),
       ("cable_drums @rear !dusk level=close", "Dusk: cable drums")]


def texts(i):
    return [f"{i} {t}" for t, _ in FIXED] + [f"{i} {t} level=close" for t, _ in BODIES[i][2]]


def main():
    from truck_special_sheet import name_of
    a = argparse.ArgumentParser()
    a.add_argument("--pictures", action="store_true")
    a.add_argument("--jobs", type=int, default=2)
    a.add_argument("--only", default="")
    o = a.parse_args()
    ids = [i for i in BODIES if not o.only or i in o.only.split(",")]
    if o.pictures:
        todo = ([t for t, _ in TOP] if not o.only else []) + [t for i in ids for t in texts(i)]
        return subprocess.call([sys.executable, str(ROOT / "tools" / "truck_special_sheet.py"), "--out", str(OUT / "img"), "--width", "900", "--samples", "20", "--jobs", str(o.jobs), *todo])
    from vehicle_sheet import SCRIPT, STYLE
    e = html.escape
    pic = lambda t, c: f'<figure><a href="img/{name_of(t)}"><img src="img/{name_of(t)}" width="900" height="504" loading="lazy" alt="{e(c)}"></a><figcaption>{e(c)}</figcaption></figure>'  # noqa: E731
    each = ""
    for n, (i, (title, about, more, deep)) in enumerate(BODIES.items(), 1):
        rows = "".join(f"<tr><td>{e(p)}</td><td>{e(w)}</td><td>{mm} mm</td></tr>" for p, w, mm in deep)
        shots = "".join(pic(f"{i} {t}", c) for t, c in FIXED) + "".join(pic(f"{i} {t} level=close", c) for t, c in more)
        each += (f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{i}"><h2>{n} · {e(title)}</h2></label><p>{e(about)}</p><div class="six">{shots}</div>'
                 f'<table><tr><th>Piece</th><th>Where</th><th>Depth in ours</th></tr>{rows}</table>'
                 f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>')
    contents = " · ".join(f'<a href="#d{n}">{n} {e(BODIES[i][0])}</a>' for n, i in enumerate(BODIES, 1))
    css = STYLE + "table{border-collapse:collapse;margin:0 0 14px;font-size:15px}td,th{text-align:left;padding:4px 18px 4px 0;border-bottom:1px solid var(--line)}"
    (OUT / "index.html").write_text(
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Special truck bodies (0883i)</title><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<style>{css}</style></head><body><header class="band top"><div class="in"><h1>Special truck bodies</h1><p>18 bodies, each on a truck that suits it. Tick every body that is good, write a remark where it is not, '
        'then press Copy my picks and paste the line in the chat.</p><p>The cab is the building-site cab as task 0883a has it, not the final one (0883b); the chassis is still plain (0883e). Only the bodies are for your OK here.</p></div></header>'
        f'<section class="band"><div class="in"><div class="six" style="grid-template-columns:1fr">{pic(*TOP[0])}</div><div class="six">{"".join(pic(*t) for t in TOP[1:])}</div><p>{contents}</p></div></section><main class="band"><div class="in">{each}</div></main>'
        '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="What is missing? (optional)" aria-label="What is missing">'
        f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0883i"))}</script></body></html>\n', encoding="utf-8")
    gone = [t for t in [t for t, _ in TOP] + [t for i in BODIES for t in texts(i)] if not (OUT / "img" / name_of(t)).is_file()]
    print("missing pictures:", gone)
    return 1 if gone else 0


if __name__ == "__main__":
    sys.exit(main())
