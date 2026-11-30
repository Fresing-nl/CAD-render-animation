"""Prototype (study 0458, part B): one lifting-gear arrangement as a TREE – plain Python, no Blender.

Not app code. It shows the file format proposed for the builder window and the checks it needs, on top of
``fresing_render/core/lifting_gear.py`` (task 0232) and its library format (``core/lifting_library.py``).

**Format (proposal).** The library file stays ``"format": "fresing-lifting-equipment"``; the version goes 1.0 -> 1.1
(a minor step = only additions, so a 1.0 app keeps such a file and names it in a note). A new kind ``"rigging_set"``
holds the arrangement in ``rigging.tree``: a list of nodes from the top (the hook side) down. Each node::

    {"id": "top",  "type": "master_link", "wll": 11.2}                         # inline numbers
    {"id": "q1",   "type": "intermediate_link", "parent": "top", "wll": 8.0}
    {"id": "legA", "type": "chain", "parent": "q1", "grade": 8, "diameter": 10, "length": 2.5,
     "shortener": true, "shorten_links": 0}
    {"id": "endA", "type": "shackle", "parent": "legA", "ref": "builtin:SH-4.75", "style": "bow", "pin": "safety"}

``ref`` = a library item (built-in or the user's own) whose numbers are used; inline numbers override it. A node
without children is an END: it is snapped onto a lift point (part C) – its name ("A", "B" …) is the lift point it goes
to. ``"use": "once"`` marks an arrangement kept only in its project (Use once): same data, stored on the load.

**An old sling-set file** (kind "sling", task 0232) reads as the tree ``master_link -> N legs`` with no end fittings
(the shackle picked in the panel as today): ``tree_of(old)`` below. Nothing is rewritten on disk.

**Ratings.** The uniform load method of EN 818-4 (chain grade 8), EN 13414-1 (wire rope slings) and EN 1492-1/-2
(web / round slings) gives the marked rating of an assembly as a factor x the leg WLL by its leg count and the largest
leg angle to the vertical (beta). ASME B30.9 (US) uses the real angle (the 'trigonometric method'): the leg force
grows as 1 / cos(beta). Both are offered; the app's default = the uniform load method (what the tag on a European
sling says). Values to be re-read from the standards' texts at build time.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

G = 9.80665

# uniform load method: (legs, beta max in degrees, factor x leg WLL); beta above 60 = not rated
UNIFORM = {1: ((0.0, 1.0),), 2: ((45.0, 1.4), (60.0, 1.0)), 3: ((45.0, 2.1), (60.0, 1.5)), 4: ((45.0, 2.1), (60.0, 1.5))}
MAX_BETA = 60.0

# invented size tables in public catalogue ranges (grade 8 per EN 818-2 steps; grade 10 ~ 1.25 x grade 8)
CHAIN8 = {6: 1.12, 7: 1.5, 8: 2.0, 10: 3.15, 13: 5.3, 16: 8.0, 20: 12.5, 22: 15.0, 26: 21.2, 32: 31.5}
CHAIN10 = {d: round(w * 1.25, 2) for d, w in CHAIN8.items()}
CHAIN_KG_M = {6: 0.8, 7: 1.1, 8: 1.4, 10: 2.2, 13: 3.8, 16: 5.7, 20: 9.0, 22: 10.9, 26: 15.2, 32: 22.9}


def pitch(diameter_mm: float) -> float:
    """A short-link lifting chain's pitch (EN 818-2: 3 x d), m."""
    return 3.0 * diameter_mm / 1000.0


def factor(legs: int, beta: float, method: str = "uniform") -> float | None:
    """The assembly's rating as a multiple of ONE leg's WLL; None = not rated (beta above 60 degrees)."""
    if beta > MAX_BETA + 1e-9:
        return None
    if legs == 1:
        return 1.0
    if method == "uniform":
        for top, f in UNIFORM[min(legs, 4)]:
            if beta <= top + 1e-9:
                return f
        return None
    # trigonometric: n legs (3 / 4: two of them carry, as LEEA plans a rigid load) x cos(beta)
    n = 2 if legs >= 3 else legs
    return n * math.cos(math.radians(beta))


@dataclass
class Node:
    id: str
    type: str
    parent: str | None = None
    wll: float | None = None          # t (a leg: its own WLL)
    mass: float = 0.0                 # kg, own (a leg: from its length)
    length: float = 0.0               # m (legs)
    data: dict = field(default_factory=dict)
    children: list = field(default_factory=list)


