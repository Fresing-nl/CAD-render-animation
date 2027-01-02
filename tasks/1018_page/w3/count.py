"""Use placements measured by measure.py. Count a construction once within each street."""
from collections import defaultdict
import json
from pathlib import Path
import sys

from measure import ST, shell, street
from fresing_render.core import building as B


def kinds(b, record, new):
    assert B.number_of(b) == record["number"]
    c = shell.constructions(shell.new_front(b)) if new else {}
    tags, det = record["tags"], ST.details(b)
    wall = b.looks["wall"].split()[0]
    main = tags.get("main/0", [])
    plot = tags.get("plot", [])

    def use(key, default):
        return default if c.get(key, "-") == "-" else c[key]

    if "wall" in main:
        yield "wall", "pierced"
        yield "ground", det.get("ground", "plain")
        if wall.startswith("brick"):
            yield "brick", "return"
        for style in record.get("relief", []):
            yield "wall", style
        if "timber" in tags.get("main/0", ()):
            yield "wall", "timber"
    if "plinth" in main:
        base = det.get("plinth", "flush")
        yield "foot", use("foot", base) if base == "flush" else base
    if "vent" in main:
        yield "vent", "airbrick"
    if "path" in main:
        yield "path", "slab"
    if "corner" in main:
        yield "corner", use("angle", det["corners"])
    if "band" in main:
        yield "band", use("string", "strip")
        yield "position", det.get("bands", "floor")
    for mat in (wall, b.looks.get("base", "").split(" ")[0] if "plinth" in main else ""):
        if mat.startswith("stone_"):
            bed = use("courses", mat)
            yield "stone", bed if bed == "alternating" or (bed == "levelling" and mat == "stone_rubble") or (
                bed == "rock") else mat
    if "fence" in plot:
        f = b.plot["fence"]
        yield "fence", use("boundary", f) if f in ("low wall", "hedge", "iron", "timber") else f
        if f == "garden wall":
            yield "gate", "paired"
        elif "gate" in plot:
            yield "gate", use("leaf", "iron")
    for o in B.openings(b, b.parts[0], 0):
        slot = o.slot("main", 0)
        shown = tags.get(slot, [])
        key = record.get("words", {}).get(slot)
        w = json.loads(key[4]) if key else ST.piece(b, o.letter)
        if "step" in shown and o.kind in ("door", "shop"):
            depth, corners = record.get("steps", {}).get(slot, (0, 0))
            if abs(depth + .90) < .001:
                yield "step", "grate" if corners > 600 else "slab"
            elif abs(depth + .64) < .001 and w.get("_step") == "wrap":
                yield "step", "wrap"
            else:
                yield "step", "straight"
        if "ledge" in shown and o.kind == "window" and not w.get("box"):
            ledge = w.get("ledge")
            if ledge == "tile":
                yield "sill", "hook" if w.get("_sill") == "hook" and not w.get("_repeated") else "tile"
            elif ledge == "brick":
                yield "sill", "edge"
            else:
                if w.get("_sill") == "ears" and key and min(key[5]) >= .18:
                    yield "sill", "ears"
                else:
                    yield "sill", "tray" if w.get("_sill") == "tray" else "sloped"
        if "surround" in shown and w.get("surround") not in (None, "none"):
            yield "surround", w["surround"]
        if "lintel" in shown:
            head = w.get("lintel")
            if head == "soldier" and w.get("head", "flat") == "flat":
                style = w.get("_head")
                side, up = (min(key[5]), key[8]) if key else (0, 0)
                required = {"toe": (0, .15), "soldiers": (0, .20), "pads": (.20, .20),
                            "relief": (.11, .50), "skew": (.12, .09)}
                room, height = required.get(style, (10, 10))
                yield "head", style if not w.get("_repeated") and side >= room and up >= height else "soldier"
            elif head in ("stone", "concrete", "timber"):
                yield "head", "beam"
            elif head not in (None, "none"):
                yield "head", head
        if "balcony" in shown and w.get("balcony"):
            balcony = w["balcony"]
            width = key[1] + sum(min(balcony.get("over", .4), max(0, v - .04)) for v in key[5]) if key else 0
            support = w.get("_support") if balcony.get("d", 0) >= .52 and width >= 1 else None
            yield "balcony", support or balcony["form"]
            if "rail" in shown:
                yield "rail", w.get("_guard", "bars" if balcony["form"] == "jamb" else balcony["rail"])


def report(folder, index):
    houses = street(index)
    results = []
    for mode in ("old", "new"):
        rows = [json.loads(s) for s in (folder / f"{mode}{index}.jsonl").read_text().splitlines()]
        assert len(rows) == len(houses) == 200
        print(index, mode, "seconds", round(sum(x["seconds"] for x in rows), 2), "maxima", *(max(x[k] for x in rows) for k in ("own", "total", "peak", "shared", "body", "largest")))
        for n in (40, 200):
            found = defaultdict(set)
            for house, row in zip(houses[:n], rows):
                for key, name in kinds(house, row, mode == "new"):
                    found[key].add(name)
            results.append(found)
    for k in sorted(set().union(*results)):
        print(index, k, *(len(r[k]) for r in results), " ".join(sorted(results[-1][k])))
    print(index, "subtotal", *(sum(map(len, r.values())) for r in results))


if __name__ == "__main__":
    for i in range(7):
        report(Path(sys.argv[1]), i)
