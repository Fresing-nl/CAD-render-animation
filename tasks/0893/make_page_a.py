"""The page for the owner's OK of task 0893a: ``tasks/0893_page/a/`` (by hand, not part of the app).

    ~/venv/bin/python tasks/0893/make_page_a.py 0 2 &  … 1 2     (the pictures, in two halves at once)
    ~/venv/bin/python tasks/0893/make_page_a.py page             (index.html from what is there)
``only=<text>`` = the pictures whose name holds it; ``draft`` = small and quick, to /tmp/pic; ``new`` = only those that are not there.
"""
from __future__ import annotations

import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tasks", "0893_page", "a")
WHITE, BLUE, GREEN, SAND = "#e9e9e6", "#2c5f8a", "#4f7a4a", "#c9b48a"
R, L = "right", "left"


def d(wall, at, **own):
    return ["door", {"wall": wall, "at": at, **own}]


def th(i, wall, at=None, **own):
    return [i, {"wall": wall, **({"at": at} if at is not None else {}), **own}]


# (name, words, {choices}, angle, options)
BIG = [
    ("one", "One side door", dict(body_places=[d(R, 3.4)]), 60, {}),
    ("two", "Two, one wider and hinged at its front edge", dict(body_places=[d(R, .5), d(R, 4.2, wide=1.25, hinge="front")]), 60, {}),
    ("four", "Four, spread evenly", dict(body_places=[d(R, .27), d(R, 1.7), d(R, 3.1), d(R, 4.75, wide=.8)]), 60, {"spread": R}),
    ("four_open", "The same, open: the steps come out where no wheel is", dict(body_places=[d(R, .27), d(R, 1.7), d(R, 3.1), d(R, 4.75, wide=.8)], body_open="side"), 60, {"spread": R}),
    ("slide", "A sliding door of 1.60 m, closed", dict(body_look="posts", body_places=[th("sliding", R, 1.0, wide=1.6)]), 60, {"colour": BLUE}),
    ("slide_open", "… and open", dict(body_look="posts", body_places=[th("sliding", R, 1.0, wide=1.6, open=100)], body_cargo="pallets"), 60, {"colour": BLUE}),
    ("win_right", "Windows and a hatch, on the right", dict(body_places=[d(R, .4), th("window", R, 1.9), th("window", R, 3.2), th("window", R, 4.5), th("hatch", R, 3.2, up=.1, wide=1.0)]), 60, {"colour": GREEN}),
    ("win_left", "The same truck on the left: “the same on the other side”", dict(body_places=[d(R, .4), th("window", R, 1.9), th("window", R, 3.2), th("window", R, 4.5), th("hatch", R, 3.2, up=.1, wide=1.0)]), -60, {"colour": GREEN, "mirror": R}),
    ("market", "Flap, roller shutter, double door", dict(body_places=[th("flap", R, 1.8, wide=2.6, open=100), th("shutter", R, .4, wide=1.0, high=1.99, open=60), th("double", R, 4.7, wide=1.05)]), 60, {"colour": SAND}),
    ("awning", "On its left side: an awning, a sliding door, a window", dict(body_places=[th("awning", L, 1.0, wide=4.0, open=100), th("sliding", L, 1.0, high=1.9, open=100), th("window", L, 4.2)]), -60, {"colour": SAND}),
    ("rear", "A closed rear wall with a door, a ladder and a lamp", dict(body_look="ribbed", body_rear="wall", body_places=[d("rear", .35), th("ladder", "rear"), th("lamp", "rear", 1.5), th("window", L, 2.0), th("vent", L, 4.0)]), 148, {}),
    ("roof", "On the roof and at the front: hatch, window, vent", dict(body_height=2.8, body_places=[th("hatch", "roof", 1.2, open=100), th("window", "roof", 2.6), th("vent", "roof", 4.6), th("window", "front"), th("lamp", "front", .3, up=2.2)]), 35, {"eye": 5.6}),
    ("reefer", "Refrigerated: sliding door and hatch in the thick wall", dict(body="reefer", body_look="steel", body_places=[th("sliding", R, 1.4, open=100), th("hatch", R, 4.6, up=.9, hinge="rear"), th("vent", R, 4.6)]), 60, {}),
    ("furniture", "Furniture: three doors, one on the left too", dict(body="furniture", body_look="band", body_places=[d(R, .4, wide=1.15, high=2.2), th("double", R, 2.4, high=2.2), d(R, 5.0, high=2.2, wide=.9), d(L, .4)]), 60, {"colour": BLUE}),
]
_SIDE, _REAR, _TOP = {"near": (3.1, 1.1), "far": 8.5}, {"near": (6.2, 1.3), "far": 7.5}, {"near": (2.4, 2.6, 0), "far": 7.5, "eye": 6.4}
_IN = {"near": (6.0, 1.12, 0), "far": 4.3, "eye": 2.45}
_LAMPS = {"near": (4.0, 1.75, 0), "far": 4.0, "eye": 2.0, "lit": "cab"}
THINGS = []
for i, name, own, two in (
        ("door", "Hinged door", {}, (("hinge", "rear", "at its rear edge"), ("hinge", "front", "at its front edge"))), ("double", "Double door", {}, ()),
        ("sliding", "Sliding door", {}, (("hinge", "rear", "to the rear"), ("hinge", "front", "to the front"))), ("shutter", "Roller shutter", {}, ()),
        ("hatch", "Hatch", {"wide": 1.1, "high": .8, "up": .5}, (("hinge", "top", "at its top"), ("hinge", "bottom", "at its bottom"), ("hinge", "rear", "at its rear edge"), ("hinge", "front", "at its front edge"))),
        ("flap", "Flap", {}, (("hinge", "top", "swings up"), ("hinge", "bottom", "folds down"))), ("window", "Window", {}, (("hinge", "top", "tilts out"), ("hinge", "fixed", "does not open"))),
        ("vent", "Vent", {"wide": .6, "high": .4, "up": 1.2}, ()), ("lamp", "Work lamp", {}, ()), ("ladder", "Ladder in the wall", {}, ()), ("awning", "Awning", {}, ()), ("step", "Fold-out step", {}, ())):
    at = {"sliding": 2.4, "flap": 1.9, "awning": 1.6, "step": 1.2, "double": 2.2}.get(i, 2.6)
    opens = i not in ("vent", "lamp", "ladder")
    for k, w, say in two or ((None, None, ""),):
        o = {**own, **({k: w} if k else {}), **({"open": 100} if opens and w != "fixed" else {})}
        THINGS.append((f"t_{i}{'_' + w if w else ''}", name + (f", {say}" if say else ""), dict(body_places=[th(i, R, 1.9 if w == "front" and i == "sliding" else at, **o)]), 65, _SIDE if i not in ("awning", "step", "lamp") else {**_SIDE, "far": 9.5}))
