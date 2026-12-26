"""Study 0503 – the gear set laid out top-down, and what a drop does (plain Python, no Blender).

Works on G1's set format (``core/lifting_set.Graph``: nodes with ``id`` / ``kind``, links ``from`` → ``to`` with an
optional ``port``). The canvas never places freely: it asks ``layout`` after every change.

* ``layout(g)``      – rows by depth (the longest way down from a start), each node centred over its children, a node
                        hung by two (a spreader under two legs) centred under both; starts side by side (tandem).
                        The lead's mock-up rule (``tasks/0503/lead_mockup.html``), ported.
* ``decide(g, target, kind=… | moving=…)`` – what a drop on ``target`` does: ``add`` (a free place below),
                        ``between`` (the target takes one piece below and it is taken: the new piece goes in between),
                        or a refusal in plain words.
* ``apply(g, d, …)`` – does it; ``remove(g, nid)`` – a piece in a chain → the rest moves up; a piece with several
                        below → it and everything only below it go.
* ``nearest(places, point, …)`` – the node a drop at a canvas point lands on (or None).

Children keep their order: by ``port`` where a node has several outs, else in the order of the links. That order is
the only thing of a node's place the set stores; G1's ``pos`` is no longer read (the canvas lays itself out).
"""
from __future__ import annotations

import copy
import importlib

LS = None                      # core/lifting_set (set by ``use``: the repository's, or the installed app's)


def use(module=None):
    global LS
    if module is None:
        module = importlib.import_module("fresing_render.core.lifting_set")
    LS = module
    return LS


def _ls():
    return LS or use()


# --------------------------------------------------------------------------------------------------------------------
# reading

def kids(g, nid: str) -> list:
    return g.children(nid)


def parents(g, nid: str) -> list:
    return [k["from"] for k in g.ins(nid)]


def roots(g) -> list:
    """Nodes nothing hangs above, starts first, each kind in the set's order."""
    ids = [n["id"] for n in g.nodes if not g.ins(n["id"])]
    starts = [i for i in ids if g.kind(i) in _ls().STARTS]
    return starts + [i for i in ids if i not in starts]


def cap(g, nid: str):
    """How many pieces may hang below a node (None: as many as its item says – 4 when it says nothing)."""
    n = g.node(nid)
    c = _ls()._max_outs(g, n)
    return 4 if c is None else c


def cap_of_kind(kind: str) -> int:
    c = _ls().MAX_OUTS.get(kind)
    return 4 if c is None else c


def below(g, nid: str) -> set:
    """Everything that hangs below a node (not the node)."""
    out, todo = set(), list(kids(g, nid))
    while todo:
        x = todo.pop()
        if x in out:
            continue
        out.add(x)
        todo += kids(g, x)
    return out


def only_below(g, nid: str) -> set:
    """The node and everything that hangs ONLY from it (a spreader also hung by another leg stays)."""
    gone = {nid}
    more = True
    while more:
        more = False
        for n in g.nodes:
            x = n["id"]
            p = parents(g, x)
            if x not in gone and p and all(y in gone for y in p):
                gone.add(x)
                more = True
    return gone


def depths(g) -> dict:
    """Row of every node: the longest way down from a start (rows by depth)."""
    d = {r: 0 for r in roots(g)}
    for _ in range(len(g.nodes) + 1):
        changed = False
        for k in g.links:
            a, b = k.get("from"), k.get("to")
            if a in d and (b not in d or d[b] < d[a] + 1):
                d[b] = d[a] + 1
                changed = True
        if not changed:
            break
    for n in g.nodes:                      # a loop: nothing above it reaches it – row 0
        d.setdefault(n["id"], 0)
    return d


# --------------------------------------------------------------------------------------------------------------------
# layout

def slots(g) -> tuple[dict, dict]:
    """(column of every node in units of one node's width + gap, row of every node). The mock-up's rule."""
    d = depths(g)
    seen, order, slot = set(), [], {}
    leaf = [0]

    def walk(nid):
        stack = [nid]
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            order.append(x)
            k = kids(g, x)
            if not k:
                slot[x] = leaf[0]
                leaf[0] += 1
            stack += list(reversed(k))
    for r in roots(g):
        walk(r)
    for n in g.nodes:                      # left over (in a loop): side by side at the right
        if n["id"] not in seen:
            walk(n["id"])
    for x in order:
        if x not in slot and not kids(g, x):
            slot[x] = leaf[0]
            leaf[0] += 1
    top = max(d.values()) if d else 0
    for lv in range(top, -1, -1):
        want = []
        for x in order:
            if d[x] != lv:
                continue
            k = [c for c in kids(g, x) if c in slot and d[c] > lv]
            w = sum(slot[c] for c in k) / len(k) if k else slot.get(x, 0.0)
            want.append((w, x))
        want.sort(key=lambda t: t[0])
        blocks = []                        # [members, centre]
        for w, x in want:
            blocks.append([[(w, x)], w])
            while len(blocks) > 1:
                B, A = blocks[-1], blocks[-2]
                if (B[1] - (len(B[0]) - 1) / 2) - (A[1] + (len(A[0]) - 1) / 2) >= 1 - 1e-9:
                    break
                its = A[0] + B[0]
                blocks[-2:] = [[its, sum(t[0] for t in its) / len(its)]]
        for members, c in blocks:
            for i, (_w, x) in enumerate(members):
                slot[x] = c - (len(members) - 1) / 2 + i
    lo = min(slot.values()) if slot else 0.0
    return {x: s - lo for x, s in slot.items()}, d


