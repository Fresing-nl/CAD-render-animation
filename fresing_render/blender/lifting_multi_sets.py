"""Multi-crane lifts on a Lifting gear set (task 0610, piece C; DESIGN §5, lead's answer 2): which crane holds which
lift point when the load hangs from a set made in the Lifting gear window (task 0546).

A set for a multi-crane lift has ONE start per crane (``crane_hook`` / ``hoist_hook`` …). Each crane row of the lift
names its start (``FRMultiLiftCrane.start`` = the start node's id). The set is read here, READ-ONLY – it is the load's
own text (``lifting_rig.set_of``); ``core/lifting_set.problems(solving=True)`` still refuses two starts (that is the
window's and 0605's lane), so this module calls it with ``solving=False`` and walks the graph itself:

* from every start (and every spreader's bottom padeyes) down to what it holds: a lift point, or a spreader's top
  padeye. Each such way is an EDGE with its length – the legs on it (their carrying length) and the shackles (pin to
  crown: ``lifting_snap.Shackle.inside``), so a length is hook → pin "with every shackle in it" (0609's ``Hold``);
* a lift point held straight from one start -> ``MM.Hold`` of that start's crane;
* every spreader is a body of its own (0609: ``lifting_hang.Body``, bodies 1, 2 …): holds from the cranes to its top
  padeyes, ``MM.Link`` legs from its bottom padeyes to the points (or to a spreader below);
* where a spreader stands at rest: level, turned to fit its bottom padeyes over the points they go to, its CoG over the
  load's CoG when it holds every point (as ``lifting_snap.place_spreader`` puts a set's spreader), and as high as its
  legs let it with the tightest leg just tight – the core wants "everything before the lift with every leg just tight".
  No drawing is needed for that: the gear window draws a set's spreader only at Put on the load, which a set with two
  starts cannot do yet. ``draw_spreaders`` draws each body's spreader for the lift (tagged with the lift's uid, so
  Delete takes it away); ``spreader_objects`` finds those drawings for the hang empties to carry.

Lift points are world metres at rest: the lift's hang (``lifting_multi_table``'s Child Of on the load) taken off, as
``lifting_multi.core_holds`` does for Rigging's sling.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import bpy
import numpy as np

from ..core import lifting_hang as LH
from ..core import lifting_multi as MM
from ..core import lifting_set as LS
from ..core import units_text as ut

BODY = "fr_multi_spreader"          # on a drawn spreader: its body number (1, 2 …)
SPREADER = "FR multi spreader "     # a drawn spreader's name: + the lift's name (+ its body number past the first)
TOP_LENGTH = 2.0                    # m: a spreader hung straight on a hook without legs and without ``top_length``
                                    # (``lifting_snap.place_spreader``'s default)


# ---------------------------------------------------------------------------------------------------------------------
# the set of a lift's load

def _load(scene, it):
    from . import lifting
    return lifting.plan(scene).loads.get(it.load)


def _set(load):
    """The load's Lifting gear set with its groups opened (``LS.flatten``), or None."""
    from . import lifting_rig as RG
    g = RG.set_of(load) if load is not None else None
    if g is None:
        return None
    try:
        return LS.flatten(g)
    except Exception:  # noqa: BLE001 – a set that cannot be opened: no set (the Rigging path says why)
        return None


def uses_set(scene, it) -> bool:
    """True when the lift's load hangs from a Lifting gear set and the lift's crane rows name its starts; False: the
    lift's own hold rows (Rigging's sling) say which crane holds which point."""
    if not any(r.start for r in it.cranes):
        return False
    return _set(_load(scene, it)) is not None


def starts(scene, it) -> list:
    """[(node id, label)] – the starts of the load's set, for 0611's window to offer per crane ('Crane hook 1' …, or
    the name the user gave the node). [] when the load has no set."""
    g = _set(_load(scene, it))
    if g is None:
        return []
    ss = g.starts()
    out = []
    for k, n in enumerate(ss, 1):
        word = LS.TITLES.get(n.get("kind", ""), "Start")
        out.append((n["id"], n.get("name") or (f"{word} {k}" if len(ss) > 1 else word)))
    return out


