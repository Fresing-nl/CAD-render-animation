"""The lifting-gear canvas, top-down (task 0545, Lifting G2a; study 0503's ``topdown.py`` made real) – plain Python, no
Blender.

The owner's pick (0503, 5 Dec 2026): the set hangs the way the gear hangs – the start (crane hook, hoist hook, fixed
point) at the top, every piece in the row below the piece it hangs from, children centred under their parent, a frame
hung by two legs centred under both. **The canvas never places freely**: ``slots`` / ``layout`` lay it out after every
change from the set's links alone (their port order, ``core/lifting_set``); nothing of a node's place is stored.

* ``slots(g)`` / ``layout(g)`` – rows by depth (the longest way down from a start), leaves left to right in port order,
  each parent centred over its children, a node hung by several centred under them, branches packed side by side;
  starts side by side (tandem). ``hide`` leaves branches out (the fold "× 4" of task 0548).
* **The fold** (task 0548, 0503 pick 4): ``alike(g)`` = under one node, child branches of the same shape and numbers;
  ``fold(g, opened=…)`` = which of them the canvas leaves out (3 or more alike: the first is drawn with "× n");
  ``mirrors(g, nid, f)`` = the node and its places in every folded repeat (an edit goes to all of them). A view only:
  nothing of it is stored in the set.
* ``decide(g, target, kind=… | moving=…)`` – what a drop on ``target`` does: ``add`` (a free place below), ``between``
  (the target takes one piece below and it is taken: the new piece goes in between), ``same`` (a move back onto its
  own parent) or a refusal in plain words (0478's messages).
* ``apply(g, d, …)`` – does it; ``remove(g, nid)`` – a piece in a chain → the rest moves up; with several below → it
  and everything only below it go; the last start stays.
* ``nearest(boxes, point, reach)`` – the node a drop at a canvas point lands on.
* ``STRIP`` / ``strip_items`` – the gear strip's groups and pieces (pick 2 + note a), the user's own items as nodes.
* **Slings round a part** (task 0604b, study 0504 pick 1): "Round a part" is an end like a lift point – nothing hangs
  below it, it hangs only right below a sling that goes round a part (round, web, chain), nothing is put in between
  them; lift points and round parts go in one set (task 0656a); since task 0655b a round part may hang below a spreader
  (not below two, and every end of the set or none: ``lifting_set.wrap_refusals``). ``decide`` tries the drop on a copy of the set and refuses one that
  would make such a set (a set that already was one is not made worse – any other change of it is left as it is).
"""
from __future__ import annotations

import copy

from . import lifting_set as LS
from . import units_text as UT

# --------------------------------------------------------------------------------------------------------------------
# reading


def kids(g, nid: str) -> list:
    """A node's children in port order (``Graph.outs``)."""
    return g.children(nid)


def parents(g, nid: str) -> list:
    """The pieces a node hangs from, by top padeye (``in``)."""
    return [k["from"] for k in LS.ins_in_order(g, nid)]


def roots(g) -> list:
    """Nodes nothing hangs above, starts first, each in the set's order."""
    ids = [n["id"] for n in g.nodes if not g.ins(n["id"])]
    starts = [i for i in ids if g.kind(i) in LS.STARTS]
    return starts + [i for i in ids if i not in starts]


def cap(g, nid: str, lookup=None) -> int:
    """How many pieces may hang below a node (4 when its item does not say)."""
    n = g.node(nid)
    c = LS._max_outs(g, n, lookup=lookup) if n is not None else None
    return 4 if c is None else c


def cap_of_kind(kind: str) -> int:
    c = LS.MAX_OUTS.get(kind)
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
    """The node and everything that hangs ONLY from it (a frame also hung by another leg stays)."""
    gone = {nid}
    more = True
    while more:
        more = False
        for n in g.nodes:
            x = n["id"]
            p = [k["from"] for k in g.ins(x)]
            if x not in gone and p and all(y in gone for y in p):
                gone.add(x)
                more = True
    return gone


def depths(g) -> dict:
    """Row of every node: the longest way down from a node nothing hangs above."""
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
    for n in g.nodes:                      # in a loop: nothing above it reaches it – row 0
        d.setdefault(n["id"], 0)
    return d


