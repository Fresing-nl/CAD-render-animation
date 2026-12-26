"""Study 0635 prototype: the checks a workshop's settings must pass – a stand-in for 0618's (its brief, "Do" 3: a
room not closed, a wall too short, openings that overlap or leave the wall, a roof angle out of range – each a
sentence, none a traceback), plus the checks the generator's own pieces need (columns, lamps, cranes, mezzanines,
things). ``problems(d)`` -> a list of plain sentences; an empty list = fine.

Every generated dict has to pass (tests/test_gen.py), and so has a generated dict after an edit in the tab – that is
the test of "always editable": the generator may not write anything the tab could not have written.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "0571", "proto"))

import workshop as W  # noqa: E402  (0571's prototype of core/workshop.py)

import workshop_gen as G  # noqa: E402

MIN_WALL = 0.5
ROOF_MIN, ROOF_MAX = 2.0, 45.0
OPENING_KINDS = {"door", "double", "roller", "sectional", "window", "gate"}
ROOFS = {"flat", "pitched", "sawtooth"}


def to_plan(d: dict) -> W.Plan:
    """The settings as 0571's prototype reads them (walls, rooms, openings – the shell)."""
    plan = W.Plan({k: tuple(v) for k, v in d["nodes"].items()}, [(w["a"], w["b"], w["t"]) for w in d["walls"]])
    plan.openings = [W.Opening(tuple(o["wall"]), o["at"], o["width"], o["height"], o["sill"], o["kind"])
                     for o in d["openings"]]
    for r in d["rooms"]:
        plan.rooms[r["name"]] = W.Room(tuple(r["nodes"]), r["eaves"], r["roof"], r.get("pitch", 6.0) or 6.0,
                                       r.get("ridge", "x"), r.get("roof_lights", False), r.get("floor", "concrete"),
                                       r["name"])
    return plan


