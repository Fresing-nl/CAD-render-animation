"""The page for the owner's OK of task 0893c: ``tasks/0893_page/c/`` (by hand, not part of the app).

    ~/venv/bin/python tasks/0893/make_page_c.py list <list.json>     (the shots, for tools/truck_body_sheet.py)
    ~/venv/bin/python tasks/0893/make_page_c.py page                 (index.html from what is there)
"""
from __future__ import annotations

import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tasks", "0893_page", "c")
OPEN = dict(aim=[.68, 1.9], zoom=1.35)
SIDE = dict(turn=112, aim=[.62, 1.7], zoom=1.25)
REAR = dict(turn=160, aim=[.80, 1.7], zoom=1.75)
UP = dict(aim=[.62, 2.5], zoom=1.0)
HIGH = dict(turn=150, aim=[.66, 1.8], zoom=1.35, eye=5.2)
NEAR = dict(turn=135, aim=[.85, 1.5], zoom=2.6)
HEAPS = (("sand", "Sand"), ("gravel", "Gravel"), ("soil", "Soil"), ("rubble", "Rubble"), ("asphalt", "Asphalt"), ("wood_chips", "Wood chips"), ("grain", "Grain"), ("snow", "Snow"))
PIECES = (("bricks", "Bricks"), ("blocks", "Concrete blocks"), ("plasterboard", "Plasterboard"), ("big_bags", "Big bags"), ("rings", "Concrete rings"), ("packs", "Packs of boards"), ("scaffolding", "Scaffolding"), ("cages", "Mesh boxes"))


def each(field, pairs, view=OPEN, **own):
    return [(say, {**own, field: x}, view) for x, say in pairs]


AF = dict(turn=160, aim=[.72, 2.2], zoom=1.25)
EDGE = dict(turn=125, aim=[.80, 1.15], zoom=3.4, eye=1.9)
FRONT = dict(turn=40, aim=[.55, 5.2], zoom=2.4, eye=6.5)
LEFT = dict(OPEN, turn=-142)


LOGS = dict(turn=152, aim=[.72, 1.9], zoom=1.5)
PILES = [("The standard: spruce, 5 m, 20–35 cm, full", {}, LOGS), ("Birch, 3 m, two stacks, crooked", dict(wood="birch", log_long=3.0, crook="crooked"), LOGS), ("Oak, 30–70 cm", dict(wood="oak", log_thin=30, log_thick=70), LOGS),
         ("Pine under snow", dict(wood="pine", state="snow"), LOGS), ("Peeled poles, 10–20 cm", dict(wood="poles", log_thin=10, log_thick=20), LOGS), ("Boards in packs", dict(wood="packs"), LOGS)]
KINDS = [("Glass", "a_frame", dict(cargo="glass"), "RAL 5010", OPEN), ("Stone slabs", "a_frame", dict(cargo="stone"), "RAL 3020", OPEN), ("Steel coils in wells", "coil_well", dict(cargo="coils"), "RAL 7024", OPEN), ("Gas bottles", "gas_bottles", dict(cargo="bottles"), "RAL 2004", OPEN),
         ("Straw, round bales", "bales", dict(cargo="straw"), "RAL 6018", OPEN), ("Trees", "plants", dict(cargo="trees"), "RAL 6005", OPEN), ("Portable toilets", "toilets", dict(cargo="toilets"), "RAL 9010", dict(turn=125, aim=[.62, 1.9], zoom=1.25)),
         ("Side tipper", "side_tipper", dict(pose="right"), "RAL 1003", OPEN), ("Grain and wood chips", "grain_tipper", dict(cargo="grain", cover="none"), "RAL 6018", OPEN), ("Pushes its load out", "push_out", dict(pose="out", pushed=50, cargo="wood_chips"), "RAL 3020", OPEN),
         ("Bricks on a flat bed, with a crane", "flat", dict(cargo="bricks", crane="loader"), "RAL 5010", OPEN), ("Container with a tank on the hook lift", "hook_lift", dict(kind="tank"), "RAL 2004", OPEN)]