LEG_TYPES = ("chain", "wire", "round", "web")
TOP_TYPES = ("master_link", "quad_assembly", "hook", "spreader", "hoist_hook", "crane_hook")


def _leg_numbers(d: dict) -> tuple[float | None, float]:
    """(WLL t, kg/m) of a leg node from its type and size."""
    if d["type"] == "chain":
        table = CHAIN10 if int(d.get("grade", 8)) == 10 else CHAIN8
        dia = int(d.get("diameter", 10))
        return d.get("wll", table.get(dia)), CHAIN_KG_M.get(dia, 0.0) * (1.0 if d.get("grade", 8) == 8 else 1.02)
    if d["type"] == "round":
        w = float(d.get("wll", 2.0))
        return w, 0.12 + 0.14 * w
    return d.get("wll"), float(d.get("mass_per_m", 1.0))


def build(nodes: list[dict]) -> dict[str, Node]:
    out: dict[str, Node] = {}
    for d in nodes:
        n = Node(d["id"], d["type"], d.get("parent"), d.get("wll"), float(d.get("mass", 0.0)),
                 float(d.get("length", 0.0)), dict(d))
        if n.type in LEG_TYPES:
            n.wll, kgm = _leg_numbers(d)
            n.length = effective_length(d)
            n.mass = n.length * kgm
        out[n.id] = n
    for n in out.values():
        if n.parent is not None:
            if n.parent not in out:
                raise ValueError(f"'{n.id}' hangs on '{n.parent}', which is not in the set.")
            out[n.parent].children.append(n.id)
    tops = [n for n in out.values() if n.parent is None]
    if len(tops) != 1:
        raise ValueError("A set has one top (a master link, a hook or a spreader).")
    return out


def effective_length(d: dict) -> float:
    """A chain leg shortened by a clutch: nominal length minus whole links (pitch steps)."""
    L = float(d.get("length", 3.0))
    if d.get("type") == "chain" and d.get("shortener"):
        L -= int(d.get("shorten_links", 0)) * pitch(float(d.get("diameter", 10)))
    return L


def legs_of(tree: dict[str, Node]) -> list[Node]:
    return [n for n in tree.values() if n.type in LEG_TYPES]


def ends_of(tree: dict[str, Node]) -> list[Node]:
    """The nodes that go onto lift points: the leaves."""
    return [n for n in tree.values() if not n.children]


def path_up(tree: dict[str, Node], nid: str) -> list[Node]:
    out, n = [], tree[nid]
    while n is not None:
        out.append(n)
        n = tree[n.parent] if n.parent else None
    return out


def mass(tree: dict[str, Node]) -> float:
    return sum(n.mass for n in tree.values())


@dataclass
class Rating:
    rating: float | None        # t, the whole set at this angle
    weakest: str                # node id
    why: str
    rows: list                  # (node id, needed t, WLL t, use)


def rate(tree: dict[str, Node], beta: float, method: str = "uniform") -> Rating:
    """The set's rating at a largest leg angle ``beta``: the legs' factor x the smallest leg WLL, then every other
    node must carry its share of that rating (a master link the whole; an intermediate link the legs under it; an end
    fitting its leg's share). The weakest node is named; mixed leg WLLs: the smallest counts (EN 818-4 rates an
    assembly by its legs as if all were equal)."""
    legs = legs_of(tree)
    if not legs:
        raise ValueError("No legs in the set.")
    n = len(legs)
    f = factor(n, beta, method)
    if f is None:
        return Rating(None, legs[0].id, f"A leg stands {beta:.1f}° from vertical: above {MAX_BETA:g}° not rated.", [])
    lw = [l.wll for l in legs]
    if any(w is None for w in lw):
        return Rating(None, legs[lw.index(None)].id, "A leg has no WLL.", [])
    base = min(lw)
    rating = f * base
    rows = []
    weakest, worst = None, 0.0
    for nd in tree.values():
        if nd.type in LEG_TYPES:
            need = rating / f
        else:
            under = [l for l in legs if nd.id in [p.id for p in path_up(tree, l.id)]]
            if not under:                       # an end fitting: its leg's share
                leg = next((p for p in path_up(tree, nd.id) if p.type in LEG_TYPES), None)
                need = rating / f if leg is not None else rating
            else:                               # a link above k of the n legs: their share
                need = rating * len(under) / n
        if nd.wll is None:
            rows.append((nd.id, need, None, None))
            continue
        use = need / nd.wll
        rows.append((nd.id, need, nd.wll, use))
        if use > worst:
            worst, weakest = use, nd.id
    mixed = len(set(lw)) > 1
    why = f"{f:g} x {base:g} t ({n} legs, up to {beta:.0f}°)"
    if mixed:
        why += f"; legs of different WLL ({', '.join(f'{w:g}' for w in sorted(set(lw)))} t): the smallest counts"
    if worst > 1.0 + 1e-9:
        rating = rating / worst
        why += f"; limited by '{weakest}' ({tree[weakest].wll:g} t) to {rating:.2f} t"
    return Rating(rating, weakest or legs[0].id, why, rows)


