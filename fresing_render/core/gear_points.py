"""The lifting points of the Lifting gear window (task 0546, Lifting G2b; study 0503 note c) – plain Python + NumPy, no
Blender.

A click in the window's small 3D view of the load lands on a CAD face. When that face is a round HOLE, the lift point is
worked out from the face itself – one set of numbers per point, never per object, so a padeye on a merged object (task
0341: one object per sub-assembly) gives its numbers as well as a padeye that is a part of its own:

* the hole's axis (the importer's round face: ``joints.axis_from_hit``),
* its diameter,
* the plate's thickness = how long the round face is along its axis,
* its middle = halfway along that length, on the axis (where the shackle's pin goes).

The set's lift-point nodes are numbered 1, 2, 3 … from left to right as the canvas lays them out; a marker on the load
shows the same number. ``target`` says which node a click gives its point to (the selected lift point, else the next
one without a point) or why none (in words).

**Slings round a part** (task 0604c, Lifting W3 P2; study 0504 picks 2 and 4): a "Round a part" end takes a click on
ANY face of a load part – the spot the sling goes round. ``target`` gives it the click when its node is selected, or
when no lift point is left free; the end is known by its letter ("A"), not by a number. A set may have both (task
0656a): then a click in a hole a shackle's pin can go through (``pin_hole``) is the next lift point's, any other click
the next sling's. Since task 0655b round parts may hang from a spreader's padeyes. ``as_gear`` reads a set as
the gear today's Rigging works with (task 0232: a sling set, a shackle, a spreader), so Hang on the hook reads the set.
"""

from __future__ import annotations

import numpy as np

from . import gear_layout as GL
from . import lifting_set as LS

NOT_HOLE = "Not a round hole – click inside a hole or the eye of a padeye"
NOT_LOAD = "Not the load – click a hole of the load (the parts of 8 Lifting plan > Load)"
NO_SET = "No set yet – start from a card above"
EYE_BOLT = "an eye bolt: load it in the plane of its eye only (its angle shares are not known to Fresing Render)"
EYE_WORDS = ("EYE BOLT", "EYEBOLT", "RING BOLT", "RINGBOLT", "LIFTING EYE NUT", "OOGBOUT", "RINGSCHRAUBE")
PLATE_MIN = 0.002            # m: a "plate" thinner than this is a sheet's edge, not a padeye – the round face is a rim
NOT_PART = "Not the load – click a part of the load (the parts of 8 Lifting plan > Load)"
NO_SECTION = "The cut through the part is not closed here – click on its body"
PIN_HOLE = 0.150             # m (planning, 0656): a wider hole is no shackle's – the largest shackle's pin is 73 mm (55 t)
PIN_PLATE = 2.5              # a "plate" thicker than this times its hole is a bore (a pipe's own), not a padeye


def already(n: int) -> str:
    return f"This hole is already lifting point {n}"


def full(n: int) -> str:
    return f"The set has {n} lift point{'s' if n != 1 else ''} – add one in the canvas first"


def is_eye_bolt(name: str) -> bool:
    up = str(name).upper()
    return any(w in up for w in EYE_WORDS)


def round_hole(points, origin, direction, diameter_mm: float):
    """(centre, axis, hole Ø m, plate m) of a round face from its points (any frame, m), the axis through ``origin``
    along ``direction`` and its diameter in mm. The plate is the face's length along the axis."""
    P = np.asarray(points, float).reshape(-1, 3)
    o = np.asarray(origin, float)
    d = np.asarray(direction, float)
    n = float(np.linalg.norm(d))
    if n < 1e-12:
        raise ValueError(NOT_HOLE)
    d = d / n
    if len(P):
        t = (P - o) @ d
        lo, hi = float(t.min()), float(t.max())
    else:
        lo = hi = 0.0
    centre = o + d * (lo + hi) / 2.0
    return centre, d, float(diameter_mm) / 1000.0, max(0.0, hi - lo)


def full_wraps(n: int) -> str:
    return f"The set has {n} sling{'s' if n != 1 else ''} round a part – each has its spot; select one to move it"


def full_both(n: int, w: int) -> str:
    return (f"The set has {n} lift point{'s' if n != 1 else ''} and {w} sling{'s' if w != 1 else ''} round a part – each "
            "has its place; select one to move it")