def give_start(it, crane: str, node_id: str) -> None:
    """The crane row ``crane`` hangs from the set's start ``node_id`` ('' = none). A start belongs to one crane: a
    row that had it before loses it."""
    row = next((r for r in it.cranes if r.crane == crane), None)
    if row is None:
        raise ValueError(f"“{crane}” is not a crane of the lift “{it.name}”.")
    if node_id:
        for r in it.cranes:
            if r is not row and r.start == node_id:
                r.start = ""
    row.start = node_id or ""


# ---------------------------------------------------------------------------------------------------------------------
# the walk

@dataclass
class Edge:
    """One way down the set: from a start or a spreader's bottom padeye to a lift point or a spreader's top padeye."""
    src: tuple                     # ("start", node id) | ("spreader", node id, bottom port)
    dst: tuple                     # ("end", node id) | ("top", spreader id, top padeye or None)
    length: float                  # m: the legs and shackles on the way
    path: list = field(default_factory=list)


def _look(ref: str):
    """An item of the set with the project's own gear (kept with Use once or saved) looked at first (task 0926)."""
    from . import lifting_rig as RG
    return RG.lookup()(ref)


def _shackle_inside(n: dict) -> float:
    """m from a shackle's pin to its crown (where the leg above starts)."""
    from ..core import lifting_snap as SN
    data = _look(n["ref"]) if n.get("ref") else None
    try:
        s = SN.Shackle.of_item(data) if data else SN.Shackle.of_wll(float(n.get("wll", 4.75)), n.get("style", "bow"))
    except Exception:  # noqa: BLE001 – a size the table does not know: no length counted for it
        return 0.0
    return float(s.inside)


def _own_length(g, nid: str, words: list) -> float:
    n = g.node(nid) or {}
    k = n.get("kind")
    if k in LS.SLINGS:
        num = LS.numbers(n, _look)
        if num.problems:
            words.append(f"The {g.title(nid)}: " + (num.problems[0].split(": ", 1)[-1]))
        return float(num.length)
    if k == "shackle":
        return _shackle_inside(n)
    return 0.0


def walk(g) -> tuple[list, list]:
    """([Edge], [problem words]) of a flattened set: every way from a start or a spreader's bottom padeye down to the
    next lift point or spreader."""
    edges, words = [], []
    sources = [(("start", s["id"]), [(k, s["id"]) for k in g.outs(s["id"])]) for s in g.starts()]
    for n in g.nodes:
        if n.get("kind") == "spreader":
            outs = g.outs(n["id"])
            sources.append((("spreader", n["id"]), [(k, n["id"]) for k in outs]))
    for src, firsts in sources:
        for i, (lk, top) in enumerate(firsts):
            s = src if src[0] == "start" else src + (int(lk["port"]) if isinstance(lk.get("port"), int) else i,)
            todo = [(lk, 0.0, [top])]
            while todo:
                link, length, path = todo.pop()
                x = link.get("to")
                if x in path or len(path) > 200:              # a loop: LS.problems says so
                    continue
                k = g.kind(x)
                if k == "lift_point":
                    edges.append(Edge(s, ("end", x), length, path + [x]))
                elif k == LS.ROUND_PART:
                    words.append(f"The {g.title(x)}: a sling round a part is not offered in a multi-crane lift yet – "
                                 "use lift points.")
                elif k == "spreader":
                    pin = link.get("in")
                    edges.append(Edge(s, ("top", x, pin if isinstance(pin, int) else None), length, path + [x]))
                else:
                    add = _own_length(g, x, words)
                    for nxt in reversed(g.outs(x)):
                        todo.append((nxt, length + add, path + [x]))
    return edges, words


# ---------------------------------------------------------------------------------------------------------------------
# problems

def _point_numbers(g) -> dict:
    from ..core import gear_points as GP
    return {nid: k for k, nid in enumerate(GP.numbered(g), 1)}


def _crane_of(it) -> dict:
    return {r.start: r.crane for r in it.cranes if r.start}