# --------------------------------------------------------------------------------------------------------------------
# layout

def slots(g, hide=()) -> tuple[dict, dict]:
    """({id: column}, {id: row}) in units of one node's width + gap and one row. ``hide``: ids whose branch (the node and
    everything only below it) is left out – the fold "× n" of task 0548 shows one branch and hides its repeats."""
    if hide:
        gone = set()
        for h in hide:
            if g.node(h) is not None and h not in gone:
                gone |= only_below(g, h) if branch(g, h) is None else branch(g, h)
        g = LS.Graph({"nodes": [n for n in g.nodes if n["id"] not in gone],
                      "links": [k for k in g.links if k.get("from") not in gone and k.get("to") not in gone]})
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


def layout(g, col: float = 196.0, row: float = 84.0, hide=()) -> dict:
    """{id: (x, y)}: every node's top left, x to the right, y DOWN (the canvas turns y over)."""
    s, d = slots(g, hide)
    return {x: (s[x] * col, d[x] * row) for x in s}


def size(g, hide=()) -> tuple:
    """(columns, rows) of the laid-out set."""
    s, d = slots(g, hide)
    return (max(s.values()) + 1 if s else 0, max(d.values()) + 1 if d else 0)


# --------------------------------------------------------------------------------------------------------------------
# a drop

class Decision:
    """What a drop does: ``ok``, ``how`` ("add" / "between" / "same"), the ``target``, the ``child`` it goes above (in
    between) and the ``message`` of a refusal."""

    def __init__(self, ok: bool, how: str = "", target: str = "", child: str | None = None, message: str = ""):
        self.ok, self.how, self.target, self.child, self.message = ok, how, target, child, message

    def __repr__(self):
        return f"Decision({self.ok}, {self.how!r}, {self.target!r}, {self.child!r}, {self.message!r})"


def word(kind: str) -> str:
    """'shackle', 'chain leg' – a kind in a sentence."""
    return LS.TITLES.get(kind, kind).lower()


def _a(text: str) -> str:
    return ("an " if text[:1] in "aeiou" else "a ") + text


def is_leg(kind: str) -> bool:
    return kind in LS.LEGS


def decide(g, target: str, kind: str | None = None, moving: str | None = None, extra=(), lookup=None) -> Decision:
    """What a drop of a NEW piece of ``kind`` – or of the node ``moving`` with everything below it – on ``target`` does.
    The rules of the lead's mock-up (owner's pick 4 Dec) and 0478's refusals, in G1's terms. ``extra``: the kinds of
    everything below a pasted piece (task 0604b: a pasted branch with round parts or lift points in it).
    ``lookup``: reads a spreader kept in the project (task 0926), else the library's."""
    d = _decide(g, target, kind, moving, lookup)
    if not d.ok or d.how == "same":
        return d
    why = _wraps_refused(g, d, kind if moving is None else g.kind(moving), moving, extra, lookup)
    return Decision(False, target=target, message=why) if why else d


def _wraps_refused(g, d: Decision, kind: str, moving: str | None, extra=(), lookup=None) -> str:
    """Task 0655b: the set after the drop, tried on a copy – a set with round parts that cannot be hung is refused in
    ``lifting_set``'s words (two spreaders, some of its ends under a spreader and some not –
    ``lifting_set.wrap_refusals``). Lift points beside round parts are fine since task 0656a."""
    kinds = {n.get("kind") for n in g.nodes} | {kind} | set(extra)
    if LS.ROUND_PART not in kinds:
        return ""
    before = set(LS.wrap_refusals(g, lookup=lookup))
    t = LS.Graph({"nodes": copy.deepcopy(g.nodes), "links": copy.deepcopy(g.links), "next": g.next})
    try:
        nid = apply(t, d, kind=None if moving is not None else kind, moving=moving)
    except Exception:  # noqa: BLE001 – a drop the copy cannot take: the plain rules have said what they say
        return ""
    for k in extra:                                    # a pasted branch: its own pieces below the new top
        if k in LS.END_KINDS:
            t.link(nid, t.add(k))
    after = LS.wrap_refusals(t, lookup=lookup)
    return next((w for w in after if w not in before), "")


