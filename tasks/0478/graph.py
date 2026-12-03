"""Study 0478 – the lifting-gear graph as plain data (a STAND-IN for G1's format, task 0479): node kinds, the five
template cards, the rules that refuse a link, a stand-in solver (use % per node) and group nodes. No Blender.

The graph (what the project would keep as text – choices only):

    {"format": "fresing-gear-graph", "version": 1,
     "nodes": [{"id": "n1", "kind": "crane_hook", "p": {"wll": 10.0}, "at": [0, 300]}, ...],
     "links": [{"a": "n1", "o": 0, "b": "n2", "i": 0}, ...],     # from node a's output o to node b's input i
     "groups": {"4-leg 10 mm": {<a graph>, "in": ["n2", 0], "out": [["n7", 0], ...]}}}   # saved sets used as one node

``id`` is stable (never re-used in one graph), ``at`` is the canvas position (optional: a graph without it is laid
out by ``layout``). ``p`` holds only the kind's own numbers (``KINDS[kind].params``).
"""
from __future__ import annotations

import json
import math

FORMAT = "fresing-gear-graph"
VERSION = 1

# ---------------------------------------------------------------------------------------------------------------------
# kinds
# ---------------------------------------------------------------------------------------------------------------------

CHAIN_WLL_G8 = {6: 1.12, 7: 1.5, 8: 2.0, 10: 3.15, 13: 5.3, 16: 8.0}       # t, a single leg (invented, public ranges)
SHACKLE_WLL = (1.0, 2.0, 3.25, 4.75, 6.5, 8.5, 12.0)
SLING_WLL = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0)


class Kind:
    def __init__(self, kind, label, family, n_in, n_out, params, icon):
        self.kind, self.label, self.family = kind, label, family
        self.n_in, self.n_out, self.params, self.icon = n_in, n_out, params, icon


# params: name -> (type, default, extra) ; type "f" float, "i" int, "e" enum (extra = items), "s" string
KINDS = {k.kind: k for k in (
    Kind("crane_hook", "Crane hook", "start", 0, 1, {"wll": ("f", 10.0, None)}, "TRIA_DOWN_BAR"),
    Kind("hoist_hook", "Hoist hook", "start", 0, 1, {"wll": ("f", 5.0, None)}, "TRIA_DOWN_BAR"),
    Kind("fixed_point", "Fixed point", "start", 0, 1, {"wll": ("f", 6.0, None)}, "PIVOT_CURSOR"),
    Kind("master_link", "Master link", "connector", 1, "legs", {"legs": ("i", 2, (1, 4)), "size": ("e", "10", ("7", "8", "10", "13", "16"))}, "LINKED"),
    Kind("quad_set", "Quad set", "connector", 1, 4, {"size": ("e", "10", ("7", "8", "10", "13", "16"))}, "LINKED"),
    Kind("shackle", "Shackle", "connector", 1, 1, {"wll": ("e", "4.75", tuple(str(w) for w in SHACKLE_WLL)), "shape": ("e", "bow", ("bow", "D"))}, "DECORATE"),
    Kind("hook", "Hook", "connector", 1, 1, {"size": ("e", "10", ("7", "8", "10", "13", "16"))}, "HOOK"),
    Kind("equaliser", "Equaliser plate", "connector", 2, 1, {"wll": ("f", 6.0, None)}, "CON_CHILDOF"),
    Kind("chain_leg", "Chain leg", "leg", 1, 1, {"size": ("e", "10", ("6", "7", "8", "10", "13", "16")), "grade": ("e", "8", ("8", "10")), "length": ("f", 2.0, None)}, "MOD_CLOTH"),
    Kind("round_sling", "Round sling", "leg", 1, 1, {"wll": ("e", "2.0", tuple(str(w) for w in SLING_WLL)), "length": ("f", 1.5, None)}, "MOD_CLOTH"),
    Kind("spreader", "Spreader beam", "frame", 2, "outs", {"outs": ("i", 2, (2, 4)), "wll": ("f", 8.0, None), "length": ("f", 1.8, None)}, "TRIA_DOWN_BAR"),
    Kind("hoist", "Chain hoist", "hoist", 1, 1, {"wll": ("e", "5.0", ("1.0", "2.0", "3.0", "5.0", "10.0")), "chain_out": ("f", 1.2, None)}, "FORCE_FORCE"),
    Kind("lift_point", "Lift point", "end", 1, 0, {"name": ("s", "A", None), "wll": ("f", 5.0, None)}, "EMPTY_SINGLE_ARROW"),
    Kind("group", "Group", "group", 1, "group", {"group": ("s", "", None)}, "NODETREE"),
)}
STARTS = {k for k, v in KINDS.items() if v.family == "start"}
LEGS = {k for k, v in KINDS.items() if v.family == "leg"}