def _feeders(edges, g) -> tuple[dict, dict]:
    """{lift point id: [edges into it]}, {spreader id: {start ids above it, through spreaders above too}}."""
    into = {}
    for e in edges:
        if e.dst[0] == "end":
            into.setdefault(e.dst[1], []).append(e)
    above = {n["id"]: set() for n in g.nodes if n.get("kind") == "spreader"}
    for _ in range(len(above) + 1):                         # spreaders under spreaders: a few rounds
        for e in edges:
            if e.dst[0] != "top":
                continue
            got = {e.src[1]} if e.src[0] == "start" else set(above.get(e.src[1], ()))
            above[e.dst[1]] |= got
    return into, above


def _starts_of_edge(e, above) -> set:
    return {e.src[1]} if e.src[0] == "start" else set(above.get(e.src[1], ()))


def _problems(scene, it, load, g, edges, walk_words) -> list:
    out = []
    if g is None:
        return ["The load has no Lifting gear set: make one in the Lifting gear window, or pick which crane holds "
                "which lift point."]
    from . import lifting_rig as RG
    if RG.has_wraps(load):                     # task 0604e: the sets hand the cranes lift points only (W4 later)
        return [RG.WRAPS_MULTI]
    ids = {s["id"] for s in g.starts()}
    title = {s: t for s, t in starts(scene, it)}
    seen = {}
    for r in it.cranes:
        if not r.start:
            out.append(f"{r.crane} hangs from no start of the load's Lifting gear set: give it one.")
        elif r.start not in ids:
            out.append(f"{r.crane}'s start is no longer in the load's Lifting gear set: give it another.")
        elif r.start in seen:
            out.append(f"{seen[r.start]} and {r.crane} are given the same start of the set: give each crane its own.")
        else:
            seen[r.start] = r.crane
    for s in g.starts():
        if s["id"] not in seen:
            out.append(f"The set's {title.get(s['id'], 'start')} is given to no crane of the lift: give it to one, or "
                       "take it out of the set.")
    into, above = _feeders(edges, g)
    num = _point_numbers(g)
    crane = _crane_of(it)
    for e in g.ends():
        if e.get("kind") != "lift_point":
            continue
        nid = e["id"]
        k = num.get(nid, 0)
        ways = into.get(nid, [])
        if not ways:
            out.append(f"Lift point {k} hangs from no crane's start: link it to the gear above it.")
            continue
        if len(ways) > 1:
            who = []
            for w in ways:
                for s in sorted(_starts_of_edge(w, above)):
                    c = crane.get(s, title.get(s, "a start"))
                    if c not in who:
                        who.append(c)
            out.append(f"Lift point {k} hangs from " + " and ".join(who) + " at once: a point hangs from one crane, "
                       "or from a spreader that both cranes hold.")
    for w in LS.problems(g, solving=False):
        if not w.startswith("Two ways meet again at the lift point"):    # said above, with the cranes' names
            out.append(w)
    out += walk_words
    if load is not None:
        picked = {p.node for p in load.points if p.node and p.obj is not None}
        lost = [num.get(e["id"], 0) for e in g.ends() if e.get("kind") == "lift_point" and e["id"] not in picked]
        if lost:
            out.append("Pick the hole of lift point " + ", ".join(str(k) for k in sorted(lost))
                       + " on the load first (click it in the Lifting gear window).")
    return out


def problems(scene, it) -> list:
    """What keeps the lift's set from saying which crane holds what, in plain words ([] = fine, or the lift does not
    use a set): a crane row without a start, a start no crane has, a lift point no start reaches, a point hanging from
    two cranes not through a spreader, a point not picked on the load."""
    if not any(r.start for r in it.cranes):
        return []
    load = _load(scene, it)
    g = _set(load)
    edges, words = walk(g) if g is not None else ([], [])
    return _problems(scene, it, load, g, edges, words)


# ---------------------------------------------------------------------------------------------------------------------
# which crane holds which point