def tree_of(old: dict) -> list[dict]:
    """An old sling-set file (kind "sling", task 0232 / format 1.0) read as a tree: master link -> N legs, no end
    fittings (the shackle comes from the panel, as before). The file on disk is not changed."""
    r = old.get("rigging") or {}
    legs = int(r.get("legs", 1))
    mat = {"chain": "chain", "wire": "wire", "round": "round"}.get(r.get("material", "chain"), "chain")
    wll = old.get("wll")
    if isinstance(wll, dict):
        wll = wll.get("straight", max(wll.values()))
    nodes = [{"id": "top", "type": "master_link", "mass": float(r.get("master_link", 0.0)),
              "wll": None if legs == 1 else round(float(wll) * (factor(legs, 45.0) or 1.0), 3)}]
    for i in range(legs):
        nodes.append({"id": chr(ord("A") + i), "type": mat, "parent": "top", "wll": wll,
                      "length": float(r.get("length", 3.0)), "diameter": float(r.get("diameter", 16)),
                      "mass_per_m": float(r.get("mass_per_m", 1.0))})
    return nodes


def four_leg_example(dia: int = 10, length: float = 2.5, shackle: float = 4.75) -> list[dict]:
    """The owner's example: 4 shackles -> 4 chain legs -> one master link (a quad assembly: master link + 2
    intermediate links, as EN 1677-4 sets carry 3 / 4 legs)."""
    w = CHAIN8[dia]
    nodes = [{"id": "top", "type": "quad_assembly", "wll": round(2.1 * w, 2), "mass": 0.9 * w * 2},
             {"id": "q1", "type": "intermediate_link", "parent": "top", "wll": round(1.4 * w, 2), "mass": 0.4 * w},
             {"id": "q2", "type": "intermediate_link", "parent": "top", "wll": round(1.4 * w, 2), "mass": 0.4 * w}]
    for i, q in zip("ABCD", ("q1", "q1", "q2", "q2")):
        nodes.append({"id": f"leg{i}", "type": "chain", "parent": q, "grade": 8, "diameter": dia, "length": length,
                      "shortener": True, "shorten_links": 0})
        nodes.append({"id": i, "type": "shackle", "parent": f"leg{i}", "wll": shackle, "style": "bow",
                      "pin": "safety", "mass": 0.12 * shackle ** 1.55 / 1.0})
    return nodes


if __name__ == "__main__":
    t = build(four_leg_example())
    print(f"4-leg grade 8, 10 mm: {len(legs_of(t))} legs, ends {[e.id for e in ends_of(t)]}, mass {mass(t):.1f} kg")
    for beta in (30.0, 44.0, 50.0, 59.0, 62.0):
        r = rate(t, beta)
        print(f"  beta {beta:4.0f}°: rating {r.rating if r.rating is None else round(r.rating, 2)} t – {r.why}")
    print("  trigonometric 50°:", round(rate(t, 50.0, "trig").rating, 2), "t")
    mixed = four_leg_example()
    mixed[3]["diameter"] = 8
    r = rate(build(mixed), 40.0)
    print(f"mixed legs (one 8 mm): {r.rating:.2f} t – {r.why}")
    weak = four_leg_example(shackle=2.0)
    r = rate(build(weak), 40.0)
    print(f"2 t shackles on 10 mm legs: {r.rating:.2f} t – weakest {r.weakest}: {r.why}")
    old = {"kind": "sling", "wll": 5.3, "rigging": {"material": "chain", "legs": 4, "length": 3.0, "diameter": 13,
                                                    "mass_per_m": 3.8, "master_link": 9.5}}
    print("old 4-leg file as a tree:", [(n["id"], n["type"], n.get("parent")) for n in tree_of(old)])
