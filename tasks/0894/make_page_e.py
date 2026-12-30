"""The owner's page for the tanks, cleaning and waste trucks (task 0894e): pictures and tasks/0894_page/e/index.html.

    ~/venv/bin/python tasks/0894/make_page_e.py --pictures [--jobs 4] [--only silo,feed_rear] [--missing] [--main]
    ~/venv/bin/python tasks/0894/make_page_e.py

Every choice of a body gets its picture by itself: a new option needs no line here. The pictures "before" were drawn with the app as it was before this task.
"""
import argparse
import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
OUT = ROOT / "tasks" / "0894_page" / "e"
WIKI = "https://commons.wikimedia.org/wiki/Category:"
HANG = "crane_pose=work crane_turn=0"
# body: title, what it is, what every picture has, where one looks at a choice from, {name: (words, caption)} at work, {…} close by, {field: words it needs to be seen}, three trucks, links
KINDS = {
    "tank_fuel": ("Fuel", "A tank with rooms for diesel and petrol, the pan on top, the cabinet with meters and hoses.", "", "@rear",
                  {"open": ("works=rear lids=open rail=up @rear", "Ready to deliver: lids open, rail up")},
                  {"cabinet": ("lids=open @cam=10.4,2.2,1.6,6.4,0,.9,38", "Meters, pumps, reels and couplings"), "top": ("lids=open rail=up @cam=9.4,4.0,4.4,3.0,0,1.8,40", "Lids, pan and rail on top"), "foot": ("@cam=8.2,5.6,.7,4.6,1.0,.2,42", "The panel along the foot, lamps, signs")},
                  {"boxes": "apron=rail", "tubes": "apron=rail"}, ("axles=4x2 length=4.6", "axles=6x2 length=6.6", "axles=8x4 length=8.8"), [("Fuel trucks", WIKI + "Heating_oil_delivery_trucks")]),
    "tank_milk": ("Milk", "Collects milk on farms: an insulated tank of stainless steel, the cabinet with pump, meter and samples at the rear.", "", "@rear",
                  {"open": ("works=flap lids=work rail=up @rear", "At the farm: cabinet open, lids open")},
                  {"cabinet": ("works=flap lids=work @cam=10.6,2.0,1.5,6.6,0,.9,38", "Pump, air separator, meter, hose, sample bottles"), "hose": ("side=hose @cam=-.2,4.6,1.0,2.0,1.0,.4,42", "The hose coiled at the foot")},
                  {}, ("axles=4x2 length=4.6", "axles=6x2 length=7.0", "axles=8x2 length=8.8"), [("Milk trucks", WIKI + "Milk_tank_trucks")]),
    "tank_water": ("Water", "For dust, plants and washing roads: spray gun, fans at the rear, hose reel, cones.", "", "@rear",
                   {"open": ("lids=open rail=up @rear", "Being filled")},
                   {"rear": ("@cam=8.0,2.6,1.4,4.6,0,.6,40", "Platform, pump, spray fans, reel"), "gun": ("@cam=-1.6,2.6,3.4,.8,0,2.2,44", "The water gun behind the cab")},
                   {}, ("axles=4x2 length=3.8", "axles=4x2 length=5.0", "axles=6x4 length=7.6"), [("Water trucks", WIKI + "Water_tank_trucks")]),
    "silo": ("Silo for powder", "Cement, lime, flour: emptied with air. Two ways to build it: standing with cones, or a tube that tips.", "", "@rear",
             {"tipping": ("style=tipping pose=tipped axles=8x4 length=7.2 @side", "The tipping one, up")},
             {"cones": ("@cam=9,5.4,1.2,4.6,0,.7,44", "Cones, valves, air pipe and hoses"), "rear": ("ladder=rear lids=open @cam=11.4,3.4,3.6,6.0,0,1.8,38", "Ladder at the rear, lids open"), "outlet": ("style=tipping pose=tipped @cam=10.4,3.4,1.0,6.6,0,.1,32", "The tipping one: its outlet, the pipe to the hose")},
             {}, ("axles=6x4 length=5.4", "axles=8x4 length=7.2", "axles=8x4 length=8.8"), [("Silo trucks", WIKI + "Silo_rigid_trucks")]),
    "vacuum": ("Vacuum and sewer", "Sewer: sucks and washes with high pressure, the big reel turns at the rear. Suction: a plain vacuum tank.", "", "@rear",
               {"sucking": ("pose=suck @cam=11.6,-7.4,2.4,5.0,0,.8,34", "Sucking and washing: boom and reel swung out"), "emptied": ("pose=work @side", "Tipped, the rear door open"), "open": ("doors=open @rear", "Side doors open")},
               {"reel": ("@cam=10.4,2.6,1.4,6.2,0,.9,38", "Reel, levers, manometers"), "side": ("doors=open @cam=2.6,5.6,1.2,3.0,1.0,.8,40", "Behind the side doors")},
               {"boom": ""}, ("axles=6x2 length=5.6", "axles=6x2 length=6.4", "axles=8x4 length=7.6"), [("Sewer trucks", "https://en.wikipedia.org/wiki/Vacuum_truck")]),
    "sweeper": ("Road sweeper", "Suction sweeper with its own engine, plate brush and roller under it, leaf hose on top.", "", "@rear",
                {"sweeping": ("pose=sweeping @front", "Sweeping: brushes and suction mouth down"), "tipped": ("pose=tipped @rear", "Tipped"), "open": ("doors=open @cam=.0,6.6,1.4,1.4,0,.7,36", "Engine and fan behind the doors")},
                {"brush": ("pose=sweeping @cam=-1.4,4.6,.0,1.9,.9,-.6,42", "Plate brush, suction mouth, water jets"), "hose": ("@cam=8.0,2.8,2.4,4.0,0,1.5,40", "Leaf hose and rear door")},
                {}, ("axles=4x2 length=4.2", "axles=4x2 length=5.2", "axles=6x2 length=6.0"), [("Street sweepers", WIKI + "Rigid_street_sweeper_trucks")]),
    "gritter": ("Gritter with plough", "Spreads salt with brine; the plough is of its own steps, sides and widths.", "", "@rear",
                {"ploughing": ("front=plough:down @front", "Plough and disc down"), "legs": ("legs=yes @cam=3.4,4.6,.1,2.2,1.0,.1,40", "Legs of its own, folded under the salt box")},
                {"disc": ("@cam=6.9,2.3,-.5,4.5,0,-.35,40", "Chute and spreading disc"), "top": ("@cam=6.4,3.4,3.4,2.2,0,1.4,40", "Salt under the grid"), "plough": ("front=plough:down @cam=-7.4,4.2,.7,-3.2,0,-.5,40", "Plough: rubber edge, springs, marker poles")},
                {}, ("axles=4x2 length=4.0", "axles=4x4 length=4.4", "axles=6x4 length=5.6"), [("Snow ploughs with spreaders", WIKI + "Snowplow_trucks_with_salt_spreaders")]),
    "suction_dig": ("Suction excavator", "New. Digs with air: the arm lies on top, a box with filters collects the soil and tips to the side.", "", "@rear",
                    {"dig": ("pose=dig @cam=12.0,7.6,2.2,5.0,.8,.6,32", "Digging"), "tip": ("pose=tip @cam=13.0,-8.6,2.6,4.0,0,1.2,32", "Emptying to the side"), "open": ("doors=open @rear", "Doors open: fans and filters")},
                    {"mouth": ("pose=dig @cam=10.2,4.6,.2,7.0,1.2,-.4,42", "The suction mouth with its teeth"), "arm": ("@cam=9.4,3.2,2.8,5.2,0,1.8,40", "The arm on the road")},
                    {}, ("axles=6x4 length=5.6", "axles=6x4 length=6.3", "axles=8x4 length=7.6"), [("Suction excavators", WIKI + "Suction_excavators")]),
    "glass_bank": ("Glass and bottle banks", "New. An open box in chambers for white, green and brown glass; the truck's own crane empties the banks.", "", "@cam=10.6,5.6,3.6,3.2,0,1.0,38",
                   {"bell": (f"pose=work {HANG} crane_reach=5 crane_lift=7 @cam=9.6,8.0,3.2,3.0,0,2.7,42", "Emptying a bell"), "pit": (f"pose=work bank=pit crane_size=m {HANG} crane_reach=5 crane_lift=9 @cam=10.6,9.0,3.4,3.0,0,3.4,44", "Emptying an underground container"), "tipped": ("pose=tipped @cam=11.6,7.0,2.2,4.8,0,.8,38", "Tipped, the gates open")},
                   {"glass": ("@cam=6.6,3.0,3.6,3.0,0,1.4,42", "The glass in its chambers")}, {"bank": None}, ("axles=4x2 length=4.4", "axles=6x2 length=5.6", "axles=8x2 length=6.8"), [("Glass collection", WIKI + "Bottle_banks")]),
    "food_waste": ("Food waste, 7.5 t", "New. A light tight tub for kitchen and garden waste with a bin lifter.", "", "@rear",
                   {"lift": ("pose=lift @cam=7.6,5.0,2.0,2.4,0,1.3,36", "Emptying two bins"), "tipped": ("pose=tipped @cam=9.0,5.4,1.6,2.6,0,.6,36", "Tipped"), "closed": ("style=closed @rear", "The closed one")},
                   {"lifter": ("@cam=6.6,2.4,1.4,3.0,0,.5,40", "Lifter, comb, control box")}, {"bin_look": "pose=lift", "bins": "pose=lift", "cover": "", "carries": "cover=none"},
                   ("axles=4x2 length=3.6", "axles=4x2 length=3.8", "axles=4x2 length=4.0"), [("Small waste trucks", WIKI + "Waste_collection_vehicles")]),
    "feed": ("Animal feed", "New. Four to six chambers; an auger with a long arm or a blower with hoses empties them.", "", "@rear",
             {"auger": ("pose=work @cam=16.5,-11.0,2.6,6.4,-3.2,2.4,40", "The auger swung over a silo"), "blower": ("unload=blower pose=work @cam=13.6,-5.4,1.8,7.0,-.4,.2,34", "Blowing feed through the hose"), "filled": ("lids=open rail=up @cam=11.0,5.0,4.8,3.6,0,1.6,36", "Being filled from above")},
             {"rear": ("@cam=11.0,2.8,1.4,7.2,0,1.0,40", "Weighing screen, levers, ladder")}, {"carries": "lids=open"}, ("axles=6x2 length=5.6", "axles=6x2 length=7.2", "axles=8x2 length=8.6"), []),
    "tank_gas": ("Gas in bulk", "New. Propane under pressure, or cold liquid gas (nitrogen) in a double tank with its vaporiser.", "", "@rear",
                 {"propane": ("pose=work @cam=12.6,7.0,2.0,4.6,.6,.3,36", "Delivering propane"), "cold": ("style=cold pose=work @cam=12.6,7.0,2.0,4.6,.6,.3,36", "Delivering cold liquid gas")},
                 {"cabinet": ("pose=work @cam=9.4,2.2,1.4,5.6,0,.9,38", "Pump, meter, valves and reel"), "cold_cabinet": ("style=cold pose=work @cam=9.4,2.2,1.4,5.6,0,.9,38", "Cold gas: frost on the pipes, gauges, pump")},
                 {}, ("axles=4x2 length=4.6", "axles=4x2 length=5.8", "axles=6x2 length=8.4"), [("Gas trucks", WIKI + "LPG_tank_trucks")]),
    "refuse_side": ("Refuse: side loader", "New, after your photo. The arm behind the cab takes a bin from the kerb and turns it over the hopper; the driver stays in the cab.", "", "@cam=-6.0,-9.0,2.8,2.0,0,1.0,38",
                    {"grab": ("pose=grab @cam=-4.6,-7.6,1.8,1.4,-1.2,.5,40", "The arm out: it takes the bin"), "lift": ("pose=lift @cam=-4.6,-7.6,2.6,1.4,-.6,1.5,40", "The bin over the hopper"), "tipped": ("pose=tipped @rear", "The whole container tips, rear door up")},
                    {"arm": ("@cam=-2.0,-5.2,1.4,1.2,-.9,.6,44", "The arm at rest"), "hopper": ("@cam=-1.6,-4.6,4.4,1.1,0,1.4,42", "In the hopper"), "hand": ("pose=grab @cam=-1.8,-6.4,.6,1.1,-2.2,-.2,46", "The hand round the bin")},
                    {"bin_look": "pose=lift", "carries": ""}, ("axles=6x2 length=5.4", "axles=6x2 length=6.6", "axles=8x2 length=7.8"), [("Side loaders", "https://en.wikipedia.org/wiki/Garbage_truck#Side_loaders")]),
    "refuse_front": ("Refuse: front loader", "New: the American kind. Two arms swing a steel container over the cab.", "", "@front",
                     {"grab": ("pose=grab @front", "Forks in the container"), "lift": ("pose=lift @cam=-13.0,11.0,2.6,.6,0,2.2,30", "Over the cab, the lids fall open"), "tipped": ("pose=tipped @rear", "Rear door up, emptied")},
                     {"arm": ("@cam=-1.2,5.6,1.6,1.4,1.1,.9,42", "The arm on its pin, its ram"), "container": ("pose=grab @cam=-10.4,5.0,1.5,-3.0,0,.1,44", "The container of shops and flats")},
                     {"carries": "pose=grab"}, ("axles=6x4 length=5.8", "axles=6x4 length=7.0", "axles=8x4 length=8.2"), [("Front loaders", "https://en.wikipedia.org/wiki/Garbage_truck#Front_loaders")]),
    "refuse_crane": ("Refuse: with crane for underground containers", "New, after your photo. A rear loader with a hopper on its tail; the crane behind the cab lifts the container out of the ground.", "crane_size=l", "@rear",
                     {"work": (f"pose=work {HANG} crane_reach=5.3 crane_lift=9 @cam=13.6,8.6,3.6,4.6,0,3.0,42", "The container over the hopper, its floor open"), "tipped": ("pose=tipped @side", "Tail up, emptied")},
                     {"hopper": ("@cam=11.0,3.4,3.6,5.8,0,1.9,40", "The hopper on the tail with its screens")}, {}, ("axles=6x2 length=5.0", "axles=6x2 length=6.0", "axles=8x2 length=7.0"), [("Underground containers", WIKI + "Underground_waste_collection_trucks")]),
    "refuse_drum": ("Refuse: turning drum", "New. The drum turns while loading; a screw inside carries the waste forward and out again.", "", "@rear",
                    {"lift": ("pose=lift @cam=12.0,6.0,2.0,6.0,0,.7,36", "Lifting bins"), "tipped": ("pose=tipped @side", "Tail up, emptied")},
                    {"drum": ("@cam=5.4,5.8,1.6,4.4,0,1.2,44", "Where the drum meets the tail: collar, ring, the weld of the screw"), "mouth": ("@cam=11.4,1.6,1.6,6.4,0,1.0,40", "The feed mouth with the screw behind it")}, {"bin_look": "pose=lift"}, ("axles=4x2 length=5.0", "axles=6x2 length=7.0", "axles=8x2 length=8.0"), []),
}
EXTRA = {"low_cab": ("refuse design=truck_electric cab=low_entry axles=6x2 @front", "Your third photo: the rear loader (0894b) with the electric low-entry cab. The app had both already")}
BEFORE = ("tank_fuel", "tank_milk", "tank_water", "silo", "vacuum", "sweeper", "gritter")