def rigging_by_crane(it, load) -> dict | None:
    """kg of set gear per crane, excluding spreaders already in the solved bodies.

    Follow each named start down. With direct hold rows instead, trace each
    held point up (there are no solved spreader bodies in that case). A node
    may occur on several paths, but its mass belongs to the set just once.
    """
    g = _set(load)
    if g is None:
        return None
    starts = _crane_of(it)
    held = {h.point: h.crane for h in it.holds}
    owners = {}
    if starts:
        todo = list(starts.items())
    else:
        todo = [(p.node, held[p.name]) for p in load.points if p.node and p.name in held]
    while todo:
        nid, crane = todo.pop()
        seen = owners.setdefault(nid, set())
        if crane in seen:
            continue
        seen.add(crane)
        neighbours = g.children(nid) if starts else [lk["from"] for lk in g.ins(nid)]
        todo.extend((other, crane) for other in neighbours)

    kg = {r.crane: 0.0 for r in it.cranes}
    for node in g.nodes:
        kind = node["kind"]
        if kind in LS.STARTS + LS.END_KINDS or (starts and kind == "spreader"):
            continue
        mass = LS.numbers(node, _look).mass
        if not mass:
            continue
        keys = owners.get(node["id"])
        if not keys or not keys.issubset(kg):
            raise MM.LiftError(f"The {g.title(node['id'])} has no crane to carry it: "
                               "assign its lift point or give each crane a start.")
        for k in keys:
            kg[k] += mass / len(keys)
    return kg


def holds_from_set(scene, it) -> list:
    """[(lift point name, crane)] walked from each crane's start down to the lift points: a point held from exactly
    one start (straight, or under a spreader only that crane holds) is that start's crane. Points under a spreader
    several cranes hold are not listed (the spreader is a body of the lift: ``core_parts``). Written into the lift's
    hold rows too (``it.holds``: made again, so rows of points that are gone go)."""
    load = _load(scene, it)
    g = _set(load)
    if g is None:
        return []
    edges, _w = walk(g)
    into, above = _feeders(edges, g)
    crane = _crane_of(it)
    by_node = {p.node: p for p in load.points if p.node}
    out = []
    for e in g.ends():
        ways = into.get(e["id"], [])
        p = by_node.get(e["id"])
        if p is None or len(ways) != 1:
            continue
        ss = _starts_of_edge(ways[0], above)
        if len(ss) == 1 and next(iter(ss)) in crane:
            out.append((p.name, crane[next(iter(ss))]))
    try:
        it.holds.clear()
        from . import lifting_multi as ML
        for point, c in out:
            ML.hold(it, point, c)
    except AttributeError:                     # (not while Blender draws: a draw may not write)
        pass
    return out


# ---------------------------------------------------------------------------------------------------------------------
# the core's parts: holds, spreader bodies, links

@dataclass
class Parts:
    holds: list
    spreaders: list                # lifting_hang.Body, bodies 1, 2 …
    links: list
    order: list                    # spreader node ids in body order
    rest: list                     # their 4 x 4 at rest (world, m), in body order
    nodes: list                    # their node dicts (with the library item's numbers), in body order
    hold_paths: list = field(default_factory=list)      # task 0813: per hold / link the set's node ids on its way
    link_paths: list = field(default_factory=list)


def _spreader_numbers(n: dict) -> dict:
    """A spreader node's numbers with its library item's under them (as ``lifting_snap.place_spreader`` reads them)."""
    d = dict(n)
    if n.get("ref"):
        data = _look(n["ref"]) or {}
        d = {**dict(data.get("rigging") or {}), **{k: v for k, v in n.items() if k != "ref"}}
        if "mass" not in d and data.get("mass") is not None:
            d["mass"] = data["mass"]
    d["bottom"] = [list(map(float, b))[:3] + [0.0] * (3 - len(b)) for b in LS.spreader_bottom(n, _look)]
    top = LS.spreader_top(n, _look) or [[0.0, 0.0, float(d.get("height", 0.3)) / 2.0]]
    d["top"] = [list(map(float, t))[:3] + [0.0] * (3 - len(t)) for t in top]
    d["cog"] = [float(x) for x in (d.get("cog") or (0.0, 0.0, 0.0))][:3]
    return d