def _decide(g, target: str, kind: str | None = None, moving: str | None = None, lookup=None) -> Decision:
    if moving is not None:
        kind = g.kind(moving)
        if target == moving or target in below(g, moving):
            return Decision(False, target=target, message=f"The {word(kind)} cannot hang from the "
                            f"{word(g.kind(target))} below it: that would make a loop – gear hangs from the start "
                            "down to the load.")
    pk = g.kind(target)
    T, P = word(kind), word(pk)
    if kind in LS.STARTS:
        return Decision(False, target=target, message=f"A {T} is a start: it goes at the top. Drop it beside the "
                        "set for a second hook (a tandem lift).")
    if pk == "lift_point":
        return Decision(False, target=target, message="A lift point is an end: nothing hangs below it.")
    if pk == LS.ROUND_PART:
        return Decision(False, target=target, message=LS.ROUND_PART_IS_END)
    if kind == LS.ROUND_PART and pk not in LS.WRAP_SLINGS:
        return Decision(False, target=target, message=(
            "A wire rope sling round a part is not offered yet – drop it under a round sling, a web sling or a chain."
            if pk == "wire" else f"Put a sling above it: a sling goes round the part, {_a(P)} does not."))
    if is_leg(kind) and is_leg(pk):
        return Decision(False, target=target, message=f"{_a(T).capitalize()} cannot hang straight from {_a(P)}: put "
                        "a shackle or a master link between them.")
    if kind == LS.HEAVE_UNIT and any(g.kind(x) in LS.SLINGS + ("spreader",) for x in LS.path_up(g, target)):
        return Decision(False, target=target, message=LS.UNIT_PLACE)
    room = cap(g, target, lookup)
    if (is_leg(kind) or kind == "spreader") and pk not in LS.END_KINDS and len(kids(g, target)) >= room \
            and any(g.kind(x) == LS.HEAVE_UNIT for c in kids(g, target) for x in below(g, c) | {c}):
        return Decision(False, target=target, message=LS.UNIT_PLACE)       # it would end up above the unit
    if moving is not None and moving in kids(g, target):
        return Decision(True, "same", target)
    have = [c for c in kids(g, target) if c != moving]
    if kind == LS.HEAVE_UNIT and have:                     # task 0858g: it goes into the line, never beside it
        if len(have) == 1 and (moving is None or not kids(g, moving)):
            return Decision(True, "between", target, have[0])
        return Decision(False, target=target, message=f"The passive heave unit takes one piece below it: put a "
                        f"master link under the {P} first, then drop the unit above it.")
    if len(have) < room:
        return Decision(True, "add", target)
    mine_free = moving is None or not kids(g, moving)
    if room == 1 and len(have) == 1 and cap_of_kind(kind) >= 1 and mine_free:
        ck = g.kind(have[0])
        if ck == LS.ROUND_PART:
            return Decision(False, target=target, message=f"The {P} goes round the part itself: nothing goes between "
                            "a sling and its round part.")
        if len(g.ins(have[0])) > 1:
            return Decision(False, target=target, message=f"The {P} holds a {word(ck)} that hangs from more than one "
                            "leg: put the new piece above the leg instead.")
        if is_leg(kind) and is_leg(ck):
            return Decision(False, target=target, message=f"The {word(ck)} below would then hang straight from the "
                            f"{T}: put a shackle or a master link between them.")
        return Decision(True, "between", target, have[0])
    if cap_of_kind(kind) == 0:
        return Decision(False, target=target, message=f"The {P} is full: drop the {T} on a node with a free "
                        "place below.")
    extra = " A set with 3 or 4 legs needs a quad set." if pk == "master_link" else ""
    return Decision(False, target=target, message=f"The {P} is full: it takes {room} below it. Put a master link or "
                    f"a quad set in between to split.{extra}")


def free_port(g, nid: str):
    """The first free port of a node with several places below (None for a node that takes one)."""
    used = {k.get("port") for k in g.outs(nid)}
    if cap(g, nid) <= 1:
        return None
    p = 0
    while p in used:
        p += 1
    return p