THINGS.append(("t_step_none", "Hinged door without its step", dict(body_places=[d(R, 2.6 - 1.4, step="none", open=100)]), 65, _SIDE))


def opt(i, words, own, turn=60, **o):
    return "o_" + i, words, own, turn, o


V2 = {"body_places": [th("window", R, 1.6)]}
BOX = {
    "Walls": [opt("smooth", "Smooth", {}), opt("posts", "Sheets between posts", dict(body_look="posts")), opt("ribbed", "Pressed ribs", dict(body_look="ribbed"))],
    "Rear": [opt("double", "Two doors", {}, 140), opt("roller", "Roller door", dict(body_rear="roller"), 140), opt("wall", "Closed wall", dict(body_rear="wall"), 140)],
    "Door in the side (quick choice)": [opt("sn", "None", {}, 60), opt("sr", "On the right", dict(body_side_door="right"), 60), opt("sl", "On the left", dict(body_side_door="left"), -60), opt("sb", "On both sides", dict(body_side_door="both"), -60)],
    "Stands": [opt("shut", "Closed", dict(body_side_door="right"), 130), opt("orear", "Open at the rear", dict(body_side_door="right", body_open="rear"), 130), opt("oside", "Side doors open", dict(body_side_door="right", body_open="side"), 130),
               opt("oall", "Everything open", dict(body_side_door="right", body_open="all"), 130)],
    "Height · length": [opt("low", "2.00 m high", dict(body_height=2.0)), opt("high", "3.00 m high (here 2.90: this truck may be 4 m)", dict(body_height=2.9)), opt("short", "4.20 m long", dict(body_length=4.2)), opt("long", "7.20 m long", dict(body_length=7.2))],
    "Inside": [opt("empty", "Empty", dict(body_open="rear"), 180, **_IN), opt("pallets", "Pallets", dict(body_open="rear", body_cargo="pallets"), 180, **_IN)],
    "More · Posts in each wall": [opt("p5", "5", dict(body_look="posts", body_posts=5)), opt("p16", "16", dict(body_look="posts", body_posts=16))],
    "More · Rear frame": [opt("falu", "Aluminium (as usual on a box)", dict(body_frame="alu"), 160, near=(6.2, 1.9, -1.0), far=2.6), opt("fst", "Stainless steel (as usual on a refrigerated body)", dict(body_frame="stainless"), 160, near=(6.2, 1.9, -1.0), far=2.6), opt("fgal", "Galvanised steel", dict(body_frame="galv"), 160, near=(6.2, 1.9, -1.0), far=2.6)],
    "More · Roof": [opt("rc", "Closed", dict(body_open="rear"), 180, **_IN), opt("rl", "Lets light in", dict(body_open="rear", body_skin="light"), 180, **_IN), opt("rlt", "Lets light in, from above", dict(body_skin="light"), 35, eye=6.8)],
    "More · Lashing rails inside": [opt("r1", "One row", dict(body_open="rear", body_rails="one", body_skin="light"), 180, **_IN), opt("r2", "Two rows", dict(body_open="rear", body_rails="two", body_skin="light"), 180, **_IN)],
    "More · Lashing points · kick plate": [opt("ring", "12 lashing points in the floor", dict(body_open="rear", body_rings=12, body_skin="light"), 180, **_IN), opt("kick", "Kick plate 0.60 m", dict(body_open="rear", body_kick=.6, body_skin="light"), 180, **_IN)],
    "More · Lamps inside": [opt("l1", "Round lamps", dict(body_open="rear", body_lights="round"), 180, **_LAMPS), opt("l2", "Light strips", dict(body_open="rear", body_lights="strip"), 180, **_LAMPS)],
    "More · Partition wall": [opt("pa", "Closed, 2.50 m from the front", dict(body_open="rear", body_partition="wall", body_partition_at=2.5, body_skin="light"), 180, **_IN), opt("pd", "With a door, 4.00 m from the front", dict(body_open="rear", body_partition="door", body_partition_at=4.0, body_skin="light"), 180, **_IN)],
    "More · Second floor": [opt("d1", "Over the front half", dict(body_open="rear", body_deck="half", body_skin="light"), 180, **_IN), opt("d2", "Over the whole length", dict(body_open="rear", body_deck="full", body_skin="light"), 180, **_IN)],
}
REEFER = {
    "Cooling unit": [opt("uf", "Over the cab", dict(body="reefer", body_unit="front"), 40), opt("uu", "Under the floor", dict(body="reefer", body_unit="under"), 60)],
    "Finish": [opt("rs", "Smooth", dict(body="reefer")), opt("rst", "Stainless rails", dict(body="reefer", body_look="steel"))],
    "Rear": [opt("rd", "Two doors", dict(body="reefer"), 140), opt("rr", "Roller door", dict(body="reefer", body_rear="roller"), 140), opt("rw", "Closed wall", dict(body="reefer", body_rear="wall"), 140)],
}
FURN = {
    "Over the cab": [opt("on", "No", dict(body="furniture"), 40), opt("oy", "Yes", dict(body="furniture", body_over="yes"), 40)],
    "Walls": [opt("ws", "Smooth", dict(body="furniture")), opt("wb", "Smooth with a band", dict(body="furniture", body_look="band"))],
    "Doors in the right side (quick choice)": [opt("q1", "One", dict(body="furniture")), opt("q2", "Two", dict(body="furniture", body_side_doors="two")), opt("q0", "None", dict(body="furniture", body_side_doors="none"))],
    "Rear": [opt("fd", "Two doors", dict(body="furniture"), 140), opt("fr", "Roller door", dict(body="furniture", body_rear="roller"), 140), opt("fw", "Closed wall", dict(body="furniture", body_rear="wall"), 140)],
    "Inside": [opt("fe", "Empty", dict(body="furniture", body_open="rear"), 180, **_IN), opt("fh", "Furniture and cartons", dict(body="furniture", body_open="rear", body_cargo="household"), 180, **_IN)],
}