def layout(g, col: float = 170.0, row: float = 150.0) -> dict:
    """{id: (x, y)}: the top left of every node, x to the right, y DOWN (the canvas turns y over)."""
    s, d = slots(g)
    return {x: (s[x] * col, d[x] * row) for x in s}


def size(g, col: float = 170.0, row: float = 150.0) -> tuple:
    """(columns, rows) of the laid-out set."""
    s, d = slots(g)
    return (max(s.values()) + 1 if s else 0, max(d.values()) + 1 if d else 0)


# --------------------------------------------------------------------------------------------------------------------
# a drop

class Decision:
    def __init__(self, ok: bool, how: str = "", target: str = "", child: str | None = None, message: str = ""):
        self.ok, self.how, self.target, self.child, self.message = ok, how, target, child, message

    def __repr__(self):
        return f"Decision({self.ok}, {self.how!r}, {self.target!r}, {self.child!r}, {self.message!r})"


def _t(kind: str) -> str:
    return _ls().TITLES.get(kind, kind).lower()


def _is_leg(kind: str) -> bool:
    return kind in _ls().LEGS


def decide(g, target: str, kind: str | None = None, moving: str | None = None) -> Decision:
    """What a drop of a NEW piece of ``kind`` – or of the node ``moving`` with everything below it – on ``target`` does.

    The rules of the lead's mock-up (owner's pick 4 Dec) and 0478's refusals, in G1's terms."""
    LSm = _ls()
    if moving is not None:
        kind = g.kind(moving)
        if target == moving or target in below(g, moving):
            return Decision(False, target=target, message=f"The {_t(kind)} cannot hang from the {_t(g.kind(target))} "
                            "below it: that would make a loop – gear hangs from the start down to the load.")
    pk = g.kind(target)
    T, P = _t(kind), _t(pk)
    if kind in LSm.STARTS:
        return Decision(False, target=target, message=f"A {T} is a start: it goes at the top. Drop it beside the "
                        "set for a second hook (a tandem lift).")
    if pk == "lift_point":
        return Decision(False, target=target, message="A lift point is an end: nothing hangs below it.")
    if _is_leg(kind) and _is_leg(pk):
        return Decision(False, target=target, message=f"A {T} cannot hang straight from a {P}: put a shackle or a "
                        "master link between them.")
    have = [c for c in kids(g, target) if c != moving]
    room = cap(g, target)
    if moving is not None and moving in kids(g, target):
        return Decision(True, "same", target)
    if len(have) < room:
        return Decision(True, "add", target)
    mine_free = moving is None or not kids(g, moving)
    if room == 1 and len(have) == 1 and cap_of_kind(kind) >= 1 and mine_free:
        ck = g.kind(have[0])
        if _is_leg(kind) and _is_leg(ck):
            return Decision(False, target=target, message=f"The {_t(ck)} below would then hang straight from the "
                            f"{T}: put a shackle or a master link between them.")
        return Decision(True, "between", target, have[0])
    if cap_of_kind(kind) == 0:
        return Decision(False, target=target, message=f"The {P} is full: drop the lift point on a node with a free "
                        "place below.")
    return Decision(False, target=target, message=f"The {P} is full: it takes {room} below it. Put a master link or "
                    "a quad set in between to split.")


def _free_port(g, nid: str):
    used = {k.get("port") for k in g.outs(nid)}
    if cap(g, nid) <= 1:
        return None
    p = 0
    while p in used:
        p += 1
    return p