def pin_hole(hole: float, plate: float) -> bool:
    """A round hole (Ø and length along its axis, m) a shackle's pin can go through – not a pipe's own bore."""
    return 0.0 < hole <= PIN_HOLE and plate <= PIN_PLATE * hole


def picked_words(letter: str, part: str, hitch: str) -> str:
    """What the window says after a click put a sling's spot on a part."""
    return f"Sling {letter}: round {part}, {hitch} – Put on the load to see it"


def round_parts(g) -> list:
    """The set's "Round a part" ends, in the set's order: [node id, …] (each is known by its letter)."""
    return [n["id"] for n in LS.as_graph(g).nodes if n.get("kind") == LS.ROUND_PART]


def letter_of(g, nid: str) -> str:
    """The round-part end's letter ("A") – its node's name, else its place in the set."""
    g = LS.as_graph(g)
    n = g.node(nid) or {}
    name = str(n.get("name") or "").strip()
    if name:
        return name
    ids = round_parts(g)
    return chr(ord("A") + ids.index(nid)) if nid in ids else ""


def hitch_words(g, nid: str) -> str:
    """'choke', 'basket' or (task 0655e) 'basket across two padeyes' of a round-part end."""
    g = LS.as_graph(g)
    return str((g.node(nid) or {}).get("hitch") or "choke") + (" across two padeyes" if LS.across(g, nid) else "")


def refusal(g, lookup=None) -> str:
    """Why a set with round-part ends cannot be put on ('' when it can): what W4 does not hang – two spreaders, some
    ends under it and some not (``lifting_set.wrap_refusals``). Lift points beside them are fine since task 0656a.
    ``lookup``: the project's (``lifting_rig.lookup``) – without it a spreader kept in the project has no padeyes."""
    g = LS.as_graph(g)
    return next(iter(LS.wrap_refusals(g, lookup=lookup)), "") if round_parts(g) else ""


def numbered(g) -> list:
    """The set's lift-point ends in the canvas's order, left to right: [node id, …] – point k is ``[k - 1]``."""
    g = LS.as_graph(g)
    ends = [e["id"] for e in g.ends() if e.get("kind") == "lift_point"]
    if not ends:
        return []
    try:
        P = GL.layout(g)
    except Exception:  # noqa: BLE001 – a set the layout cannot lay out: the set's own order
        return ends
    return sorted(ends, key=lambda i: (P.get(i, (0.0, 0.0))[0], ends.index(i)))


def number_of(g, nid: str) -> int:
    """1, 2 … of a lift-point node (0 when it is none)."""
    ids = numbered(g)
    return ids.index(nid) + 1 if nid in ids else 0


def target(g, selected: str | None, taken: dict, wraps: dict | None = None, hole: bool = True) -> tuple:
    """(node id, '') – the end a click gives its point to: the selected end (a lift point or a round part), else the
    first lift point without a point, else the first round part without a spot; (None, why) when there is none.
    ``taken`` / ``wraps`` = {node id: anything} of the lift points that have a point / the round parts that have a
    spot (task 0604c). ``hole`` False (task 0656a, a set with both): the click is on no hole a shackle fits – a free
    round part comes first."""
    g = LS.as_graph(g)
    wraps = wraps or {}
    ids = numbered(g)
    rounds = round_parts(g)
    if not g.nodes:
        return None, NO_SET
    if not ids and not rounds:
        return None, full(0)
    if selected in ids or selected in rounds:
        return selected, ""
    points = [i for i in ids if i not in taken]
    spots = [i for i in rounds if i not in wraps]
    for i in points + spots if hole else spots + points:
        return i, ""
    if ids and rounds:
        return None, full_both(len(ids), len(rounds))
    return None, full(len(ids)) if ids else full_wraps(len(rounds))


def same_hole(a, b, tol: float = 0.002) -> bool:
    """Two lift points (centre, axis) on one hole: the centres within ``tol`` m."""
    return float(np.linalg.norm(np.asarray(a, float) - np.asarray(b, float))) < tol