def rows():
    """{picture: (what is drawn, caption, which tool)} of every kind, and the blocks of the page."""
    import bpy  # noqa: F401
    from fresing_render.core.vehicles import truck_frame as F
    pics, blocks = {}, []
    for body, (title, about, base, opt, work, close, need, trucks, links) in KINDS.items():
        m = F.module("body", body)
        g = f"{body} {base} guards=metal"
        own = {"rear": ("@rear", "New, rear corner"), "front": ("@front", "New, front corner"), "side": ("@side", "Side"), "grey": ("!grey @rear", "Grey"), "grey_near": ("!grey level=near @rear", "Grey, the lighter model for 5 m and further")}
        own |= {f"l{k + 1}": (f"{t} @side", f"{t.split()[0][5:]}, body {float(t.split('length=')[1]):.2f} m") for k, t in enumerate(trucks)}
        own |= {f"w_{k}": x for k, x in work.items()} | {f"c_{k}": x for k, x in close.items()}
        choices = []
        for f in m.fields:
            if f.sort != "one" or f.id in ("pose", "livery") or need.get(f.id, "") is None:
                continue
            for o in f.options[1:]:
                own[f"o_{f.id}_{o.id}"] = (f"{need.get(f.id, '')} {f.id}={o.id} {opt}", f"{f.label}: {o.label}")
                choices.append(f"{body}_o_{f.id}_{o.id}")
        for k, (t, c) in own.items():
            pics[f"{body}_{k}"] = (f"{g} {t}" + ("" if "!grey" in t else " !colour") + ("" if "level=" in t else " level=close"), c, "sheet")
        ready = [f"{body}_r_{r.id}" for r in m.ready]
        for r in m.ready:
            pics[f"{body}_r_{r.id}"] = (f"{body} {base} guards=metal ready={r.id} @front", r.label, "paint")
        n = lambda *ks: [f"{body}_{k}" for k in ks]                                                        # noqa: E731
        first = [f"before_{body}_rear", f"{body}_rear", f"before_{body}_front", f"{body}_front"] if body in BEFORE else n("rear", "front")
        shown = [("Before and after" if body in BEFORE else "New", first), ("Side", n("side")), ("At work", n(*(f"w_{k}" for k in work))), ("Close by", n(*(f"c_{k}" for k in close))), ("Ready paints", ready)]
        shown += [("Three truck lengths", n("l1", "l2", "l3")), ("Grey", n("grey", "grey_near")), ("All other choices", choices)]
        if body == "refuse_crane":
            pics["low_cab"] = (EXTRA["low_cab"][0] + " guards=metal !colour level=close", EXTRA["low_cab"][1], "sheet")
            shown.insert(2, ("Low-entry cab", ["low_cab"]))
        blocks.append((body, title, about, shown, links))
        if body in BEFORE:
            pics |= {f"before_{body}_{s}": ("", f"Before, {s} corner", "before") for s in ("rear", "front")}
    return pics, blocks


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pictures", action="store_true")
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--only", default="", help="names or beginnings, by commas")
    a.add_argument("--missing", action="store_true")
    a.add_argument("--main", action="store_true", help="only corners, at work and close by: what the review looks at")
    a.add_argument("--before", default="", help="a checkout of the app as it was: draws the pictures before")
    o = a.parse_args()
    pics, blocks = rows()
    if o.before:
        texts = [f"{b} guards=metal @{s} !colour level=close as=before_{b}_{s}" for b in BEFORE for s in ("rear", "front")]
        return subprocess.call([sys.executable, str(Path(o.before) / "tools" / "truck_special_sheet.py"), "--out", str(OUT / "img"), "--width", "800", "--samples", "12", "--jobs", str(o.jobs), *texts])
    if o.pictures:
        (OUT / "img").mkdir(parents=True, exist_ok=True)
        chosen = lambda n: (not o.only or any(n.startswith(q) for q in o.only.split(","))) and not (o.missing and (OUT / "img" / f"{n}.jpg").is_file()) and (not o.main or n.split("_")[-1] in ("rear", "front") or "_w_" in n or "_c_" in n)    # noqa: E731
        todo = {n: p for n, p in pics.items() if p[2] != "before" and chosen(n)}
        for tool, wide, names in (("truck_special_sheet.py", "800", [n for n, p in todo.items() if p[2] == "sheet" and "_o_" not in n]), ("truck_special_sheet.py", "640", [n for n in todo if "_o_" in n]), ("body_paint_sheet.py", "640", [n for n, p in todo.items() if p[2] == "paint"])):
            if names:
                subprocess.call([sys.executable, str(ROOT / "tools" / tool), "--out", str(OUT / "img"), "--width", wide, "--samples", "12", "--jobs", str(o.jobs), *(f"{todo[n][0]} as={n}" for n in names)])
        return 0
    from vehicle_sheet import SCRIPT, STYLE
    e = html.escape
    pic = lambda n: f'<figure><a href="img/{n}.jpg"><img src="img/{n}.jpg" width="800" height="448" loading="lazy" alt="{e(pics[n][1])}"></a><figcaption>{e(pics[n][1])}</figcaption></figure>'  # noqa: E731
    each, n, shown = "", 0, []
    for body, title, about, parts, links in blocks:
        n += 1
        real = (" Real ones: " + " · ".join(f'<a href="{e(u)}">{e(t)}</a>' for t, u in links)) if links else ""
        inner = ""
        for k, (what, names) in enumerate(parts):
            names = [q for q in names if q in pics]
            if not names:
                continue
            shown += names
            how = " one" if len(names) == 1 else " two" if len(names) in (2, 4) else ""
            grid = f'<div class="six{how}">{"".join(map(pic, names))}</div>'
            inner += f"<h3>{e(what)}</h3>{grid}" if k < 5 else f"<details><summary>{e(what)} ({len(names)})</summary>{grid}</details>"
        each += (f'<section class="d" id="{body}"><label class="h"><input type="checkbox" id="t{n}" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label><p>{e(about)}{real}</p>{inner}'
                 f'<input type="text" id="r{n}" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>')
    css = STYLE + (".six.one{grid-template-columns:1fr}.top a,main a{color:#9fd0ff}main a{color:#1667a8}h3{margin:18px 0 6px;font-size:1rem}details{margin:12px 0}summary{cursor:pointer;font-weight:600;padding:8px 0}"
                   "@media(min-width:700px){.six.two{grid-template-columns:1fr 1fr}}")
    clip = '<section><h2>What moves</h2><video controls muted playsinline preload="metadata" src="clip.mp4" style="width:100%;max-width:960px"></video></section>' if (OUT / "clip.mp4").is_file() else ""
    menu = " · ".join(f'<a href="#{b}">{e(t)}</a>' for b, t, *_ in blocks)
    (OUT / "index.html").write_text(
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Tanks, cleaning and waste trucks (0894e)</title><meta name="claude:search" content="Pictures of 3D models of sixteen truck bodies: tanks, silo, vacuum, sweeper, gritter, suction excavator, '
        'glass banks, food waste, feed, gas and four refuse trucks. One ticks what is good, writes remarks and copies the picks as one line."><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<style>{css}</style></head><body><header class="band top"><div class="in"><h1>Tanks, cleaning and waste trucks</h1><p>Seven made again, five new, and four more waste trucks after your photos. Tick what is good, write a remark where it is not, then press Copy my picks and paste the line in the chat.</p>'
        f'<p>Only the bodies are for your OK here: the cab is not the final one (0883b).</p><p>{menu}</p></div></header>'
        f'<main class="band"><div class="in">{clip}{each}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="What is missing? (optional)" aria-label="What is missing">'
        f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0894e"))}</script></body></html>\n', encoding="utf-8")
    left = [k for k in pics if k not in shown]
    gone = [k for k in shown if not (OUT / "img" / f"{k}.jpg").is_file()]
    print("kinds:", len(blocks), "pictures:", len(shown), "not shown:", left, "missing:", len(gone), gone[:8])
    return 1 if gone or left else 0


if __name__ == "__main__":
    sys.exit(main())