def params_of(node: dict) -> dict:
    out = {name: spec[1] for name, spec in KINDS[node["kind"]].params.items()}
    out.update(node.get("p") or {})
    return out


def n_outputs(node: dict, groups: dict | None = None) -> int:
    k = KINDS[node["kind"]]
    p = params_of(node)
    if k.n_out == "legs":
        return int(p["legs"])
    if k.n_out == "outs":
        return int(p["outs"])
    if k.n_out == "group":
        g = (groups or {}).get(p["group"])
        return len(g["out"]) if g else 0
    return k.n_out


def wll_of(node: dict, groups=None) -> float | None:
    """The node's own WLL in t (None: it carries no rating of its own – a start without one, a group)."""
    kind, p = node["kind"], params_of(node)
    if kind in ("chain_leg", "hook"):
        size = int(p["size"])
        w = CHAIN_WLL_G8.get(size, 3.15)
        return w * (1.25 if p.get("grade") == "10" else 1.0)
    if kind == "master_link":
        return CHAIN_WLL_G8.get(int(p["size"]), 3.15) * {1: 1.0, 2: 1.4, 3: 2.1, 4: 2.1}[int(p["legs"])]
    if kind == "quad_set":
        return CHAIN_WLL_G8.get(int(p["size"]), 3.15) * 2.1
    if kind in ("shackle", "round_sling", "hoist", "equaliser", "spreader", "lift_point", "crane_hook",
                "hoist_hook", "fixed_point"):
        return float(p["wll"])
    return None


# ---------------------------------------------------------------------------------------------------------------------
# building graphs
# ---------------------------------------------------------------------------------------------------------------------

class Builder:
    def __init__(self):
        self.g = {"format": FORMAT, "version": VERSION, "nodes": [], "links": [], "groups": {}}
        self.n = 0

    def add(self, kind, at=None, **p) -> str:
        self.n += 1
        nid = f"n{self.n}"
        node = {"id": nid, "kind": kind, "p": p}
        if at is not None:
            node["at"] = [int(at[0]), int(at[1])]
        self.g["nodes"].append(node)
        return nid

    def link(self, a, b, o=0, i=0):
        self.g["links"].append({"a": a, "o": o, "b": b, "i": i})


def template(name: str) -> dict:
    """The five cards of 0458 (pick 2 D): ready-made starting graphs."""
    b = Builder()
    hook = b.add("crane_hook")
    if name == "1 leg":
        ml = b.add("master_link", legs=1)
        b.link(hook, ml)
        legs = [ml]
    elif name == "2 legs":
        ml = b.add("master_link", legs=2)
        b.link(hook, ml)
        legs = [ml, ml]
    elif name == "4 legs + master link":
        ml = b.add("quad_set", size="10")
        b.link(hook, ml)
        legs = [ml] * 4
    elif name == "spreader + 4":
        ml = b.add("master_link", legs=2)
        b.link(hook, ml)
        sp = b.add("spreader", outs=4)
        for o in range(2):                  # the two legs hang the beam by its two top lugs (a frame may take both)
            leg = b.add("chain_leg", size="10", length=2.5)
            b.link(ml, leg, o=o)
            b.link(leg, sp, i=o)
        for o in range(4):
            sl = b.add("round_sling", wll="2.0")
            b.link(sp, sl, o=o)
            pt = b.add("lift_point", name="ABCD"[o])
            b.link(sl, pt)
        return layout(b.g)
    elif name == "hoist + 2 legs":
        fp = b.g["nodes"][0]
        fp["kind"] = "fixed_point"
        hs = b.add("hoist", wll="5.0")
        b.link(hook, hs)
        ml = b.add("master_link", legs=2)
        b.link(hs, ml)
        legs = [ml, ml]
    else:
        raise KeyError(name)
    for o, top in enumerate(legs):
        leg = b.add("chain_leg", size="10", length=2.0)
        b.link(top, leg, o=o)
        sh = b.add("shackle", wll="4.75")
        b.link(leg, sh)
        pt = b.add("lift_point", name="ABCD"[o])
        b.link(sh, pt)
    return layout(b.g)