def _fit_yaw(B, T) -> float:
    """The turn about z that lays the points ``B`` (own frame, xy) best over ``T`` (world, xy): 2-D Kabsch."""
    B = np.asarray(B, float)[:, :2]
    T = np.asarray(T, float)[:, :2]
    if len(B) < 2:
        return 0.0
    b, t = B - B.mean(axis=0), T - T.mean(axis=0)
    if float(np.abs(b).max()) < 1e-9 or float(np.abs(t).max()) < 1e-9:
        return 0.0
    s = float((b[:, 0] * t[:, 1] - b[:, 1] * t[:, 0]).sum())
    c = float((b * t).sum())
    return math.atan2(s, c)


def _rest_inv(load) -> np.ndarray:
    from . import lifting_multi as ML
    inv = ML._rest_inv(load)
    return np.array(inv) if inv is not None else np.eye(4)


def parts(scene, it, load) -> Parts:
    """The holds, spreader bodies and links of the lift from the load's set (raises ``MM.LiftError`` in words)."""
    from . import lifting_multi as ML
    from . import lifting_rig as RG
    g = _set(load)
    edges, words = walk(g) if g is not None else ([], [])
    probs = _problems(scene, it, load, g, edges, words)
    if probs:
        raise MM.LiftError(probs[0])
    crane = _crane_of(it)
    inv = _rest_inv(load)
    by_node = {p.node: p for p in load.points if p.node and p.obj is not None}
    point = {}
    for nid, p in by_node.items():
        w = RG.pin_world(load, p)
        point[nid] = ((inv @ np.r_[w, 1.0])[:3], p.name)
    cog = ML._rest_cog(load)
    all_ends = {e["id"] for e in g.ends() if e.get("kind") == "lift_point"}

    # the spreaders in body order: as the cranes' starts reach them, in the crane rows' order
    order = []
    for r in it.cranes:
        todo = [("start", r.start)]
        while todo:
            src = todo.pop(0)
            for e in edges:
                if e.src[:2] == src and e.dst[0] == "top" and e.dst[1] not in order:
                    order.append(e.dst[1])
                    todo.append(("spreader", e.dst[1]))
    body = {sp: i + 1 for i, sp in enumerate(order)}
    nums = {sp: _spreader_numbers(g.node(sp)) for sp in order}
    ins_of = {sp: [e for e in edges if e.dst[0] == "top" and e.dst[1] == sp] for sp in order}
    rest: dict = {}

    def tops(sp, e):
        """[(top padeye's index, extra length)] the edge ``e`` holds on spreader ``sp``."""
        d = nums[sp]
        if e.dst[2] is not None:
            if e.dst[2] >= len(d["top"]):
                raise MM.LiftError(f"The {g.title(sp)} has top padeyes 0 to {len(d['top']) - 1}.")
            return [(e.dst[2], 0.0)]
        if len(ins_of[sp]) > 1:
            k = ins_of[sp].index(e)
            if k >= len(d["top"]):
                raise MM.LiftError(f"The {g.title(sp)} hangs from {len(ins_of[sp])} legs but has {len(d['top'])} top "
                                   "padeyes.")
            return [(k, 0.0)]
        extra = 0.0
        if e.length <= 0.0:
            tl = d.get("top_length")
            extra = float(tl) if isinstance(tl, (int, float)) and tl > 0 else TOP_LENGTH
        return [(i, extra) for i in range(len(d["top"]))]

    def targets(e):
        """[(body, world point at rest, extra length, name)] the edge ``e`` ends on (a spreader below placed first)."""
        if e.dst[0] == "end":
            p, name = point[e.dst[1]]
            return [(0, p, 0.0, name)]
        sp = e.dst[1]
        M = rest[sp]
        name = g.node(sp).get("name") or g.title(sp)
        return [(body[sp], (M @ np.r_[nums[sp]["top"][i], 1.0])[:3], extra, f"{name} top {i + 1}")
                for i, extra in tops(sp, e)]

    def place(sp):
        d = nums[sp]
        below = [e for e in edges if e.src[0] == "spreader" and e.src[1] == sp]
        if not below:
            raise MM.LiftError(f"Nothing hangs under the {g.title(sp)}: hang the load's legs on it.")
        B, Tw, L = [], [], []
        for e in below:
            port = e.src[2]
            if port >= len(d["bottom"]):
                raise MM.LiftError(f"The {g.title(sp)} has bottom padeyes 0 to {len(d['bottom']) - 1}.")
            for _b, p, extra, _n in targets(e):
                B.append(np.asarray(d["bottom"][port], float))
                Tw.append(np.asarray(p, float))
                L.append(e.length + extra)
        B, Tw = np.array(B), np.array(Tw)
        yaw = _fit_yaw(B, Tw)
        R = np.array([[math.cos(yaw), -math.sin(yaw), 0.0], [math.sin(yaw), math.cos(yaw), 0.0], [0.0, 0.0, 1.0]])
        ends_below = {e.dst[1] for e in below if e.dst[0] == "end"}
        if ends_below == all_ends and len(below) == len(ends_below):
            c = np.asarray(d["cog"], float)                     # its CoG over the load's (place_spreader)
            t = np.array(cog[:2]) - (R @ c)[:2]
        else:
            t = Tw[:, :2].mean(axis=0) - (R @ B.T).T[:, :2].mean(axis=0)
        z = None
        for b, p, length in zip(B, Tw, L):
            q = R @ b
            dxy = float(np.linalg.norm(q[:2] + t - p[:2]))
            if dxy > length - 1e-6:
                raise MM.LiftError(f"The legs under the {g.title(sp)} are too short to reach the load's lift points "
                                   f"from its bottom padeyes ({ut.m(length, 2)} for {ut.m(dxy, 2)} across): use longer legs "
                                   "or a spreader with its padeyes over the lift points.")
            zz = float(p[2]) + math.sqrt(length * length - dxy * dxy) - float(q[2])
            z = zz if z is None else min(z, zz)
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = R, (t[0], t[1], z)
        rest[sp] = M

    left = list(order)
    for _ in range(len(order) + 1):                      # the lowest spreaders first: those above lean on them
        for sp in list(left):
            under = {e.dst[1] for e in edges if e.src[:2] == ("spreader", sp) and e.dst[0] == "top"}
            if not (under & set(left)):
                place(sp)
                left.remove(sp)
    if left:
        raise MM.LiftError("The spreaders of the set hang from each other in a loop: gear hangs from the starts down.")

    holds, links, hold_paths, link_paths = [], [], [], []
    for e in edges:
        if e.src[0] == "start":
            c = crane[e.src[1]]
            for b, p, extra, name in targets(e):
                holds.append(MM.Hold(c, tuple(float(x) for x in p), float(e.length + extra), name, body=b))
                hold_paths.append(e.path)
        else:
            sp = e.src[1]
            bottom = (rest[sp] @ np.r_[nums[sp]["bottom"][e.src[2]], 1.0])[:3]
            for b, p, extra, name in targets(e):
                links.append(MM.Link((body[sp], tuple(float(x) for x in bottom)), (b, tuple(float(x) for x in p)),
                                     float(e.length + extra), name))
                link_paths.append(e.path)
    bodies = []
    for sp in order:
        n = g.node(sp)
        mass = float(LS.numbers(n, _look).mass or nums[sp].get("mass") or 0.0)
        c = (rest[sp] @ np.r_[nums[sp]["cog"], 1.0])[:3]
        bodies.append(LH.Body(mass, tuple(float(x) for x in c), n.get("name") or g.title(sp)))
    return Parts(holds, bodies, links, order, [rest[sp] for sp in order], [nums[sp] for sp in order],
                 hold_paths, link_paths)