def swap_for(ends: list, points_by_end: dict, named) -> dict:
    """``lifting_snap.place``'s ``swap`` that puts every end on the point picked for it: ``named`` = the points as
    ``name_points`` named them, ``points_by_end`` = {end id: the LiftPoint picked for it}."""
    out = {}
    for e in ends:
        p = points_by_end.get(e)
        if p is not None:
            out[e] = p.name
    return out


def as_gear(g, lookup=None):
    """The set as today's Rigging gear (task 0232): (sling, shackle or None, spreader or None) – ``lifting_gear.Gear``s
    with the numbers Hang on the hook reads. The sling: the legs under the hook (or under the spreader), their smallest
    WLL, their length, material and mass per metre; the shackle: the smallest one at an end; the spreader: its padeyes."""
    from . import lifting_gear as GR
    g = LS.flatten(LS.as_graph(g))
    legs = [n for n in g.nodes if n.get("kind") in LS.LEGS]
    name = "Lifting gear set"
    sling = GR.Gear(name=name, kind="sling")
    if legs:
        nums = [LS.numbers(n, lookup) for n in legs]
        wlls = [x.wll for x in nums if x.wll]
        sling.wll = min(wlls) if len(wlls) == len(nums) else None
        k = legs[0].get("kind")
        sling.material = {"chain": "chain", "wire": "wire", "round_sling": "round"}.get(k, "chain")
        sling.diameter = nums[0].diameter or (0.016 if k != "round_sling" else 0.03)
        sling.length = nums[0].length or GR.DEFAULT_LENGTH
        sling.mass_per_m = nums[0].mass_per_m
        if k in ("round_sling", "web_sling") and sling.wll:     # task 0657b: a web leg's colour too
            from . import sling_standard as SS              # task 0657a: the stamped colour, else EN's step (F1)
            own = legs[0].get("colour")
            sling.colour = own if SS.is_colour(own) else SS.en_colour(round(sling.wll / 1000.0, 3))
    else:
        sling.problems.append("The set has no legs.")
    ends = [e for e in g.ends() if e.get("kind") == "lift_point"]
    sling.legs = max(1, min(4, len(ends) or 1))
    sling.master_link = sum(LS.numbers(n, lookup).mass for n in g.nodes
                            if n.get("kind") in ("master_link", "quad_set", "swivel", "hook", "hoist", "heave_unit"))
    shackle = None
    sh = [n for n in g.nodes if n.get("kind") == "shackle"]
    if sh:
        nums = [(LS.numbers(n, lookup), n) for n in sh]
        num, n = min(nums, key=lambda x: x[0].wll or 1e12)
        shackle = GR.Gear(name="Shackle", kind="shackle", wll=num.wll if all(x.wll for x, _ in nums) else None,
                          mass=num.mass)
        w = (num.wll or 4750.0) / 1000.0
        pin = 0.0098 * w ** 0.5 * 1.0
        shackle.pin = float(n.get("pin_d", pin)) if isinstance(n.get("pin_d"), (int, float)) else pin
        shackle.inside_width, shackle.inside_length, shackle.bow = 1.6 * shackle.pin, 3.9 * shackle.pin, 0.85 * shackle.pin
    spreader = None
    sps = [n for n in g.nodes if n.get("kind") == "spreader"]
    if sps:
        sp = sps[0]
        d = dict(sp)
        if sp.get("ref"):
            data = (lookup or LS.default_lookup)(sp["ref"]) or {}
            d = {**dict(data.get("rigging") or {}), **{k: v for k, v in sp.items() if k != "ref"}}
            if "mass" not in d and data.get("mass") is not None:
                d["mass"] = data["mass"]
        num = LS.numbers(sp, lookup)
        spreader = GR.Gear(name="Spreader of the set", kind="lifting_frame", wll=num.wll, mass=num.mass)
        spreader.bottom = [tuple(float(x) for x in b) for b in LS.spreader_bottom(sp, lookup)]
        spreader.top = [tuple(float(x) for x in t) for t in (d.get("top") or [[0.0, 0.0, 0.15]])]
        spreader.height = float(d.get("height", 0.3))
        spreader.cog = tuple(float(x) for x in (d.get("cog") or (0.0, 0.0, 0.0)))
    return sling, shackle, spreader