CARDS = ("1 leg", "2 legs", "4 legs + master link", "spreader + 4", "hoist + 2 legs")


def picture_b() -> dict:
    """The lead's mock-up of 3 Dec: crane hook → shackle → chain hoist → master link → 2 chain legs + a spreader with
    2 round slings → 4 lift points. (Read as: the master link's two legs go down to the two ends of a spreader beam
    – the first leg hangs the beam, both are drawn – and the beam's 4 lugs carry … here: 2 legs straight to points A, B
    and the spreader's two round slings to C, D.)"""
    b = Builder()
    hook = b.add("crane_hook", wll=10.0)
    sh = b.add("shackle", wll="6.5")
    hs = b.add("hoist", wll="5.0")
    ml = b.add("master_link", legs=3, size="10")
    b.link(hook, sh)
    b.link(sh, hs)
    b.link(hs, ml)
    for o, name in enumerate("AB"):
        leg = b.add("chain_leg", size="10", length=2.2)
        b.link(ml, leg, o=o)
        s2 = b.add("shackle", wll="3.25")
        b.link(leg, s2)
        pt = b.add("lift_point", name=name)
        b.link(s2, pt)
    leg = b.add("chain_leg", size="10", length=1.0)
    b.link(ml, leg, o=2)
    sp = b.add("spreader", outs=2, wll=4.0, length=1.4)
    b.link(leg, sp)
    for o, name in enumerate("CD"):
        sl = b.add("round_sling", wll="2.0", length=1.2)
        b.link(sp, sl, o=o)
        pt = b.add("lift_point", name=name)
        b.link(sl, pt)
    return layout(b.g)


def picture_c() -> dict:
    """Two hoists in tandem on one load (format only – shown, solved later)."""
    b = Builder()
    for side, names in ((0, "AB"), (1, "CD")):
        fp = b.add("fixed_point", wll=6.0)
        hs = b.add("hoist", wll="3.0")
        b.link(fp, hs)
        ml = b.add("master_link", legs=2, size="8")
        b.link(hs, ml)
        for o, name in enumerate(names):
            leg = b.add("chain_leg", size="8", length=1.6)
            b.link(ml, leg, o=o)
            pt = b.add("lift_point", name=name)
            b.link(leg, pt)
    return layout(b.g)


def group_4leg() -> dict:
    """A saved set "4-leg 10 mm": quad set → 4 legs → 4 shackles (its 4 shackles are the group's outputs)."""
    b = Builder()
    q = b.add("quad_set", size="10")
    outs = []
    for o in range(4):
        leg = b.add("chain_leg", size="10", length=2.0)
        b.link(q, leg, o=o)
        sh = b.add("shackle", wll="4.75")
        b.link(leg, sh)
        outs.append([sh, 0])
    g = layout(b.g)
    g["in"] = [q, 0]
    g["out"] = outs
    g.pop("groups", None)
    return g