def core_parts(scene, it, load):
    """(holds, spreaders, links) for ``MM.Lift`` walked from the load's Lifting gear set when the lift's crane rows
    name its starts; None when they don't (the lift's own hold rows: Rigging's sling – ``lifting_multi.core_holds``).
    Raises ``MM.LiftError`` with the set's first problem in words."""
    if load is None or not uses_set(scene, it):
        return None
    p = parts(scene, it, load)
    return p.holds, p.spreaders, p.links


# ---------------------------------------------------------------------------------------------------------------------
# the spreaders drawn for the lift

def _tag():
    from . import lifting_multi_table as T
    return T.TAG


def spreader_objects(scene, it) -> list:
    """[[objects of spreader body 1], [body 2] …] – the spreaders ``draw_spreaders`` drew for this lift, in body order
    (what the hang empties of bodies 1, 2 … carry); [] when none are drawn."""
    tag = _tag()
    by = {}
    for o in bpy.data.objects:
        if o.get(tag) == it.uid and BODY in o.keys():
            by.setdefault(int(o[BODY]), []).append(o)
    return [by[b] for b in sorted(by)]


def remove_spreaders(scene, it) -> None:
    for objs in spreader_objects(scene, it):
        for o in objs:
            me = o.data if o.type == "MESH" else None
            bpy.data.objects.remove(o, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)