def _next_letter(g) -> str:
    used = {n.get("name") for n in g.nodes if n.get("kind") == "lift_point"}
    for i in range(26 * 3):
        s = chr(ord("A") + i % 26) + ("" if i < 26 else str(i // 26))
        if s not in used:
            return s
    return "?"


DEFAULTS = {                        # a new piece's numbers (the window's side panel changes them – G2)
    "master_link": {"ref": "builtin:ML8-10"}, "quad_set": {"ref": "builtin:QS8-10"},
    "shackle": {"wll": 4.75, "style": "bow", "pin": "safety", "mass": 1.0},
    "hook": {"wll": 3.15, "style": "clevis_self_locking", "mass": 1.5}, "swivel": {"wll": 3.15, "mass": 1.2},
    "chain": {"grade": 8, "diameter": 10, "length": 2.5, "shorten_links": 0},
    "wire": {"diameter": 16, "length": 3.0}, "round_sling": {"wll": 2.0, "length": 2.0},
    "hoist": {"ref": "builtin:CH-5", "chain_out": 1.0},
    "spreader": {"wll": 10.0, "mass": 350.0, "top": [[-0.6, 0.0, 0.25], [0.6, 0.0, 0.25]],
                 "bottom": [[-1.0, -0.6, -0.15], [1.0, -0.6, -0.15], [1.0, 0.6, -0.15], [-1.0, 0.6, -0.15]],
                 "height": 0.3, "cog": [0.0, 0.0, 0.0]},
    "crane_hook": {"wll": 10.0}, "hoist_hook": {"wll": 5.0}, "fixed_point": {"wll": 10.0}, "lift_point": {},
}


def apply(g, d: Decision, kind: str | None = None, moving: str | None = None, numbers: dict | None = None) -> str:
    """Do a decided drop; returns the id of the piece that snapped in."""
    if not d.ok:
        raise ValueError(d.message)
    if moving is not None:
        if d.how == "same":
            return moving
        for k in list(g.ins(moving)):
            g.links.remove(k)
        nid = moving
    else:
        extra = copy.deepcopy(DEFAULTS.get(kind, {}))
        extra.update(numbers or {})
        if kind == "lift_point" and "name" not in extra:
            extra["name"] = _next_letter(g)
        nid = g.add(kind, **extra)
    if d.how == "between":
        old = next(k for k in g.outs(d.target) if k["to"] == d.child)
        port = old.get("port")
        g.links.remove(old)
        g.link(d.target, nid, port)
        g.link(nid, d.child, 0 if cap(g, nid) > 1 else None)
    else:
        g.link(d.target, nid, _free_port(g, d.target))
    return nid


def add_root(g, kind: str) -> str:
    """A second start beside the first (tandem; G1 shows it, the solve comes later)."""
    extra = copy.deepcopy(DEFAULTS.get(kind, {}))
    return g.add(kind, **extra)


def remove(g, nid: str) -> tuple[bool, str]:
    """Take a piece out: in a chain (one above, one below) the rest moves up; with several below, it and everything
    only below it go. The last start stays."""
    LSm = _ls()
    if g.node(nid) is None:
        return True, ""
    k = g.kind(nid)
    if k in LSm.STARTS and len(g.starts()) <= 1:
        return False, f"The {_t(k)} stays: a set starts at the top."
    up, down = g.ins(nid), g.outs(nid)
    if len(up) == 1 and len(down) == 1:
        a, port, c = up[0]["from"], up[0].get("port"), down[0]["to"]
        g.remove(nid)
        bad = _is_leg(g.kind(a)) and _is_leg(g.kind(c))
        g.link(a, c, port)
        return True, (f"Removed – the rest moved up. The {_t(g.kind(c))} now hangs straight from the "
                      f"{_t(g.kind(a))}: put a connector between them." if bad else "Removed – the rest moved up.")
    gone = only_below(g, nid)
    for x in gone:
        g.remove(x)
    n = len(gone)
    return True, ("Removed." if n == 1 else f"Removed with the {n - 1} {'piece' if n == 2 else 'pieces'} below it.")


# --------------------------------------------------------------------------------------------------------------------
# where a drop lands

def nearest(boxes: dict, point, reach: float, skip=()) -> str | None:
    """The node whose bottom middle is nearest to ``point`` (a point inside a node counts as on it): ``boxes`` =
    {id: (x0, y0, x1, y1)} with y DOWN; ``reach`` = how far from a node a drop still lands on it."""
    best, bd = None, 1e18
    px, py = point
    for nid, (x0, y0, x1, y1) in boxes.items():
        if nid in skip:
            continue
        if x0 <= px <= x1 and y0 <= py <= y1:
            dd = 0.0
        else:
            ax, ay = (x0 + x1) / 2, y1
            dd = ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
        if dd < bd:
            bd, best = dd, nid
    return best if bd <= reach else None


def same_shape(a, b) -> bool:
    """Two sets alike in nodes (id, kind, numbers) and links – places left out (the canvas lays itself out)."""
    def norm(g):
        ns = sorted((n["id"], n.get("kind"), str(sorted((k, v) for k, v in n.items() if k not in ("pos",))))
                    for n in g.nodes)
        ls = sorted((k.get("from"), k.get("to"), k.get("port")) for k in g.links)
        return ns, ls
    return norm(a) == norm(b)