def picture_d() -> dict:
    """A group node "4-leg 10 mm" inside a bigger graph: crane hook → shackle → hoist → group → 4 lift points, beside
    a tag line (fixed point → round sling → lift point E) on the same load."""
    b = Builder()
    b.g["groups"]["4-leg 10 mm"] = group_4leg()
    hook = b.add("crane_hook", wll=10.0)
    sh = b.add("shackle", wll="8.5")
    hs = b.add("hoist", wll="10.0")
    grp = b.add("group", group="4-leg 10 mm")
    b.link(hook, sh)
    b.link(sh, hs)
    b.link(hs, grp)
    for o, name in enumerate("ABCD"):
        pt = b.add("lift_point", name=name)
        b.link(grp, pt, o=o)
    return layout(b.g)


def picture_e() -> dict:
    """A refused loop: crane hook → master link → 2 legs → equaliser plate (the two legs meet again) → lift point; and a
    leg hung straight from a leg."""
    b = Builder()
    hook = b.add("crane_hook")
    ml = b.add("master_link", legs=2)
    b.link(hook, ml)
    eq = b.add("equaliser")
    for o in range(2):
        leg = b.add("chain_leg", size="10")
        b.link(ml, leg, o=o)
        b.link(leg, eq, i=o)
    pt = b.add("lift_point", name="A")
    b.link(eq, pt)
    return layout(b.g)


def chain_graph(n_nodes: int) -> dict:
    """About ``n_nodes`` nodes for timing: a crane hook, master links of 4 legs (leg + shackle each) fanning out
    breadth first, every open shackle ending in a lift point."""
    b = Builder()
    hook = b.add("crane_hook", wll=500.0)
    free = [(hook, 0)]
    while free and b.n < n_nodes:
        parent, o = free.pop(0)
        left = n_nodes - b.n
        legs = 4 if left >= 9 + len(free) + 4 else (2 if left >= 5 + len(free) + 2 else 0)
        if legs:
            ml = b.add("master_link", legs=legs, size="13")
            b.link(parent, ml, o=o)
            for j in range(legs):
                leg = b.add("chain_leg", size="10")
                b.link(ml, leg, o=j)
                sh = b.add("shackle")
                b.link(leg, sh)
                free.append((sh, 0))
        else:
            pt = b.add("lift_point", name=f"P{b.n}")
            b.link(parent, pt, o=o)
    return layout(b.g)


# ---------------------------------------------------------------------------------------------------------------------
# reading a graph
# ---------------------------------------------------------------------------------------------------------------------

def index(g):
    nodes = {n["id"]: n for n in g["nodes"]}
    down: dict = {nid: [] for nid in nodes}
    up: dict = {nid: [] for nid in nodes}
    for k, l in enumerate(g["links"]):
        if l["a"] in nodes and l["b"] in nodes:
            down[l["a"]].append((l["b"], k))
            up[l["b"]].append((l["a"], k))
    return nodes, down, up


def starts_above(g, nid) -> set:
    """The start nodes above a node (following inputs up)."""
    nodes, _down, up = index(g)
    seen, stack, out = set(), [nid], set()
    while stack:
        x = stack.pop()
        if x in seen:
            continue
        seen.add(x)
        if nodes[x]["kind"] in STARTS:
            out.add(x)
        stack += [a for a, _k in up[x]]
    return out