# body: (title, words, paint, axles, [(the choice as named in the app, words or "", [(caption, choices, view)])])
SHEETS = {
    "timber": ("Timber, with stakes", "Another pile (1 to 99) gives other logs of the same kind; the same number always gives the same pile.", "RAL 6018", "6x4", [
        ("Wood", "", each("wood", (("spruce", "Spruce"), ("pine", "Pine"), ("birch", "Birch"), ("beech", "Beech"), ("oak", "Oak"), ("mixed", "Mixed"), ("poles", "Peeled poles"), ("beams", "Sawn beams"), ("packs", "Boards in packs")), LOGS)),
        ("Log length · stacks", "In half metres from 2 to 7 m.", [("2 m", dict(log_long=2.0), SIDE), ("4 m", dict(log_long=4.0), SIDE), ("7 m", dict(log_long=7.0), SIDE), ("3 m, one stack only", dict(log_long=3.0, stacks=1), SIDE)]),
        ("Thinnest and thickest log", "From 8 to 80 cm.", [("8–12 cm", dict(log_thin=8, log_thick=12), LOGS), ("60–80 cm", dict(log_thin=60, log_thick=80), LOGS)]),
        ("How full · another pile", "", [("30 %", dict(fill=30), LOGS), ("60 %", dict(fill=60), LOGS), ("Pile 2", dict(pile=2), LOGS)]),
        ("The wood is", "", each("state", (("fresh", "Freshly cut"), ("dry", "Dry and grey"), ("snow", "Under snow")), LOGS)),
        ("Logs are", "Seen best on long logs.", each("crook", (("straight", "Straight"), ("little", "Slightly bent"), ("crooked", "Crooked")), HIGH)),
        ("Stakes", "", [("Steel, painted", dict(look="steel"), SIDE), ("Aluminium", dict(look="alu"), SIDE), ("1.4 m high", dict(stake_height=1.4), SIDE), ("2.6 m high", dict(stake_height=2.6), SIDE), ("2 pairs", dict(pairs=2), SIDE), ("6 pairs, evenly along the bed", dict(pairs=6, spread="even"), SIDE)]),
        ("Wall behind the cab", "Shown without logs.", each("front", (("bars", "High, with bars"), ("sheet", "High, closed"), ("low", "Low"), ("none", "None")), OPEN, cargo="empty"))]),
    "flat": ("Flat bed", "", "RAL 5010", None, [
        ("On it", "", each("cargo", (("empty", "Empty"), ("pallets", "Pallets"), ("drums", "Cable drums"), ("pipes", "Steel pipes"), *PIECES))),
        ("How full · stakes · rail", "", [("30 %", dict(cargo="bricks", fill=30), OPEN), ("3 stakes on each side", dict(side_stakes=3), OPEN), ("5 stakes, 2 m high", dict(side_stakes=5, side_stakes_high=2.0), OPEN), ("Lashing rail along the edge", dict(track="rail"), EDGE), ("14 lashing rings on each side", dict(rings_side=14), EDGE), ("No lashing rings", dict(rings_side=0), EDGE)]),
        ("Look · front wall", "", [("Wooden floor", {}, OPEN), ("Aluminium", dict(look="alu"), OPEN), ("Painted steel", dict(look="steel"), OPEN), ("High, with bars", dict(head="mesh"), OPEN), ("Low", dict(head="low"), OPEN), ("None", dict(head="none"), OPEN), ("2.2 m high", dict(head_height=2.2), OPEN)])]),
    "drop_side": ("Drop sides", "Pallets, pipes, bricks and the other piece goods are the same as on the flat bed.", "RAL 5010", None, [
        ("On it: loose material", "The same eight heaps lie in every tipper, skip and container.", each("cargo", HEAPS, HIGH)),
        ("Sides", "", [*each("sides", (("closed", "Up"), ("right", "Right side down"), ("rear", "Rear board down"), ("open", "All down"))), ("Left side down", dict(sides="left"), LEFT), ("One by one: here right 1 and the rear", dict(sides="single", down=["r1", "rear"]), OPEN)]),
        ("Look · height · boards", "", [("Aluminium", {}, OPEN), ("Painted", dict(look="paint"), OPEN), ("Wood", dict(look="wood"), OPEN), ("0.4 m high", dict(side_height=.4), OPEN), ("1 m high", dict(side_height=1.0), OPEN), ("2 boards on each side", dict(panels=2), OPEN), ("4 boards on each side", dict(panels=4), OPEN)]),
        ("Stakes · cover", "", [("As high as the sides", {}, OPEN), ("Tall, for long loads", dict(stakes="tall"), OPEN), ("Taken out", dict(stakes="none"), OPEN), ("Cloth on hoops", dict(hoops="cloth"), OPEN), ("Hoops, no cloth", dict(hoops="bare"), OPEN)])]),
    "tipper": ("Tipper", "", "RAL 1003", "6x4", [
        ("Tailgate", "", [q for x, say in (("top", "Hangs from above"), ("chute", "With a chute"), ("bottom", "Folds down"), ("doors", "Two doors")) for q in ((say, dict(tailgate=x), REAR), (say + ", tipped", dict(tailgate=x, pose="up"), dict(turn=150, aim=[.7, 2.2], zoom=1.05)))]),
        ("Shape · sides", "", [("Square, posts", {}, OPEN), ("Folded, few posts", dict(look="smooth"), OPEN), ("Half round", dict(shape="half_round"), OPEN), ("Insulated, for asphalt", dict(shape="insulated"), OPEN), ("0.6 m high", dict(height=.6), OPEN), ("1.8 m high", dict(height=1.8), OPEN), ("Boards on top, 0.4 m", dict(boards=.4), OPEN)]),
        ("Tipped by · cover · ladder", "", [("15°", dict(pose="up", tilt=15), UP), ("50°", dict(pose="up", tilt=50), UP), ("Cloth", dict(cover="tarp"), OPEN), ("With its ladder at the front", {}, dict(turn=40, aim=[.35, 1.9], zoom=1.9)), ("Without", dict(ladder="none"), dict(turn=40, aim=[.35, 1.9], zoom=1.9))])]),
    "tipper_three": ("Three-way tipper", "Heaps, how full and tailgates as on the tipper.", "RAL 3020", None, [
        ("Position", "", each("pose", (("rest", "Down"), ("rear", "Tipped to the rear"), ("left", "Tipped to the left"), ("right", "Tipped to the right")), UP)),
        ("Sides open", "", [("Fold down", dict(pose="right"), OPEN), ("Hang from above", dict(pose="right", hang="above"), OPEN)]),
        ("Look · height", "", [("Steel", {}, OPEN), ("Aluminium sides", dict(look="alu"), OPEN), ("1.2 m high", dict(height=1.2), OPEN)])]),
    "hook_lift": ("Hook lift", "Heaps and piece goods as on the drop sides.", "RAL 2004", "6x4", [
        ("Container", "", each("kind", (("open", "Open"), ("closed", "With lids"), ("flat", "Flat"), ("crane", "Flat with a crane"), ("tank", "Tank"), ("workshop", "Workshop"), ("box", "Closed box"), ("none", "None")))),
        ("Length · height", "The arm slides to the container's length.", [("4 m long", dict(long=4.0), SIDE), ("7 m long", dict(long=7.0), SIDE), ("0.6 m high", dict(height=.6), SIDE), ("2.2 m high", dict(height=2.2, long=5.0), SIDE)]),
        ("Position · doors · over the load", "", [("Setting it down", dict(pose="setting"), dict(turn=112, aim=[.75, 1.7], zoom=.95)), ("Setting it down, 24°", dict(pose="setting", angle=24.0), dict(turn=112, aim=[.75, 1.7], zoom=.95)), ("Rear doors open", dict(doors="open"), REAR), ("Net", dict(cargo="rubble", net="net"), HIGH), ("Cloth", dict(cargo="rubble", net="cloth"), HIGH)])]),
    "skip_loader": ("Skip loader", "Heaps, net and cloth as on the hook lift.", "RAL 1003", None, [
        ("Skip", "", each("kind", (("open", "Open"), ("flap", "With a flap at the rear"), ("lid", "With lids"), ("stack", "Two, one in the other"), ("none", "None")), HIGH)),
        ("Skip's size", "5 to 10 m³; the arms slide out for a long one.", [("5 m³", dict(size=5), SIDE), ("7 m³ (as usual)", {}, SIDE), ("10 m³", dict(size=10), SIDE)]),
        ("Position", "", [("Setting it down", dict(pose="setting"), dict(turn=112, aim=[.8, 1.6], zoom=.9)), ("Setting down 10 m³", dict(pose="setting", size=10), dict(turn=112, aim=[.8, 1.6], zoom=.9))])]),
    "container": ("Container carrier", "", "RAL 5010", "6x2", [
        ("Container", "20 ft, high looks like 20 ft and is 0.3 m higher; only a truck with a low frame may carry it.", [("20 ft", {}, OPEN), *each("kind", (("two10", "Two of 10 ft"), ("c10", "One of 10 ft"), ("c24", "24 ft"), ("side20", "20 ft, opens at the side"), ("none", "None")))]),
        ("Container doors", "", [("Open", dict(doors="open"), REAR), ("Only its side open", dict(kind="side20", doors="side"), OPEN)])]),
    "swap": ("Swap body", "The box takes doors, windows and hatches in its walls, as the box truck does.", "RAL 5010", "6x2", [
        ("Swap body", "", [("Box", {}, OPEN), ("Curtain sides", dict(kind="curtain"), OPEN), ("None", dict(kind="none"), OPEN)]),
        ("Doors and windows · legs · rear doors", "", [("A side door, a window and an awning", dict(places=[["door", {"wall": "right", "at": 5.6}], ["window", {"wall": "right", "at": 3.8}], ["awning", {"wall": "right", "at": 1.9}]]), SIDE), ("Legs on the ground", dict(legs="down"), OPEN), ("Rear doors open", dict(doors="open"), REAR)])]),
    "beavertail": ("Beaver tail with ramps", "", "RAL 1003", "6x4", [
        ("Kind of ramps", "", [("Two, up", {}, OPEN), ("One across the whole width, up", dict(ramp_kind="one"), OPEN), ("Two, down", dict(ramps="down"), OPEN), ("One, down", dict(ramp_kind="one", ramps="down"), OPEN)]),
        ("Ramps' size · how far down", "", [("1.8 m long", dict(ramps="down", ramp_long=1.8), SIDE), ("2.8 m long", dict(ramps="down", ramp_long=2.8), SIDE), ("Each 1 m wide", dict(ramps="down", ramp_wide=1.0), REAR), ("Half way down", dict(ramps="down", ramp_open=50), SIDE)]),
        ("Winch · floor · rings", "", [("Winch", {}, HIGH), ("No winch", dict(winch="none"), HIGH), ("Painted steel floor", dict(look="steel"), HIGH), ("14 lashing rings on each side", dict(rings_side=14), NEAR)])]),
    "long_goods": ("Steel and pipes", "", "RAL 7024", "6x2", [
        ("On it", "", each("cargo", (("empty", "Empty"), ("pipes", "Steel pipes"), ("beams", "Steel beams"), ("bars", "Reinforcing bars")))),
        ("Length and thickness of the load · how full", "", [("Pipes 10 cm", dict(cargo="pipes", load_thick=10), OPEN), ("Pipes 60 cm", dict(cargo="pipes", load_thick=60), OPEN), ("Beams 60 cm", dict(cargo="beams", load_thick=60), OPEN), ("3 m long", dict(cargo="pipes", load_long=3.0), SIDE), ("30 %", dict(cargo="pipes", fill=30), OPEN)]),
        ("Posts · wood · look", "", [("2 pairs of posts", dict(post_pairs=2), SIDE), ("8 pairs of posts", dict(post_pairs=8), SIDE), ("1.8 m high", dict(post_height=1.8), SIDE), ("No wood under the load", dict(cargo="pipes", bunks="none"), NEAR), ("Steel floor", dict(look="steel"), OPEN), ("Painted", dict(look="paint"), OPEN), ("Front wall 2.2 m high", dict(head_height=2.2), OPEN)])]),
    "a_frame": ("New: glass and slabs", "", "RAL 5010", None, [
        ("On it", "", each("cargo", (("empty", "Empty"), ("glass", "Glass"), ("stone", "Stone slabs"), ("marble", "Light marble"), ("walls", "Concrete walls")))),
        ("Loaded · how full · frame · look", "", [("Only on the right", dict(cargo="stone", sides_used="right"), AF), ("Only on the left", dict(cargo="stone", sides_used="left"), AF), ("30 %", dict(cargo="glass", fill=30), AF), ("Frame 1.6 m high", dict(rack_high=1.6), OPEN), ("Frame 2.6 m high", dict(rack_high=2.6), OPEN), ("Painted", dict(look="paint"), OPEN)])]),
    "coil_well": ("New: steel coils in wells", "The number, the size and the wells go together: a coil always lies in its own well.", "RAL 7024", None, [
        ("On it · coils", "", [("Empty, wells open", dict(cargo="empty"), HIGH), ("1 coil, 2 m", dict(cargo="coils", coils=1, coil_across=2.0), OPEN), ("4 coils, 0.9 m", dict(cargo="coils", coils=4, coil_across=.9), OPEN), ("0.6 m wide", dict(cargo="coils", coil_wide=.6), OPEN), ("In film", dict(cargo="coils", wrapped="yes"), OPEN), ("Posts taken out", dict(cargo="coils", posts_in="none"), OPEN)])]),
    "gas_bottles": ("New: gas bottles", "", "RAL 2004", None, [
        ("Colour of their shoulders", "", each("gas", (("mixed", "Mixed"), ("grey", "Grey"), ("green", "Green"), ("red", "Red"), ("blue", "Blue"), ("brown", "Brown")), dict(turn=135, aim=[.80, 2.5], zoom=2.4), cargo="bottles")),
        ("Roof · sides · how full", "", [("Empty", dict(cargo="empty"), OPEN), ("Sheet", dict(cargo="bottles", roof="sheet"), OPEN), ("Only its frame", dict(cargo="bottles", roof="bars"), OPEN), ("Sides 0.6 m", dict(cargo="bottles", side_height=.6), OPEN), ("Sides 1.6 m", dict(cargo="bottles", side_height=1.6), OPEN), ("40 %", dict(cargo="bottles", fill=40), OPEN)])]),
    "bales": ("New: straw and hay", "", "RAL 6018", "6x4", [
        ("On it · bales", "", [("Empty", dict(cargo="empty"), OPEN), ("Straw, round", dict(cargo="straw"), OPEN), ("Hay, large and square", dict(cargo="hay", bale="square"), OPEN), ("Straw, small and square", dict(cargo="straw", bale="small"), OPEN), ("Wrapped in film", dict(cargo="wrapped"), OPEN)]),
        ("Layers · ladders · look · how full", "", [("1 layer", dict(cargo="straw", layers=1), OPEN), ("3 layers: only on a low truck", dict(cargo="straw", bale="square", layers=3), dict(OPEN, cab="town", axles="")), ("50 %", dict(cargo="straw", fill=50), OPEN), ("No ladder at the rear", dict(cargo="straw", rear_ladder="none"), OPEN), ("Ladders 2.6 m high", dict(ladder_high=2.6), OPEN), ("Painted", dict(look="paint"), OPEN)])]),
    "plants": ("New: trees and plants", "", "RAL 6005", None, [
        ("On it", "", [("Empty", dict(cargo="empty"), OPEN), ("Trees, lying", dict(cargo="trees"), OPEN), ("Trees, lying: conifers", dict(cargo="trees", plant="conifer"), OPEN), ("Plants in pots", dict(cargo="pots"), OPEN), ("Conifers in pots", dict(cargo="pots", plant="conifer"), OPEN), ("Hedges in tubs", dict(cargo="hedge"), OPEN)]),
        ("Length of the trees · net · sides", "", [("3 m", dict(cargo="trees", tree_long=3.0), OPEN), ("7 m", dict(cargo="trees", tree_long=7.0), OPEN), ("Under a net", dict(cargo="trees", net="net"), OPEN), ("40 %", dict(cargo="pots", fill=40), OPEN), ("Painted sides", dict(look="paint"), OPEN)])]),
    "toilets": ("New: portable toilets", "", "RAL 9010", None, [
        ("Number · tank · colour", "The bed grows with the number, up to 14.", [("3", dict(cargo="toilets", toilets=3), OPEN), ("10", dict(cargo="toilets", toilets=10), OPEN), ("No tank", dict(cargo="toilets", tank="none"), OPEN), ("Empty, with its tank", dict(cargo="empty"), OPEN), ("Green", dict(cargo="toilets", toilet_look="green"), OPEN), ("Grey", dict(cargo="toilets", toilet_look="grey"), OPEN), ("As the truck", dict(cargo="toilets", toilet_look="body"), OPEN)])]),
    "side_tipper": ("New: side tipper", "The same eight heaps.", "RAL 1003", "6x4", [
        ("Position · tipped by · height", "", [("Down", {}, OPEN), ("Tipped to the left", dict(pose="left"), OPEN), ("Tipped to the right", dict(pose="right"), OPEN), ("Tipped by 20°", dict(pose="right", tilt=20), OPEN), ("0.7 m high", dict(height=.7), OPEN), ("1.6 m high", dict(height=1.6), OPEN), ("Full of rubble", dict(cargo="rubble"), HIGH)])]),
    "grain_tipper": ("New: grain and wood chips", "The same eight heaps; tilt as on the tipper.", "RAL 6018", "6x4", [
        ("Tailgate · look", "", [("With a chute", {}, REAR), ("Two doors", dict(tailgate="doors"), REAR), ("Hangs from above", dict(tailgate="top", pose="up"), UP), ("Folds down", dict(tailgate="bottom", pose="up"), UP), ("Painted", dict(look="paint"), OPEN)]),
        ("Position · cover · height · front", "", [("Tipped up", dict(pose="up"), UP), ("Cloth that rolls", {}, HIGH), ("No cover, wood chips", dict(cover="none", cargo="wood_chips"), HIGH), ("1.2 m high", dict(height=1.2), OPEN), ("2.2 m high", dict(height=2.2), OPEN), ("Ladder and window at the front", dict(cover="none", pose="up"), FRONT), ("Neither", dict(cover="none", ladder="none", window="none", pose="up"), FRONT)])]),
    "push_out": ("New: pushes its load out", "The same eight heaps, net and cloth as on the hook lift.", "RAL 3020", "6x4", [
        ("Position · how far the wall has gone · height", "", [("Closed", {}, OPEN), ("Just opened, 0 %", dict(pose="out", pushed=0, cargo="wood_chips"), OPEN), ("60 %", dict(pose="out", pushed=60, cargo="wood_chips"), REAR), ("100 %, empty", dict(pose="out"), REAR), ("1.2 m high", dict(height=1.2), OPEN), ("2.4 m high", dict(height=2.4), OPEN)])]),
}