def draw_spreaders(scene, it) -> list:
    """Draw each spreader body of the lift where it stands at rest (the gear's own shape, ``lifting_shapes.spreader``),
    tagged with the lift's uid and its body number, never parented (the hang empty of its body carries it by a Child
    Of). Earlier drawings of the lift go first. Returns ``spreader_objects``; [] when the lift uses no set or has no
    spreader. Raises ``MM.LiftError`` in words when the set cannot be read."""
    remove_spreaders(scene, it)
    load = _load(scene, it)
    if load is None or not uses_set(scene, it):
        return []
    p = parts(scene, it, load)
    if not p.order:
        return []
    from mathutils import Matrix

    from ..core import lifting_shapes as S
    from . import gear_looks
    tag = _tag()
    for b, (M, d) in enumerate(zip(p.rest, p.nodes), 1):
        wll = d.get("wll")
        known = isinstance(wll, (int, float)) and wll > 0
        m = S.spreader(d["bottom"], float(wll) if known else 5.0, d.get("top"), rated=known)
        name = SPREADER + it.name + (f" {b}" if b > 1 else "")
        ob = bpy.data.objects.new(name, gear_looks.mesh(name, m, np.eye(4), "spreader"))
        scene.collection.objects.link(ob)
        ob.matrix_world = Matrix([list(r) for r in M])
        ob[tag] = it.uid
        ob[BODY] = b
        ob.hide_select = True
        gear_looks.two_levels(ob, scene, m)
    return spreader_objects(scene, it)


# ---------------------------------------------------------------------------------------------------------------------
# the web 3D page (task 0735, ``web3d.hooks``)

def web_objects(scene) -> list:
    """The spreaders drawn for the multi-crane lifts (each rides on the hang empty of its body), and what hangs in the
    hooks (task 0813; the legs go along as lines, ``web3d_rope``)."""
    from . import lifting_multi_gear as MG
    return [ob for ob in scene.objects if ob.type == "MESH" and (ob.get(BODY) or ob.get(MG.KEY) in ("link", "lug"))]


def web_left_out(scene) -> list:
    """The shackles of a lift with more than one crane turn between hook and load: not on the page. A lift proposed
    before task 0813 has no slings drawn at all. Said by the lift's name while its load is shown."""
    from . import lifting, web3d
    from . import lifting_multi_gear as MG
    out = []
    L = lifting.plan(scene)
    for it in L.multi_lifts:
        if not it.master or not (len(it.holds) or any(r.start for r in it.cranes)):
            continue
        load = L.loads.get(it.load)              # (a load renamed after the lift was made: its own spreaders tell)
        if any(web3d._visible(ob) for ob in (lifting.load_parts(load) if load is not None else
                                             [ob for ob in web_objects(scene) if ob.get(_tag()) == it.uid])):
            out.append(f"the shackles of {it.name} (its slings go along as plain lines)" if MG.objects(it) else
                       f"the slings and shackles of {it.name} (Propose the lift again: they are drawn then)")
    return out


WEB_PARTS = web_objects
WEB_LEFT = web_left_out