def refusals(g) -> list:
    """The links the first round refuses, each (link index, node id, plain words). A link is refused when it makes no
    sense or cannot be solved yet: a leg straight into a leg, a loop, a path that splits and joins again, two starts
    into one node."""
    nodes, down, up = index(g)
    out = []
    for k, l in enumerate(g["links"]):
        a, b = nodes.get(l["a"]), nodes.get(l["b"])
        if a is None or b is None:
            continue
        if a["kind"] in LEGS and b["kind"] in LEGS:
            out.append((k, b["id"], f"A {KINDS[b['kind']].label.lower()} cannot hang straight from a "
                                    f"{KINDS[a['kind']].label.lower()}: put a shackle or a master link between them."))
    # loops: a link whose end can reach its start going down
    for k, l in enumerate(g["links"]):
        seen, stack = set(), [l["b"]]
        hit = False
        while stack and not hit:
            x = stack.pop()
            if x == l["a"]:
                hit = True
            if x in seen:
                continue
            seen.add(x)
            stack += [b for b, _kk in down.get(x, [])]
        if hit:
            out.append((k, l["b"], "This link makes a loop: the load path must run from the hook down to the lift "
                                   "points and never come back up."))
    # joins: a node fed by two links
    for nid, ups in up.items():
        if len(ups) < 2:
            continue
        sets = [starts_above(g, a) for a, _k in ups]
        if all(sets) and len({frozenset(s) for s in sets}) > 1 and not set.intersection(*sets):
            for _a, k in ups[1:]:
                out.append((k, nid, "Two hooks pull on one fitting: in a tandem lift each hook takes its own lift "
                                    "points (two hooks on one fitting cannot be solved yet)."))
        elif KINDS[nodes[nid]["kind"]].family == "frame" and len({frozenset(s) for s in sets}) == 1:
            pass                       # a spreader / frame hung by two legs of one set: rigid, G1 solves it
        else:
            for _a, k in ups[1:]:
                out.append((k, nid, "The load path splits and joins again here: such sets (an equaliser plate under "
                                    "two legs) are not solved yet – take one leg off, or use a master link."))
    seen = set()
    uniq = []
    for k, nid, text in out:
        if k not in seen:
            seen.add(k)
            uniq.append((k, nid, text))
    return uniq


def expand(g) -> dict:
    """Group nodes replaced by their graphs (ids "<group node id>/<id>"), so the solver sees one flat graph."""
    groups = g.get("groups") or {}
    if not any(n["kind"] == "group" for n in g["nodes"]):
        return g
    nodes, links = [], []
    entry, exits = {}, {}
    for n in g["nodes"]:
        if n["kind"] != "group":
            nodes.append(n)
            continue
        sub = groups.get(params_of(n)["group"])
        if sub is None:
            nodes.append(n)
            continue
        pre = n["id"] + "/"
        for m in sub["nodes"]:
            nodes.append(dict(m, id=pre + m["id"], group_of=n["id"]))
        for l in sub["links"]:
            links.append({"a": pre + l["a"], "o": l["o"], "b": pre + l["b"], "i": l["i"]})
        entry[n["id"]] = (pre + sub["in"][0], sub["in"][1])
        exits[n["id"]] = [(pre + a, o) for a, o in sub["out"]]
    for l in g["links"]:
        a, o, b, i = l["a"], l["o"], l["b"], l["i"]
        if a in exits:
            if o >= len(exits[a]):
                continue
            a, o = exits[a][o]
        if b in entry:
            b, i = entry[b]
        links.append({"a": a, "o": o, "b": b, "i": i})
    return {"format": FORMAT, "version": VERSION, "nodes": nodes, "links": links}