def shots():
    """{name: (caption, shot)}"""
    out = {}

    def add(name, say, body, own, view, colour, axles, **more):
        view = dict(view)
        axles = view.pop("axles", axles)
        sp = {"body": body, **({"axles": axles} if axles else {}), **{(k if k in ("crane", "permit") else "body_" + k): x for k, x in own.items()}}
        out[name] = (say, {"name": name, "cab": "long_square", "colour": colour, "turn": 142, **view, "sp": sp, **more})
    for n, (say, own, view) in enumerate(PILES):
        add(f"pile{n + 1}", say, "timber", own, view, "RAL 6018", "6x4", big=True)
    for n, (say, body, own, colour, view) in enumerate(KINDS):
        add(f"kind{n + 1}", say, body, own, view, colour, SHEETS[body][3], big=True)
    for body, (_t, _w, colour, axles, choices) in SHEETS.items():
        for k, (_c, _say, pics) in enumerate(choices):
            for n, (say, own, view) in enumerate(pics):
                add(f"{body}_{k + 1}{chr(97 + n)}", say, body, own, view, colour, axles)
    return out


def page():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from vehicle_sheet import SCRIPT, STYLE
    e, all_ = html.escape, shots()
    lost = [n for n in all_ if not os.path.isfile(os.path.join(OUT, "img", n + ".jpg"))]
    if lost:
        raise SystemExit("not made yet: " + ", ".join(lost))

    def fig(name):
        say, big = e(all_[name][0]), all_[name][1].get("big")
        w, h = (960, 538) if big else (520, 291)
        return f'<figure><button type="button" class="big"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{say}"></button><figcaption>{say}</figcaption></figure>'

    def part(n, title, words, body):
        return (f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label>{f"<p>{e(words)}</p>" if words else ""}{body}'
                f'<input type="text" id="r{n}" data-n="{n}" placeholder="What should change on {n}? (optional)" aria-label="What should change on {n}"></section>')
    two = lambda names: '<div class="two">' + "".join(map(fig, names)) + "</div>"                                    # noqa: E731
    parts = [("Timber: six piles", "Choose the wood, the length, the thickness from – to, how bent, how full, fresh, dry or under snow. No two logs are alike.", two([n for n in all_ if n.startswith("pile")])),
             ("More kinds", "Nine new bodies; and new loads and containers on the ones that were there.", two([n for n in all_ if n.startswith("kind")]))]
    for body, (title, words, _c, _a, choices) in SHEETS.items():
        out = []
        for k, (head, say, pics) in enumerate(choices):
            out.append(f"<h3>{e(head)}</h3>" + (f"<p>{e(say)}</p>" if say else "") + '<div class="four">' + "".join(fig(f"{body}_{k + 1}{chr(97 + n)}") for n in range(len(pics))) + "</div>")
        parts.append(("All options: " + title, words, "".join(out)))
    main_ = "".join(part(n, *q) for n, q in enumerate(parts, 1))
    toc = '<nav class="toc">' + "".join(f'<a href="#d{n}">{n} · {e(q[0].replace("All options: ", ""))}</a>' for n, q in enumerate(parts, 1)) + "</nav>"
    css = STYLE + (".two,.four{display:grid;gap:14px;margin-bottom:16px;grid-template-columns:repeat(auto-fill,minmax(min(100%,440px),1fr))}.four{grid-template-columns:repeat(auto-fill,minmax(min(100%,250px),1fr))}.d h3{font-size:18px;margin:18px 0 6px}"
                   ".toc{display:flex;flex-wrap:wrap;gap:6px 16px;margin:12px 0 4px}.toc a{color:inherit;padding:6px 0}"
                   ":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.big{padding:0;border:0;background:none;display:block;width:100%;cursor:zoom-in}img{height:auto;max-width:100%}"
                   "dialog{border:0;padding:0;background:none;max-width:96vw;width:1400px}dialog::backdrop{background:#0009}")
    js = SCRIPT.replace("__TASK__", '"0893c"') + ('\nconst dlg=document.getElementById("large"),pic=document.getElementById("pic");$("main .big").forEach(b=>b.onclick=()=>{pic.src=b.firstChild.src;pic.alt=b.firstChild.alt;dlg.showModal()});'
                                                'dlg.onclick=()=>dlg.close();')
    text = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Open and tipping truck bodies</title><meta name="claude:search" content="A picture sheet of open and tipping truck bodies: timber with six piles, nine new kinds, and every option of every choice. Tick what is good, write what should change, and copy one line."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{css}</style></head><body>'
            '<header class="band top"><div class="in"><h1>Open and tipping truck bodies</h1><p>Tick what is good. Write what should change. Then press Copy my picks and paste the line in the chat. A click on a picture shows it large.</p>'
            f'<p>The cab is a first draft of another task: only the bodies and their loads are asked about here.</p>{toc}</div></header>'
            f'<main class="band"><div class="in">{main_}</div></main><dialog id="large"><button type="button" class="big" aria-label="Close"><img id="pic" src="img/pile1.jpg" alt=""></button></dialog>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my picks</button></div></div>'
            f"<script>{js}</script></body></html>")
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(len(all_), "pictures,", len(parts), "points")


if __name__ == "__main__":
    if sys.argv[1] == "page":
        page()
    else:
        json.dump([q[1] for q in shots().values()], open(sys.argv[2], "w", encoding="utf-8"))
        print(len(shots()))
