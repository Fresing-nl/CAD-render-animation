"""1018x. From the repository root with PYTHONPATH=. run with the test Python.
Print Markdown. Draw one house at a time, never read a comparison key from
the planner to decide whether two actual pieces are alike.
"""
import json
import math
from collections import defaultdict

import numpy as np

from fresing_render.core import building as B, building_draw as D, building_gen as G
from fresing_render.core import building_rows as R, building_styles as ST, building_twins as T
from fresing_render.core import building_pieces as P
from fresing_render.core.building_pieces import behind_glass, doors, roof_parts

STYLES = ["nl_thirties", "gb_thirties", "it_old_town", "plain"]


def walk(i, after):
    if i < 4:
        return R.street([(0, 0), (3000, 0)], 1018, kinds="semi" if i == 1 else "row",
                        styles=STYLES[i], sides=(1,), plan=after).buildings[:200]
    bs, x = [], 0
    for j in range(200):
        k = j % 10
        b = G.make("row row shop shop row shop flats row shop row".split()[k], 1000+j, STYLES[j//10 % 4])
        if k in (3, 5):
            b.plot.update(front=4.5, fence="none")
        b.at = [round(x, 3), 0.]
        x += math.dist(*b.parts[0].outline[:2])
        bs.append(b)
    if after:
        T.plan(bs, runs=[bs])
    return bs


def capture(b, level):
    d = D.draw(b, level)
    return (d.level, [d.place(t) for t in np.unique(d.mesh.tag)],
            [(d.slots[p.tag//64], p.key, [P.WHATS[t % 64] for t in np.unique(p.pack.tag)])
             for p in d.puts if d.slots[p.tag//64].startswith(("main/0", "front_gable/0")) or p.key[0] == "roof/course"])


def read(i, after):
    for b in walk(i, after):
        yield b, capture(b, "close"), capture(b, "light" if i == 4 else "full")


def openings(b, close, full):
    got = defaultdict(set)
    det = ST.details(b)
    roof = b.parts[0].roof
    tags = set(map(tuple, close[1]))
    got["Roof"].add(roof.type)
    got["Eaves assembly"].add(det["eaves"])
    if ("main", "gutter") in tags:
        got["Trough"].add(det["eaves"] == "box_gutter")
    if ("main/0", "downpipe") in tags:
        got["Pipe"].add(det["downpipes"])
    for slot, tag in tags:
        if slot.startswith("main/"):
            if tag == "dormer":
                d = roof.dormers[int(slot.split("/")[-1])]
                if d["wall"] == 0:
                    got["Dormer"].add(d["form"])
            if tag == "chimney":
                top = det["chimney_top"]
                cowl = top in ("pots", "tall_pots") or B.place_number(B.number_of(b), slot+"/pot0") > .6
                got["Chimney"].add("hood" if top == "hood" else (top in ("band", "tall_pots"), cowl))
            if tag in ("roof window", "antenna"):
                got["Roof light" if tag == "roof window" else "Aerial"].add(1)
    for slot, key, _ in full[2]:
        if not slot.startswith(("main/0/", "front_gable/0/")) or key[0] not in ("window", "door"):
            continue
        kind, w, h, level, words = key[:5]
        v = json.loads(words)
        head = v.get("head", "flat")
        if kind == "window" and "box" not in v:
            f = min(w*.2, h*.2, v.get("frame", .06))
            n = max(1, min(v.get("leaves", 1), int((w-f)/.22) if head == "flat" else int(w/.3)))
            key = head, n, head == "flat" and v.get("top", 0) > .05, head == "flat" and v.get("opens") == "sash"
            got["Coarse division"].add(key)
            got["Window"].add((*key, v.get("bars", 0), v.get("bars_across", 0), v.get("glass") in ("leaded", "stained")))
        if kind == "door":
            op = P.Op(kind, w, h, level, v)
            a, c, z = doors.frame_and_lights(op, op.depth)
            n = max(1, min(v.get("leaves", 1), int((c-a)/.4)))
            leaf = v.get("panel", "flush")
            width = (c-a)/n-.003
            shape = (leaf, z >= 2.35, width > .55) if leaf == "panelled" else (leaf, width >= 1.15 if leaf == "half_glazed" else False)
            got["Door leaf"].add(shape)
            left, right, high = doors._shapes(op)
            got["Entrance"].add((shape, head, n, high <= h-min(.08, op.f)-.02, (left > .05)+(right < w-.05)))
    for slot, key, _ in close[2]:
        if key[0] == "roof/course" and slot == "main":
            got["Tile profile"].add(tuple(roof_parts.profile(key[2])))
        if not slot.startswith(("main/0/", "front_gable/0/")):
            continue
        if key[0].startswith("shutters/"):
            got["Shutter"].add(key[0])
        if key[0] == "window":
            if "box" in (v := json.loads(key[4])):
                got["Bay plan"].add({"cant": "slant", "bow": "round"}.get(v["box"]["form"], v["box"]["form"]))
            if (slot, "blind") in tags and len(key) > 9:
                seed = key[-1][0]
                dress = behind_glass.DRESSINGS[seed % 10]
                got["Dressing"].add("pair" if dress == "net" else dress)
                if key[7] == "home" and key[1] > .62 and key[2] > .92:
                    got["Furniture"].add(seed % 3)
                    if seed % 3 != 1:
                        got["Sill object"].add(seed % 3)
                    if (slot, "plants") in tags:
                        got["Sill object"].add("pot")
    got["Opening set"].add(tuple(frozenset(got[k]) for k in ("Window", "Entrance", "Bay plan", "Shutter")))
    return got


def mixed(b, view):
    level, tags, puts = view
    close = level == P.CLOSE
    det = ST.details(b)
    got = defaultdict(set)
    surface = {k: v.split()[0] for k, v in b.looks.items()}
    for k, v in surface.items():
        got["Finish "+k].add(v)
    front = {t for s, t in tags if s == "main/0" or s.startswith("main/0/")}
    plot = {t for s, t in tags if s == "plot"}
    got["Wall"].add("timber" if "timber" in front else det["form"])
    got["Ground"].add(det["ground"])
    if close and surface["wall"] == "brick":
        got["Brick return"].add(1)
    if close:
        got["Stone"].update(surface[k] for k in ("wall", "base") if surface[k].startswith("stone_"))
    for name, tag in (("Airbrick", "vent"), ("Paving strip", "path"), ("Band", "band")):
        if tag in front:
            got[name].add(1)
    for name, tag, word in (("Corner", "corner", "corners"), ("Band run", "band", "bands"), ("Foot", "plinth", "plinth")):
        if tag in front:
            got[name].add(det[word])
    if "fence" in plot:
        fence = b.plot["fence"]
        got["Fence"].add(fence)
        if fence == "garden wall" or "gate" in plot:
            got["Gate"].add("paired" if fence == "garden wall" else "timber" if fence == "timber" else "iron")
    for slot, key, what in puts:
        if not slot.startswith("main/0/"):
            continue
        kind = key[0]
        if kind.startswith("life/"):
            name = kind[5:]
            got[name.capitalize()].add(1)
            if name == "address" and key[3]:
                got["Mail"].add(1)
                if "bell" in what:
                    got["Bell"].add(1)
            if name == "sign" and close:
                got["Lamp"].add(1)
                if key[3] % 2 == 0:
                    got["Camera"].add(1)
            if name == "terrace":
                w, which = key[2:4]
                shut = which % 5 == 0
                got["Setting"].add("stacked" if shut else 1 + (w >= 4.12))
                got["Parasol"].add(1)
                got["Parasol state"].add("covered" if shut else which % 2)
                got["Parasol base"].add(which % 2)
                got["Chair"].add(1)
            continue
        if kind not in ("shop", "door", "window", "balcony"):
            continue
        w, h, v, floor = key[1], key[2], json.loads(key[4]), key[6]
        head = v.get("head", "flat")
        seed = key[-1][0] if len(key) > 9 else 0
        all_tags = set(what) | {t for s, t in tags if s == slot}
        if "lintel" in all_tags:
            lintel = v.get("lintel", "none")
            if lintel in ("soldier", "arch"):
                lintel = "soldier" if head == "flat" else "arch"
            got["Lintel"].add("beam" if lintel in ("concrete", "stone", "timber") else lintel)
        if "surround" in all_tags:
            got["Surround"].add(v.get("surround"))
        if "ledge" in all_tags and v.get("ledge", "none") != "none":
            word = v["ledge"]
            got["Sill"].add(word if close and word in ("tile", "brick") else "sloped")
        if "step" in all_tags:
            got["Step"].add(1)
        if "balcony" in all_tags:
            plate = v["balcony"]
            got["Balcony"].add(plate["form"])
            rail = plate["rail"] if close else "bars"
            got["Rail"].add(rail)
        if "awning" in all_tags:
            form = "drop" if w < 1.65 or seed % 4 == 1 else "folding"
            if kind == "window" and seed % 3 == 1:
                form = "roller"
            got["Shade"].add(v.get("shade", form) if close else "cloth")
        if kind == "shop":
            if v.get("opens") == "leaf" or head != "flat" and floor < .35:
                got["Shop"].add(head)
            else:
                foot = min(.45-floor, h*.2) if close or floor < .3 else 0
                got["Shop"].add("panels" if close and foot > .25 else "foot" if foot > .05 else "glass")
                if close and "sign" in all_tags:
                    got["Display"].add(1)
                    got["Stock"].add(seed % 2)
            if "shutter" in all_tags:
                got["Security shutter"].add(1)
    return got


def stats(rows, name, mixed=False):
    seen, previous = {}, set()
    first, count, adjacent, near = "–", 0, 0, 0
    for i, (x, row) in enumerate(rows):
        shapes = row.get(name, set())
        if shapes:
            count += 1
        if shapes & previous:
            adjacent += 1
        previous = shapes
        if shared := shapes & seen.keys():
            gap = x-max(seen[k] for k in shared)
            if first == "–":
                first = f"{x:.2f} (+{gap:.2f})"
            near += gap < 30-1e-8
        seen.update(dict.fromkeys(shapes, x))
        if i == 39:
            short = len(seen), count, adjacent, near
    a, n, u, v = short
    counts = f"{a}/{n} · {len(seen)}/{count}" if mixed else f"{a}/{len(seen)}"
    return f"{counts} · {first}", f"{u}/{v} · {adjacent}/{near}", set(seen)


def families():
    """Audit the same walks. Keep intentional construction out of the unresolved column."""
    print("\n## Combinations and matching pairs\n")
    print("Both sizes pool the five walks without joining their ends. Windows count once per storey. "
          "Each cell gives distinct combinations, intentional pairs and other matching pairs in that order. "
          "The last row uses whole fronts strictly within 30 m, all other rows use adjacent houses.\n")
    print("|Family|Before 40|After 40|Before 200|After 200|\n|---|---|---|---|---|")
    names = [*sorted(T.FAMILIES), "front"]
    columns = defaultdict(list)
    walks = [[walk(i, after) for i in range(5)] for after in (False, True)]
    for n in (40, 200):
        for streets in walks:
            distinct = defaultdict(set)
            pairs = defaultdict(lambda: [0, 0])
            for street in streets:
                bs = street[:n]
                for b in bs:
                    for layers in T.describe(b).values():
                        distinct["front"].add(tuple(sorted(layers.items())))
                        for name, value in layers.items():
                            distinct[name.split()[0]].add(value)
                for note in T.plan(bs, runs=[bs], audit=True):
                    pairs[note.family.split()[0]][int(not note.intentional)] += 1
            for name in names:
                columns[name].append(" / ".join(map(str, (len(distinct[name]), *pairs[name]))))
    for name in names:
        print("", name, *columns[name], "", sep="|")


def report():
    for after in (False, True):
        print("\n##", "After" if after else "Before", "planning\n")
        streets = [[(b.at[0], openings(b, c, f)) for b, c, f in read(i, after)] for i in range(4)]
        print("|v1|NL|GB|IT|Plain|Union|\n|---|---|---|---|---|---|")
        for name in "Window,Coarse division,Door leaf,Entrance,Bay plan,Shutter,Dressing,Furniture,Sill object,Opening set,Roof,Tile profile,Eaves assembly,Trough,Pipe,Chimney,Dormer,Roof light,Aerial".split(","):
            data = [stats(rows, name) for rows in streets]
            print("", name, *(s[0] for s in data), len(set.union(*(s[2] for s in data))), "", sep="|")
        print("\n|One part in common|NL|GB|IT|Plain|\n|---|---|---|---|---|")
        for name in ("Window", "Entrance", "Opening set", "Shutter", "Bay plan"):
            print("", name, *(stats(rows, name)[1] for rows in streets), "", sep="|")
        samples = list(read(4, after))
        close, light = [[(b.at[0], mixed(b, v[level])) for b, *v in samples] for level in (0, 1)]
        print("\n|v2|Close|Light|\n|---|---|---|")
        names = "Wall,Ground,Brick return,Airbrick,Stone,Corner,Band,Band run,Lintel,Surround,Sill,Step,Foot,Paving strip,Balcony,Rail,Fence,Gate,Shade,Shop,Display,Stock,Security shutter,Sign,Lamp,Camera,Terrace,Setting,Parasol,Parasol state,Parasol base,Chair,Address,Mail,Bell,Bin,Flower box,Dish,Aircon,Washing,Chairs,Plants,Boarded,Broken pane"
        for name in names.split(","):
            print("", name, *(stats(r, name, True)[0] for r in (close, light)), "", sep="|")
        print("\n|Assigned finish|Kinds and fronts|\n|---|---|")
        for name in B.SLOTS:
            print("", name, stats(close, "Finish "+name, True)[0], "", sep="|")
        print("\n|Common part|Next door / within 30 m|\n|---|---|")
        for name in ("Fence", "Shop", "Stock", "Shade", "Balcony", "Rail", "Terrace", "Setting", "Band", "Aircon"):
            print("", name, stats(close, name)[1], "", sep="|")


if __name__ == "__main__":
    report()
    families()
