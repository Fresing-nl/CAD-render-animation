"""The picture page of the things on a truck (task 0883f): every option of every choice, the thing in grey at Close-up and Normal, its lamps at
dusk, and eight whole trucks by day and at dusk.

    ~/venv/bin/python tools/truck_things_sheet.py page --out tasks/0883_page/f --only 0/4     # four of these side by side make the pictures …
    ~/venv/bin/python tools/truck_things_page.py tasks/0883_page/f                            # … and this writes the page
"""
from __future__ import annotations

import html
import os
import sys

SMALL, SHAPE = 400, .62
L, S = ("long_round", "high"), ("site", "day")
FACE = (("bull", (4.9, 2.2, 1.35), (1.35, 0, 1.05), 52), ("low", (4.4, 1.9, 1.0), (1.4, .05, .66), 55), ("top", (4.7, 2.0, 2.2), (1.2, 0, 2.72), 52), ("mid", (4.4, 1.8, 1.65), (1.4, 0, 1.28), 55))
ROOF = {"site": ((3.9, 1.9, 3.95), (.36, 0, 3.17), 56), "tall": ((4.1, 2.0, 4.0), (.36, 0, 3.30), 52), "back": ((-3.2, 2.7, 4.3), (.0, 0, 3.15), 50)}
FRONT = {k: tuple(v) for k, *v in FACE}
# thing: (cab, camera, choices that go with it, the lamps lit at dusk, a camera for dusk)
ALONG = ((1.6, 7.4, 1.25), (-2.3, .9, .85), 46)
UNDER = ((1.2, 5.6, 1.0), (-2.3, .9, .48), 50)
NIGHT = {"arch_lamps", "under_glow", "step_lamps"}      # what can be told apart in the dark only: every choice at dusk, one by day
SIDE = ((-1.0, 4.2, 1.15), (-1.65, 1.0, .75), 50)
REAR = ((-8.6, 1.9, 1.35), (-5.1, .1, .85), 50)
PANE = ((3.9, .75, 2.65), (1.0, .0, 2.55), 50)
HIGH, WORKS, SMALLS = ("high",), ("work",), ()
SHOTS = {
    "low_tube": (L, FRONT["low"], {}, ("high", "fogf")), "lamp_tube": (L, FRONT["bull"], {}, HIGH), "bull_bar": (L, FRONT["bull"], {}, HIGH), "bull_bar_3": (L, FRONT["bull"], {}, HIGH),
    "front_guard": (L, FRONT["bull"], {}, HIGH), "moose_guard": (L, FRONT["bull"], {}, HIGH), "site_beam": (S, FRONT["low"], {}, HIGH), "plough_plate": (S, FRONT["low"], {}, HIGH),
    "lamp_guards": (S, FRONT["bull"], {}, HIGH), "screen_guard": (S, ((4.7, 2.0, 2.0), (1.2, 0, 2.35), 48), {}, ()),
    "light_bar": (S, ROOF["tall"], {}, ("high", "work")), "led_bar": (S, ROOF["site"], {}, HIGH), "roof_markers": (S, ROOF["site"], {}, SMALLS), "beacons": (S, ROOF["site"], {}, ("beacon",)),
    "amber_bar": (S, ROOF["site"], {}, ("beacon",)), "roof_work": (S, ROOF["back"], {}, WORKS), "visor_lamps": (L, ((3.7, 1.0, 2.9), (1.2, 0, 3.0), 48), {}, SMALLS),
    "grille_lamps": (L, FRONT["mid"], {}, HIGH), "bumper_lamps": (L, FRONT["low"], {}, ("high", "fogf")), "grille_flash": (L, FRONT["mid"], {}, ("beacon",)),
    "cab_row": (L, ((-2.2, 4.4, 2.3), (-.75, 1.1, 2.1), 50), {}, SMALLS), "step_lamps": (L, ((2.5, 3.6, .95), (.95, 1.05, .78), 34), {}, ("cab",)), "frame_row": (S, ((.4, 4.9, 1.45), (-2.1, 1.1, .92), 50), {}, SMALLS), "arch_lamps": (S, UNDER, {}, ("cab",)),
    "under_glow": (S, UNDER, {}, ("cab",)), "side_work": (S, ((.9, 5.0, 1.5), (-1.7, 1.0, .85), 50), {}, WORKS), "back_work": (S, ((-3.0, 2.3, 3.6), (-.45, 0, 2.55), 45), {}, WORKS), "rear_work": (S, REAR, {}, WORKS), "rear_reverse": (S, REAR, {}, ("reverse",)),
    "name_board": (S, ROOF["site"], {}, SMALLS), "wide_roof": (S, ROOF["tall"], {}, ()), "wide_front": (L, FRONT["mid"], {}, ()), "boards_front": (L, FRONT["mid"], {}, ()), "orange_front": (L, FRONT["low"], {}, ()),
    "corner_flags": (L, FRONT["bull"], {}, ()), "orange_rear": (S, REAR, {}, ()), "heavy_plates": (S, REAR, {}, ()), "wide_rear": (S, REAR, {}, ()), "mud_flaps": (S, REAR, {}, ()),
    "spoiler": (S, ((3.9, 3.1, 4.1), (-.05, 0, 3.30), 46), {}, ()), "horns": (S, ((3.4, 2.4, 3.9), (.05, .1, 3.12), 58), {}, ()), "aerials": (S, ((3.8, 2.4, 3.7), (.0, 0, 3.42), 46), {}, ()), "air_con": (S, ROOF["back"], {}, ()), "flags_roof": (S, ((3.9, 3.1, 3.9), (-.05, 0, 3.45), 44), {}, ()),
    "deck": (S, ((-1.1, 4.6, 2.5), (-.75, .7, 1.25), 42), {}, ()), "ladder": (S, ((-1.9, 4.6, 2.4), (-.35, 1.0, 2.05), 42), {}, ()), "broom_shovel": (S, SIDE, {}, ()), "extinguisher": (S, SIDE, {}, ()), "cones": (S, SIDE, {}, ()), "water_can": (S, SIDE, {}, ()),
    "pelmet": (L, PANE, {}, ()), "curtains": (L, PANE, {}, ()), "pennants": (L, PANE, {}, ()), "name_plate": (L, PANE, {}, ("cab",)), "table": (L, ((3.0, -.4, 2.75), (1.05, -.40, 2.35), 60), {}, ()),
}
GROUPS = (
    ("Bull bars and guards", "low_tube lamp_tube bull_bar bull_bar_3 front_guard moose_guard site_beam plough_plate lamp_guards screen_guard"),
    ("Lights on the roof", "light_bar led_bar roof_markers beacons amber_bar roof_work"), ("Lights at the front", "visor_lamps grille_lamps bumper_lamps grille_flash"),
    ("Lights along the truck and at the rear", "cab_row step_lamps frame_row arch_lamps under_glow side_work back_work rear_work rear_reverse"),
    ("Boards, plates, flags and flaps", "name_board wide_roof wide_front wide_rear boards_front orange_front orange_rear corner_flags flags_roof heavy_plates mud_flaps"),
    ("On the roof", "spoiler horns aerials air_con"), ("Deck, ladder and gear", "deck ladder broom_shovel extinguisher cones water_can"), ("Behind the windscreen", "curtains pelmet pennants name_plate table"))