def every() -> list:
    return [*((s, 960) for s in BIG), *((s, 560) for s in THINGS), *((s, 560) for g in (BOX, REEFER, FURN) for ss in g.values() for s in ss)]


def main(argv):
    if argv[:1] == ["page"]:
        return page()
    k, n = int(argv[0]), int(argv[1])
    only, draft = next((a[5:] for a in argv if a.startswith("only=")), ""), "draft" in argv
    import bpy                                                       # noqa: F401
    from shots import shoot, truck
    from fresing_render.core import vehicles as V
    folder = "/tmp/pic" if draft else os.path.join(OUT, "img")
    todo = [q for q in every() if only in q[0][0] and not ("new" in argv and os.path.isfile(os.path.join(folder, q[0][0] + ".jpg")))][k::n]
    for wide in (960, 560):
        shots = []
        for (name, _say, own, turn, o), w in todo:
            if w == wide:
                own = {"body": "box", **({} if "body_length" in own else {"body_length": 6.2}), **own}
                try:
                    sp = truck(**own)
                    if "spread" in o:
                        sp = V.change(sp, body_places=V.board(sp).spread(o["spread"]))
                    if "mirror" in o:
                        sp = V.change(sp, body_places=V.board(sp).mirror_wall(o["mirror"]))
                except ValueError as e:
                    print("REFUSED", name, e)
                    continue
                shots.append((name, sp, turn, o))
        shoot(shots, folder, (wide * 2 // 3 if draft else wide), 8 if draft else 24 if wide == 960 else 14, level="NEAR")


GROUPS = (("One, two and four side doors", ("one", "two", "four", "four_open"), "Each door has its own place, width, height and hinges. Its step comes by itself where no wheel or tank is in the way."),
          ("A sliding door", ("slide", "slide_open"), "It runs along the wall to the rear or to the front; nothing else can stand in its way."),
          ("Windows and a hatch, right and left", ("win_right", "win_left"), "One click sets the same on the other side."),
          ("Flap, roller shutter, double door, awning", ("market", "awning"), "A market or service truck from the same box."),
          ("Closed rear wall, roof and front", ("rear", "roof"), "All five walls take things. Ribs, posts, rails and tape make way."),
          ("Refrigerated and furniture bodies", ("reefer", "furniture"), "The same things in the thick wall of a refrigerated body and in a furniture body."))
SAID = {
    "Rear frame": "In a picture of the whole truck the three hardly look different; from close by the galvanised one is duller.",
    "Lashing points · kick plate": "Seen only with an open door.",
    "Lamps inside": "They go on with the cab light. By day they hardly light the walls.",
    "Posts in each wall": "Shows only on a box of sheets between posts.",
}


def page():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from vehicle_sheet import SCRIPT, STYLE
    e = html.escape
    by = {q[0]: q for q, _w in every()}
    lost = [n for n in by if not os.path.isfile(os.path.join(OUT, "img", n + ".jpg"))]
    if lost:
        raise SystemExit("not made yet: " + ", ".join(lost))

    def fig(name, w, h):
        say = e(by[name][1])
        return f'<figure><button type="button" class="big"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{say}"></button><figcaption>{say}</figcaption></figure>'

    def part(n, title, words, body):
        return (f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label><p>{e(words)}</p>{body}'
                f'<input type="text" id="r{n}" data-n="{n}" placeholder="What should change on {n}? (optional)" aria-label="What should change on {n}"></section>')

    def options(sheet):
        out = []
        for head, shots in sheet.items():
            head = head.replace("More · ", "")
            out.append(f'<h3>{e(head)}</h3>' + (f"<p>{e(SAID[head])}</p>" if head in SAID else "") + '<div class="four">' + "".join(fig(q[0], 560, 350) for q in shots) + "</div>")
        return "".join(out)
    parts = [(t, w, '<div class="two">' + "".join(fig(n, 960, 600) for n in names) + "</div>") for t, names, w in GROUPS]
    easy, more = ({k: v for k, v in BOX.items() if k.startswith("More") == m} for m in (False, True))
    parts += [("All options: what can stand in a wall", "Each also has its place, width, height, height above the floor and how far it stands open.", '<div class="four">' + "".join(fig(q[0], 560, 350) for q in THINGS) + "</div>"),
              ("All options: the box", "What you see first in the app.", options(easy)), ("All options: the box, under More", "Rarely needed. All of them are none or as usual until you choose.", options(more)),
              ("All options: the refrigerated body", "Inside, roof lamps, partition and second floor as on the box.", options(REEFER)), ("All options: the furniture body", "Inside as on the box.", options(FURN))]
    main_ = "".join(part(n, *q) for n, q in enumerate(parts, 1))
    css = STYLE + (".two,.four{display:grid;gap:14px;margin-bottom:16px;grid-template-columns:repeat(auto-fill,minmax(min(100%,440px),1fr))}.four{grid-template-columns:repeat(auto-fill,minmax(min(100%,250px),1fr))}.d h3{font-size:18px;margin:18px 0 6px}"
                   ":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.big{padding:0;border:0;background:none;display:block;width:100%;cursor:zoom-in}"
                   "dialog{border:0;padding:0;background:none;max-width:96vw;width:1400px}dialog::backdrop{background:#0009}")
    js = SCRIPT.replace("__TASK__", '"0893a"') + ('\nconst dlg=document.getElementById("large"),pic=document.getElementById("pic");$("main .big").forEach(b=>b.onclick=()=>{pic.src=b.firstChild.src;pic.alt=b.firstChild.alt;dlg.showModal()});'
                                                'dlg.onclick=()=>dlg.close();')
    text = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Doors where you want them</title><meta name="claude:search" content="A picture sheet of closed truck bodies with doors, windows, hatches and other things set freely in their walls, and every option of the three bodies. Tick what is good, write what should change, and copy one line."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{css}</style></head><body>'
            '<header class="band top"><div class="in"><h1>Doors, windows and hatches where you want them</h1><p>Tick what is good. Write what should change. Then press Copy my picks and paste the line in the chat. A click on a picture shows it large.</p>'
            '<p>The cab is a first draft of another task: only the bodies are asked about here.</p></div></header>'
            f'<main class="band"><div class="in">{main_}</div></main><dialog id="large"><button type="button" class="big" aria-label="Close"><img id="pic" src="img/one.jpg" alt=""></button></dialog>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my picks</button></div></div>'
            f"<script>{js}</script></body></html>")
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(len(by), "pictures,", len(parts), "points")


if __name__ == "__main__":
    main(sys.argv[1:])
