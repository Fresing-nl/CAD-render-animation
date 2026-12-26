"""Fuzz: random page-like changes on the example workshop; after each, the workshop in the scene must equal a fresh
build of its stored settings (the rule of 0620a: 'a rebuild in place gives the same meshes as a fresh build').
Prints every change kind whose rebuild in place left a part different from a fresh build (or a missing / extra part).
    ~/venv/bin/python fuzz_rebuild_in_place.py [seed] [steps]"""
import random
import sys

import numpy as np

from _common import MW, W, bpy, example, say


def meshes(sc):
    out = {}
    for name, ob in MW.objects(sc).items():
        me = ob.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        rows = co.reshape(-1, 3)
        rows = rows[np.lexsort(rows.T[::-1])]
        out[name] = rows.round(4).tobytes()
    return out


def lamps(sc):
    ob = MW.lamp_object(sc)
    if ob is None:
        return b""
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    return np.sort(co.reshape(-1, 3), axis=0).round(4).tobytes()


seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
steps = int(sys.argv[2]) if len(sys.argv) > 2 else 120
rnd = random.Random(seed)
sc = example()
bad_kinds = {}
refused = 0
for step in range(steps):
    ws = MW.get(sc)
    kind = rnd.choice(["corner", "room", "room", "wall", "wall", "opening", "column", "add_opening", "detail"])
    desc = kind
    try:
        if kind == "corner":
            nid = rnd.choice(sorted(ws.nodes))
            x, y = ws.nodes[nid]
            dx, dy = rnd.uniform(-1.5, 1.5), rnd.uniform(-1.5, 1.5)
            desc = f"corner {nid} by ({dx:.2f},{dy:.2f})"
            MW.move_corner(sc, nid, round(x + dx, 3), round(y + dy, 3))
        elif kind == "room":
            r = rnd.choice(ws.rooms)
            key, val = rnd.choice([
                ("eaves", round(rnd.uniform(3, 12), 2)), ("roof", rnd.choice(["flat", "pitched", "mono", "open"])),
                ("pitch", round(rnd.uniform(3, 25), 1)), ("ridge", rnd.choice(["long", "short", 30.0])),
                ("overhang", round(rnd.uniform(0, 1.5), 2)), ("parapet", round(rnd.uniform(0, 1.5), 2)),
                ("columns", rnd.choice(["none", "walls", "grid"])), ("lamps", rnd.choice(["none", "highbay", "line"])),
                ("roof_lights", rnd.randint(0, 3)), ("column_bay", round(rnd.uniform(3, 9), 2)),
                ("lamp_spacing", round(rnd.uniform(2, 9), 2))])
            desc = f"room {r.id} {key}={val}"
            MW.set_room(sc, r.id, **{key: val})
        elif kind == "wall":
            w = rnd.choice(ws.walls)
            key, val = rnd.choice([("thickness", round(rnd.uniform(0.1, 0.6), 3)),
                                   ("height", round(rnd.uniform(3, 12), 2)), ("height", None),
                                   ("plinth", round(rnd.uniform(0, 2), 2)), ("bulge", round(rnd.uniform(-0.3, 0.3), 2))])
            desc = f"wall {w.id} {key}={val}"
            MW.set_wall(sc, w.id, **{key: val})
        elif kind == "opening":
            if not ws.openings:
                continue
            o = rnd.choice(ws.openings)
            key, val = rnd.choice([("at", round(o.at + rnd.uniform(-1, 1), 2)), ("width", round(rnd.uniform(0.8, 4), 2)),
                                   ("height", round(rnd.uniform(1, 4), 2)), ("sill", round(rnd.uniform(0, 2), 2))])
            desc = f"opening {o.id} ({o.kind}) {key}={val}"
            MW.set_opening(sc, o.id, **{key: val})
        elif kind == "column":
            desc = "add column"
            MW.add_column(sc, round(rnd.uniform(2, 38), 2), round(rnd.uniform(2, 20), 2))
        elif kind == "add_opening":
            w = rnd.choice(ws.walls)
            k = rnd.choice(["door", "window", "roller", "double"])
            at = round(rnd.uniform(1, max(1.1, ws.length(w.id) - 1)), 1)
            desc = f"add {k} to {w.id} at {at}"
            MW.add_opening(sc, w.id, at, k)
        elif kind == "detail":
            v = rnd.choice(["SHELL", "FULL"])
            desc = f"detail {v}"
            MW.set_detail(sc, v)
    except W.WorkshopError:
        refused += 1
        continue
    after, la = meshes(sc), lamps(sc)
    want = set(W.part_names(MW.get(sc), detail=MW.detail(sc))) - MW._leaf_names(MW._claims(MW.get(sc)))
    MW.build(sc)
    fresh, lf = meshes(sc), lamps(sc)
    diff = sorted(n for n in fresh if fresh[n] != after.get(n))
    missing = sorted(want - set(after))
    extra = sorted(set(after) - want)
    if diff or missing or extra or la != lf:
        key = desc.split(" ")[0] + " " + (desc.split(" ")[2].split("=")[0] if desc.startswith(("room", "wall", "opening")) else "")
        bad_kinds.setdefault(key, []).append((step, desc, diff[:4], missing[:3], extra[:3], la != lf))
for k, rows in sorted(bad_kinds.items()):
    step, desc, diff, missing, extra, lampbad = rows[0]
    say("FOUND", f"{k}: {len(rows)} time(s); first at step {step} '{desc}': differs {diff} missing {missing} "
                 f"extra {extra} lamps {'differ' if lampbad else 'same'}")
say("info", f"seed {seed}: {steps} steps, {refused} refused, {sum(len(r) for r in bad_kinds.values())} not as fresh")