def problems(d: dict) -> list[str]:
    out: list[str] = []
    nodes, walls = d.get("nodes", {}), d.get("walls", [])
    if d.get("what") != "workshop":
        return [f"These settings are a {d.get('what')!r}, not a workshop."]
    seen = set()
    for w in walls:
        if w["a"] not in nodes or w["b"] not in nodes:
            out.append(f"Wall {w['a']}–{w['b']} uses a corner that does not exist.")
            continue
        ln = G._len(nodes, w)
        if ln < MIN_WALL:
            out.append(f"Wall {w['a']}–{w['b']} is {ln:.2f} m long – a wall needs at least {MIN_WALL} m.")
        if not 0.05 <= w["t"] <= 1.5:
            out.append(f"Wall {w['a']}–{w['b']} is {w['t']} m thick – between 0.05 and 1.5 m, please.")
        key = frozenset((w["a"], w["b"]))
        if key in seen:
            out.append(f"There are two walls between {w['a']} and {w['b']}.")
        seen.add(key)
    if out:
        return out
    plan = to_plan(d)
    faces = [set(f) for f in plan.faces()]
    for r in d["rooms"]:
        if set(r["nodes"]) not in faces:
            out.append(f"Room \"{r['name']}\" is not closed – its walls do not go all the way round.")
        if r["roof"] not in ROOFS:
            out.append(f"Room \"{r['name']}\": \"{r['roof']}\" is not a roof kind.")
        if r["roof"] == "pitched" and not ROOF_MIN <= r["pitch"] <= ROOF_MAX:
            out.append(f"Room \"{r['name']}\": a roof of {r['pitch']}° – between {ROOF_MIN:g}° and {ROOF_MAX:g}°, "
                       f"please.")
        if not 1.8 <= r["eaves"] <= 80:
            out.append(f"Room \"{r['name']}\": eaves at {r['eaves']} m – between 1.8 and 80 m, please.")
        xs = sorted({nodes[k][0] for k in r["nodes"]})
        ys = sorted({nodes[k][1] for k in r["nodes"]})
        if len(r["nodes"]) != 4 or len(xs) != 2 or len(ys) != 2:
            out.append(f"Room \"{r['name']}\" is not a rectangle – the prototype's roofs need one (0618 lifts this).")
    if out:
        return out
    by = {}
    for i, o in enumerate(d["openings"]):
        a, b = o["wall"]
        w = next((w for w in walls if {w["a"], w["b"]} == {a, b}), None)
        label = f"{_noun(o['kind'])} {i + 1}"
        if w is None:
            out.append(f"{label} is on a wall that does not exist ({a}–{b}).")
            continue
        if o["kind"] not in OPENING_KINDS:
            out.append(f"{label}: \"{o['kind']}\" is not a kind of opening.")
        ln = G._len(nodes, w)
        at = o["at"] if w["a"] == a else ln - o["at"]
        s0, s1 = at - o["width"] / 2, at + o["width"] / 2
        if s0 < w["t"] / 2 + 0.1 or s1 > ln - w["t"] / 2 - 0.1:
            out.append(f"{label} leaves its wall {a}–{b} (the wall is {ln:.2f} m long).")
        H = plan.height((w["a"], w["b"], w["t"]))
        if o["sill"] < 0 or o["sill"] + o["height"] > H - 0.2:
            out.append(f"{label} is higher than its wall {a}–{b} ({H:.1f} m): it needs 0.2 m of wall above it.")
        if o["width"] < 0.4 or o["height"] < 0.4:
            out.append(f"{label} is smaller than 0.4 m.")
        by.setdefault((w["a"], w["b"]), []).append((s0, s1, label))
    for key, rows in by.items():
        rows.sort()
        for (a0, a1, la), (b0, b1, lb) in zip(rows[:-1], rows[1:]):
            if b0 < a1 + 0.05:
                out.append(f"{la} and {lb} overlap on wall {key[0]}–{key[1]}.")
    dv = G.derive(d)
    rects = dv["rects"]
    zones = G.door_zones(d)
    rooms = {r["name"]: r for r in d["rooms"]}
    for x, y, s, h, room in dv["columns"]:
        fp = (x - s / 2, x + s / 2, y - s / 2, y + s / 2)
        for i, z in enumerate(zones):
            zz = _shrink(z, 0.25, 0.0)
            if G._hit(fp, zz):
                out.append(f"A column of \"{room}\" at {x:.1f}, {y:.1f} m stands in a door's way.")
                break
    for c in dv["cranes"]:
        r = rooms[c["room"]]
        span = c["y1"] - c["y0"]
        depth = max(0.55, span / 18.0)
        top = c["rail_z"] + (depth + 1.2 if c["girders"] == 2 else 0.4)
        if span < 3.0:
            out.append(f"{c['name']}: its room is too narrow for a crane ({span:.1f} m between the rails).")
        if top > r["eaves"] - 0.1:
            out.append(f"{c['name']}: its top ({top:.1f} m) reaches the roof (eaves {r['eaves']:.1f} m).")
        if c["x1"] - c["x0"] < 6.0:
            out.append(f"{c['name']}: its runway is only {c['x1'] - c['x0']:.1f} m long.")
        if not r.get("columns"):
            out.append(f"{c['name']}: its runway needs columns in \"{c['room']}\".")
    for m in dv["mezzanines"]:
        r = rooms[m["room"]]
        x0, x1, y0, y1 = rects[m["room"]]
        if m["x0"] < x0 or m["y0"] < y0 or m["stairs"]["x0"] < m["x0"] - 1e-6 or m["stairs"]["y"] < y0 + 0.3:
            out.append(f"The mezzanine of \"{m['room']}\" (with its stairs) does not fit in the room.")
        if m["deck"] < 2.4:
            out.append(f"The mezzanine of \"{m['room']}\": a deck at {m['deck']} m leaves no headroom under it.")
        if r["eaves"] - m["deck"] < 2.4:
            out.append(f"The mezzanine of \"{m['room']}\": no headroom on it (deck {m['deck']} m, eaves "
                       f"{r['eaves']} m).")
    for x, y, z, kind, room in dv["lamps"]:
        if z > rooms[room]["eaves"] - 0.05:
            out.append(f"A lamp of \"{room}\" hangs above its roof.")
            break
    fps = []
    hall = d["rooms"][0]
    hx0, hx1, hy0, hy1 = rects[hall["name"]]
    for i, th in enumerate(d.get("things", [])):
        fp = G.footprint(th)
        label = f"{th['kind'].replace('_', ' ').capitalize()} {i + 1}"
        if not any(fp[0] >= r_[0] and fp[1] <= r_[1] and fp[2] >= r_[2] and fp[3] <= r_[3] for r_ in rects.values()):
            out.append(f"{label} stands outside the rooms or in a wall.")
        if any(G._hit(fp, z) for z in zones):
            out.append(f"{label} stands in a door's way.")
        if th["height"] > hall["eaves"]:
            out.append(f"{label} is higher than the roof.")
        for fq, lq in fps:
            if G._hit(fp, fq):
                out.append(f"{label} and {lq} stand in each other.")
        fps.append((fp, label))
    return out


def _shrink(z, a, b):
    return (z[0] + a, z[1] - a, z[2] + b, z[3] - b) if (z[1] - z[0]) < (z[3] - z[2]) else \
        (z[0] + b, z[1] - b, z[2] + a, z[3] - a)


def _noun(kind: str) -> str:
    return {"window": "Window", "roller": "Roller door", "sectional": "Sectional door", "double": "Double door",
            "gate": "Gate"}.get(kind, "Door")
