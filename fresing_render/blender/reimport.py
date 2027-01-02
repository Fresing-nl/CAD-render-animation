"""Update the model to a new revision of the STEP file and keep all work.

Parts of the old and the new model are matched:
    1. by occurrence name path (Inventor "Frame:1" names), when those are unique
    2. by part name path, the nearest copy first (repeated bolts)
    3. by part name anywhere, when the part only moved to another subassembly
    4. by shape (triangles, size) in the same place: a renamed part (task 0117), named in the report
Matched parts keep: manual material group, hidden / removed, unlocked, free moves,
joints (moving parts and the part they sit on), poses, visibility sets, scenes and
animation targets, painted faces when the part's faces did not change, and decals whose spot is
still on the part (task 0024), labels and the camera's sharp spot (task 0052). Joints, cylinders and
mechanisms that link this model to another one stay (task 0052). New and missing parts, parts that lost
painted faces, decals that must be placed again and labels whose part is gone are listed in a report.

All or nothing (task 0052): the new revision is built first; the old model is deleted only when everything
was carried over. When a step fails, what was made on the new model is taken apart again, the new model is
deleted and the set-up is rebuilt on the old model: the project is as it was, and ``UpdateFailed`` says why.
"""

from __future__ import annotations

import json
import re
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import places, ral
from ..core.words import plural
from . import build, faces, joints, logic, states, tree_maps
from ..core import units_text as ut

_VERSION_SUFFIX = re.compile(r"\s+v\d+$", re.I)       # Fusion: "Bracket v12"
_COUNT_SUFFIX = re.compile(r"[:#]\d+$")               # Inventor: "Frame:1"


def _norm(name: str) -> str:
    n = _COUNT_SUFFIX.sub("", name or "").strip()
    return _VERSION_SUFFIX.sub("", n).strip().lower()


def _chain(ob, parent_of) -> list:
    out = []
    p = ob
    while p is not None:
        out.append(p)
        p = parent_of(p)
    out.reverse()
    return out[1:]        # without the model root (its name follows the file name)


def records(objs) -> list[dict]:
    """Matching keys and CAD-pose positions for model objects."""
    memo: dict[str, Matrix] = {}

    def cad_matrix(ob) -> Matrix:
        if ob.name in memo:
            return memo[ob.name]
        p = build.logical_parent(ob)
        m = Matrix.Identity(4) if p is None else cad_matrix(p) @ build.cad_basis(ob)
        memo[ob.name] = m
        return m

    out = []
    for ob in objs:
        if build.logical_parent(ob) is None:
            continue                            # roots are matched to each other directly
        chain = _chain(ob, build.logical_parent)
        inst = [c.get(build.PROP_INSTANCE, "") for c in chain]
        inst = ["" if i.startswith("=>[") else i for i in inst]      # OpenCascade placeholders
        centre = _centre(ob, cad_matrix(ob))
        par = build.logical_parent(ob)
        # task 0760: a body of a split part has the sub-assembly's origin (every body the same): its place is its middle
        pos = centre.copy() if par is not None and par.get(build.PROP_SPLIT) else cad_matrix(ob).translation.copy()
        out.append({
            "ob": ob,
            "uid": ob.get(build.PROP_UID),             # task 0345: a kept object takes the new ID later
            "shape": _shape(ob),
            "kind": ob.get(build.PROP_KIND),
            "key_a": tuple(inst) if all(inst) else None,
            "made": any(c.get(build.PROP_MADE_NAME) for c in chain),     # a name the mesh reader made (task 0139)
            "made_self": bool(ob.get(build.PROP_MADE_NAME)),
            "merged": bool(ob.get("fr_merged")),            # task 0341: a sub-assembly made one object
            "split": bool(ob.get(build.PROP_SPLIT)),        # task 0760: a part split into its bodies
            "key_b": tuple(_norm(c.get(build.PROP_NAME, c.name)) for c in chain),
            "leaf": _norm(ob.get(build.PROP_NAME, ob.name)),
            "name": ob.get(build.PROP_NAME, ob.name),       # as it was (a kept object takes the new name later)
            "pos": pos,
            "centre": centre,
            "turn": cad_matrix(ob).to_3x3(),
            "mat": cad_matrix(ob),                      # task 1000g: places inside its assembly
        })
    return out


def _centre(ob, m: Matrix):
    """The middle of a part's box in the CAD pose (its origin for an assembly): a mesh file's nodes mostly all have
    their origin at the model's origin, so "the same place" is the place of the part itself (task 0162)."""
    if ob.type != "MESH" or ob.data is None or not len(ob.data.vertices):
        return m.translation.copy()
    lo = [min(c[k] for c in ob.bound_box) for k in range(3)]
    hi = [max(c[k] for c in ob.bound_box) for k in range(3)]
    return m @ Vector(tuple((a + b) / 2.0 for a, b in zip(lo, hi)))


def _shape(ob):
    """A part's shape as numbers (triangles, size in 0.1 mm): a part renamed in a new revision is found by its shape
    and place (task 0117: a mesh file's renamed node). None for assemblies."""
    if ob.type != "MESH" or ob.data is None or not len(ob.data.polygons):
        return None
    lo = [min(c[k] for c in ob.bound_box) for k in range(3)]
    hi = [max(c[k] for c in ob.bound_box) for k in range(3)]
    return (len(ob.data.polygons),) + tuple(round((b - a) * 10000) for a, b in zip(lo, hi))


def _beside(o: dict, n: dict) -> float:
    """How far apart two records are that have the same origin: their middles and how they are turned (task 0857g: blades or links
    drawn as one part turned round the mast all have the origin on it, and were paired by the last bit of a number)."""
    a, b = o.get("turn"), n.get("turn")
    turned = 0.0 if a is None or b is None else sum((u - v).length_squared for u, v in zip(a, b)) ** 0.5
    return (o.get("centre", o["pos"]) - n.get("centre", n["pos"])).length + turned


PAIRS_AT_ONCE = 1_000_000       # up to here every pair is looked at (with numpy), above it the 8 nearest of each


def _same_spot(olds: list[dict], news: list[dict], at: str) -> list[tuple[float, int, int]]:
    """Task 1000g: the pairs that stand in exactly the same place, middle and turn – most of any group in most updates.
    They come first in ``_candidates``' order (distance 0, nothing beside), the first free new one for each old one."""
    def key(r):
        turn = r.get("turn")
        return (tuple(r.get(at, r["pos"])), tuple(r.get("centre", r["pos"])),
                None if turn is None else tuple(v for row in turn for v in row))
    free: dict = {}
    for j in range(len(news) - 1, -1, -1):
        free.setdefault(key(news[j]), []).append(j)
    out = []
    for i, o in enumerate(olds):
        js = free.get(key(o))
        if js:
            out.append((0.0, i, js.pop()))
    return out