def solve(g, load_t: float = 2.4, angle_deg: float = 30.0) -> dict:
    """STAND-IN solver: id -> (force t, use %, state, words). The load is shared equally by the lift points a start
    reaches; a leg under a fitting with more than one output carries 1 / cos(angle) more. G1's real hang (33–110 ms)
    takes its place in G2. A group node's line is its worst inside node."""
    flat = expand(g)
    bad = {k for k, _n, _t in refusals(flat)}
    nodes, down, up = index({"nodes": flat["nodes"], "links": [l for k, l in enumerate(flat["links"]) if k not in bad]})
    groups = g.get("groups") or {}
    starts = [nid for nid, n in nodes.items() if n["kind"] in STARTS]
    reach: dict = {}
    for s in starts:
        stack, seen = [s], set()
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            reach.setdefault(s, set()).add(x)
            stack += [b for b, _k in down[x]]
    points_of = {s: [x for x in r if nodes[x]["kind"] == "lift_point"] for s, r in reach.items()}
    total_points = sum(len(v) for v in points_of.values())
    share = {}
    for s, pts in points_of.items():
        if not pts:
            continue
        for x in pts:
            share[x] = load_t / max(1, total_points)
    force: dict = {}

    def f(x, depth=0):
        if x in force:
            return force[x]
        if depth > 500:
            return 0.0
        if nodes[x]["kind"] == "lift_point":
            v = share.get(x, 0.0)
        else:
            v = sum(f(b, depth + 1) for b, _k in down[x])
        force[x] = v
        return v

    for s in starts:
        f(s)
    fac = 1.0 / math.cos(math.radians(angle_deg))
    out = {}
    for nid, n in nodes.items():
        if nid not in force:
            out[nid] = (0.0, None, "idle", "not hung from a hook")
            continue
        v = force[nid]
        parent = [a for a, _k in up[nid]]
        if n["kind"] in LEGS and parent and n_outputs(nodes[parent[0]], groups) > 1:
            v *= fac
        w = wll_of(n, groups)
        if w is None or w <= 0:
            out[nid] = (v, None, "ok", f"{v:.2f} t")
            continue
        use = 100.0 * v / w
        state = "ok" if use < 80 else ("warn" if use <= 100 else "bad")
        out[nid] = (v, use, state, f"{use:.0f} % of {w:g} t")
    for nid, n in {x["id"]: x for x in g["nodes"]}.items():
        if n["kind"] == "group":
            inner = [(k, r) for k, r in out.items() if k.startswith(nid + "/")]
            if inner:
                k, r = max(inner, key=lambda kr: kr[1][1] or 0)
                out[nid] = (r[0], r[1], r[2], f"worst inside: {r[3]}")
    for k, nid, text in refusals(g):
        prev = out.get(nid, (0.0, None, "bad", ""))
        out[nid] = (prev[0], prev[1], "refused", text)
    if len([s for s in starts if points_of.get(s)]) > 1:
        for s in starts:
            if s in out:
                v, u, st, words = out[s]
                out[s] = (v, u, "warn" if st == "ok" else st, "tandem: shown, solved later")
    return out


def layout(g, dx: int = 250, dy: int = 175) -> dict:
    """Canvas positions (``at``) for nodes without one. Blender's node editor flows left to right (inputs on a node's
    left, outputs on its right), so the hang is laid out sideways: the hook on the left, the lift points on the right,
    each end on a row of its own and a fitting in the middle of its ends."""
    nodes, down, up = index(g)
    roots = [nid for nid in nodes if not up[nid]]
    col: dict = {}
    next_x = [0.0]

    def place(x, depth, seen):
        if x in seen:
            return col.get(x, (0, depth))[0]
        seen.add(x)
        kids = [b for b, _k in sorted(down[x], key=lambda bk: g["links"][bk[1]]["o"]) if b not in col]
        if not kids:
            xx = next_x[0]
            next_x[0] += 1
        else:
            xs = [place(b, depth + 1, seen) for b in kids]
            xx = sum(xs) / len(xs)
        col[x] = (xx, depth)
        return xx

    seen: set = set()
    for r in roots:
        place(r, 0, seen)
        next_x[0] += 0.4
    for nid, n in nodes.items():
        if "at" not in n:
            xx, depth = col.get(nid, (next_x[0], 0))
            n["at"] = [int(depth * dx), int(-xx * dy)]
    return g


def dumps(g) -> str:
    return json.dumps(g, separators=(",", ":"), sort_keys=True)


def same(a, b) -> bool:
    """Two graphs are the same set (ids, kinds, numbers, links, positions within 1 px, groups)."""
    def norm(g):
        g = json.loads(dumps(g))
        for n in g["nodes"]:
            p = params_of(n)
            n["p"] = {k: (round(float(v), 6) if isinstance(v, (int, float)) else str(v)) for k, v in p.items()}
            if "at" in n:
                n["at"] = [round(n["at"][0]), round(n["at"][1])]
        g["nodes"].sort(key=lambda n: n["id"])
        g["links"].sort(key=lambda l: (l["a"], l["o"], l["b"], l["i"]))
        g.setdefault("groups", {})
        return g
    return norm(a) == norm(b)