WHERE = {"door": "side", "side": "left"}
# eight whole trucks: title, cab, size, colour, choices
TRUCKS = (
    ("Long distance, for show", "long_round", "high", "#5b0d12", {"front": [["bull_bar", {"lamps": 4}], "visor_lamps"], "along": [["frame_row", {"density": "many"}], "arch_lamps", ["mud_flaps", {"print": "name"}]], "side": ["cab_row", "step_lamps"], "inside": ["curtains", "pelmet", "table"], "roof": ["horns", "roof_markers"]}),
    ("The north: timber and moose", "long_round", "sleeper", "#1d3b2a", {"front": [["moose_guard", {"lamps": 6}]], "roof": [["light_bar", {"shape": "led", "lamps": 6, "finish": "black"}]], "along": ["frame_row", ["mud_flaps", {"print": "stripe"}]], "side": ["step_lamps"]}),
    ("Wide load", "long_round", "high", "#d9d9d2", {"front": ["low_tube", "boards_front"], "roof": [["amber_bar", {"width": "wide"}], "wide_roof"], "along": ["frame_row", "back_work"], "behind": ["deck"], "rear": ["lamps", "heavy_plates", "rear_work"], "inside": ["pennants"]}),
    ("Fuel", "long_round", "sleeper", "#e6e8ea", {"front": [["orange_front", {"number": "petrol"}], "grille_lamps"], "rear": ["lamps", ["orange_rear", {"number": "petrol"}], "heavy_plates"], "left": ["tank", "extinguisher"], "along": ["mud_flaps"], "roof": [["aerials", {"shape": "fin"}]]}),
    ("Building site", "site", "day", "#d99a1c", {"front": ["site_beam", "lamp_guards"], "roof": ["beacons", ["roof_work", {"lamps": 2}], "aerials"], "left": ["broom_shovel", "extinguisher"], "along": [["side_work", {"number": "two"}]], "side": ["ladder"], "rear": ["lamps", "heavy_plates", "rear_work"]}),
    ("Winter service", "site", "day", "#e06a10", {"front": [["plough_plate", {"lamps": 2}], ["grille_flash", {"lamps": 4}]], "roof": [["amber_bar", {"width": "wide"}], "led_bar"], "left": ["cones", "water_can", "extinguisher"], "along": ["side_work", "back_work"], "rear": ["lamps", "heavy_plates"]}),
    ("The parade", "long_round", "high", "#123a8c", {"front": [["bull_bar_3", {"lamps": 6}], ["visor_lamps", {"shape": "line"}]], "along": [["under_glow", {"colour": "blue"}], ["arch_lamps", {"colour": "amber"}], ["frame_row", {"density": "many"}]], "roof": [["name_board", {"light": "lit"}]], "side": ["cab_row", "step_lamps"], "inside": ["pennants", "name_plate"]}),
    ("The quarry", "site", "day", "#23272b", {"front": [["front_guard", {"finish": "black", "lamps": 4}], "screen_guard"], "roof": [["light_bar", {"rise": "low", "shape": "square", "lamps": 3, "finish": "black"}], ["beacons", {"shape": "tall"}]], "along": [["side_work", {"number": "two"}], "back_work"], "side": ["ladder"], "left": ["broom_shovel", "extinguisher"], "rear": ["lamps", "rear_work"]}),
)
REAL = ()