def _ranked(olds: list[dict], news: list[dict], at: str) -> list[tuple[float, int, int]]:
    """Every pair, nearest first: the distance to 0.01 mm, then ``_beside``, then the exact distance and the order."""
    n_o, n_n = len(olds), len(news)

    def arr(recs, get):
        return np.array([get(r) for r in recs], dtype=np.float32)

    def apart(a, b):
        d = (a[:, None, :] - b[None, :, :]).astype(np.float64)
        return np.sqrt((d * d).sum(axis=2))
    dist = apart(arr(olds, lambda r: tuple(r.get(at, r["pos"]))), arr(news, lambda r: tuple(r.get(at, r["pos"]))))
    beside = apart(arr(olds, lambda r: tuple(r.get("centre", r["pos"]))),
                   arr(news, lambda r: tuple(r.get("centre", r["pos"]))))
    if all(r.get("turn") is not None for r in olds) and all(r.get("turn") is not None for r in news):
        def turn(r):
            return [v for row in r["turn"] for v in row]
        beside = beside + apart(arr(olds, turn), arr(news, turn))
    dist, beside = dist.reshape(-1), beside.reshape(-1)
    order = np.lexsort((np.arange(n_o * n_n), dist, beside, np.round(dist, 5)))
    return list(zip(dist[order].tolist(), (order // n_n).tolist(), (order % n_n).tolist()))


def _candidates(olds: list[dict], news: list[dict], k: int = 8, at: str = "pos") -> list[tuple[float, int, int]]:
    """(distance, old index, new index) pairs, nearest first. Big groups (1,000 identical bolts)
    use a k-d tree and only the k nearest neighbours instead of every pair. ``at``: which place is compared.

    Task 1000g: what did not move is paired straight away (``_same_spot``); only the rest is ranked. (The k-d tree for
    small groups too would be as quick, but it offers any 8 of 20 links drawn round one origin: task 0857g.)"""
    first = _same_spot(olds, news, at)
    if first:
        used_o, used_n = {i for _d, i, _j in first}, {j for _d, _i, j in first}
        io = [i for i in range(len(olds)) if i not in used_o]
        jn = [j for j in range(len(news)) if j not in used_n]
        if not io or not jn:
            return first
        return first + [(d, io[i], jn[j]) for d, i, j in
                        _candidates([olds[i] for i in io], [news[j] for j in jn], k, at)]
    if len(olds) * len(news) <= PAIRS_AT_ONCE:
        return _ranked(olds, news, at)

    def p(r):
        return r.get(at, r["pos"])
    from mathutils.kdtree import KDTree
    tree = KDTree(len(news))
    for j, n in enumerate(news):
        tree.insert(p(n), j)
    tree.balance()
    cand = []
    for i, o in enumerate(olds):
        for _co, j, dist in tree.find_n(p(o), min(k, len(news))):
            cand.append((dist, i, j))
    cand.sort(key=lambda c: (round(c[0], 5), _beside(olds[c[1]], news[c[2]]), *c))
    return cand


def match(old: list[dict], new: list[dict], move_tolerance: float = 0.005, answers: dict | None = None,
          ask: list | None = None) -> list[tuple[dict, dict]]:
    """Pair old and new records. Returns [(old, new)].

    Task 1000g: ``answers`` – what the user said, {old part ID: new part ID, "" = gone} (without scope) – come first and
    so decide what hangs on them. ``ask`` gets what still fits two new ones equally well and was not paired:
    {"old": record, "new": [records]} (``own_place``)."""
    pairs: list[tuple[dict, dict]] = []
    used_old: set[int] = set()
    used_new: set[int] = set()

    def take(o, n):
        pairs.append((o, n))
        used_old.add(id(o))
        used_new.add(id(n))

    if answers:
        news_of = {build.unscoped(n["uid"] or ""): n for n in new}
        for o in old:
            to = answers.get(build.unscoped(o["uid"] or ""))
            if to == "":
                used_old.add(id(o))
            elif to is not None and to in news_of and id(news_of[to]) not in used_new \
                    and news_of[to]["kind"] == o["kind"]:
                take(o, news_of[to])
                if o["leaf"] != news_of[to]["leaf"]:
                    o["renamed"] = "said"

    # 1. occurrence names
    def by(key, recs):
        g: dict = {}
        for r in recs:
            k = key(r)
            if k is not None:
                g.setdefault(k, []).append(r)
        return g

    ga = by(lambda r: (r["kind"], r["key_a"]) if r["key_a"] else None, old)
    gb = by(lambda r: (r["kind"], r["key_a"]) if r["key_a"] else None, new)
    for k, olds in ga.items():
        news = gb.get(k, [])
        if len(olds) == 1 and len(news) == 1 and id(olds[0]) not in used_old and id(news[0]) not in used_new:
            take(olds[0], news[0])

    # 1b. names the mesh reader made (piece numbers, "Node 3") shift when a piece is added or removed: those match
    #     by shape and place first (task 0139, 0131 row 3); their assemblies by their parts (``_made_assemblies``)
    #     A part with a name of its own inside a made group ("B1" in "Node 5") keeps that name in the key, and the
    #     place compared is the middle of its box, not its origin (all at the model's origin; task 0162)
    made = (lambda r: (r["kind"], r["shape"], "made", "" if r.get("made_self") else r["leaf"])
            if r.get("made") and r.get("shape") else None)
    # 2. name path, nearest first (a made name only in the same place); 3. same name anywhere, only if it did not
    #    move; 4. renamed: the same shape in the same place (task 0117), reported
    renamed = (lambda r: (r["kind"], r["shape"]) if r.get("shape") else None)

    def free(recs, used):
        # an assembly whose own name the reader made ("Node 5") says nothing by its name, and its origin is mostly
        # the model's: "the same place" paired the wrong groups once one was added or removed (0147 row 3). Those
        # pair only through their parts (``_made_assemblies``).
        return [r for r in recs if id(r) not in used and not (r.get("made_self") and r["kind"] != "part")
                and (inside is None or id(r) not in inside.held)]
    def by_leaf(r):
        return (r["kind"], r["leaf"])
    leaf_old = _leaf_counts(old)
    leaf_new = _leaf_counts(new)
    # task 1000g: assemblies first, then what is in each by its name and place inside it (an assembly that moved)
    inside = None
    open_: list = []
    if all("ob" in x and "mat" in x for x in old + new):
        from . import own_place
        inside = own_place.Matcher(old, new, take, used_old, used_new, open_)

    def path(r):
        return r["kind"], r["key_b"]
    for key, tol in ((made, move_tolerance), (path, None), (by_leaf, move_tolerance), (renamed, move_tolerance)):
        if inside is not None and key is path:
            inside.seed(pairs)
            inside.assemblies()
            inside.same_names()
        elif inside is not None and key is renamed:
            inside.seed(pairs)
            inside.new_names()
        go = by(key, free(old, used_old))
        gn = by(key, free(new, used_new))
        for k, olds in go.items():
            news = gn.get(k, [])
            if not news:
                continue
            t = tol
            if t is None and any(r.get("made") for r in olds + news):
                t = move_tolerance               # a made name says nothing on its own: the place must agree
            if t is None and len(olds) == 1 and len(news) == 1:
                take(olds[0], news[0])
                continue
            if key is by_leaf and len(olds) == 1 and len(news) == 1 and _own_name(olds[0], leaf_old) \
                    and _own_name(news[0], leaf_new):
                # a part with a name of its own, the only one so called, inside a group whose name the reader made:
                # its name says who it is, wherever the group went (task 0188, 0183 row 5)
                take(olds[0], news[0])
                continue
            while True:                      # repeat: the k-d tree only offers the nearest few
                rem_o = [o for o in olds if id(o) not in used_old]
                rem_n = [n for n in news if id(n) not in used_new]
                if not rem_o or not rem_n:
                    break
                progress = False
                for dist, i, j in _candidates(rem_o, rem_n, at="centre" if key is made else "pos"):
                    o, n = rem_o[i], rem_n[j]
                    if id(o) in used_old or id(n) in used_new:
                        continue
                    if t is not None and dist > t:
                        break
                    take(o, n)
                    if key is renamed and o["leaf"] != n["leaf"] and not (o.get("made") and n.get("made")):
                        o["renamed"] = True
                    progress = True
                if not progress or t is not None:
                    break
    _shifted_made_parts(old, new, pairs, take, used_old, used_new, move_tolerance)
    _made_assemblies(old, new, pairs, take, used_old, used_new, move_tolerance)
    if _groups_by_place(old, new, pairs, take, used_old, used_new):
        _made_assemblies(old, new, pairs, take, used_old, used_new, move_tolerance)
    _split_pairs(old, new, take, used_old, used_new)
    _renamed_splits(old, new, pairs, take, used_old, used_new)
    _merged_pairs(old, new, take, used_old, used_new)
    if ask is not None:
        for q in open_:
            left = [n for n in q["new"] if id(n) not in used_new]
            if id(q["old"]) not in used_old and left:
                ask.append({"old": q["old"], "new": left})
    return pairs


def _renamed_splits(old, new, pairs, take, used_old, used_new) -> None:
    """Task 0760: a split part the supplier renamed – its sub-assembly has a new name (so no name rule pairs it), but
    its bodies paired by their own names, shapes and places. An old and a new split sub-assembly, both unpaired, pair
    when most bodies of the old one went to the new one (reported as renamed)."""
    olds = {r["ob"].name: r for r in old if r.get("split") and id(r) not in used_old and "ob" in r}
    news = {r["ob"].name: r for r in new if r.get("split") and id(r) not in used_new and "ob" in r}
    if not olds or not news:
        return
    votes: dict = {}
    count: dict = {}
    for o, n in pairs:
        po = build.logical_parent(o["ob"]) if "ob" in o else None
        pn = build.logical_parent(n["ob"]) if "ob" in n else None
        if po is None or pn is None or po.name not in olds or pn.name not in news:
            continue
        votes[(po.name, pn.name)] = votes.get((po.name, pn.name), 0) + 1
    for o in old:
        po = build.logical_parent(o["ob"]) if "ob" in o else None
        if po is not None and po.name in olds:
            count[po.name] = count.get(po.name, 0) + 1
    for (a, b), v in sorted(votes.items(), key=lambda t: -t[1]):
        o, n = olds[a], news[b]
        if id(o) in used_old or id(n) in used_new or 2 * v <= count.get(a, 0):
            continue
        if o["leaf"] != n["leaf"]:
            o["renamed"] = True
        take(o, n)


def _split_pairs(old, new, take, used_old, used_new) -> None:
    """Task 0760: a part split into its bodies is a sub-assembly of the same name, ID and place. When a model update
    (or Split into its bodies / One part again) has the choice the other way, the part pairs with the sub-assembly it
    became, and the other way round – by the part ID (the path of names in the file), else by occurrence names or the
    name path. Both records become "assembly" pairs, so what sits on the part as a whole (a joint, a place, hidden)
    goes to the sub-assembly; what sits on its faces is handed to the bodies by ``bodies.carry_over`` (``to_bodies`` /
    ``from_bodies`` on the record)."""
    for split_new in (True, False):
        olds = [r for r in old if id(r) not in used_old and (r["kind"] == "part" if split_new else r.get("split"))]
        news = [r for r in new if id(r) not in used_new and (r.get("split") if split_new else r["kind"] == "part")]
        if not olds or not news:
            continue
        by_uid = {build.unscoped(r["uid"] or ""): r for r in news if r["uid"]}
        by_a = {r["key_a"]: r for r in news if r["key_a"]}
        by_b: dict = {}
        for r in news:
            by_b.setdefault(r["key_b"], []).append(r)
        for o in olds:
            n = by_uid.get(build.unscoped(o["uid"] or "")) if o["uid"] else None
            if n is None and o["key_a"]:
                n = by_a.get(o["key_a"])
            if n is None:
                cands = [r for r in by_b.get(o["key_b"], []) if id(r) not in used_new]
                n = cands[0] if len(cands) == 1 else None
            if n is None or id(n) in used_new:
                continue
            o["kind"] = n["kind"] = "assembly"
            o["to_bodies" if split_new else "from_bodies"] = True
            take(o, n)


def _merged_pairs(old, new, take, used_old, used_new) -> None:
    """Task 0341: a sub-assembly made one object ("One object per sub-assembly") pairs with that sub-assembly when a
    model update has the switch the other way (by its occurrence names, else its name path) – what was on the object
    (a joint, a place) goes to the assembly, and the other way round. Both records become "assembly" pairs, so nothing
    a part carries (painted faces, logos) is handed between a part and an assembly."""
    def free(recs, used, merged):
        return [r for r in recs if id(r) not in used and (bool(r.get("merged")) if merged else r["kind"] == "assembly")]
    for olds, news, swap in ((free(old, used_old, True), free(new, used_new, False), False),
                             (free(old, used_old, False), free(new, used_new, True), True)):
        if not olds or not news:
            continue
        by_a = {r["key_a"]: r for r in news if r["key_a"]}
        by_b: dict = {}
        for r in news:
            by_b.setdefault(r["key_b"], []).append(r)
        for o in olds:
            n = by_a.get(o["key_a"]) if o["key_a"] else None
            if n is None:
                cands = [r for r in by_b.get(o["key_b"], []) if id(r) not in used_new]
                n = cands[0] if len(cands) == 1 else None
            if n is None or id(n) in used_new:
                continue
            o["kind"] = n["kind"] = "assembly"
            take(o, n)


def _leaf_counts(recs) -> dict:
    out: dict = {}
    for r in recs:
        out[(r["kind"], r["leaf"])] = out.get((r["kind"], r["leaf"]), 0) + 1
    return out


def _own_name(r, counts) -> bool:
    """A part named in the file ("B1"), the only record so called, inside a group whose name the reader made. Only
    when the record says outright that its own name is the file's (a piece number "W 2" never pairs by name)."""
    return (r["kind"] == "part" and bool(r.get("made")) and r.get("made_self") is False and bool(r["leaf"])
            and counts.get((r["kind"], r["leaf"])) == 1)


def _made_assemblies(old, new, pairs, take, used_old, used_new, tol) -> None:
    """An assembly with a name the mesh reader made ("Node 3") that no rule matched: it pairs with the new assembly
    that holds the most of its matched parts, in the same place (task 0139) – or moved by just as much as those parts
    moved (task 0188: the revision moved the whole group). Level by level, from the parts up."""
    rec_of = {r["ob"].name: r for r in old + new if "ob" in r}
    if not rec_of:
        return
    while True:
        votes: dict = {}
        shifts: dict = {}
        for o, n in pairs:
            po, pn = build.logical_parent(o["ob"]), build.logical_parent(n["ob"])
            ro, rn = (rec_of.get(po.name) if po else None), (rec_of.get(pn.name) if pn else None)
            if ro is None or rn is None or id(ro) in used_old or id(rn) in used_new:
                continue
            if not (ro.get("made") or rn.get("made")) or ro["kind"] != rn["kind"]:
                continue
            votes[(id(ro), id(rn))] = votes.get((id(ro), id(rn)), 0) + 1
            shifts.setdefault((id(ro), id(rn)), []).append(
                (n["centre"] - o["centre"], o.get("shape") == n.get("shape")))
        only: dict = {}                           # the groups each group's paired parts went to / came from
        for io, jn in votes:
            only.setdefault(io, set()).add(jn)
            only.setdefault(jn, set()).add(io)
        ranked = sorted(votes.items(), key=lambda kv: -kv[1])
        by_id = {id(r): r for r in old + new}
        progress = False
        for (io, jn), count in ranked:
            ro, rn = by_id[io], by_id[jn]
            if id(ro) in used_old or id(rn) in used_new:
                continue
            moved = rn["pos"] - ro["pos"]
            if moved.length > tol and not _moved_along(moved, shifts[(io, jn)], tol) \
                    and not (count >= 2 and only.get(io) == {jn} and only.get(jn) == {io}):
                continue                          # not in the same place, its parts did not move with it, and
                #                                   they did not all stay together (task 0237: re-arranged)
            take(ro, rn)
            progress = True
        if not progress:
            return


def _groups_by_place(old, new, pairs, take, used_old, used_new) -> bool:
    """A group with no name in the file whose parts ALL changed shape (task 0325, bug hunt 0328 row 23): no rule pairs
    any of its parts (no shape is left to compare), so nothing pairs the group either. It is the same node of the
    tree when it sits at the same place in it: the reader's own id (``fr_uid``: the path of made names, "Node 4#1",
    from the root) is the same, its parent is the same (both under the model's root, or paired with each other) and
    it holds as many parts, each again at the same place (same id, same kind) and of about the same size (no side
    more than twice or half as long, give or take 50 mm). Then the group and its parts pair; the parts as changed.
    Only when none of the group's parts paired on either side: a group with one part left as it was pairs through
    that part (``_shifted_made_parts``, ``_made_assemblies``). Returns whether it paired anything."""
    rec_of = {r["ob"].name: r for r in old + new if "ob" in r}
    if not rec_of:
        return False
    paired = {id(o): id(n) for o, n in pairs}

    def parent(r):
        p = build.logical_parent(r["ob"])
        return rec_of.get(p.name) if p is not None else None

    def kids(recs):
        out: dict = {}
        for r in recs:
            p = parent(r) if "ob" in r else None
            if p is not None:
                out.setdefault(id(p), []).append(r)
        return out

    def uid(r):
        return r["ob"].get(build.PROP_UID, "")

    def alike(a, b) -> bool:
        if a.get("shape") is None or b.get("shape") is None:
            return a.get("shape") is None and b.get("shape") is None
        for x, y in zip(a["shape"][1:], b["shape"][1:]):                    # sizes in 0.1 mm
            lo, hi = sorted((x, y))
            if hi > 2 * lo + 500:
                return False
        return True

    kids_o, kids_n = kids(old), kids(new)
    groups_n = {uid(r): r for r in new if r["kind"] == "assembly" and r.get("made_self") and id(r) not in used_new
                and uid(r)}
    found = False
    for ro in old:
        if ro["kind"] != "assembly" or not ro.get("made_self") or id(ro) in used_old or not uid(ro):
            continue
        rn = groups_n.get(uid(ro))
        if rn is None or id(rn) in used_new:
            continue
        po, pn = parent(ro), parent(rn)
        if (po is None) != (pn is None) or (po is not None and paired.get(id(po)) != id(pn)):
            continue
        ko, kn = kids_o.get(id(ro), []), kids_n.get(id(rn), [])
        if not ko or len(ko) != len(kn) or any(id(k) in used_old for k in ko) or any(id(k) in used_new for k in kn):
            continue
        by_uid = {uid(k): k for k in kn}
        twins = [(k, by_uid.get(uid(k))) for k in ko]
        if any(n is None or n["kind"] != o["kind"] or not alike(o, n) for o, n in twins):
            continue
        take(ro, rn)
        paired[id(ro)] = id(rn)
        for o, n in twins:
            take(o, n)
            if o["kind"] == "part" and o.get("shape") != n.get("shape"):
                o["changed"] = True
        found = True
    return found


def _moved_along(moved, shifts, tol) -> bool:
    """Did a group's parts move with the group (task 0237, 0209 row 5)? ``shifts``: (the part's box-middle shift,
    its shape unchanged). A part whose shape changed has another box middle and does not veto: the parts of
    unchanged shape vote (all parts when every one changed), and more than half of them must have moved by just as
    much as the group. A real re-arrangement (most parts elsewhere in the group) still fails."""
    voters = [d for d, same in shifts if same] or [d for d, _same in shifts]
    agree = sum(1 for d in voters if (d - moved).length <= tol)
    return 2 * agree > len(voters)


def _shifted_made_parts(old, new, pairs, take, used_old, used_new, tol) -> None:
    """Parts with no name in the file ("Node 7") inside a group the revision moved (task 0237, 0209 row 5): the
    name rules and "same shape in the same place" leave them all unpaired. Per pair of groups (an old and a new
    group not yet paired elsewhere, or already paired with each other), the shift most of their same-shaped unpaired
    parts share is the group's move: those parts pair by shape at that shift; then a part that is the only one of
    its shape on both sides (re-arranged inside the group); then a part left over on both sides whose box middle
    sits where the move puts it, give or take half its change in size, is the same part changed (``changed``)."""
    rec_of = {r["ob"].name: r for r in old + new if "ob" in r}
    if not rec_of:
        return

    def parent(r):
        p = build.logical_parent(r["ob"]) if "ob" in r else None
        return rec_of.get(p.name) if p is not None else None

    def loose(recs, used):
        out: dict = {}
        for r in recs:
            if id(r) in used or r["kind"] != "part" or not r.get("made_self") or not r.get("shape"):
                continue
            p = parent(r)
            if p is not None:
                out.setdefault(id(p), []).append(r)
        return out
    by_parent_o, by_parent_n = loose(old, used_old), loose(new, used_new)
    if not by_parent_o or not by_parent_n:
        return
    # where the groups' paired parts went: a group pair is only a candidate when neither sent parts elsewhere
    went: dict = {}
    for o, n in pairs:
        po, pn = parent(o), parent(n)
        if po is not None and pn is not None:
            went.setdefault(("o", id(po)), set()).add(id(pn))
            went.setdefault(("n", id(pn)), set()).add(id(po))
    paired = {id(o): id(n) for o, n in pairs}
    paired_n = {id(n): id(o) for o, n in pairs}
    by_id = {id(r): r for r in old + new}

    def fits(io, jn) -> bool:
        po, pn = by_id[io], by_id[jn]
        if po["kind"] != pn["kind"]:
            return False
        if io in paired or jn in paired_n:
            return paired.get(io) == jn
        return went.get(("o", io), {jn}) == {jn} and went.get(("n", jn), {io}) == {io}

    parents_of_shape: dict = {}                   # only group pairs that share a shape are looked at
    for jn, ns in by_parent_n.items():
        for n in ns:
            parents_of_shape.setdefault(n["shape"], set()).add(jn)
    ranked = []
    for io, os_ in by_parent_o.items():
        for jn in set().union(*(parents_of_shape.get(o["shape"], set()) for o in os_)):
            if not fits(io, jn):
                continue
            ns = by_parent_n[jn]
            count, shift = _best_shift(os_, ns, tol)
            if count and 2 * count >= max(len(os_), len(ns)):    # else most of their parts went elsewhere
                ranked.append((count, io, jn, shift))
    ranked.sort(key=lambda t: -t[0])
    done_o: set = set()
    done_n: set = set()
    for _count, io, jn, shift in ranked:
        if io in done_o or jn in done_n:
            continue
        done_o.add(io)
        done_n.add(jn)
        os_ = [o for o in by_parent_o[io] if id(o) not in used_old]
        ns = [n for n in by_parent_n[jn] if id(n) not in used_new]
        trees = _shape_trees(ns)
        for o in os_:
            hit = trees.get(o["shape"])
            if hit is None:
                continue
            tree, recs = hit
            for _co, j, _dist in tree.find_range(o["centre"] + shift, tol):
                if id(recs[j]) not in used_new:
                    take(o, recs[j])
                    break
        os_ = [o for o in os_ if id(o) not in used_old]
        ns = [n for n in ns if id(n) not in used_new]
        # a part re-arranged inside the group: the only one of its shape on both sides is the same part
        so = _counts(o["shape"] for o in os_)
        sn = _counts(n["shape"] for n in ns)
        for o in os_:
            if so[o["shape"]] == 1 and sn.get(o["shape"]) == 1:
                take(o, next(n for n in ns if n["shape"] == o["shape"]))
        os_ = [o for o in os_ if id(o) not in used_old]
        ns = [n for n in ns if id(n) not in used_new]
        if not os_ or not ns or len(os_) * len(ns) > 40000:
            continue
        cand = []
        for i, o in enumerate(os_):
            for j, n in enumerate(ns):
                off = n["centre"] - o["centre"] - shift
                grow = [abs(a - b) / 20000.0 for a, b in zip(o["shape"][1:], n["shape"][1:])]   # half, in m
                if all(abs(off[k]) <= tol + grow[k] for k in range(3)):
                    cand.append((off.length, i, j))
        for _dist, i, j in sorted(cand):
            if id(os_[i]) not in used_old and id(ns[j]) not in used_new:
                take(os_[i], ns[j])
                os_[i]["changed"] = True


def _shape_trees(recs) -> dict:
    """{shape: (k-d tree of the box middles, the records)}."""
    from mathutils.kdtree import KDTree
    groups: dict = {}
    for r in recs:
        groups.setdefault(r["shape"], []).append(r)
    out = {}
    for shape, rs in groups.items():
        tree = KDTree(len(rs))
        for j, r in enumerate(rs):
            tree.insert(r["centre"], j)
        tree.balance()
        out[shape] = (tree, rs)
    return out


def _best_shift(os_, ns, tol, tries: int = 64) -> tuple:
    """(how many of ``os_`` have a same-shaped part of ``ns`` at that shift, the shift) for the shift most of them
    share. The shifts tried come from the rarest shapes first (a bolt of 1,000 says little), at most ``tries``;
    each is counted with one k-d tree per shape, so 3,000 parts cost milliseconds, not every pair."""
    trees = _shape_trees(ns)
    olds: dict = {}
    for o in os_:
        if o["shape"] in trees:
            olds.setdefault(o["shape"], []).append(o)
    if not olds:
        return 0, None
    tried: list = []
    for shape in sorted(olds, key=lambda k: len(olds[k]) * len(trees[k][1])):
        for o in olds[shape]:
            for n in trees[shape][1]:
                d = n["centre"] - o["centre"]
                if not any((d - e).length <= tol for e in tried):
                    tried.append(d)
                if len(tried) >= tries:
                    break
            if len(tried) >= tries:
                break
        if len(tried) >= tries:
            break
    best = (0, None)
    for d in tried:
        count = 0
        for shape, os_s in olds.items():
            tree = trees[shape][0]
            for o in os_s:
                dist = tree.find(o["centre"] + d)[2]
                count += dist is not None and dist <= tol
        if count > best[0] or (count and count == best[0] and d.length < best[1].length):
            best = (count, d)                    # a tie: the smaller move (task 0760: two bolts that each moved)
    return best


def _counts(items) -> dict:
    out: dict = {}
    for k in items:
        out[k] = out.get(k, 0) + 1
    return out


def _group_notes(pairs, tol) -> list[str]:
    """One line per group with a name the mesh reader made that the revision moved (task 0237): "Node 4 moved
    100 mm; 1 part changed – its work is kept"."""
    by_parent: dict = {}
    for o, n in pairs:
        if o["kind"] != "part" or "ob" not in o:
            continue
        po, pn = build.logical_parent(o["ob"]), build.logical_parent(n["ob"])
        if po is not None and pn is not None:
            by_parent.setdefault((po.name, pn.name), []).append((o, n))
    out = []
    for o, n in pairs:
        if o["kind"] != "assembly" or not o.get("made_self") or "ob" not in o or "pos" not in n:
            continue
        kids = by_parent.get((o["ob"].name, n["ob"].name), [])
        same = [b["centre"] - a["centre"] for a, b in kids if a.get("shape") == b.get("shape")]
        if not same:                                       # every part changed (task 0325): the move of the side of
            same = [_side_move(a, b) for a, b in kids if a.get("shape") and b.get("shape")]   # each box that kept
        if not same:                                       # its place against the others
            continue
        same.sort(key=lambda d: d.length)
        moved = same[len(same) // 2]                       # the median part's move
        if moved.length <= tol:
            continue
        changed = sum(1 for a, b in kids if a.get("shape") != b.get("shape"))
        line = f"{o['ob'].get(build.PROP_NAME, o['ob'].name)} moved {ut.mm(moved.length)}"
        if changed:
            line += f"; {plural(changed, 'part')} changed"
        out.append(line + " – its work is kept")
    return out


def _side_move(a, b):
    """How far a part whose box changed size moved (task 0325): per axis the move of the side of its box that moved
    least (a box made 20 mm wider on one side keeps the other side where the group's move puts it)."""
    d = b["centre"] - a["centre"]
    out = []
    for k in range(3):
        half = (b["shape"][k + 1] - a["shape"][k + 1]) / 20000.0          # half the change in size, m
        out.append(min((d[k] - half, d[k] + half), key=abs))
    return Vector(out)


def _made_root(old_recs, new_root, pairs) -> list[tuple[dict, dict]]:
    """0162's open point (task 0188): when a mesh revision leaves one group whose name the reader made ("Node 4"), the
    reader makes that group the model's root, and the root pairs with the old root. Its work (the eye, steps aimed at
    it) belongs to the old group that held most of the parts now directly under the new root: pair that group with
    the new root as well. Only for a root whose name the reader made; STEP roots never are."""
    if not new_root.get(build.PROP_MADE_NAME):
        return []
    paired = {id(o) for o, _n in pairs}
    rec_of = {r["ob"].name: r for r in old_recs}
    votes: dict = {}
    under = 0
    for o, n in pairs:
        if build.logical_parent(n["ob"]) is not new_root:
            continue
        under += 1
        po = build.logical_parent(o["ob"])
        ro = rec_of.get(po.name) if po is not None else None
        if ro is not None and ro.get("made_self") and ro["kind"] == "assembly" and id(ro) not in paired:
            votes[id(ro)] = votes.get(id(ro), 0) + 1
    if not votes:
        return []
    best, count = max(votes.items(), key=lambda kv: kv[1])
    if 2 * count <= under:
        return []                          # the new root's parts came from many groups: none of them is it
    ro = next(r for r in old_recs if id(r) == best)
    return [(ro, {"ob": new_root, "kind": "assembly", "mat": Matrix.Identity(4)})]      # (the root's place in the CAD pose)


def _model_objects_of(root, tree) -> list:
    return [root] + [d for d in tree.descendants(root) if d.get(build.PROP_KIND) in build.MODEL_KINDS]


class _NodeOb:
    """A node of the new revision before it has an object (task 0345): what ``records`` and ``match`` read of one.
    A model update pairs these with the old objects first and then makes objects only for what it does not keep."""

    __slots__ = ("name", "parent", "type", "data", "props", "index", "_boxes", "mid")

    def __init__(self, index, props: dict, parent, data, boxes: dict):
        self.index = index
        self.name = f"\x01node {index}"            # never an object's name: records key on names
        self.props = props
        self.parent = parent
        self.data = data
        self.type = "MESH" if data is not None else "EMPTY"
        self._boxes = boxes
        self.mid = -1

    def get(self, key, default=None):
        return self.props.get(key, default)

    def __contains__(self, key) -> bool:
        return key in self.props

    def __getitem__(self, key):
        return self.props[key]

    @property
    def matrix_basis(self) -> Matrix:
        return build.list_to_mat(self.props[build.PROP_CAD_BASIS])

    @property
    def bound_box(self) -> list:
        """The two corners of its mesh's box (an object without modifiers has its mesh's box)."""
        me = self.data
        if me is None or not len(me.vertices):
            return [(0.0, 0.0, 0.0)] * 2
        box = self._boxes.get(me.as_pointer())
        if box is None:
            co = np.empty(len(me.vertices) * 3, dtype=np.float32)
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            box = self._boxes[me.as_pointer()] = (tuple(float(v) for v in co.min(axis=0)),
                                                  tuple(float(v) for v in co.max(axis=0)))
        return list(box)


def _node_obs(prep) -> tuple:
    """Stand-ins for the objects ``build.make_objects`` would make of ``prep`` (no merge): ([root] + the rest, root)."""
    nodes, scope = prep.nodes, prep.scope
    boxes: dict = {}
    obs: list = []
    for i, n in enumerate(nodes):
        props = {build.PROP_UID: build.scoped(n["uid"], scope), build.PROP_NAME: n["name"],
                 build.PROP_KIND: n["kind"], build.PROP_INSTANCE: n.get("instance", "") or "",
                 build.PROP_CAD_BASIS: build.mat_to_list(build.node_matrix(n))}
        if n.get("made_name"):
            props[build.PROP_MADE_NAME] = True
        if n.get("split"):                       # task 0760
            props[build.PROP_SPLIT] = int(n["split"])
        data = prep.mesh_blocks.get(n["mesh"]) if n["kind"] == "part" else None
        obs.append(_NodeOb(i, props, obs[n["parent"]] if n["parent"] >= 0 else None, data, boxes))
        if data is not None:
            obs[-1].mid = n["mesh"]
    tops = [o for o, n in zip(obs, nodes) if n["parent"] < 0]
    if len(tops) > 1:
        root = _NodeOb("root", {build.PROP_UID: build.scoped(prep.src_name, scope), build.PROP_NAME: prep.src_name,
                                build.PROP_KIND: "assembly", build.PROP_INSTANCE: "",
                                build.PROP_CAD_BASIS: build.mat_to_list(Matrix.Identity(4))}, None, None, boxes)
        for o in tops:
            o.parent = root
        obs.insert(0, root)
    else:
        root = tops[0]
    root.props[build.PROP_ROOT] = True
    return obs, root


def _keep_unread(scene, prep, old_root, answers=None) -> None:
    """Task 0983 (finding 6): parts of the new file the mesher could not read. The old part stays: its mesh stands for
    the one that is missing, so the pair keeps its object like any unchanged part (it was made an empty and the old
    shape deleted, reported as "kept"). ``RuntimeError`` when the old shape cannot stay by itself – it is in a
    sub-assembly made one object, or split into its bodies: the update is refused before anything changed."""
    from . import merged
    if not prep.unread:
        return
    olds = _model_objects_of(old_root, logic.Tree(scene))
    old_recs = records(olds)
    nodes, _root = _node_obs(prep)
    stuck = set()
    inside = {build.unscoped(u) for r in old_recs if r.get("merged") for u in merged.member_uids(r["ob"])}
    into = {k for mem in prep.plan.members.values() for k in mem} if prep.plan is not None else set()
    had = {build.unscoped(r["uid"] or "") for r in old_recs}
    for i in prep.unread:
        uid = build.unscoped(prep.nodes[i]["uid"])
        if uid in inside or (i in into and uid in had):
            stuck.add(i)
    for o, n in match(old_recs, records(nodes), answers=answers):
        i = n["ob"].index
        if i not in prep.unread:
            continue
        ob = o["ob"]
        if o.get("from_bodies") or ob.get("fr_merged"):
            stuck.add(i)
        elif ob.type == "MESH" and ob.data is not None and i not in into:
            prep.mesh_blocks.setdefault(prep.nodes[i]["mesh"], ob.data)
            if not prep.nodes[i].get("color") and ob.get(build.PROP_COLOR):        # (the colour came from its faces)
                prep.nodes[i] = dict(prep.nodes[i], color=ral.hex_to_rgb(ob[build.PROP_COLOR]))
    if stuck:
        names = sorted({prep.nodes[i]["name"] for i in stuck}, key=str.lower)
        raise RuntimeError(f"{_some(names)} could not be read from the new file, and the old shape cannot stay on its "
                           "own: it is part of a sub-assembly made one object, or split into its bodies (Import "
                           "settings)")


def _some(names: list) -> str:
    return ", ".join(names[:SHOWN]) + (f" … and {len(names) - SHOWN} more" if len(names) > SHOWN else "")


def _unread_report(prep, pairs, new_recs) -> tuple:
    """Task 0983: (the part IDs that could not be read, how many of the pairs they are, notes that name them)."""
    if not prep.unread:
        return set(), 0, []
    name_of = {build.scoped(prep.nodes[i]["uid"], prep.scope): prep.nodes[i]["name"] for i in prep.unread}
    uids = set(name_of)
    stayed = [r["ob"].get(build.PROP_UID) for r in new_recs         # (a new copy of it shows the old shape too)
              if r["ob"].type == "MESH" and r["ob"].get(build.PROP_UID) in uids]
    empty = [u for u in name_of if u not in set(stayed)]
    paired = sum(1 for _o, n in pairs if n["kind"] == "part" and n["ob"].get(build.PROP_UID) in uids)
    notes = []
    for ids, what in ((stayed, (", the old one stays", ", the old ones stay")),
                      (empty, (" and is not shown", " and are not shown"))):
        names = sorted({name_of[u] for u in ids}, key=str.lower)
        if names:
            notes.append(f"{plural(len(ids), 'part')} could not be read from the new file{what[len(ids) > 1]}: "
                         f"{_some(names)}. Update again to try once more")
    return uids, paired, notes


def _keepable(ob_old, node) -> bool:
    """May the old object stand for this node (task 0345)? A part when it keeps its very mesh (the build took it from
    the old revision: same shape, same faces – ``build._same_mesh``), an assembly when both are plain empties. Never a
    merged object (task 0341), an object from a linked file, or a pair of kinds that differ."""
    if getattr(ob_old, "library", None) is not None or ob_old.get("fr_merged"):
        return False
    kind = ob_old.get(build.PROP_KIND)
    if kind != node.get(build.PROP_KIND) or kind not in build.MODEL_KINDS:
        return False
    if kind == "part":
        return ob_old.type == "MESH" and node.data is not None and ob_old.data == node.data
    return ob_old.type == "EMPTY" and node.data is None


def _same_meshes(pairs, prep, nodes) -> int:
    """Copies of one shape that are separate parts in the file (several meshes with one key) took the old meshes in
    the order the pool had them, not each its own part's (task 0345): a pair whose old object has a mesh of the same
    key as its node's, both from the old revision, swaps the two meshes between their nodes, so the old object keeps
    its very mesh. Returns how many were swapped."""
    mid_of = {me.as_pointer(): mid for mid, me in prep.mesh_blocks.items()}
    by_mid: dict = {}
    for nd in nodes:
        if nd.mid >= 0:
            by_mid.setdefault(nd.mid, []).append(nd)
    n_swaps = 0
    for o, n in pairs:
        ob, node = o["ob"], n["ob"]
        if not isinstance(node, _NodeOb) or node.data is None or ob.type != "MESH" or ob.data is None \
                or ob.data == node.data or o.get("changed"):
            continue
        key = node.data.get(build.MESH_KEY)
        if not key or ob.data.get(build.MESH_KEY) != key:
            continue
        mid_a, mid_b = node.mid, mid_of.get(ob.data.as_pointer())
        me_a, me_b = node.data, ob.data
        if mid_b is None or mid_a == mid_b or mid_of.get(me_a.as_pointer()) != mid_a:
            continue
        if (len(me_a.vertices), len(me_a.polygons)) != (len(me_b.vertices), len(me_b.polygons)):
            continue
        prep.mesh_blocks[mid_a], prep.mesh_blocks[mid_b] = me_b, me_a
        mid_of[me_a.as_pointer()], mid_of[me_b.as_pointer()] = mid_b, mid_a
        for nd in by_mid.get(mid_a, []):
            nd.data = me_b
        for nd in by_mid.get(mid_b, []):
            nd.data = me_a
        n_swaps += 1
    return n_swaps


def _kept(pairs, old_root, root_node) -> dict:
    """{node: old object} for the pairs whose old object stays (task 0345), each object and node once; the roots
    first (a made root pairs twice, ``_made_root``)."""
    out: dict = {}
    taken: set = set()
    for ob_old, node in [(old_root, root_node)] + [(o["ob"], n["ob"]) for o, n in pairs if not o.get("changed")]:
        if not isinstance(node, _NodeOb) or node in out or ob_old.as_pointer() in taken:
            continue
        if _keepable(ob_old, node):
            out[node] = ob_old
            taken.add(ob_old.as_pointer())
    return out


# what an import, its sort and the eye write on a part – nothing of it belongs to the shape the part has
_BARE_KEYS = {build.PROP_UID, build.PROP_NAME, build.PROP_KIND, build.PROP_COLOR, build.PROP_CAD_MATERIAL,
              build.PROP_INSTANCE, build.PROP_CAD_BASIS, build.PROP_REST_BASIS, build.PROP_MADE_NAME, "fr_group",
              "fr_group_manual", "fr_hidden", "fr_id"}


def _reshaped(scene, pairs, keep: dict) -> dict:
    """{node: old object} for parts with another shape that still keep their object (task 1000g): it gets the new mesh
    (``_give_meshes``). Making a new object and deleting the old one leaves Blender some fifteen notices a part, and
    every deletion walks them all: 7,500 of 25,000 parts took 90 s of the update's 120.

    Only a **bare** part, one nothing hangs on but its group, its eye and its ID: no other property, nothing painted or
    stuck on, no modifier, constraint, animation or child, and nothing in the project that points at it except its
    collections and its row in 2 Structure. Everything else goes the way it went: a new object beside the old one, and
    each module carries its own work from one to the other."""
    taken = {ob.as_pointer() for ob in keep.values()}
    todo = []
    for o, n in pairs:
        ob, node = o["ob"], n["ob"]
        if (o["kind"] != "part" or not isinstance(node, _NodeOb) or node in keep or ob.as_pointer() in taken
                or node.get(build.PROP_KIND) != "part" or node.data is None or ob.type != "MESH" or ob.data is None
                or ob.library is not None or ob.data.library is not None or ob.data == node.data):
            continue
        if (not _BARE_KEYS.issuperset(ob.keys()) or len(ob.modifiers) or len(ob.constraints)
                or ob.animation_data is not None or ob.data.shape_keys is not None or len(ob.vertex_groups)
                or len(ob.fresing_decals) or len(ob.fresing_screens) or faces._worth_keeping(ob.data, [ob])):
            continue
        taken.add(ob.as_pointer())
        todo.append((node, ob))
    if not todo:
        return {}
    maps = tree_maps.Maps()
    rows: dict = {}
    for sc in bpy.data.scenes:
        for it in sc.fresing.tree:
            if it.obj is not None:
                rows[it.obj.name] = rows.get(it.obj.name, 0) + 1
    return {node: ob for node, ob in todo
            if ob.users == len(maps.collections(ob)) + rows.get(ob.name, 0) and not maps.children(ob)}


def _give_meshes(reshaped: dict) -> None:
    for node, ob in reshaped.items():
        ob.data = node.data
        faces.link_slots(ob)


def _plain(v):
    if hasattr(v, "to_dict"):
        return v.to_dict()
    if hasattr(v, "to_list"):
        return v.to_list()
    return v


class _Kept:
    """What a model update changes on the objects it keeps (task 0345), to put back when a later step fails: their
    names, parent, place, locks, visibility and selectability – and every custom property (IDs, colour, CAD place,
    exclusion, a Place's file place …; on the model root the new revision's source, cache, stats; a copy its group's
    name): whatever a step or another module's hook writes there. The review found two such keys outside a fixed
    list (``fr_file_basis``, exclusion)."""

    def __init__(self, objs, root, reshaped=()):
        self.rows = []
        self.shapes = [(ob, ob.data, [(sl.link, sl.material) for sl in ob.material_slots]) for ob in reshaped]
        for ob in objs:
            props = {k: _plain(ob[k]) for k in ob.keys()}
            self.rows.append((ob, ob.parent, ob.matrix_parent_inverse.copy(), ob.matrix_basis.copy(),
                              tuple(ob.lock_location), tuple(ob.lock_rotation), tuple(ob.lock_scale), props,
                              (ob.hide_select, ob.hide_viewport), ob.name, ob.hide_render))

        self.by_ptr = {r[0].as_pointer(): r[7] for r in self.rows}

    def objects(self) -> list:
        return [r[0] for r in self.rows]

    def show_moved(self) -> None:
        """A kept object hidden only because the assembly it was in is hidden, now in another assembly: shown, as a
        new object would be (step 4 hides what the new revision's hidden assemblies hold)."""
        logic.set_visible_flags_many(
            [ob for ob, parent, *_rest in self.rows if ob.parent is not parent and ob.hide_render
             and not logic.is_hidden(ob) and not ob.get(build.PROP_EXCLUDED)], False)

    def props_of(self, ob) -> dict:
        return self.by_ptr.get(ob.as_pointer(), {})

    def cad_was(self, ob):
        """The CAD matrix the kept object had before this update (None: not kept)."""
        v = self.by_ptr.get(ob.as_pointer(), {}).get(build.PROP_CAD_BASIS)
        return build.list_to_mat(v) if v is not None and len(v) == 16 else None

    def shapes_back(self) -> None:
        """Task 1000g: the parts that kept their object and got a new mesh take their old one again."""
        for ob, me, slots in self.shapes:
            if not _alive(ob) or not _alive(me):
                continue
            ob.data = me
            for sl, (link, mat) in zip(ob.material_slots, slots):
                sl.link = link
                if link == "OBJECT":
                    sl.material = mat

    def restore(self) -> None:
        flips = [(r[0], r[10]) for r in self.rows if _alive(r[0]) and r[10] is not None and r[0].hide_render != r[10]]
        logic.set_visible_flags_many([ob for ob, _h in flips], [h for _ob, h in flips])
        for ob, parent, inv, basis, ll, lr, ls, props, flags, name, hidden in self.rows:
            if not _alive(ob):
                continue
            for k in list(ob.keys()) + [k for k in props if k not in ob]:
                if k in props:
                    if k not in ob or _plain(ob[k]) != props[k]:
                        ob[k] = props[k]
                elif k in ob:
                    del ob[k]
            if ob.parent is not parent:
                ob.parent = parent
            ob.matrix_parent_inverse = inv
            ob.matrix_basis = basis
            ob.lock_location, ob.lock_rotation, ob.lock_scale = ll, lr, ls
            if (ob.hide_select, ob.hide_viewport) != flags:
                ob.hide_select, ob.hide_viewport = flags
            if ob.name != name:
                ob.name = name


class _Gone:
    """The old objects a model update does not keep (task 0345), out of the scene until they are deleted, so walks
    over the scene's new model (welds, joints, the tree) see the new revision only – as the old model's collections
    are set aside when nothing is kept. Those hanging from an object that stays are taken off it too (in the same
    world place): walks by parent (``children_map``, ``tree_maps``) found the old parts beside the new ones (the PC
    check's Heavy welds: 38 welds instead of 36). They still belong to the model being updated through the CAD parent
    (``build.PROP_CAD_PARENT``, read first by ``logical_parent``), so ``model_root_of`` finds it (welds report a lost
    part). ``put_back`` for a way back."""

    def __init__(self, objs):
        self.rows = []
        self.lifted = []
        maps = tree_maps.Maps()                         # one map of the file, not ``users_collection`` per object
        gone = {ob.as_pointer() for ob in objs}
        for ob in objs:
            cols = maps.collections(ob)
            self.rows.append((ob, cols))
            for col in cols:
                col.objects.unlink(ob)
        for ob in objs:
            p = ob.parent
            if p is None or p.as_pointer() in gone:
                continue
            had = ob.get(build.PROP_CAD_PARENT, _NONE)
            self.lifted.append((ob, p, ob.matrix_parent_inverse.copy(), ob.matrix_basis.copy(), had))
            world = logic.world(ob)
            if not isinstance(had, bpy.types.Object):
                ob[build.PROP_CAD_PARENT] = p
            ob.parent = None
            ob.matrix_basis = world

    def put_back(self) -> None:
        for ob, p, inv, basis, had in reversed(self.lifted):
            if not _alive(ob):
                continue
            if _alive(p):
                ob.parent = p
            ob.matrix_parent_inverse = inv
            ob.matrix_basis = basis
            if had is _NONE:
                if build.PROP_CAD_PARENT in ob:
                    del ob[build.PROP_CAD_PARENT]
            else:
                ob[build.PROP_CAD_PARENT] = had
        self.lifted = []
        for ob, cols in self.rows:
            if not _alive(ob):
                continue
            for col in cols:
                if _alive(col) and col.objects.get(ob.name) is None:
                    col.objects.link(ob)
        self.rows = []


_NONE = object()


class _Was:
    """The old root as it was before the build gave it the new revision's properties (a kept root, task 0345)."""

    def __init__(self, ob, props: dict):
        self.name = ob.name
        self.props = props

    def get(self, key, default=None):
        return self.props.get(key, default)

    def __getitem__(self, key):
        return self.props[key]


class _Clock:
    """Seconds per stage of an update (task 0324): ``lap(name)`` adds the time since the last lap to ``name``."""

    def __init__(self):
        self.t0 = self.t = time.perf_counter()
        self.laps: dict = {}

    def lap(self, name: str) -> None:
        now = time.perf_counter()
        self.laps[name] = self.laps.get(name, 0.0) + now - self.t
        self.t = now

    def table(self) -> dict:
        out = {k: round(v, 2) for k, v in self.laps.items()}
        out["total"] = round(time.perf_counter() - self.t0, 2)
        return out


class UpdateFailed(RuntimeError):
    """The model update did not happen; the message says why (and whether the project is unchanged)."""


def _names(coll) -> set:
    return {x.name for x in coll}


def _uid_was(ob, st):
    """``ob``'s part ID before this update (a kept object has the new one by now, task 0345)."""
    if st.kept is not None:
        props = st.kept.props_of(ob)
        if build.PROP_UID in props:
            return props[build.PROP_UID]
    return ob.get(build.PROP_UID)


class _State:
    """What an update has done so far, for putting it back when a later step fails."""

    def __init__(self, old_root, new_root, before):
        self.old_root, self.new_root, self.before = old_root, new_root, before
        self.cyl_specs = self.mech_specs = self.specs = self.loop_specs = None
        self.old_objs: list = []
        self.mapping: dict = {}
        self.decals_moved = False
        self.screens_moved = False                # task 0579b1: screens follow decals
        self.welds_undo = None                    # task 0319: puts the welds back on the old parts
        self.rebuilding = False
        self.pairs: list = []                  # (old object, new object)
        self.aside: list = []                  # old collections out of the scene: (collection, parents)
        self.clock = _Clock()
        self.prep = None                       # task 0345: the new revision's meshes, its objects still to make
        self.kept = None                       # task 0345: the old objects it keeps (``_Kept``), for a way back
        self.created: list = []                # task 0345: the objects it made
        self.gone = None                       # task 0345: the old objects it does not keep (``_Gone``)
        self.family = None                     # task 1000g: which old part is in which (``own_place.Family``)
        self.lives = set()                     # … assemblies that are gone while parts of theirs are still there
        self.own: list = []                    # … what was on the parts that are gone (``update_losses.own_work``)
        self.hanging: list = []                # … and what named them (``update_losses._hanging``)


def _set_aside(scene, old_collections, old_names: set) -> list:
    """While the set-up is rebuilt on the new model, the old one stays (for a way back) but leaves the scene,
    so scene updates and walks over the scene's objects see one model, not two. Only collections that hold
    nothing but the old model. Returns what to put back (``_put_back``)."""
    cols = [c for c in old_collections if all(o.name in old_names for o in c.all_objects)]
    out = []
    for col in cols:
        parents = [p for p in [scene.collection] + list(bpy.data.collections) if col.name in p.children]
        for p in parents:
            p.children.unlink(col)
        out.append((col, parents))
    return out


def _alive(idb) -> bool:
    try:
        idb.name
        return True
    except ReferenceError:
        return False


def _put_back(aside: list) -> None:
    for col, parents in aside:
        for p in parents:
            if col.name not in p.children:
                p.children.link(col)
    aside.clear()


def _remove_new(before: dict, root=None, extra=(), spare=()) -> None:
    """Delete what the update made (the new model and anything left over), never what was there before. ``extra``:
    objects it made (task 0345), ``spare``: pointers of objects never to delete (those it kept)."""
    obs = []
    if root is not None:
        try:
            obs = [root] + list(root.children_recursive)
        except ReferenceError:
            obs = []
    obs += [ob for ob in extra if _alive(ob)]
    obs += [ob for ob in bpy.data.objects if ob.name not in before["objects"]]
    seen, unique = set(spare), []
    for ob in obs:
        if ob.as_pointer() not in seen:
            seen.add(ob.as_pointer())
            unique.append(ob)
    if unique:
        bpy.data.batch_remove(unique)
    meshes = [me for me in bpy.data.meshes if me.name not in before["meshes"] and me.users == 0]
    if meshes:
        bpy.data.batch_remove(meshes)
    for col in [c for c in bpy.data.collections if c.name not in before["collections"]]:
        if len(col.objects) == 0 and len(col.children) == 0:
            bpy.data.collections.remove(col)


def _both(first, second):
    """Two undo functions as one (the welds of 0319, then those from the CAD file, task 0323)."""
    def undo():
        if second is not None:
            second()
        if first is not None:
            first()
    return undo


KEEP_OFF = "FRESING_UPDATE_NEW_OBJECTS"      # hidden: "1" = every object made new (the path before task 0345)


def keeps_objects(prep, old_root) -> bool:
    """Task 0345: does this update keep the old objects of unchanged parts? Not on the full path (``update_full``:
    no mesh is taken from the old revision), not when the new revision merges sub-assemblies (task 0341: a merged
    object is made new as a whole), not for a model from a linked file."""
    import os
    from ..importer.runner import update_full
    return (prep.plan is None and not update_full() and os.environ.get(KEEP_OFF) != "1"
            and getattr(old_root, "library", None) is None)


def update_model(context, old_root, cache_dir: str, copies: bool = True, answers: dict | None = None) -> dict:
    """Replace ``old_root`` by the model in ``cache_dir``, keeping all work (``_update_model``). An exploded view shown
    now is put aside first – its places are worked out, never the model's own (task 0480c) – and shown again after.
    ``answers`` (task 1000g): which old part is which new one, as the user picked it before (``update_ask``)."""
    from . import xviews
    shown = xviews.put_aside(context.scene)
    try:
        out = _update_model(context, old_root, cache_dir, copies, answers)
        from . import maker_cranes
        maker_cranes.machine_changed(context.scene)      # task 0834b: Lift and move ends over the new revision
        return out
    finally:
        xviews.show_again(context.scene, shown)


def _update_model(context, old_root, cache_dir: str, copies: bool = True, answers: dict | None = None) -> dict:
    """Replace ``old_root`` by the model in ``cache_dir``, keeping all work. Returns a summary.

    Task 0293: a whole model that was copied (or a copy of one) updates the other models of its copy group too
    (``copies``), each keeping its own work and place; a copy of a subassembly or parts is refused (it is frozen).

    Raises ``UpdateFailed`` when it could not be done; the project is then as it was."""
    scene = context.scene
    from . import compat
    if compat.blocked(scene):                    # task 0352: never write an older app's model into a newer project
        raise UpdateFailed(compat.blocked(scene))
    if old_root.get("fr_lifting"):               # task 0214 (0209 row 4): a crane is rigged from its equipment file
        raise UpdateFailed("this is a crane of the lifting plan: Remove it in 8 Lifting plan and place it again")
    from . import copy as copy_mod
    why = copy_mod.refused_update(old_root)
    if why:
        raise UpdateFailed(why)
    followers = [r.name for r in copy_mod.others(scene, old_root)] if copies else []
    removed = old_root.get("fr_removed", "")   # task 0292: parts Remove took out of this model
    from . import project_name
    own_name = str(old_root.get(project_name.MODEL_NAME, "") or "")   # task 0522: the model keeps its name
    before = {"objects": _names(bpy.data.objects), "meshes": _names(bpy.data.meshes),
              "collections": _names(bpy.data.collections)}
    build.ensure_bases(scene)
    clock = _Clock()
    # 1. the new revision first: when it cannot be read or built, nothing has changed yet
    try:
        # the new revision keeps the old one's part-ID scope (task 0056: the second copy of a STEP stays itself)
        from ..importer.runner import update_full
        pool = None if update_full() else build.mesh_pool(_model_objects_of(old_root, logic.Tree(scene)))
        from . import hidden_check, import_settings
        hidden_check.confirm(cache_dir)          # task 0341: parts hidden inside others (once per stored import)
        split = import_settings.split_for(cache_dir, import_settings.stored_dict(old_root),
                                          old_cache=str(old_root.get("fr_cache", "") or ""))
        prep = build.prepare(cache_dir, scope=build.uid_scope(old_root), taken=build.used_uids(but=old_root),
                             reuse=pool,
                             merge=import_settings.merge_for(cache_dir, import_settings.stored_dict(old_root)),
                             split=split)
        _keep_unread(scene, prep, old_root, answers)      # task 0983: what could not be read keeps its old shape
        read = prep
        if keeps_objects(prep, old_root):
            new_root = None                      # task 0345: the objects come once the old ones are paired
        else:                                    # every object new (as before 0345); in the scene once the old
            new_root = build.make_objects(prep, link=False)     # model is taken apart (0324)
            prep = None
    except Exception as exc:
        _remove_new(before)
        raise UpdateFailed(f"the new revision could not be built ({exc or type(exc).__name__}). "
                           "Nothing was changed") from exc
    clock.lap("build new" if new_root is not None else "meshes new")
    st = _State(old_root, new_root, before)
    st.prep = prep
    st.read = read
    st.clock = clock
    from . import import_settings                # task 0340: the old model's import settings, read while it is there
    st.import_old = import_settings.stored_dict(old_root)
    if st.import_old and split.get("names") is not None:       # task 0760: a part split by hand, renamed: its choice
        st.import_old = dict(st.import_old, split_names=dict(split["names"]))     # under the new name too
    st.cache_dir = cache_dir
    st.answers, st.ask = answers, []             # task 1000g
    from . import vessel_motion
    with vessel_motion.at_rest(scene):           # task 0085: joints are rebuilt from world places on a still sea
        try:
            out = _carry_over(context, st)
        except Exception as exc:
            if st.old_objs is None:            # past the point of no return (the old model is deleted)
                raise UpdateFailed(f"it failed after the old model was replaced ({exc or type(exc).__name__}). "
                                   "Check the model, or reopen the project without saving") from exc
            try:
                _roll_back(scene, st)
            except Exception as exc2:
                raise UpdateFailed(f"it failed ({exc or type(exc).__name__}) and could not be undone "
                                   f"({exc2 or type(exc2).__name__}). Reopen the project without saving") from exc
            raise UpdateFailed(f"it failed ({exc or type(exc).__name__}). The project is as it was before") from exc
    for n in vessel_motion.after_model_update(scene, st.mapping or {}):   # the new model moves with the vessel
        scene.fresing.report_notes.add().text = n
        out["notes"].append(n)
    if removed:                                  # task 0292: what Remove took out stays out
        from . import remove
        for n in remove.after_update(scene, removed, out.get("root")):
            scene.fresing.report_notes.add().text = n
            out["notes"].append(n)
    clock.lap("after")
    out["stages"] = clock.table()
    if out.get("root") is not None:
        out["root"]["fr_update_stats"] = json.dumps(out["stages"])
        project_name.after_update(own_name, out["root"])   # task 0522: "· updated 4 Dec" on its line in 1 Import
    from . import pattern                        # task 0798: the light copies show the new revision
    pattern.after_update(scene)
    title = scene.fresing.report_title
    from . import update_motion
    for name in followers:                       # task 0293: the copies of a whole model follow it
        other = bpy.data.objects.get(name)
        if other is None:
            continue
        label = other.get(build.PROP_NAME, other.name)
        keep = [(x.text, x.uid) for x in scene.fresing.report_new], [(x.text, x.uid) for x in scene.fresing.report_missing], \
            [(x.text, x.uid) for x in scene.fresing.report_notes]
        motion = update_motion.report(scene)
        own: list = []                           # task 0983: what the report says of this copy alone (its own
        try:                                     # joints, labels, welds that lost their part; parts only it had)
            update_model(context, other, cache_dir, copies=False, answers=answers)
            more_motion = update_motion.report(scene)
            motion["rows"] = update_motion.combine(motion["rows"], more_motion["rows"])
            motion["lanes"] += more_motion["lanes"]
            scene[update_motion.REPORT] = json.dumps(motion)
            n = f"The copy '{label}' was updated too"
            said = {text for text, _uid in keep[2]}
            own = [x.text for x in scene.fresing.report_notes if x.text not in said]
            for lines, was, word in ((scene.fresing.report_missing, keep[1], "missing"),
                                     (scene.fresing.report_new, keep[0], "new")):
                known = {(text, build.unscoped(uid)) for text, uid in was}
                more = [x.text for x in lines if (x.text, build.unscoped(x.uid)) not in known]
                if more:
                    own.append(f"{plural(len(more), 'part')} {word}: {_some(more)}")
        except UpdateFailed as exc:
            n = f"The copy '{label}' could not follow: {exc}"
        s = scene.fresing                        # the report stays the first model's, with a line per copy
        s.report_new.clear()
        s.report_missing.clear()
        s.report_notes.clear()
        for text, uid in keep[0]:
            line = s.report_new.add()
            line.text, line.uid = text, uid
        for text, uid in keep[1]:
            line = s.report_missing.add()
            line.text, line.uid = text, uid
        for text, uid in keep[2]:
            line = s.report_notes.add()
            line.text, line.uid = text, uid
        for n in [n] + [f"Copy '{label}': {line}" for line in own]:
            s.report_notes.add().text = n
            out["notes"].append(n)
        s.report_title = title
    return out


def _merge_report(old_recs, new_recs, new_parts, missing) -> tuple:
    """Task 0341: parts that went into a merged object (or came out of one) are neither missing nor new: one note
    each way instead. Returns (new parts, missing, notes)."""
    from . import merged
    from ..core.words import plural
    old_members = {build.unscoped(u) for r in old_recs if r.get("merged") for u in merged.member_uids(r["ob"])}
    new_members = {build.unscoped(u) for r in new_recs if r.get("merged") for u in merged.member_uids(r["ob"])}
    notes = []
    if new_members:
        before = len(missing)
        missing = [(name, uid) for name, uid in missing if build.unscoped(uid) not in new_members]
        n_obj = sum(1 for r in new_recs if r.get("merged"))
        if before != len(missing):
            notes.append(f"{plural(before - len(missing), 'part')} now inside {plural(n_obj, 'object')} (One object "
                         "per sub-assembly)")
    if old_members:
        before = len(new_parts)
        new_parts = [ob for ob in new_parts if build.unscoped(ob.get(build.PROP_UID, "")) not in old_members]
        if before != len(new_parts):
            notes.append(f"{plural(before - len(new_parts), 'part')} came out of the merged sub-assemblies: each is an "
                         "object of its own again")
    return new_parts, missing, notes


def _hangs_on_gone(scene, st, old_recs, pairs, deltas) -> None:
    """Task 1000g: right after the pairing, while the old model is whole: what is on the parts without a new one, for the
    report (``_lost_notes``), and where the joints' axes go when only the parts of an assembly moved."""
    from . import own_place, update_losses
    st.family = own_place.Family(old_recs)
    st.specs = _axes_along(st.specs, old_recs, pairs, st.family, st.old_root)
    if st.specs:
        from . import update_motion
        st.specs = update_motion.anchors(st.specs, old_recs, pairs, st.old_root)
    if st.motion:
        from . import update_motion
        st.motion = update_motion.assess(st.motion, old_recs, pairs, st.specs or [])
    did = {id(o) for o, _n in pairs}
    gone = [r for r in old_recs if id(r) not in did]
    if not gone:
        return
    obs = [r["ob"] for r in gone]
    st.lives = update_losses.with_living_parts(pairs, st.family)
    st.own = update_losses.own_work(scene, obs, moved={r["ob"].name for r in gone if r["uid"] in deltas})
    st.hanging = update_losses._hanging(scene, obs)


def _axes_along(specs, old_recs, pairs, fam, root):
    """Task 1000g: the joints' specs with their axes where the parts went, in two cases an axis used to stay behind:

    * it sits on an assembly (or the model) whose own place stayed while what is in it went the same way: the export wrote
      the move into the parts. Parts this joint does not move have to say so – a door that was moved in its cabinet is no
      reason to move the hinge;
    * the part it sits on is gone: the axis went with the parts it moves.

    A part only counts with its shape unchanged and its middle gone the same way as its origin: an origin put elsewhere in
    the CAD moves nothing."""
    if not specs:
        return specs
    new_of = {id(o): n for o, n in pairs}
    by_uid = {r["uid"]: r for r in old_recs}
    top = root.get(build.PROP_UID)
    here = root.matrix_world.copy()                       # the specs' places are the world's, the records' the model's own

    def off(a, b) -> float:
        return max(abs(x - y) for u, v in zip(a, b) for x, y in zip(u, v))

    def went(parts):
        """The one motion most of these parts – and every one still to be found – made, None: none, or not known."""
        way, n_same = None, 0
        for o in parts:
            n = new_of.get(id(o))
            if n is None or not o.get("shape") or n.get("shape") != o["shape"]:
                continue
            m = n["mat"] @ o["mat"].inverted_safe()
            if (m @ o["centre"] - n["centre"]).length > own_place_tol or (
                    (n["centre"] - o["centre"]).length <= own_place_tol and off(m, Matrix.Identity(4)) > 1e-5):
                return None                               # its origin moved in the CAD, the part did not (so)
            if way is not None and off(way, m) > 1e-4:
                return None
            way = way or m
            n_same += 1
        return way if 2 * n_same > len(parts) else None
    from . import own_place
    own_place_tol = own_place.TOL

    def below(uids) -> list:
        """The parts under these part IDs."""
        out: dict = {}
        for u in uids:
            r = by_uid.get(u)
            if r is not None:
                for p in ([r] if r["kind"] == "part" else fam.parts(r)[0]):
                    out[id(p)] = p
        return list(out.values())

    def moved_by(sp) -> list:
        """What the joint moves, with the joints that ride on it."""
        names, uids = {sp["name"]}, list(sp["members"])
        while True:
            more = [x for x in specs if x.get("base_joint") in names and x["name"] not in names]
            if not more:
                return below(uids)
            for x in more:
                names.add(x["name"])
                uids += x["members"]
    out = []
    for sp in specs:
        uid = sp.get("base") if not sp.get("base_joint") else None
        base = by_uid.get(uid) if uid else None
        if uid and (base is not None or uid == top):
            whole = base is None or uid == top
            nb = None if whole else new_of.get(id(base))
            mine = moved_by(sp)
            if nb is None and not whole:
                way = went(mine) if mine else None
                if way is not None and off(way, Matrix.Identity(4)) > 1e-5:
                    way = here @ way @ here.inverted_safe()
                    sp = dict(sp, world_was=sp["world"], world=build.mat_to_list(way @ build.list_to_mat(sp["world"])))
            elif whole or base["kind"] == "assembly":
                parts = fam.parts(None if whole else base)[0]
                its = {id(p) for p in mine}
                still = [p for p in parts if id(p) not in its]
                a = Matrix.Identity(4) if whole else base["mat"]
                b = Matrix.Identity(4) if whole else nb["mat"]
                own = b @ a.inverted_safe()
                way = went(still) if still else went(mine) if len(mine) >= 2 else None
                if way is not None and off(way, own) > 1e-4 and (not mine or went(mine) is not None and
                                                                 off(went(mine), way) <= 1e-4):
                    local = b.inverted_safe() @ way @ a @ build.list_to_mat(sp["base_local"])
                    sp = dict(sp, base_local_was=sp["base_local"], base_local=build.mat_to_list(local))
        out.append(sp)
    return out


def _lost_notes(scene, st, old_recs, matched_old, missing: set, replaced: bool, said: list) -> list[str]:
    """Task 1000g: what went with the parts nothing was found for and no other line of the report says – hidden parts that
    show again, groups picked by hand, painted faces, poses, steps without their part –, and what fitted two new parts
    equally well. Called with the new joints in place and the part IDs not yet changed over. ``said``: the other lines."""
    from . import update_losses
    gone = [r for r in old_recs if id(r) not in matched_old and (r["kind"] == "assembly" or r["uid"] in missing)]
    if not gone:
        return []
    here = {r["ob"].name for r in gone}
    work = update_losses.own_of(scene, [r["ob"] for r in gone], replaced, st.lives, st.own)
    away = {sp["name"] for sp in st.specs or ()} - {j.name for j in scene.fresing.joints}
    names = {r["uid"]: r["name"] for r in gone if r["uid"]}
    def told(words: str, name: str) -> bool:             # a module's own line names it already
        quoted = re.findall(r'"([^"]+)"', words)
        if quoted:                                       # (its name in quotes, in a line about the same kind of thing)
            kind = words.split()[0].lower()
            return any(kind in t.lower() and any(f"'{q}'" in t or f'"{q}"' in t for q in quoted) for t in said)
        keys = {"Painted faces": "painted", "Logos and stickers": "ecal", "Screens": "creen"}
        return any(name in t and keys.get(words, words) in t for t in said)
    out = update_losses.own_lines([(w, ob) for w, ob in work if w.startswith("Material group")
                                   or w not in ("Painted faces", "Logos and stickers", "Screens")
                                   or not told(w, update_losses._name(ob))])
    by: dict = {}
    for words, name in st.hanging:
        if name in here and not told(words, name):
            ob = bpy.data.objects.get(name)
            by.setdefault(words, []).append(name if ob is None else update_losses._name(ob))
    out += [f"{words}: was on {update_losses.some(ns)}" for words, ns in by.items()]
    out += update_losses.step_lines(scene, names, away)
    if st.ask:
        used = {ob.name for _w, ob in work}
        used |= {r["ob"].name for r in gone if r["uid"] in {u for sp in st.specs or () for u in sp["members"]}}
        used |= {r["ob"].name for r in gone if r["uid"] in {b.target_uid for a in scene.fresing.animations for b in a.blocks}}
        used |= {name for _w, name in st.hanging}
        fam = st.family
        for q in st.ask:
            if any(r["ob"].name in used for r in [q["old"], *fam.parts(q["old"])[0]]):
                news = [n["ob"].get(build.PROP_NAME, "") for n in q["new"]]
                fits = f"fits {_some(news)} equally well" if len(news) > 1 else f"may be {_some(news)}, but nothing says so"
                out.append(f"{q['old']['name']} {fits}: not guessed, its work was not carried over. Ctrl+Z, then Update to "
                           "new revision… asks you which one it is")
    return out


def _set_up_hooks():
    from . import cylinders, gcode, linkages, machining, waycover
    return cylinders, gcode, linkages, machining, waycover


def _take_apart(scene, root) -> tuple:
    """Everything that hangs on the parts of the model under ``root`` comes apart (parts back in the CAD
    tree); returns the specs (cylinders, mechanisms, joints, closed rings) to build it again."""
    cylinders, gcode, linkages, machining, _waycover = _set_up_hooks()
    from . import paths, section
    paths.before_model_update(scene, root)       # cables (task 0192): is it the same model that comes back?
    section.before_model_update(scene, root)     # cutaways (task 0086): their slide joints come off first
    machining.before_model_update(scene)         # milling (task 0027): the workpiece gets its CAD mesh back
    gcode.before_model_update(scene)             # CNC machine (task 0026): its marker and toolpath hang on parts
    from . import loops
    loop_specs = loops.before_model_update(scene, root)           # closed rings (task 0857f): before what they join
    # cylinders (task 0013) first: their pins hang on parts the joints move. Task 1000g: a project without any does not
    # go through its CAD pose for them (each time every part's place worked out twice)
    s = scene.fresing
    cyl_specs, mech_specs, specs = [], [], []
    if s.cylinders and s.joints and not s.mechanisms:
        # A crane's pins and joints come apart in the same CAD pose. Keep the
        # separate passes when mechanism links must come off between them.
        values = {j.name: joints.get_value(j) for j in s.joints}
        with joints.cad_pose(scene):
            cyl_specs = cylinders.dissolve_in_pose(scene, root)
            if cyl_specs:
                bpy.context.view_layer.update()  # detached parts now sit under their CAD parents
            specs = joints.dissolve_in_pose(scene, root, values)
        return cyl_specs, mech_specs, specs, loop_specs
    if len(s.cylinders):
        cyl_specs = cylinders.before_model_update(scene, root=root)
    if len(s.mechanisms):
        mech_specs = linkages.before_model_update(scene, root=root)   # mechanisms (task 0014): links back in place
    if len(s.joints):
        specs = joints.dissolve_all(scene, root=root)       # joints of other models stay
    else:
        bpy.context.view_layer.update()
    return cyl_specs, mech_specs, specs, loop_specs


def _put_together(scene, st, by_uid, mapping) -> list[str]:
    """Build joints, mechanisms and cylinders from the specs on the parts in ``by_uid``; the rest of the
    set-up follows. Returns notes for the report."""
    cylinders, gcode, linkages, machining, waycover = _set_up_hooks()
    notes = []
    if st.specs or len(scene.fresing.joints):            # (task 1000g: no CAD pose for a project without a joint)
        notes = joints.rebuild_from_specs(scene, st.specs or [], by_uid)
    notes += linkages.rebuild_from_specs(scene, st.mech_specs or [], by_uid)  # after the joints: their input joint
    notes += cylinders.rebuild_from_specs(scene, st.cyl_specs or [], by_uid, new_revision=True)  # after the joints: drive mode needs them
    from . import loops
    notes += loops.rebuild_from_specs(scene, st.loop_specs, by_uid, new_revision=True)     # closed rings (task 0857f)
    notes += machining.after_model_update(scene, mapping, by_uid)
    notes += gcode.after_model_update(scene, mapping, by_uid)
    notes += waycover.after_joints_rebuilt(scene, mapping, by_uid)           # way covers (task 0034, 0035)
    from . import trails
    notes += trails.after_model_update(scene, by_uid, mapping)               # trail lines (task 0073)
    from . import section
    notes += section.after_model_update(scene, by_uid, mapping)              # cutaways (task 0086)
    from . import flex
    notes += flex.after_model_update(scene, by_uid, mapping)                 # hoses and drag chains (task 0058)
    from . import spool
    notes += spool.after_model_update(scene, by_uid, mapping)                # drums and carousels (task 0080)
    from . import paths
    notes += paths.after_model_update(scene, by_uid, mapping)                # cables and paths (task 0078)
    from . import tracks
    notes += tracks.after_model_update(scene, by_uid, mapping)               # tracks and belts (task 0079)
    from . import weather_sky
    notes += weather_sky.after_model_update(scene, mapping, by_uid)          # work lights (task 0109)
    from . import lifting
    notes += lifting.after_model_update(scene, by_uid, mapping)              # lifting loads (task 0214)
    from . import vehicle_rig
    notes += vehicle_rig.after_model_update(scene, by_uid, mapping)          # vehicles on their wheels (task 0847a)
    from . import track_ride
    notes += track_ride.after_model_update(scene, by_uid, mapping)           # machines on track sets (task 0868a)
    from . import platforms
    notes += platforms.after_model_update(scene, by_uid, mapping)            # platforms on cylinders (task 0857e)
    from . import jets
    notes += jets.after_model_update(scene, by_uid, mapping)                 # nozzles (task 0898c)
    from . import swashplate
    notes += swashplate.after_model_update(scene, by_uid, mapping)           # swashplates (task 0857g)
    from . import maker_car_park
    notes += maker_car_park.after_model_update(scene, by_uid, mapping)       # bays on a part (task 0895c)
    return notes


def _roll_back(scene, st) -> None:
    """A step failed: take apart what was built on the new model, delete it, rebuild on the old model. Task 0345:
    the objects the update kept get back what it changed on them (``_Kept``); only the objects it made are deleted."""
    for sp in st.specs or []:                         # task 1000g: the axes where they were (``_axes_along``)
        sp.pop("anchor", None)
        sp.pop("axis_question", None)
        for k in ("world", "base_local"):
            if k + "_was" in sp:
                sp[k] = sp.pop(k + "_was")
    if st.rebuilding and st.new_root is not None:
        _take_apart(scene, st.new_root)
        _repoint(scene, {n.name: o for o, n in st.pairs if n is not o}, [])     # labels and sharp spots back
    if st.kept is not None:
        kept = {ob.as_pointer() for ob in st.kept.objects()}
        st.kept.shapes_back()                         # (before the new meshes go: theirs are among them)
        _remove_new(st.before, None, extra=st.created, spare=kept)
        st.kept.restore()
        if st.gone is not None:
            st.gone.put_back()
    else:
        _remove_new(st.before, st.new_root)
    _put_back(st.aside)
    bpy.context.view_layer.update()
    old = [ob for ob in st.old_objs]
    by_uid = joints.PartLookup()
    old_of: dict = {}                                 # one look-up, not a search per entry (task 0345's review)
    for x in old:
        old_of.setdefault(x.get(build.PROP_UID), x)
    for o_uid, n_uid in st.mapping.items():          # settings that already took the new part's ID
        if not str(n_uid).startswith("gone:"):
            ob = old_of.get(o_uid)
            if ob is not None:
                by_uid[n_uid] = ob
    for ob in old:
        by_uid[ob.get(build.PROP_UID)] = ob
    if any(x is not None for x in (st.specs, st.cyl_specs, st.mech_specs, st.loop_specs)):
        _put_together(scene, st, by_uid, {})
    if st.decals_moved:
        from . import decals
        decals.sync([ob for ob in old if ob.type == "MESH" and ob.get(build.PROP_KIND) == "part"])
    if st.screens_moved:
        from . import screens
        screens.sync([ob for ob in old if ob.type == "MESH" and ob.get(build.PROP_KIND) == "part"])
    if st.welds_undo is not None:
        st.welds_undo()
    from . import maker_car_park
    maker_car_park.put_back(scene)                   # task 0895c
    logic.rebuild_tree(scene)


def _repoint(scene, by_name: dict, notes: list[str]) -> None:
    """Labels and cameras' sharp spots on parts of the old model go to the matching new part (task 0052)."""
    from . import cameras, parts
    parts.repoint(scene, by_name, notes)             # task 0859a: library parts fixed to one of them
    for sc in bpy.data.scenes:
        for c in sc.fresing.callouts:
            part = c.part
            if part is None or part.name not in by_name:
                continue
            new = by_name[part.name]
            if new is not None:
                c.part = new
            else:
                c.part = None
                notes.append(f"Label '{c.text.strip() or 'Label'}': its part "
                             f"'{part.get(build.PROP_NAME, part.name)}' is not in the new model, so it is left out "
                             f"of renders. Pick its point again ({places.where('labels')})")
    for ob in bpy.data.objects:
        if not ob.get(cameras.PROP_FOCUS):
            continue
        for con in list(ob.constraints):
            if con.type != "CHILD_OF" or con.target is None or con.target.name not in by_name:
                continue
            new = by_name[con.target.name]
            if new is not None:
                con.target = new
            else:                                   # the spot stays where it is now
                world = ob.matrix_world.copy()
                part = con.target.get(build.PROP_NAME, con.target.name)
                ob.constraints.remove(con)
                ob.matrix_world = world
                if cameras.PROP_FOCUS_PART in ob:
                    del ob[cameras.PROP_FOCUS_PART]
                notes.append(f"Sharp spot '{ob.name}': its part '{part}' is not in the new model; the spot stays "
                             "where it was (pick it again in 5 Scene & Render > Camera)")


CHANGED = "changed:"          # a report note whose ``uid`` starts so holds the changed parts' IDs, one per line
SHOWN = 6                     # names in the changed-shape line before "… and N more" (as the New line)


def changed_parts(pairs) -> list[tuple[str, str]]:
    """Task 0390 (0380 row 13): the kept parts whose shape changed in the new revision – another number of triangles
    or another size (0.1 mm), or paired as changed by a group rule (task 0237, 0325). [(name, the new part's ID)],
    sorted by name."""
    out = []
    memo: dict = {}
    for o, n in pairs:
        if o["kind"] != "part" or "ob" not in n:
            continue
        if o.get("changed") or (o.get("shape") is not None and n.get("shape") is not None
                                and o["shape"] != n["shape"]) \
                or _other_points(o["ob"], n["ob"], memo, o.get("mesh")):
            ob = n["ob"]
            out.append((ob.get(build.PROP_NAME, ob.name), ob.get(build.PROP_UID, "")))
    out.sort(key=lambda t: (t[0].lower(), t[1]))
    return out


def _other_points(ob_old, ob_new, memo: dict, was=None) -> bool:
    """Same triangle count and size, yet another shape (a handrail's posts moved: 0380 row 13)? The meshes' points
    are compared as a set (rounded to 1 µm; the order of points may differ between two readings of the same part,
    and a colour change alone keeps them). A mesh the update kept from the old revision is the same object: no work."""
    a, b = was or ob_old.data, ob_new.data                # (``was``: the mesh a kept object had, task 1000g)
    if ob_old.type != "MESH" or ob_new.type != "MESH" or a is None or b is None or a == b:
        return False
    key = (a.as_pointer(), b.as_pointer())
    if key not in memo:
        memo[key] = len(a.vertices) != len(b.vertices) or not np.array_equal(_point_set(a), _point_set(b))
    return memo[key]


def _point_set(me) -> np.ndarray:
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = np.round(co.reshape(-1, 3).astype(np.float64) * 1e6).astype(np.int64)
    return co[np.lexsort(co.T[::-1])] if len(co) else co


def changed_line(names: list[str]) -> str:
    """"14 parts changed shape: SHEAVE, STIFFENER … and 8 more – their work is kept"."""
    return (f"{plural(len(names), 'part')} changed shape: {_some(names)} – "
            + ("its work is kept" if len(names) == 1 else "their work is kept"))


_SUFFIX = re.compile(r"\.\d{3,}$")                   # Blender's ".001" for a name already taken


def _wanted_names(pairs_ob, new_objs) -> list:
    """Task 0390 (0380 row 12): the new revision is built while the old model is still there, so Blender gives its
    objects ".001" names. Each new object should get the name its old part had (repeated bolts keep their own
    numbers); a new part the name it would have had alone (its CAD name). Worked out before the old model goes (its
    names are read here), taken by ``_take_names`` after. Returns [(new object, name)], the paired ones first."""
    out, seen = [], set()
    for ob_old, ob_new in sorted(pairs_ob, key=lambda p: build.logical_parent(p[1]) is not None):
        if ob_new.as_pointer() in seen:          # a made root paired twice (``_made_root``): the model root's name
            continue
        seen.add(ob_new.as_pointer())
        if ob_new.name != ob_old.name:
            out.append((ob_new, ob_old.name))
    for ob in new_objs:
        if ob.as_pointer() in seen or not _SUFFIX.search(ob.name):
            continue
        name = ob.get(build.PROP_NAME, "")
        if name and ob.name != name and _SUFFIX.sub("", ob.name) == name:
            out.append((ob, name))
    return out


def _take_names(wanted) -> int:
    """Give each new object its wanted name where no other object has it now. Everything the app keeps points at
    parts by ID or by the object itself (joints, looks, poses, saved scenes, welds), never by its name, so a rename
    loses nothing. Returns how many were renamed.

    Task 0428 (hunt 10 row 10): the names taken are one set made once – ``bpy.data.objects.get`` searches the list
    from the start, and once per name that grew with the square (11,000 names 7.9 s) – and ``ID.rename`` with mode
    NEVER measured ~40 % cheaper than ``ob.name =``. What is left is Blender's own: each rename walks its sorted list
    of objects from the end to the new name's place (stress model, 11,228 parts: 16.7 s -> 3.0 s in the real app on
    a web machine; only naming the objects right when they are built would save that)."""
    n = 0
    taken = set(bpy.data.objects.keys())
    for ob, name in wanted:
        was = ob.name
        if was == name or name in taken:
            continue
        ob.rename(name, mode="NEVER")
        taken.discard(was)
        taken.add(ob.name)
        n += ob.name == name
    return n


def _wanted_mesh_names(pairs_ob, before: set, was: dict) -> list:
    """[(new mesh, the name of the old mesh it replaces)] for changed parts (read while the old meshes are there).
    ``was``: {object pointer: the mesh it had} of the objects that stayed and got a new one (task 1000g)."""
    out, seen = [], set()
    for ob_old, ob_new in pairs_ob:
        a = was.get(ob_old.as_pointer(), ob_old.data) if ob_old.type == "MESH" else None
        b = ob_new.data if ob_new.type == "MESH" else None
        if a is None or b is None or a == b or b.name in before or b.as_pointer() in seen or a.library is not None:
            continue
        seen.add(b.as_pointer())
        out.append((b, a.name))
    return out


def _take_mesh_names(wanted, objs, before: set) -> int:
    """Task 0345 (0390's open point): a mesh made for a changed or new part while the old revision's mesh of that name
    was still there got a ".001" name; once that one is gone it takes the name of the mesh it replaces (``wanted``),
    else its plain name (and ``fr_mesh_of`` follows, so the next update finds it). Only meshes this update made.
    Returns how many were renamed."""
    meshes = {}
    taken = None
    n = 0
    for me, name in wanted:
        if not _alive(me) or me.name == name:
            continue
        if taken is None:
            taken = set(bpy.data.meshes.keys())
        if name in taken:
            continue
        was = me.name
        follow = me.get(build.MESH_OF) == was
        me.rename(name, mode="NEVER")
        if follow:
            me[build.MESH_OF] = me.name
        taken.discard(was)
        taken.add(me.name)
        n += 1
    for ob in objs:
        if not _alive(ob):
            continue
        me = ob.data if ob.type == "MESH" else None
        if me is not None and me.name not in before and _SUFFIX.search(me.name) and me.library is None \
                and _SUFFIX.sub("", me.name) == ob.get(build.PROP_NAME):    # never a CAD name's own ".000"
            meshes[me.as_pointer()] = me
    if not meshes:
        return n
    taken = set(bpy.data.meshes.keys()) if taken is None else taken
    for me in sorted(meshes.values(), key=lambda m: m.name):
        was = me.name
        name = _SUFFIX.sub("", was)
        if not name or name in taken:
            continue
        follow = me.get(build.MESH_OF) == was
        me.rename(name, mode="NEVER")
        if follow:
            me[build.MESH_OF] = me.name
        taken.discard(was)
        taken.add(me.name)
        n += me.name == name
    return n


def _carry_over(context, st) -> dict:
    scene = context.scene
    s = scene.fresing
    from . import animation, sequence
    sequence.end_preview(scene)          # parts an Assembly sequence preview moved are not free moves (0121)
    animation.clear_keys(scene)
    old_root, new_root = st.old_root, st.new_root
    lap = st.clock.lap
    lap("before")

    # 1. joints off (parts back in the CAD tree), remember free moves by part ID
    tree = logic.Tree(scene)
    old_objs = _model_objects_of(old_root, tree)
    st.old_objs = old_objs
    from . import update_motion
    st.motion = update_motion.inventory(scene)
    st.cyl_specs, st.mech_specs, st.specs, st.loop_specs = _take_apart(scene, old_root)
    old_set = {ob.name for ob in old_objs}
    deltas = {bpy.data.objects[n].get(build.PROP_UID): d for n, d in joints.free_moves(scene).items()
              if n in old_set}
    old_meshes = {ob.data for ob in old_objs if ob.type == "MESH" and ob.data is not None}
    old_collections = list(old_root.users_collection)
    root_basis, root_rest = old_root.matrix_basis.copy(), build.rest_basis(old_root)
    lap("take apart")
    old_recs = records(old_objs)
    lap("records")

    from . import copy as copy_mod
    root_was = old_root
    if st.prep is not None:
        # 2. task 0345: pair the new revision's nodes with the old objects first, then make objects only for the
        #    nodes no old object stays for (new and changed parts); the kept objects take the new IDs and places
        nodes, root_node = _node_obs(st.prep)
        new_recs = records(nodes)
        lap("records")
        pairs = match(old_recs, new_recs, answers=st.answers, ask=st.ask)
        pairs += _made_root(old_recs, root_node, pairs)
        from . import update_lanes
        st.lanes = update_lanes.offers(scene, pairs, new_recs)
        _hangs_on_gone(scene, st, old_recs, pairs, deltas)
        for o, n in pairs:                       # task 0983: could not be read: each keeps its very own old mesh
            if n["ob"].index in st.prep.unread and n["kind"] == "part" and o["ob"].type == "MESH":
                n["ob"].data, n["shape"], o["changed"] = o["ob"].data, o["shape"], False
        _same_meshes(pairs, st.prep, nodes)
        keep = _kept(pairs, old_root, root_node)
        reshaped = _reshaped(scene, pairs, keep)     # task 1000g
        keep.update(reshaped)
        st.kept = _Kept(keep.values(), old_root, reshaped.values())
        meshes_was = {ob.as_pointer(): me for ob, me, _slots in st.kept.shapes}
        for o, _n in pairs:
            o["mesh"] = meshes_was.get(o["ob"].as_pointer())
        if old_root in keep.values():
            root_was = _Was(old_root, st.kept.props_of(old_root))
        lap("match")
        kept_ids = {ob.as_pointer() for ob in keep.values()}
        st.gone = _Gone([ob for ob in old_objs if ob.as_pointer() not in kept_ids])
        new_root = build.make_objects(st.prep, collection=old_collections[0] if old_collections else None,
                                      keep={node.index: ob for node, ob in keep.items()})
        _give_meshes(reshaped)
        st.new_root = new_root
        real = st.prep.objects
        st.created = [ob for ob in real if ob is not None and ob.as_pointer() not in kept_ids]
        if new_root is not None and new_root.as_pointer() not in kept_ids and new_root not in st.created:
            st.created.append(new_root)
        for o, n in pairs:
            node = n["ob"]
            n["ob"] = new_root if node is root_node else real[node.index]
        for r in new_recs:
            if isinstance(r["ob"], _NodeOb):
                r["ob"] = new_root if r["ob"] is root_node else real[r["ob"].index]
        st.kept.show_moved()
        lap("build new")
    else:
        kept_ids = set()
        meshes_was = {}

    # 2. the new revision (built first, in update_model, outside the scene: taking the old model apart updates the
    #    scene again and again, and need not work out 10,000 new objects each time), placed where the old one was
    for col in new_root.users_collection:
        if col is not scene.collection and col.name not in scene.collection.children:
            scene.collection.children.link(col)
    new_root.matrix_basis = root_basis
    kept_root = copy_mod.carry_root(root_was, new_root)     # task 0293: a copy keeps its group and name
    build.set_mat(new_root, build.PROP_REST_BASIS, root_rest)
    tree = logic.Tree(scene)
    new_objs = _model_objects_of(new_root, tree)
    for ob in new_objs:
        ob.lock_location = ob.lock_rotation = ob.lock_scale = (True,) * 3
        if ob.get(build.PROP_KIND) == "assembly" and ob.as_pointer() not in kept_ids:
            ob[build.PROP_LOCKED] = True         # (a kept assembly keeps its own: step 4 reads it)

    lap("place new")
    # 3. match
    if st.prep is None:
        new_recs = records(new_objs)
        lap("records")
        pairs = match(old_recs, new_recs, answers=st.answers, ask=st.ask)
        pairs += _made_root(old_recs, new_root, pairs)
        from . import update_lanes
        st.lanes = update_lanes.offers(scene, pairs, new_recs)
        _hangs_on_gone(scene, st, old_recs, pairs, deltas)
    from . import own_place
    renamed = own_place.notes(pairs)                                            # tasks 0117, 1000g
    renamed += _group_notes(pairs, 0.005)                                       # task 0237
    mapping = {_uid_was(old_root, st): new_root.get(build.PROP_UID)}
    by_uid_new = joints.PartLookup({_uid_was(old_root, st): new_root})
    for r in old_recs:                       # parts that are gone: their IDs must not hit a new part
        mapping[r["uid"]] = "gone:" + r["uid"]
    for o, n in pairs:
        mapping[o["uid"]] = n["ob"].get(build.PROP_UID)
        by_uid_new[o["uid"]] = n["ob"]
    st.mapping = mapping
    lap("match")

    # 4. carry over per-part settings
    pairs_ob = [(o["ob"], n["ob"]) for o, n in pairs] + [(old_root, new_root)]
    uids_was = [o["uid"] for o, _n in pairs] + [_uid_was(old_root, st)]
    to_hide, to_exclude = [], []
    rids_carried = set()                        # task 0776: one old part's id goes to ONE new part (a split: the first)
    for (ob_old, ob_new), uid_was in zip(pairs_ob, uids_was):
        manual = ob_old.get("fr_group_manual")
        if manual:
            ob_new["fr_group_manual"] = manual
        rid = ob_old.get("fr_id")               # task 0776: a part's lasting id (review links) goes with its work
        if isinstance(rid, str) and rid and ob_new is not ob_old and rid not in rids_carried:
            ob_new["fr_id"] = rid
        if isinstance(rid, str) and rid:
            rids_carried.add(rid)
        if ob_old.get(build.PROP_EXCLUDED):
            to_exclude.append(ob_new)
        elif logic.is_hidden(ob_old):
            to_hide.append(ob_new)
        if ob_old.get(build.PROP_KIND) == "assembly" and not ob_old.get(build.PROP_LOCKED, True):
            logic.set_locked(ob_new, False, tree)
        if ob_old.get(build.BOUNDS_CAD):         # the model's size counts its CAD shape (a cable into the sea, a
            ob_new[build.BOUNDS_CAD] = True      # rider): lost, the sea and the cameras measured another model (0192)
        if "fr_tree_open" in ob_old:             # open/closed rows in 2 Structure
            ob_new["fr_tree_open"] = ob_old["fr_tree_open"]
        from . import condition                  # task 0921a: how worn it was chosen to be
        condition.carry_over(ob_old, ob_new)
        from . import ground_drag                # task 0797: how it stands on the ground goes along
        ground_drag.carry_over(ob_old, ob_new)
        from . import soil                       # task 0861b: what moves the ground still does
        soil.carry_over(scene, ob_old, ob_new)
        from . import drive                      # task 0846c: what drives along a path drives on in the new revision
        drive.carry_over(scene, ob_old, ob_new)
        from . import vehicle_combos             # task 0884c: … and stays coupled
        vehicle_combos.carry_over(scene, ob_old, ob_new)
        from . import moving_water               # task 0862b: what moves the water goes on moving it
        moving_water.carry_over(scene, ob_old, ob_new)
        from . import ground_cut                 # task 0869b
        ground_cut.carry_over(scene, ob_old, ob_new)
        from . import cable_lift                 # task 0870d: a rack, a crane, a cable on the rack
        cable_lift.carry_over(scene, ob_old, ob_new)
        if ob_new is not new_root:
            from . import place                  # task 0292: a placed part stays placed in the new revision
            place.carry_over(ob_old, ob_new, st.kept.cad_was(ob_new) if st.kept is not None else None)
        d = deltas.get(uid_was)
        if d is not None and ob_new is not new_root:
            ob_new.matrix_basis = build.rest_basis(ob_new) @ d
    if to_exclude:
        logic.exclude(to_exclude, True)
    logic.set_hidden_many(to_hide, True, tree)
    lap("settings")
    lost_faces = faces.carry_over([(o["ob"], n["ob"]) for o, n in pairs if o["kind"] == "part"])
    from . import bodies                         # task 0760: a part split into its bodies, or one part again
    splits = [(o["ob"], n["ob"]) for o, n in pairs if o.get("to_bodies")]
    joins = [(o["ob"], n["ob"]) for o, n in pairs if o.get("from_bodies")]
    from . import decals
    st.decals_moved = True
    decal_notes = decals.carry_over([(o["ob"], n["ob"]) for o, n in pairs if o["kind"] == "part"], old_objs)
    if splits or joins:                          # their decals are handed on below (bodies.carry_over), not gone
        decal_notes = bodies.not_gone(decal_notes, splits, joins)
    from . import screens                        # task 0579b1: screens find their faces again, as decals do
    st.screens_moved = True
    decal_notes = decal_notes + screens.carry_over([(o["ob"], n["ob"]) for o, n in pairs if o["kind"] == "part"],
                                                   old_objs)
    from . import welds                          # task 0319: welds find their faces again on the new parts
    weld_notes, st.welds_undo = welds.carry_over(scene, [(o["ob"], n["ob"]) for o, n in pairs if o["kind"] == "part"])
    from . import weld_cad                       # task 0323: welds from the CAD file follow the new model's beads
    from . import import_settings
    weld_bodies = [n["ob"] for o, n in pairs if o["kind"] == "part" and (o["ob"].get(weld_cad.SOURCE)
                                                                        or o["ob"].get(import_settings.WELD_OFF))]
    if import_settings.update_welds_on(getattr(st, "import_old", None), getattr(st, "cache_dir", "")):
        cad_notes, cad_undo = weld_cad.carry_over(scene, [(o["ob"], n["ob"]) for o, n in pairs
                                                          if o["kind"] == "part"], new_root)
    else:                                        # task 0340: Welds off – the weld bodies are left out after the sort,
        cad_notes, cad_undo = [], None           # and the old model's welds from the CAD file go
        gone = import_settings.drop_cad_welds(scene, [o["ob"] for o, _n in pairs if o["kind"] == "part"])
        if gone:
            cad_notes = [f"Welds off: {plural(gone, 'weld')} from the CAD file removed"]
    weld_notes = list(weld_notes) + cad_notes
    st.welds_undo = _both(st.welds_undo, cad_undo)
    body_notes = bodies.carry_over(scene, splits, joins) if splits or joins else []
    changed = changed_parts(pairs)               # task 0390: read while the old meshes are still there
    lap("faces, decals, welds")

    matched_new = {id(n) for _o, n in pairs}
    matched_old = {id(o) for o, _n in pairs}
    new_parts = [r["ob"] for r in new_recs if id(r) not in matched_new and r["kind"] == "part"]
    missing = [(r["ob"].get(build.PROP_NAME, r["ob"].name), r["uid"] or "")
               for r in old_recs if id(r) not in matched_old and r["kind"] == "part"]
    unread, unread_kept, unread_notes = _unread_report(st.read, pairs, new_recs)      # task 0983
    new_parts = [ob for ob in new_parts if ob.get(build.PROP_UID) not in unread]
    new_parts, missing, merge_notes = _merge_report(old_recs, new_recs, new_parts, missing)   # task 0341
    if splits or joins:                          # task 0760: the bodies of a split are not new, nor missing back
        btree = logic.Tree(scene)
        came = {ob.as_pointer() for _o, n in splits for ob in bodies.body_parts(n, btree)}
        new_parts = [ob for ob in new_parts if ob.as_pointer() not in came]
        went = {ob.get(build.PROP_UID) for o, _n in joins for ob in bodies.old_body_parts(o)}
        missing = [(name, uid) for name, uid in missing if uid not in went]

    # 5. joints, mechanisms, cylinders and the rest of the set-up on the new model (the old one is still
    #    there: when this fails, it gets its set-up back)
    st.rebuilding = True
    if st.prep is None:                          # (kept objects stay in their collections, task 0345)
        st.aside = _set_aside(scene, old_collections, old_set)
    bpy.context.view_layer.update()
    lap("set aside")
    notes = _put_together(scene, st, by_uid_new, mapping)
    lap("joints and set-up")
    lost_notes = _lost_notes(scene, st, old_recs, matched_old, {uid for _n, uid in missing}, bool(new_parts),
                             notes + decal_notes + weld_notes + body_notes + renamed)
    st.pairs = pairs_ob
    _repoint(scene, {o.name: n for o, n in pairs_ob}, notes)
    from . import pattern                        # task 0798: a sub-assembly or part is the original of a pattern
    if len(pattern.patterns(scene)):
        for o, n in pairs_ob:
            if o is not n:
                pattern.repoint(o, n)
    from . import paths
    paths.remap_routes(scene, mapping)
    states.remap_uids(scene, mapping)
    lap("repoint")

    # 6. the old model goes (from here on there is no way back)
    st.old_objs = None
    matched = {o.name for o, _n in pairs_ob}
    _repoint(scene, {o.name: None for o in old_objs if o.name not in matched}, notes)   # their part is gone
    old_name = old_collections[0].name if old_collections else None
    wanted = _wanted_names(pairs_ob, new_objs)
    wanted_meshes = _wanted_mesh_names(pairs_ob, st.before["meshes"], meshes_was)
    gone = [ob for ob in old_objs if ob.as_pointer() not in kept_ids]   # task 0345: only what is not kept
    if gone:
        bpy.data.batch_remove(gone)
    gone_meshes = [me for me in old_meshes if me.users == 0]
    if gone_meshes:
        bpy.data.batch_remove(gone_meshes)       # one by one was quadratic (0131 row 15)
    from . import hover, mesh_import
    mesh_import.release_materials()              # the old revision's file materials (0131 row 4)
    hover.clear()                                # its meshes' names may come back on new meshes (0131 row 16c)
    aside, st.aside = st.aside, []
    for col in old_collections:
        if len(col.objects) == 0 and len(col.children) == 0:
            bpy.data.collections.remove(col)
    _put_back([(c, p) for c, p in aside if _alive(c)])       # not emptied (a child collection): back in place
    if old_name and new_root.users_collection and old_name not in bpy.data.collections:
        new_root.users_collection[0].name = old_name
    _take_names(wanted)                          # task 0390 (0380 row 12): no ".001" names after an update
    _take_mesh_names(wanted_meshes, new_objs, st.before["meshes"])            # task 0345: meshes too
    copy_mod.after_root(new_root, kept_root)
    bpy.context.view_layer.update()
    lap("remove old")
    new_colours, picks = import_settings.carry(new_root, getattr(st, "import_old", None),
                                                     getattr(st, "cache_dir", ""))     # task 0340: before the sort
    logic.apply_rules(scene)
    import_settings.apply_picks(scene, new_root, picks)
    mesh_import.release_materials()              # task 1000g: an object that kept its place showed the old one until now
    from . import condition                      # tasks 0807b, 0921a: a worn machine stays worn, its new parts too
    condition.follow(scene, new_root)
    welds_left = 0
    if import_settings.settings(new_root) is not None and not import_settings.welds_on(new_root):
        welds_left = import_settings.leave_out_welds(scene, new_root,          # (renamed since: no ".001")
                                                     include=[o.name for o in weld_bodies])
    elif not (getattr(st, "import_old", None) or {}).get("welds", True):     # task 0340: Welds on again
        import_settings.welds_back(scene, new_root, [o.name for o in weld_bodies])
    lap("sort")
    logic.rebuild_tree(scene)
    lap("structure list")
    logic.update_bounds(scene)
    from . import section
    section.sync(scene)                          # cutaways (task 0086): groups are known only now
    from . import world
    world.apply(scene, s)
    lap("bounds, surroundings")

    # 7. report
    s.report_new.clear()
    s.report_missing.clear()
    s.report_notes.clear()
    # task 0342: parts the import settings leave out are listed as left out, not missing
    left_total = import_settings.report_left_out(scene, getattr(st, "cache_dir", ""), "", welds_left)
    try:
        from ..core import import_options
        gone = import_options.left_out_uids(import_settings.tree_of(getattr(st, "cache_dir", "")))
    except (OSError, ValueError):
        gone = set()
    if gone:
        missing = [(name, uid) for name, uid in missing if build.unscoped(uid) not in gone]
    for ob in new_parts:
        line = s.report_new.add()
        line.text, line.uid = ob.get(build.PROP_NAME, ob.name), ob.get(build.PROP_UID, "")
    for name, uid in missing:
        line = s.report_missing.add()
        line.text, line.uid = name, uid
    for n in unread_notes:                       # task 0983: first, it is what was not done
        s.report_notes.add().text = n
    for n in notes:
        s.report_notes.add().text = n
    for n in lost_notes:                         # task 1000g
        s.report_notes.add().text = n
    for n in renamed:
        s.report_notes.add().text = n
    for name in lost_faces:
        s.report_notes.add().text = f"{name}: its faces changed, the faces painted on it are gone (paint them again)"
    for n in decal_notes:
        s.report_notes.add().text = n
    for n in weld_notes:
        s.report_notes.add().text = n
    for n in merge_notes:                        # task 0341
        s.report_notes.add().text = n
    for n in body_notes:                         # task 0760
        s.report_notes.add().text = n
    finish = getattr(import_settings.settings(new_root), "finish", "PAINT")
    for n in import_settings.colour_notes(new_colours, finish):      # task 0340: colours this revision brings
        s.report_notes.add().text = n
    if changed:                                  # task 0390 (0380 row 13): what changed shape, by name
        line = s.report_notes.add()
        line.text = changed_line([name for name, _uid in changed])
        line.uid = CHANGED + "\n".join(uid for _name, uid in changed)
    kept = sum(1 for o, _n in pairs if o["kind"] == "part") - unread_kept
    no_faces = min(left_total, import_settings.LAST_NO_FACES[0]) if left_total else 0      # task 0759
    s.report_title = f"Model updated: {plural(kept, 'part')} kept, {len(new_parts)} new, {len(missing)} missing" + (
        f", {len(unread)} could not be read" if unread else "") + (
        f", {left_total - no_faces} left out by the import settings" if left_total > no_faces else "") + (
        f", {no_faces} without faces left out" if no_faces else "")
    update_motion.finish(scene, st.motion, notes, s.report_title, st.lanes)
    return {"kept": kept, "left_out": left_total, "new": len(new_parts), "missing": len(missing),
            "changed": len(changed), "unread": len(unread), "notes": unread_notes + notes, "root": new_root}