def next_letter(g) -> str:
    """The next free end name (lift points and round parts share them): A … Z, A1 …"""
    used = {n.get("name") for n in g.nodes if n.get("kind") in LS.END_KINDS}
    for i in range(26 * 3):
        s = chr(ord("A") + i % 26) + ("" if i < 26 else str(i // 26))
        if s not in used:
            return s
    return "?"


SPREADER = {"wll": 10.0, "mass": 350.0, "top": [[-0.6, 0.0, 0.25], [0.6, 0.0, 0.25]],
            "bottom": [[-1.0, -0.6, -0.15], [1.0, -0.6, -0.15], [1.0, 0.6, -0.15], [-1.0, 0.6, -0.15]],
            "height": 0.3, "cog": [0.0, 0.0, 0.0]}
DEFAULTS = {                        # a new piece's numbers (the window's Gear side panel changes them – 0546)
    "master_link": {"ref": "builtin:ML8-10"}, "quad_set": {"ref": "builtin:QS8-10"},
    "shackle": {"wll": 4.75, "style": "bow", "pin": "safety", "mass": 1.0},
    "hook": {"wll": 3.15, "style": "clevis_self_locking", "mass": 1.5}, "swivel": {"wll": 3.15, "mass": 1.2},
    "chain": {"grade": 8, "diameter": 10, "length": 2.5, "shorten_links": 0},
    "wire": {"diameter": 16, "length": 3.0}, "round_sling": {"wll": 2.0, "length": 2.0},
    "web_sling": {"wll": 2.0, "length": 3.0},
    "round_part": {"hitch": "choke", "wraps": 1, "turn": 0.0, "pads": False},
    "hoist": {"ref": "builtin:CH-5", "chain_out": 1.0},
    "heave_unit": {"ref": "builtin:HU-30"},
    "spreader": SPREADER,
    "crane_hook": {"wll": 10.0}, "hoist_hook": {"wll": 5.0}, "fixed_point": {"wll": 10.0}, "lift_point": {},
}


def apply(g, d: Decision, kind: str | None = None, moving: str | None = None, numbers: dict | None = None) -> str:
    """Do a decided drop; returns the id of the piece that snapped in. ``numbers``: a new piece's own (else
    ``DEFAULTS``)."""
    if not d.ok:
        raise ValueError(d.message)
    if moving is not None:
        if d.how == "same":
            return moving
        for k in list(g.ins(moving)):
            g.links.remove(k)
        nid = moving
    else:
        extra = copy.deepcopy(DEFAULTS.get(kind, {})) if numbers is None else copy.deepcopy(numbers)
        if kind in LS.END_KINDS and "name" not in extra:
            extra["name"] = next_letter(g)
        nid = g.add(kind, **extra)
    if d.how == "between":
        old = next(k for k in g.outs(d.target) if k["to"] == d.child)
        port = old.get("port")
        g.links.remove(old)
        g.link(d.target, nid, port)
        g.link(nid, d.child, 0 if cap(g, nid) > 1 else None)
    else:
        g.link(d.target, nid, free_port(g, d.target))
    return nid


def add_root(g, kind: str, numbers: dict | None = None) -> str:
    """A second start beside the first (tandem; G1 shows it, the solve comes later)."""
    extra = copy.deepcopy(DEFAULTS.get(kind, {})) if numbers is None else copy.deepcopy(numbers)
    return g.add(kind, **extra)


def remove(g, nid: str) -> tuple[bool, str]:
    """Take a piece out: in a chain (one above, one below) the rest moves up; with several below, it and everything
    only below it go; a leg a frame also hangs from goes alone. The last start stays. (ok, plain words)."""
    if g.node(nid) is None:
        return True, ""
    k = g.kind(nid)
    if k in LS.STARTS and len(g.starts()) <= 1:
        return False, f"The {word(k)} stays: a set starts at the top."
    up, down = g.ins(nid), g.outs(nid)
    if len(down) == 1 and len(g.ins(down[0]["to"])) > 1:
        c = down[0]["to"]
        if len(up) == 1 and g.kind(c) in LS.SLINGS:       # task 0655e: a shackle at one end of a basket across two
            new = {**{k: v for k, v in up[0].items() if k != "to"}, "to": c}
            if isinstance(down[0].get("in"), int):
                new["in"] = down[0]["in"]
            g.remove(nid)
            g.links.append(new)
            g.touch()
            return True, "Removed – the rest moved up."
        g.remove(nid)
        return True, f"Removed – the {word(g.kind(c))} now hangs from the other leg."
    if len(up) == 1 and len(down) == 1:
        a, port, c = up[0]["from"], up[0].get("port"), down[0]["to"]
        g.remove(nid)
        bad = is_leg(g.kind(a)) and is_leg(g.kind(c))
        g.link(a, c, port)
        return True, (f"Removed – the rest moved up. The {word(g.kind(c))} now hangs straight from the "
                      f"{word(g.kind(a))}: put a connector between them." if bad else "Removed – the rest moved up.")
    gone = only_below(g, nid)
    for x in gone:
        g.remove(x)
    n = len(gone)
    return True, ("Removed." if n == 1 else f"Removed with the {n - 1} {'piece' if n == 2 else 'pieces'} below it.")


# a basket across two padeyes (task 0655e)

def across_refusal(g, end: str, lookup=None) -> str:
    """Why the sling round a part ``end`` cannot go up to a second padeye ('' when it can, or already does)."""
    n = g.node(end) or {}
    leg = g.parent(end)
    if n.get("kind") != LS.ROUND_PART or leg is None:
        return "Put a sling above the round part first."
    if len(g.ins(leg)) > 1:
        return ""
    k = g.kind(leg)
    if k == "chain":
        return "A chain sling is not used in a basket here: use a round or web sling."
    if k not in LS.SLINGS_ACROSS:
        return "Only a round sling or a web sling goes across two padeyes."
    ways = LS.sling_ways(g, leg)
    if not ways or ways[0][0] is None:
        return "A basket across two padeyes hangs under a spreader: put a spreader above the sling first."
    if any(len(g.outs(c)) > 1 for c in ways[0][2]):
        return "Give the sling a padeye of its own first: the piece above it holds something else too."
    if _second_padeye(g, ways[0], lookup) is None:
        return "The spreader has no free bottom padeye: take the sling off the other one first."
    return ""


def _second_padeye(g, way, lookup=None):
    """The free bottom padeye of the way's spreader nearest the one the sling hangs on (None: none free)."""
    sid, port, _b = way
    P = LS.spreader_bottom(g.node(sid), lookup)
    if not port < len(P):
        return None
    used = {k.get("port") if k.get("port") is not None else i for i, k in enumerate(g.outs(sid))}
    free = [i for i in range(len(P)) if i not in used]
    return min(free, key=lambda i: (round(sum((float(a) - float(b)) ** 2 for a, b in zip(P[i], P[port])), 9), i),
               default=None)


def put_across(g, end: str, lookup=None) -> str:
    """The other end of the sling round a part ``end`` up to the nearest free padeye of its spreader, through the same
    pieces as the first (a shackle of its own); its hitch becomes a basket. ValueError in words when it cannot."""
    why = across_refusal(g, end, lookup)
    if why:
        raise ValueError(why)
    leg = g.parent(end)
    g.node(end)["hitch"] = "basket"
    if len(g.ins(leg)) > 1:
        g.touch()
        return leg
    way = LS.sling_ways(g, leg)[0]
    port = _second_padeye(g, way, lookup)
    if g.outs(way[0]) and any(k.get("port") is None for k in g.outs(way[0])):   # links by order: name them now
        for i, k in enumerate(g.outs(way[0])):
            k.setdefault("port", i)
    g.ins(leg)[0]["in"] = 0
    up = way[0]
    for old in reversed(way[2]):                          # from the padeye down
        m = {k: copy.deepcopy(v) for k, v in g.node(old).items() if k not in ("id", "kind", "pos")}
        nid = g.add(g.kind(old), **m)
        g.link(up, nid, port)
        up, port = nid, None
    g.link(up, leg, port)
    g.links[-1]["in"] = 1
    g.touch()
    return leg


def take_across(g, end: str) -> bool:
    """A basket across two padeyes back on its first padeye: the second way up and its own pieces go. True when there
    was one."""
    leg = g.parent(end)
    if leg is None or not LS.across(g, leg):
        return False
    first, second = LS.ins_in_order(g, leg)[:2]
    gone = LS.sling_ways(g, leg)[1][2]
    g.links.remove(second)
    first.pop("in", None)
    for x in gone:
        if not g.outs(x):
            g.remove(x)
    g.touch()
    return True


def copy_branch(g, nid: str) -> dict:
    """A node and everything only below it as a small set's data (Ctrl+C), ids kept."""
    keep = only_below(g, nid)
    return {"nodes": [copy.deepcopy(n) for n in g.nodes if n["id"] in keep],
            "links": [copy.deepcopy(k) for k in g.links if k.get("from") in keep and k.get("to") in keep],
            "top": nid}


def paste_branch(g, data: dict, target: str, lookup=None) -> tuple[Decision, str | None]:
    """A copied branch hung below ``target`` by the drop rules (Ctrl+V): new ids, lift points renamed when taken.
    (decision, the new top id or None)."""
    nodes = {n["id"]: n for n in data.get("nodes", [])}
    top = data.get("top")
    if top not in nodes:
        return Decision(False, target=target, message="Nothing to paste."), None
    kind = nodes[top].get("kind")
    d = decide(g, target, kind, extra=tuple(n.get("kind") for i, n in nodes.items() if i != top), lookup=lookup)
    if d.ok and d.how == "between" and len(nodes) > 1:
        d = Decision(False, target=target, message=f"The {word(g.kind(target))} is full: a copied piece with gear "
                     "below it does not go in between. Paste it on a node with a free place below.")
    if not d.ok:
        return d, None
    new = {}
    for old, n in nodes.items():
        m = {x: copy.deepcopy(v) for x, v in n.items() if x != "id"}
        if m.get("kind") in LS.END_KINDS:
            m["name"] = next_letter(g)
        new[old] = g.add(m.pop("kind"), **m)
    for k in data.get("links", []):
        if k.get("from") in new and k.get("to") in new:
            g.links.append({**copy.deepcopy(k), "from": new[k["from"]], "to": new[k["to"]]})
    t = new[top]
    if d.how == "between":
        old = next(k for k in g.outs(target) if k["to"] == d.child)
        port = old.get("port")
        g.links.remove(old)
        g.link(target, t, port)
        g.link(t, d.child, 0 if cap(g, t) > 1 else None)
    else:
        g.link(target, t, free_port(g, target))
    return d, t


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
    """Two sets alike in nodes (id, kind, numbers) and links – ``pos`` left out (the canvas lays itself out)."""
    def norm(g):
        ns = sorted((n["id"], n.get("kind"), str(sorted((k, v) for k, v in n.items() if k != "pos")))
                    for n in g.nodes)
        ls = sorted(str(sorted(k.items())) for k in g.links)
        return ns, ls
    return norm(LS.as_graph(a)) == norm(LS.as_graph(b))


# --------------------------------------------------------------------------------------------------------------------
# the fold "× n" (task 0548): alike branches drawn once

FOLD_FROM = 3                       # 3 or more alike branches under one node fold; 2 stay open (the brief)
PER_POINT = ("name",)               # a lift point's own name (A, B …) is not a difference: every leg has its own


def branch(g, top: str) -> set | None:
    """The node and everything only below it, when that is a branch of its own: it hangs by one link and nothing in
    it hangs from or holds a node outside it (a frame hung by two legs is no branch of either leg). Else None."""
    if len(g.ins(top)) != 1:
        return None
    b = below(g, top) | {top}
    for x in b:
        if any(k["to"] not in b for k in g.outs(x)):
            return None
        if x != top and any(k["from"] not in b for k in g.ins(x)):
            return None
    return b


def _node_sig(n: dict) -> str:
    skip = ("id", "pos") + (PER_POINT if n.get("kind") == "lift_point" else ())
    return repr(sorted((k, repr(v)) for k, v in n.items() if k not in skip))


def signature(g, top: str, memo: dict | None = None) -> str:
    """A branch's shape and numbers as one text: kinds, numbers and links in port order (ids, places and a lift
    point's name left out) – two branches with the same signature are alike."""
    memo = {} if memo is None else memo
    if top in memo:
        return memo[top]
    parts = []
    for k in g.outs(top):
        link = repr(sorted((a, repr(v)) for a, v in k.items() if a not in ("from", "to")))
        parts.append(link + ">" + signature(g, k["to"], memo))
    memo[top] = out = "(" + _node_sig(g.node(top) or {}) + "[" + ",".join(parts) + "])"
    return out


def alike(g) -> list:
    """[(parent, [top, …]), …]: under one node, the child branches that are alike (2 or more), in port order; the
    first top is the one the canvas draws. Branches that differ in one number are not alike."""
    memo, out = {}, []
    for n in g.nodes:
        p = n["id"]
        groups = {}
        for c in kids(g, p):
            if branch(g, c) is None:
                continue
            groups.setdefault(signature(g, c, memo), []).append(c)
        for tops in groups.values():
            if len(tops) >= 2:
                out.append((p, tops))
    return out


class Fold:
    """The fold of a set: ``groups`` = [(parent, tops)] folded (3 or more alike, the parent not opened), ``hide`` = the
    tops left out, ``badge`` = {drawn top: n}, ``maps`` = [(drawn top's branch, [{its node: the repeat's node}])]."""

    def __init__(self, groups, g):
        self.groups = groups
        self.hide = [t for _p, tops in groups for t in tops[1:]]
        self.maps = [(set(branch(g, tops[0]) or ()), [pair(g, tops[0], t) for t in tops[1:]]) for _p, tops in groups]
        hidden = set()
        for t in self.hide:
            hidden |= branch(g, t) or {t}
        self.hidden = hidden
        self.badge = {tops[0]: len(tops) for _p, tops in groups if tops[0] not in hidden}

    def group_of(self, top: str):
        return next(((p, tops) for p, tops in self.groups if tops[0] == top), None)


def pair(g, a: str, b: str) -> dict:
    """{node of branch a: the node in the same place of the alike branch b} (both walked in port order)."""
    out, todo = {}, [(a, b)]
    while todo:
        x, y = todo.pop()
        if x in out:
            continue
        out[x] = y
        todo += list(zip(kids(g, x), kids(g, y)))
    return out


def fold(g, opened=(), on: bool = True) -> Fold:
    """What the canvas folds: every group of ``FOLD_FROM`` or more alike branches under a node that is not in
    ``opened`` (the parents the user unfolded). ``on`` False: nothing folds."""
    if not on:
        return Fold([], g)
    return Fold([(p, tops) for p, tops in alike(g) if len(tops) >= FOLD_FROM and p not in set(opened)], g)


def mirrors(g, nid: str, f: Fold) -> list:
    """The node and its places in every folded repeat (nested folds too: a leg under a spreader that is itself
    folded with 2 more), the node first. An edit of a drawn node goes to all of them."""
    out, seen = [nid], {nid}
    i = 0
    while i < len(out):
        x = out[i]
        i += 1
        for b, maps in f.maps:
            if x not in b:
                continue
            for m in maps:
                y = m.get(x)
                if y is not None and y not in seen:
                    seen.add(y)
                    out.append(y)
    return out


def repeats_words(g, nid: str, f: Fold) -> str:
    """'Changes go to all 4 chain legs – unfold to change one.' for a node that stands for more than itself, else ''."""
    from .words import plural
    m = mirrors(g, nid, f)
    if len(m) < 2:
        return ""
    return f"Changes go to all {plural(len(m), word(g.kind(nid)))} – unfold to change one."


def snap_words(g, d: Decision, kind: str) -> str:
    """'Shackle snapped in under the hoist (put in between).'"""
    return (f"{LS.TITLES.get(kind, kind)} snapped in under the {word(g.kind(d.target))}"
            + (" (put in between)." if d.how == "between" else "."))


def hover_words(g, d: Decision) -> str:
    """While dragging: 'Snaps in under the shackle (in between)' or the refusal."""
    if not d.ok:
        return d.message
    if d.how == "same":
        return f"Stays under the {word(g.kind(d.target))}"
    return f"Snaps in under the {word(g.kind(d.target))}" + (" (in between)" if d.how == "between" else "")


# --------------------------------------------------------------------------------------------------------------------
# the gear strip (pick 2 + note a): groups of pieces, the user's own items

STRIP = (
    ("Hooks and fixed points", (("crane_hook", "Crane hook", {}), ("hoist_hook", "Hoist hook", {}),
                                ("fixed_point", "Fixed point", {}))),
    ("Links and shackles", (("master_link", "Master link", {}), ("quad_set", "Quad set", {}),
                            ("shackle", "Bow shackle", {}), ("shackle", "D shackle", {"style": "d"}),
                            ("hook", "Hook", {}))),
    ("Legs and slings", (("chain", "Chain leg", {}), ("wire", "Wire rope leg", {}),
                         ("round_sling", "Round sling", {}), ("web_sling", "Web sling", {}))),
    ("Hoists and swivels", (("hoist", "Chain hoist", {}), ("hoist", "Lever hoist", {"ref": "builtin:LH-3"}),
                            ("swivel", "Swivel", {}))),
    ("Heave units", (("heave_unit", "Heave unit 10 t", {"ref": "builtin:HU-10"}),
                     ("heave_unit", "Heave unit 30 t", {"ref": "builtin:HU-30"}),
                     ("heave_unit", "Heave unit 80 t", {"ref": "builtin:HU-80"}))),
    ("Spreaders", (("spreader", "Spreader", {}),)),
    ("Ends", (("lift_point", "Lift point", {}), ("round_part", "Round a part", {}))),
)
MY_ITEMS = "My items"
IN_PROJECT = "In this project"         # task 0607: own lifting gear kept in the project (Use once), first in the strip
# a library item's kind -> the node kind it becomes
ITEM_KIND = {"shackle": "shackle", "hook": "hook", "master_link": "master_link", "quad_set": "quad_set",
             "chain_hoist": "hoist", "lever_hoist": "hoist", "beam_clamp": "fixed_point", "eye_bolt": "lift_point",
             "swivel_point": "lift_point", "spreader_beam": "spreader", "lifting_frame": "spreader",
             "rigging_set": "group", "heave_unit": "heave_unit"}


def item_node(item) -> tuple[str, dict] | None:
    """A library item (``core/lifting_library.Item``) as a strip piece: (node kind, its numbers = a ``ref`` to it), or
    None for an item that is no piece of a set."""
    data = getattr(item, "data", item) or {}
    k = data.get("kind")
    if k == "sling":
        mat = (data.get("rigging") or {}).get("material", "chain")
        kind = {"chain": "chain", "wire": "wire", "round": "round_sling", "web": "web_sling"}.get(mat, "chain")
    elif k == "lifting_tool":                          # task 0607: a yoke / special tool made with Make lifting gear
        from . import lifting_gear as LG
        kind = "spreader" if LG.is_own_tool(data) else None
    else:
        kind = ITEM_KIND.get(k)
    if kind is None:
        return None
    path = getattr(item, "path", "") or data.get("path", "")
    numbers = {"ref": path} if path else {}
    if kind == "group":
        numbers["name"] = data.get("name", "")
    return kind, numbers


def strip_items(user_items=(), project=()) -> list[tuple[str, list]]:
    """[(group title, [(kind, label, numbers), …]), …]: the strip's groups, the user's own items under "My items";
    task 0607: ``project`` = (name, ref) of the own gear kept in the project, first under "In this project"."""
    first = [(IN_PROJECT, [("spreader", name, {"ref": ref}) for name, ref in project])] if project else []
    out = first + [(title, [(k, lab, {**copy.deepcopy(DEFAULTS.get(k, {})), **nums}) for k, lab, nums in its])
           for title, its in STRIP]
    mine = []
    for it in user_items:
        if getattr(it, "builtin", False):
            continue
        kn = item_node(it)
        if kn is not None:
            data = getattr(it, "data", it) or {}
            mine.append((kn[0], data.get("name") or LS.TITLES.get(kn[0], kn[0]), kn[1]))
    if mine:
        out.append((MY_ITEMS, mine))
    return out


def tooltip(kind: str, label: str, numbers: dict, lookup=None) -> str:
    """'Bow shackle – WLL 4.75 t' (the strip's hover)."""
    if kind in ("lift_point",):
        return f"{label} – an end of the set, on the load"
    if kind == LS.ROUND_PART:
        return f"{label} – an end of the set: the sling above it goes round a part of the load"
    try:
        w = LS.numbers({"kind": kind, **numbers}, lookup).wll
    except Exception:  # noqa: BLE001 – an item that cannot be read: its name alone
        w = None
    if w is None and isinstance(numbers.get("wll"), (int, float)):
        w = numbers["wll"] * 1000.0
    return f"{label} – WLL {UT.t(w / 1000)}" if w else label