def words(o):
    return o if isinstance(o, str) else f"{o:g}"


def options(t) -> list:
    """(the words under a picture, its choices): the thing as it comes first, then every other option of every choice."""
    from fresing_render.core.vehicles.truck_frame import Number
    own, said = {}, []
    for f in t.fields:
        if isinstance(f, Number) or hasattr(f, "lo"):
            own[f.id] = f.lo if f.id == "lamps" and f.lo == 0 else (t.likes if t.grow == f.id and t.likes else None)
        else:
            own[f.id] = f.options[0].id
    out = []
    for f in t.fields:
        if hasattr(f, "lo"):
            all_ = [round(f.lo + k * f.step, 3) for k in range(int(round((f.hi - f.lo) / f.step)) + 1)]
            if f.unit:                                                 # a size: least, middle, most
                all_ = [.2, .55, .85] if t.id == "spoiler" else [all_[0], all_[len(all_) // 2], all_[-1]]      # the site's cab leaves 0.9 m under the law's 4 m
            for x in all_:
                x = int(x) if float(x).is_integer() and not f.unit else x
                out.append((f"{f.label}: {x:g}{' ' + f.unit if f.unit else ''}" if x else "No lamps", {**own, f.id: x}, f.id))
        else:
            for o in f.options:
                q = {**own, f.id: o.id}
                if f.id == "shape" and own.get("lamps", 1) == 0:
                    q["lamps"] = 2
                if f.id == "finish" and own.get("lamps", 1) == 0 and False:
                    q["lamps"] = 2
                out.append((f"{f.label}: {o.label}", q, f.id))
    done, rows = {}, []
    for text, q, _f in out:
        k = tuple(sorted((a, b) for a, b in q.items() if b is not None))
        if k in done:
            rows[done[k]][0].append(text)
        else:
            done[k] = len(rows)
            rows.append(([text], dict(k)))
    return [(" · ".join(a), q) for a, q in rows] or [("As it is", {})]


def things():
    import bpy                                                                           # noqa: F401
    from fresing_render.core.vehicles import truck_frame as F
    return [(g, [F.module("thing", i) for i in ids.split()]) for g, ids in GROUPS]


def shots() -> list:
    """Every picture: (file, kind, what)."""
    out = []
    for _g, ts in things():
        for t in ts:
            for k, (_text, q) in enumerate(options(t)):
                out.append((f"{t.id}_{k}", "dusk" if t.id in NIGHT else "day", t, q))
            best = dusk_of(t)
            if t.id in NIGHT:
                out.append((f"{t.id}_day", "day", t, best))
            elif t.id in LIT:
                out.append((f"{t.id}_dusk", "dusk", t, best))
            for lv in ("close", "near"):
                out.append((f"{t.id}_grey_{lv}", "grey_" + lv, t, best))
    return out


LIT = {i for g in GROUPS[1:4] for i in g[1].split()} | {"bull_bar", "moose_guard", "name_board", "name_plate", "low_tube"}


def dusk_of(t) -> dict:
    q = {f.id: f.options[0].id for f in t.fields if hasattr(f, "options") and getattr(f, "options", ())}
    for f in t.fields:
        if f.id == "lamps":
            q["lamps"] = 4 if f.hi >= 4 else f.hi
    return q


def _choices(t, q):
    place = WHERE.get(t.where, t.where)
    out = {"roof": [], "front": [], place: [[t.id, q]]}
    if place == "rear":
        out["rear"] = ["lamps", [t.id, q]]
    return out


def make(out, only="0/1", samples=10) -> int:
    import time
    import truck_things_sheet as T
    from fresing_render.core.vehicles import truck_frame as F
    os.makedirs(os.path.join(out, "img"), exist_ok=True)
    k, n = map(int, only.split("/"))
    mode = {}
    jobs = sorted(shots(), key=lambda s: ({"day": 0, "dusk": 1, "grey_close": 2, "grey_near": 3}[s[1]], SHOTS[s[2].id][0]))
    whole = [(i, d) for d in (False, True) for i in range(len(TRUCKS))]
    todo = [("truck", *w) for w in whole] + [("thing", *j) for j in jobs]
    # each part takes whole stretches of one kind, so it sets up as few scenes as it can
    size = [6 if a[0] == "truck" else 1 for a in todo]
    total, at, mine = sum(size), 0, []
    for a, w in zip(todo, size):
        if int(at * n / total) == k:
            mine.append(a)
        at += w
    t0 = time.time()

    def scene(dusk, grey):
        import bpy
        key = (dusk, grey)
        if mode.get("key") != key:
            mode["key"], mode["set"] = key, T.Set(samples, dusk, grey)
            bpy.context.scene.frame_set(4)
            mode["set"].scene.render.use_persistent_data = True
        return mode["set"]
    for a in mine:
        if a[0] == "truck":
            _w, i, dusk = a
            _t, cab, size_, colour, more = TRUCKS[i]
            f = os.path.join(out, "img", f"truck_{i + 1}_{'dusk' if dusk else 'day'}.jpg")
            if os.path.exists(f):
                continue
            s = scene(dusk, False)
            s.scene.cycles.samples = max(16, samples)
            more = {"cab": size_, **({"permit": "yes"} if i == 2 else {}), **more}
            said = s.truck(cab, "close", "DRIVING" if dusk else "OFF", colour, on=("high", "cab", "beacon", "work", "fogf") if dusk else (), **more)
            top = max(s.lay.top, 3.2)
            s.shoot(f, "", 900, ((8.9, 6.6, 2.0), (-1.05 if cab == "long_round" else -2.0, .1, top * .47), 57 if cab == "long_round" else 53, .68))
            s.scene.cycles.samples = samples
        else:
            _w, name, kind, t, q = a
            f = os.path.join(out, "img", name + ".jpg")
            if os.path.exists(f):
                continue
            (cab, size_), cam, extra, lit = SHOTS[t.id][:4]
            s = scene(kind == "dusk", kind.startswith("grey"))
            said = s.truck(cab, "near" if kind == "grey_near" else "close", None, "", on=lit if kind == "dusk" else (), cab=size_, **{**extra, **_choices(t, q)})
            s.shoot(f, "", SMALL, (*cam, SHAPE))
        print(round(time.time() - t0, 1), os.path.basename(f), *said, flush=True)
    _ = F
    return 0


def page(out) -> str:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from vehicle_sheet import SCRIPT, STYLE
    from fresing_render.core.vehicles import truck_frame as F
    e = html.escape
    names = {"long_round": "round long distance", "long_square": "square long distance", "town": "town", "electric": "electric", "site": "building site", "old_bonnet": "old with a bonnet"}

    def fig(f, text, w=SMALL, h=round(SMALL * SHAPE)):
        return f'<figure><img src="img/{f}.jpg" width="{w}" height="{h}" loading="lazy" alt="{e(text)}"><figcaption>{e(text)}</figcaption></figure>'
    body = ['<h1 id="trucks">Eight whole trucks</h1><p>Everything below, put together. Left by day, right at dusk with the lamps on.</p>']
    n = 0
    for k, (title, _cab, _s, _c, more) in enumerate(TRUCKS, 1):
        n += 1
        has = [F.module("thing", i if isinstance(i, str) else i[0]).label for v in more.values() if isinstance(v, list) for i in v]
        has = [h[0] + h[1:] for h in dict.fromkeys(has) if not h.startswith("Lamps, ")]
        body.append(f'<section class="d"><label class="h"><input type="checkbox" value="{n}" data-id="truck {k}"><h2>{n}. {e(title)}</h2></label><p>{e(", ".join(has))}.</p><div class="two">{fig(f"truck_{k}_day", title + ", by day", 900, 612)}{fig(f"truck_{k}_dusk", title + ", at dusk", 900, 612)}</div>'
                    f'<input type="text" data-n="{n}" aria-label="Remark on {e(title)}" placeholder="What should be different?"></section>')
    for g, ts in things():
        body.append(f'<h1 id="{e(g.split()[0].lower())}{len(body)}">{e(g)}</h1>')
        for t in ts:
            n += 1
            rows = options(t)
            pics = "".join(fig(f"{t.id}_{k}", text) for k, (text, _q) in enumerate(rows))
            more = (fig(f"{t.id}_day", "By day") if t.id in NIGHT else fig(f"{t.id}_dusk", "At dusk, lamps on") if t.id in LIT else "") + fig(f"{t.id}_grey_close", "Grey, Close-up") + fig(f"{t.id}_grey_near", "Grey, Normal")
            seen = ", ".join(names[i] for i in t.types) or "every cab"
            show = said_of(t)
            body.append(f'<section class="d"><label class="h"><input type="checkbox" value="{n}" data-id="{t.id}"><h2>{n}. {e(t.label)}</h2></label><p>By itself on: {e(seen)}. You can choose it on any truck.</p>'
                        + "".join(f'<p class="show">{e(x)}.</p>' for x in show) + f'<div class="opts">{pics}{more}</div><input type="text" data-n="{n}" aria-label="Remark on {e(t.label)}" placeholder="What should be different?"></section>')
    real = "".join(f'<li><a href="{u}">{e(a)}</a>: {e(b)}</li>' for a, u, b in real_ones())
    more = """.two{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-bottom:14px}.opts{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,230px),1fr));gap:12px;margin-bottom:14px}.show{border-left:4px solid #d08a10;padding-left:10px}main h1{margin-top:44px}@media(max-width:800px){.two{grid-template-columns:1fr}}"""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Things on the truck</title><meta name="claude:search" content="Pictures of everything that can be put on a truck in Fresing Render: bull bars, lights, boards, gear and things behind the windscreen, every choice as a small picture, and eight whole trucks by day and at dusk. Tick what is good, write remarks, copy the picks."><style>{STYLE}{more}</style></head><body>
<header class="band top"><div class="in"><h1>Things on the truck</h1><p>Tick what is good. Write a remark where something should be different. Then press Copy my picks and paste it in the chat.</p>
<p>The names are the ones in the app. An orange line is what the app says when the law does not allow it on the road.</p></div></header>
<main class="band"><div class="in">{"".join(body)}
<section class="d"><h2>The real ones beside it</h2><p>Links only. Badge, names and patterns are our own.</p><ul>{real}</ul></section>
</div></main>
<div id="bar"><div class="in"><input type="text" id="note" aria-label="Note" placeholder="Anything else?"><button id="copy" type="button">Copy my picks</button><div id="out"></div></div></div>
<script>{SCRIPT.replace("__TASK__", "'0883f'")}</script></body></html>
"""


def said_of(t) -> list:
    """What the app says of it, for every option once."""
    from fresing_render.core.vehicles.modular import values
    out = []
    for _text, q in [*options(t), ("", dusk_of(t))]:
        v = values(t, q, {})
        if (x := t.says(v)) and x not in out:
            out.append(x)
    return out


def real_ones() -> list:
    """The links of ``tasks/0883/REF-things.md``: lines "- [what](link): size"."""
    import re
    f = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tasks", "0883", "REF-things.md")
    if not os.path.exists(f):
        return []
    return re.findall(r"^- \[([^\]]+)\]\((https?://[^)]+)\): (.+)$", open(f, encoding="utf-8").read(), re.M)


if __name__ == "__main__":
    import bpy  # noqa: F401  (gives the core its mathutils)
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    with open(os.path.join(sys.argv[1], "index.html"), "w", encoding="utf-8") as h:
        h.write(page(sys.argv[1]))
    print("written")
