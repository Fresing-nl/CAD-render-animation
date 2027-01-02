"""Use this set-up on… (task 0769, 0757 gap 5): one sub-assembly set up by hand, its set-up put onto the identical
sub-assemblies already in the CAD (a ship with four of the same winch, six of the same deck roller).

**Which are the same** (``find``): a sub-assembly (or a part) with the same parts – the same shapes, as many of each –
each in the same place inside it, wherever it stands and however it is turned. Shapes are compared by their mesh
(as many points and faces, and the same points to 0.1 mm in the part's own coordinates – a mirrored part is not the
same, task 0835c), places by the CAD matrices from its top down (0.5 mm, 0.06°), so a joint moved, a
free move or a model turned changes nothing. A sub-assembly of the same name that differs is listed as **not the same**
with the part that differs named – nothing is guessed. One whose parts already have a joint, cylinder,
mechanism, hose, cable, drum, way cover or track is listed as **already set up** and left alone.

**What goes on** (``apply``, one undo step – the operator's): the source's joints (also a cable's roller or sheave
joint: a joint of its own on the target), cylinders, mechanisms, way covers, hoses and drag chains, and the cables read
from CAD with their drums (read again on the target's own parts) – made by the code a model update uses, with every
part mapped to its twin. Each sits where it sits on the source, carried by the target's own parts. Rules for what
reaches outside the source:

* a joint that also moves parts outside the source, or a cylinder / hose with an end outside: not put on (said);
* a joint coupled to a joint outside (a roller that turns with the cable): the target's follows the same joint;
* a joint that sits on something outside: on the target it sits on the same thing – or, when that is a sub-assembly
  above the source, on the one as far above the target; one riding on a joint outside sits on its CAD parent (said);
* labels, logos and welds stay on the source (they are looks, not the set-up).

**Names**: a name that holds the source's name gets the target's ("WINCH 1 drum" → "WINCH 2 drum"), any other gets the
target's in brackets ("Drum (WINCH 2)"). When the names do not tell them apart (a supplier's copies all called "PART",
task 0787) each is named by its place instead, as 0767 names a camera ("Camera 2 – BASE"): "Roller – left, row 2,
no. 3" (``places``). The place is read in the model's own coordinates (its top, Z up): the copies run along the model's
X or Y, whichever they spread over more, numbered from the model's origin outwards ("no. 1" nearest); copies on both
sides of that line are "left" / "right" (looking outwards); several rows on one side are "row 1" (nearest the line),
"row 2" … Only the words that are needed are used ("no. 3" when there is one row on one side).

**Which way** (task 0835c, ``ways`` + ``core/same_way.py``): a joint that follows a joint outside is carried along with
the target, axis and all – so its ratio keeps its sign when the target's placement leaves the leader's movement as it
is, and changes it when the placement turns that movement round (a roller turned half round under a cable; not the jaw
opposite in a chuck, nor the same roller upside down over the cable). A round roller also shows on which side of it the
leader runs; a cable's direction is read where it passes. When the sign changes, the lowest and highest limit swap round
the value the joint has with the leader at 0, also those of joints that follow it, and a table is turned over. What
cannot be known is asked in the window (``asked``, ``other_way``) and named by a script's ``apply``.

**Ratios** (task 0787): a joint that follows a TURNING joint outside (a support roller under a carousel) gets the
ratio its own place needs: the turning part's surface moves at the leader's angle times the radius where the roller
touches it, so the source's ratio gives that radius (ratio x the roller's own radius, read from its mesh) and a twin
further out or in gets it moved by as much as its roller's centre is – in proportion when the roller runs on its middle,
also one with a flange larger than its tread. The source's ratio is kept where the radius is the same, and for a leader
that slides (a cable's speed: the same roller, the same ratio; one standing askew to it: only the speed square to its
axis). A twin whose ratio cannot be worked out – beyond the turning part, a friction wheel nearer its axis (inside a
ring?) – keeps the source's and is named in the result ("check it").
The results are ordinary joints on the target's part IDs: a model update keeps
them as it keeps a hand set-up.
"""

from __future__ import annotations

import math
import time
from collections import Counter

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import same_way as SW
from ..core.words import plural
from . import build, joints, logic, own_chain

PLACE_TOL = 0.0005                    # m: a part's place inside the sub-assembly
TURN_TOL = 1e-3                       # largest difference of a rotation matrix's entries (~0.06°)
SHAPE_MM = 0.1                        # mm: a shape's size is compared to this
LAST: dict = {}                       # the last find / apply (tests, the PC check, the window)


# ---------------------------------------------------------------------------------------------------------------------
# which are the same
# ---------------------------------------------------------------------------------------------------------------------

def label(ob) -> str:
    """How 2 Structure names it: the occurrence name from the CAD file, else its name."""
    if ob is None:
        return ""
    return str(ob.get(build.PROP_INSTANCE) or ob.get(build.PROP_NAME) or ob.name)


def _points(me) -> np.ndarray:
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


class Shapes(dict):
    """The shapes met in one look: {mesh name: its key}. Two meshes get the same key when they have as many points and
    faces and the same points (0.1 mm, in the part's own coordinates, in any order) – task 0835c: a mirrored part has
    the same counts and the same size, but not the same points."""

    def __init__(self):
        super().__init__()
        self.kinds: dict = {}             # (points, faces) -> [boxes (k, 6), [points of the first mesh of each kind]]

    def key(self, me):
        got = self.get(me.name)
        if got is None:
            got = self[me.name] = self._look(me)
        return got

    def _look(self, me):
        base = ("mesh", len(me.vertices), len(me.polygons))
        if not base[1]:
            return base + (0,)
        co = _points(me)
        box = np.concatenate([co.min(axis=0), co.max(axis=0)])
        kinds = self.kinds.setdefault(base, [np.empty((0, 6), dtype=np.float32), []])
        tol = SHAPE_MM * 0.001
        for i in np.flatnonzero((np.abs(kinds[0] - box) <= tol).all(axis=1)):
            if SW.same_points(kinds[1][i], co, tol):
                return base + (int(i),)
        kinds[0] = np.vstack([kinds[0], box])
        kinds[1].append(co)
        return base + (len(kinds[1]) - 1,)


def _mesh_key(ob, memo: Shapes):
    """A part's shape – one look per mesh."""
    me = ob.data if ob.type == "MESH" else None
    return ("empty",) if me is None else memo.key(me)


def _other_shape(part, others, keys: dict, wanted) -> str:
    """How ``part`` of the source differs from what stands for it among ``others`` (the candidate's objects none of the
    source has a twin of): "is mirrored", "is drawn elsewhere", or another shape."""
    word = "has another shape or size there"
    if part is None or part.type != "MESH":
        return word
    a, tol = _points(part.data), SHAPE_MM * 0.001
    for o in others:
        if o.type != "MESH" or keys[o.name] in wanted or keys[o.name][:3] != keys[part.name][:3]:
            continue
        b = _points(o.data)
        if not len(a) or np.abs((a.max(axis=0) - a.min(axis=0)) - (b.max(axis=0) - b.min(axis=0))).max() > tol:
            continue
        if SW.is_mirror(a, b, tol):
            return "is mirrored there"
        if SW.same_points(a - a.min(axis=0), b - b.min(axis=0), tol):
            word = "is drawn at another place there"
    return word


def _key(ob, counts: dict, memo: dict):
    if ob.get(build.PROP_KIND) == "part":
        return _mesh_key(ob, memo)
    return ("asm", counts.get(ob.name, 0))


def _part_counts(scene, tree) -> dict:
    """{object name: parts at and below it} for every model object (one pass over the tree)."""
    counts: dict = {}

    def count(ob) -> int:
        got = counts.get(ob.name)
        if got is not None:
            return got
        n = 1 if ob.get(build.PROP_KIND) == "part" else 0
        stack, order = [ob], []
        while stack:                       # (no recursion: deep trees)
            o = stack.pop()
            order.append(o)
            stack.extend(c for c in tree.children(o) if c.name not in counts)
        for o in reversed(order):
            if o.name in counts:
                continue
            counts[o.name] = (1 if o.get(build.PROP_KIND) == "part" else 0) + sum(
                counts.get(c.name, 0) for c in tree.children(o) if c.get(build.PROP_KIND) in build.MODEL_KINDS)
        return counts.get(ob.name, n)
    for r in build.model_roots(scene):
        count(r)
    return counts


def _subtree(top, tree) -> list:
    return [o for o in [top] + tree.descendants(top) if o.get(build.PROP_KIND) in build.MODEL_KINDS]


def _rels(top, objs) -> dict:
    """{object name: its CAD matrix in the top's coordinates} (the CAD matrices from the top down)."""
    out = {top.name: Matrix.Identity(4)}
    names = {o.name for o in objs}

    def rel(o):
        got = out.get(o.name)
        if got is not None:
            return got
        p = build.logical_parent(o)
        m = (rel(p) if p is not None and p.name in names else Matrix.Identity(4)) @ build.cad_basis(o)
        out[o.name] = m
        return m
    for o in objs:
        rel(o)
    return out


def _handed(ob, memo: dict) -> int:
    """1, or -1 when the CAD matrices down to ``ob`` mirror it."""
    got = memo.get(ob.name)
    if got is None:
        p = build.logical_parent(ob)
        own = ob.matrix_basis if p is None else build.cad_basis(ob)
        got = memo[ob.name] = (-1 if own.to_3x3().determinant() < 0.0 else 1) * (1 if p is None else _handed(p, memo))
    return got


def _pair(src_objs, src_rel, tgt_objs, tgt_rel, keys: dict):
    """{source name: target object} pairing every object of the source with its twin (same shape, same place), or
    (None, the source object that has no twin)."""
    pool: dict = {}
    for o in tgt_objs:
        pool.setdefault(keys[o.name], []).append(o)
    out = {}
    for o in src_objs:
        cands = pool.get(keys[o.name]) or []
        a = src_rel[o.name]
        best, best_d = None, None
        for c in cands:
            b = tgt_rel[c.name]
            d = (a.translation - b.translation).length
            if d > PLACE_TOL:
                continue
            turn = max(abs(a[r][k] - b[r][k]) for r in range(3) for k in range(3))
            if turn > TURN_TOL:
                continue
            if best is None or d < best_d:
                best, best_d = c, d
        if best is None:
            return None, o
        cands.remove(best)
        out[o.name] = best
    return out, None


def _moved(scene) -> dict:
    """{object name: what already moves or bends it} – joints' members, cylinders' parts, mechanisms' links; since task
    0835c also hoses and drag chains, cables with their drums, a way cover's carriage and tracks (a second set-up made
    two hoses on one part)."""
    from . import cylinders, linkages
    s = scene.fresing
    out = {}
    for j in s.joints:
        if joints.is_valid(j):
            for o in joints.members(j):
                out.setdefault(o.name, f"joint '{j.name}'")
    for c in s.cylinders:
        if cylinders.is_valid(c):
            for o in cylinders.barrel_objs(c) + cylinders.rod_objs(c) + cylinders.stage_objs(c):
                out.setdefault(o.name, f"cylinder '{c.name}'")
    for m in s.mechanisms:
        if linkages.is_valid(m):
            for o in linkages.all_link_objs(m):
                out.setdefault(o.name, f"mechanism '{m.name}'")
    for it in s.flex:
        word = "drag chain" if it.kind == "CHAIN" else "hose"
        for o in [it.part] + [r.obj for r in it.links]:
            if o is not None:
                out.setdefault(o.name, f"{word} '{it.name}'")
    for w in s.waycovers:
        for r in (r for sec in w.sections if sec.carriage for r in sec.parts):
            if r.obj is not None:
                out.setdefault(r.obj.name, f"way cover '{w.name}'")
    uids = {}
    for it in s.cables:
        uids.setdefault(it.part_uid, f"cable '{it.name}'")
    for it in s.spools:
        for u in (it.part_uid, it.coil_uid):
            uids.setdefault(u, f"drum '{it.name}'")
    for it in s.tracks:
        for u in [it.chain_uid] + it.rider_uids.split("\n"):
            uids.setdefault(u, f"track '{it.name}'")
    uids.pop("", None)
    if uids:
        for o in scene.objects:
            u = o.get(build.PROP_UID)
            if u in uids:
                out.setdefault(o.name, uids[u])
    return out


def find(scene, source) -> dict:
    """The sub-assemblies (or parts) the same as ``source``: {"source", "label", "same": [{"name", "label", "map":
    {source object name: target object name}}], "not_same": [(label, why)], "busy": [(label, why)], "seconds"}."""
    t0 = time.perf_counter()
    tree = logic.cached_tree(scene)
    out = {"source": source.name, "label": label(source), "same": [], "not_same": [], "busy": [], "seconds": 0.0}
    kind = source.get(build.PROP_KIND)
    if kind not in build.MODEL_KINDS or build.logical_parent(source) is None:
        out["why"] = "Pick a sub-assembly or a part inside a model (not the whole model)"
        return out
    memo = Shapes()
    src_objs = _subtree(source, tree)
    src_names = {o.name for o in src_objs}
    above, p = set(), build.logical_parent(source)
    while p is not None:
        above.add(p.name)
        p = build.logical_parent(p)
    if kind == "part":
        counts = {}
        want = _mesh_key(source, memo)
        n_src = 1
        cands = [o for o in scene.objects if o.get(build.PROP_KIND) == "part" and o.name != source.name
                 and o.type == "MESH" and o.data is not None and len(o.data.vertices) == want[1]]
        cands = [o for o in cands if _mesh_key(o, memo) == want or o.get(build.PROP_NAME) == source.get(build.PROP_NAME)]
    else:
        counts = _part_counts(scene, tree)
        n_src = counts.get(source.name, 0)
        name = source.get(build.PROP_NAME)
        cands = [o for o in scene.objects if o.get(build.PROP_KIND) == "assembly" and o.name not in src_names
                 and o.name not in above and (counts.get(o.name) == n_src or o.get(build.PROP_NAME) == name)
                 and build.logical_parent(o) is not None]
    keys = {o.name: _key(o, counts, memo) for o in src_objs}
    want_bag = Counter(keys[o.name] for o in src_objs if o is not source)
    src_rel = _rels(source, src_objs)
    same_name = source.get(build.PROP_NAME)
    hands: dict = {}
    matched = []
    for c in cands:
        named = c.get(build.PROP_NAME) == same_name
        if c.name in src_names or c.name in above:
            continue
        if kind == "assembly" and counts.get(c.name) != n_src:
            if named:
                out["not_same"].append((label(c), f"{plural(counts.get(c.name, 0), 'part')} – "
                                                  f"{label(source)} has {n_src}"))
            continue
        objs = _subtree(c, tree)
        for o in objs:
            keys[o.name] = _key(o, counts, memo)
        bag = Counter(keys[o.name] for o in objs if o is not c)
        if keys[c.name] != keys[source.name] or bag != want_bag:
            miss = next((o for o in (src_objs if kind == "assembly" else ())
                         if o is not source and bag[keys[o.name]] < want_bag[keys[o.name]]), None)
            how = _other_shape(miss if miss is not None else source, objs, keys, want_bag)
            if named or how == "is mirrored there":       # (a mirrored one is named whatever it is called: task 0835c)
                out["not_same"].append((label(c), f"'{label(miss)}' {how}" if miss is not None else
                                        "it is mirrored" if how == "is mirrored there" else "another shape or size"))
            continue
        if _handed(c, hands) != _handed(source, hands):
            out["not_same"].append((label(c), "it is mirrored"))
            continue
        pairs, odd = _pair([o for o in src_objs if o is not source], src_rel, [o for o in objs if o is not c],
                           _rels(c, objs), keys)
        if pairs is None:
            if named or kind == "part":
                out["not_same"].append((label(c), f"'{label(odd)}' sits elsewhere in it"))
            continue
        pairs[source.name] = c
        matched.append((c, pairs))
    # a wrapper round a twin holds the same parts: keep the one that is built as the source is
    names = {c.name for c, _p in matched}
    drop = set()
    for c, _p in matched:
        q = build.logical_parent(c)
        while q is not None:
            if q.name in names:
                inner_ok = len(tree.children(c)) == len(tree.children(source))
                drop.add(q.name if inner_ok else c.name)
            q = build.logical_parent(q)
    moved = _moved(scene)
    for c, pairs in matched:
        if c.name in drop:
            continue
        busy = next((moved[t.name] for t in pairs.values() if t.name in moved), "")
        if busy:
            out["busy"].append((label(c), f"{busy} is on it already"))
            continue
        out["same"].append({"name": c.name, "label": label(c), "map": {a: b.name for a, b in pairs.items()}})
    out["same"].sort(key=lambda d: d["label"])
    labels = [out["label"]] + [d["label"] for d in out["same"]]
    if len(set(labels)) < len(labels):
        tops = [source] + [bpy.data.objects[d["name"]] for d in out["same"]]
        where = places(tops)
        out["source_place"] = where.get(source.name, "")
        for d in out["same"]:
            d["place"] = where.get(d["name"], "")
        out["same"].sort(key=lambda d: _place_order(where, d["name"]))
    out["seconds"] = round(time.perf_counter() - t0, 3)
    LAST.clear()
    LAST.update(find=out)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# names by place (task 0787)
# ---------------------------------------------------------------------------------------------------------------------

ROW_GAP = 0.25                        # m: copies further apart than this across the run stand in another row
SIDE_TOL = 0.05                       # m: a copy this near the model's line stands on neither side
_ORDER: dict = {}                     # {object name: sort key} of the last ``places``


def _root_of(ob):
    while build.logical_parent(ob) is not None:
        ob = build.logical_parent(ob)
    return ob


def _cad_place(ob, root) -> Vector:
    """Where ``ob``'s CAD origin stands in ``root``'s coordinates (the CAD matrices from the root down)."""
    m = Matrix.Identity(4)
    o = ob
    while o is not None and o is not root:
        m = build.cad_basis(o) @ m
        o = build.logical_parent(o)
    return m.translation.copy()


def places(tops) -> dict:
    """{object name: its place in words} for sub-assemblies (or parts) that are the same – see the module's text."""
    _ORDER.clear()
    if not tops:
        return {}
    root = _root_of(tops[0])
    pts = {o.name: _cad_place(o, root) for o in tops}
    xs = [p.x for p in pts.values()]
    ys = [p.y for p in pts.values()]
    along = 0 if (max(xs) - min(xs)) >= (max(ys) - min(ys)) else 1
    across = 1 - along
    mean = sum(p[along] for p in pts.values()) / len(pts)
    d = 1.0 if mean >= 0.0 else -1.0                  # outwards from the model's origin
    left_sign = d if along == 0 else -d               # Z x (outwards): +Y looking along +X, -X looking along +Y
    side = {}
    for n, p in pts.items():
        c = p[across] * left_sign
        side[n] = "left" if c > SIDE_TOL else ("right" if c < -SIDE_TOL else "")
    two_sides = len({v for v in side.values() if v}) == 2
    out = {}
    groups: dict = {}
    for n in pts:
        groups.setdefault(side[n] if two_sides else "", []).append(n)
    for g, names in groups.items():
        # rows: the copies' distances from the line, cut where they jump by more than ROW_GAP (nearest = row 1)
        names.sort(key=lambda n: abs(pts[n][across]))
        rows, last = [], None
        for n in names:
            a = abs(pts[n][across])
            if last is None or a - last > ROW_GAP:
                rows.append([])
            rows[-1].append(n)
            last = a
        for ri, row in enumerate(rows, 1):
            row.sort(key=lambda n: pts[n][along] * d)
            for k, n in enumerate(row, 1):
                words = ([g] if two_sides and g else []) + ([f"row {ri}"] if len(rows) > 1 else []) + [f"no. {k}"]
                out[n] = ", ".join(words)
                _ORDER[n] = ({"left": 0, "": 1, "right": 2}[g], ri, k)
    return out


def _place_order(where: dict, name: str):
    return _ORDER.get(name, (9, 0, 0))


# ---------------------------------------------------------------------------------------------------------------------
# putting it on
# ---------------------------------------------------------------------------------------------------------------------

def namer(src_label: str, tgt_label: str, place: str = ""):
    """The name of a joint (cylinder, …) on the target: the source's name with the target's in it – or, when the names
    do not tell the copies apart, with its place ("Roller – left, no. 3", task 0787)."""
    from . import copy

    def rename(base: str, taken) -> str:
        if place:
            new = f"{base} – {place}"
        elif src_label and src_label in base:
            new = base.replace(src_label, tgt_label)
        else:
            new = f"{base} ({tgt_label})"
        return new if new not in taken else copy.next_name(new, taken)
    return rename


def what(scene, source) -> dict:
    """What of ``source``'s set-up goes on (and the lines of what does not): ``copy._select`` with the "onto" rule."""
    from . import copy
    tree = logic.cached_tree(scene)
    objs_in = copy._objects(scene, {"top": [source]}, tree)
    one = {"left": []}
    copy._select(scene, objs_in, {o.name for o in objs_in}, one, onto=True)
    one["_labels"], one["_welds"] = [], []           # looks stay on the source
    one["_obs"] = objs_in
    return one


def _shown(d: dict) -> str:
    """A twin as the window and the result name it: its label, with its place when the labels repeat."""
    return f"{d['label']} – {d['place']}" if d.get("place") else d["label"]


def _count(one) -> int:
    return sum(len(one.get(k, ())) for k in ("_joints", "_cylinders", "_mechanisms", "_covers", "_flex", "_cables"))


def _above(ob, k: int):
    for _ in range(k):
        ob = build.logical_parent(ob) if ob is not None else None
    return ob


def _steps_up(source, ob) -> int:
    """How many CAD parents up from ``source`` ``ob`` is (0: not above it)."""
    k, p = 1, build.logical_parent(source)
    while p is not None:
        if p is ob:
            return k
        k, p = k + 1, build.logical_parent(p)
    return 0


def summary(r: dict) -> list:
    """The lines the result says."""
    bits = []
    for key, word in (("joints", "joint"), ("cylinders", "cylinder"), ("mechanisms", "mechanism"),
                      ("way_covers", "way cover"), ("hoses", "hose"), ("cables", "cable"), ("drums", "drum")):
        n = int(r.get(key, 0) or 0)
        if n:
            bits.append(plural(n, word))
    tg = r.get("targets", [])
    names = ", ".join(tg[:4]) + (f" and {len(tg) - 4} more" if len(tg) > 4 else "")
    lines = [f"{r.get('label', '')}'s set-up put on {names}: " + (", ".join(bits) or "nothing") if tg
             else "Nothing was put on"]
    left = list(dict.fromkeys(r.get("left", ())))
    if left:
        lines.append("Not put on: " + "; ".join(left))
    unsure = list(dict.fromkeys(r.get("unsure", ())))
    if unsure:
        lines.append("Ratio not worked out – the source's kept, check it: " + ", ".join(unsure[:6])
                     + (f" and {len(unsure) - 6} more" if len(unsure) > 6 else ""))
    for key, says in (("asked", "Which way it goes cannot be known from where it stands – as on the source, check it: "),
                      ("tables", "Follows by a table, a curve or two joints made for the source's way, check it: ")):
        got = list(dict.fromkeys(r.get(key, ())))
        if got:
            lines.append(says + ", ".join(got[:6]) + (f" and {len(got) - 6} more" if len(got) > 6 else ""))
    if r.get("built"):
        lines.append("The built animation was taken off: Build again")
    return lines


# ---------------------------------------------------------------------------------------------------------------------
# which way (task 0835c): a joint that follows something outside
# ---------------------------------------------------------------------------------------------------------------------

def _cad_world(ob, memo: dict) -> Matrix:
    """Where a part stands with every joint at 0: its model's top and the CAD matrices down to it."""
    got = memo.get(ob.name)
    if got is None:
        p = build.logical_parent(ob)
        got = memo[ob.name] = logic.world(ob) if p is None else _cad_world(p, memo) @ build.cad_basis(ob)
    return got


def _frame_world(j, by_motion: dict, memo: dict, depth: int = 0) -> Matrix:
    """A joint's arrow with every joint at 0 (it sits on a part, or on the joint below it)."""
    p = j.frame.parent
    if p is None or depth > 100:
        return j.frame.matrix_basis.copy()
    below = by_motion.get(p.name)
    if below is not None:
        W = _frame_world(below, by_motion, memo, depth + 1)
    elif p.get(build.PROP_KIND) in build.MODEL_KINDS:
        W = _cad_world(p, memo)
    else:
        W = logic.world(p)
    return W @ j.frame.matrix_parent_inverse @ j.frame.matrix_basis


def _axis_of(W: Matrix) -> tuple:
    return W.translation.copy(), (W.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()


ROUND_GAP = math.radians(60.0)        # a rim with no gap wider than this is round


def _roller(objs, point: Vector, axis: Vector, memo: dict, tree=None):
    """The members' centre (their mesh's middle along the axis), radius about the axis (0: not round, a lever), reach
    from the centre and every radius from half of that on (a flange, the tread) – world with every joint at 0, metres; None without a mesh."""
    pts = []
    for top in objs:
        for o in [top] + (tree.descendants(top) if tree is not None else []):
            me = o.data if o.type == "MESH" else None
            if me is None or not len(me.vertices) or o.get(build.PROP_KIND) not in build.MODEL_KINDS:
                continue
            M = np.array(_cad_world(o, memo), dtype=np.float64)
            pts.append(_points(me).astype(np.float64) @ M[:3, :3].T + M[:3, 3])
    if not pts:
        return None
    P = np.concatenate(pts)
    a = np.array(axis.normalized()[:])
    rel = P - np.array(point[:])
    t = rel @ a
    out = rel - np.outer(t, a)
    r = np.linalg.norm(out, axis=1)
    big = float(r.max())
    c = np.array(point[:]) + a * float((t.min() + t.max()) / 2.0)
    reach = float(np.linalg.norm(P - c, axis=1).max())
    if big > 1e-6:
        x = np.cross(a, [1.0, 0.0, 0.0] if abs(a[0]) < 0.7 else [0.0, 1.0, 0.0])
        x /= np.linalg.norm(x)
        rim = out[r > 0.97 * big]
        ang = np.sort(np.arctan2(rim @ np.cross(a, x), rim @ x))
        if float(np.diff(np.append(ang, ang[0] + 2.0 * math.pi)).max()) > ROUND_GAP:
            big = 0.0
    radii = np.unique(np.round(r[r >= 0.5 * big], 4)) if big > 0.0 else ()
    return c, big, reach, radii


def _reach_of(objs, point: Vector, axis: Vector, memo: dict, tree) -> float | None:
    """How far a turning leader's own parts reach from its axis at most (their boxes' corners); None without a part."""
    far = None
    for top in objs:
        for o in [top] + tree.descendants(top):
            if o.type != "MESH" or o.get(build.PROP_KIND) not in build.MODEL_KINDS:
                continue
            M = _cad_world(o, memo)
            for c in o.bound_box:
                v = M @ Vector(c) - point
                far = max(far or 0.0, (v - axis * v.dot(axis)).length)
    return far


def _on_cable(line: np.ndarray, at, near: float):
    """(point, direction) of a cable's middle line where it passes ``at``; None when it does not come within ``near``."""
    a, b = line[:-1], line[1:]
    d = b - a
    n2 = np.maximum((d * d).sum(axis=1), 1e-18)
    at = np.asarray(at, dtype=float)
    q = a + d * np.clip(((at - a) * d).sum(axis=1) / n2, 0.0, 1.0)[:, None]
    dist = np.linalg.norm(q - at, axis=1)
    dist[n2 < 1e-12] = np.inf
    i = int(np.argmin(dist))
    return (q[i], d[i] / math.sqrt(n2[i])) if dist[i] <= near else None


def ways(scene, source, names_j, targets) -> dict:
    """For every joint of ``names_j`` (the source's) that follows a joint outside: {target name: {joint name: (sign,
    scale)}} – what the source's ratio is multiplied with there (``core/same_way.way``); sign None = which way it goes
    cannot be known from where the target stands (asked), scale None = its ratio cannot be worked out. ``targets``:
    objects. Reads places from the CAD matrices: nothing is posed, nothing changes."""
    s = scene.fresing
    out = {t.name: {} for t in targets}
    inside = set(names_j)
    rows = []
    by_motion = {j.motion.name: j for j in s.joints if j.motion is not None}
    memo: dict = {}
    reaches: dict = {}
    tree = logic.cached_tree(scene)
    from . import paths
    for n in names_j:
        j = joints.find(scene, n)
        lead = joints.find(scene, j.follows) if j is not None and j.follows and j.follows not in inside else None
        if lead is None or lead.frame is None or j.frame is None:
            continue
        ax = _axis_of(_frame_world(j, by_motion, memo))
        roll = _roller(joints.members(j), *ax, memo, tree) if j.kind == "ROTATE" else None
        k = float(j.couple_ratio)
        tab = joints.table_of(j)
        if tab is not None:
            k = float(tab[1][-1] - tab[1][0])
        line, rope = None, None
        item = paths.cable_of_joint(scene, lead)
        if item is not None:                    # a cable's direction where it passes, not where its arrow stands
            pts = paths.shape_now(scene, item)
            if len(pts) > 1:
                line, rope = np.asarray(pts, dtype=float), 0.5 * float(item.diameter)
        lead_ax, out_to = _axis_of(_frame_world(lead, by_motion, memo)), None
        if lead.kind == "ROTATE" and roll is not None:
            if lead.name not in reaches:
                reaches[lead.name] = _reach_of(joints.members(lead), *lead_ax, memo, tree)
            out_to = reaches[lead.name]
        rows.append((n, j.kind, lead.kind, lead_ax, ax, roll, k, line, rope, out_to))
    if not rows:
        return out
    back = _cad_world(source, memo).inverted()
    for t in targets:
        T = _cad_world(t, memo) @ back
        for n, kind, lead_kind, lead_ax, ax, roll, k, line, rope, out_to in rows:
            src = tgt = lead_ax
            if line is not None:
                at = Vector(roll[0]) if roll is not None else ax[0]
                near = 3.0 * ((roll[1] if roll is not None else 0.0) + rope) + 0.1
                src, tgt = _on_cable(line, at, near), _on_cable(line, T @ at, near)
                if src is None or tgt is None:      # it does not pass there: nothing to read the way from
                    out[t.name][n] = (None, 1.0)
                    continue
            out[t.name][n] = SW.way(np.array(T), lead_kind, src, tgt, kind, ax, roll, k, rope, out_to)
    return out


def asked(way: dict) -> list:
    """The joints of one target (``ways``) whose direction has to be asked."""
    return [n for n, (sign, _scale) in way.items() if sign is None]


def _stretch(sp: dict, scale: float) -> float:
    """A spec that follows by a curve (task 0857b): the curve x ``scale`` round its value with the leader at 0, which
    stays (in rad / m, returned)."""
    more = sp.get("more") or {}
    if not more.get("curve"):
        return 0.0
    from ..core import follow_curve as FC
    pts = more["curve"]
    c = float(FC.exact(pts, 0.0, False))
    sp["more"] = dict(more, curve=[[x, c + scale * (y - c)] for x, y in pts])
    return math.radians(c) if sp["kind"] == "ROTATE" else c / 1000.0


def _turn_round(specs: dict, flipped: set, r: dict) -> None:
    """The source's specs ({name on the source: spec}) of one target whose joints in ``flipped`` go the other way: the
    ratio changes sign (a table is turned over), the value with the leader at 0 stays as on the source and the lowest and
    highest swap round it; so do the limits of the joints of the set-up that follow them."""
    about: dict = {}
    for n in flipped:
        sp = specs[n]
        if sp.get("table"):
            t = np.asarray(sp["table"], dtype=float)
            c = joints.interp(t[0::2], t[1::2], 0.0)
            t = t.copy()
            t[1::2] = 2.0 * c - t[1::2]
            sp["table"] = [float(v) for v in t]
        else:
            c = float(sp.get("offset_angle" if sp["kind"] == "ROTATE" else "offset_dist", 0.0) or 0.0)
            sp["ratio"] = -float(sp.get("ratio", 1.0))
            c += _stretch(sp, -1.0)
            if (sp.get("more") or {}).get("follows2"):       # which way its second leader takes it: said, not guessed
                r["tables"].append(n)
        about[n] = c
    todo = list(flipped)
    while todo:
        n = todo.pop()
        sp, c = specs[n], about[n]
        lo, hi = ("rot_min", "rot_max") if sp["kind"] == "ROTATE" else ("slide_min", "slide_max")
        sp[lo], sp[hi] = SW.mirrored(sp[lo], sp[hi], c)
        for m, q in specs.items():
            if q.get("follows") != n or m in about:
                continue
            if q.get("table") or (q.get("more") or {}).get("curve") or (q.get("more") or {}).get("follows2"):
                # made for one direction of its leader: said, not guessed
                r["tables"].append(m)
                about[m] = 0.0
                continue
            off = float(q.get("offset_angle" if q["kind"] == "ROTATE" else "offset_dist", 0.0) or 0.0)
            about[m] = joints.factor(sp["kind"], q["kind"], float(q.get("ratio", 1.0))) * c + off
            todo.append(m)


CHUNK_S = 1.5                         # s: a job puts on about as many at a time as fit in this (``apply_steps``)


def apply(scene, source, targets, other_way=None) -> dict:
    """Put ``source``'s set-up onto each of ``targets`` (names of objects ``find`` gave as the same). One undo step is
    the caller's. ``other_way``: {target name: True / False} – the answer for a target with a joint whose way is unknown
    (``asked``): True = the other way than on the source, False = as there; one without an answer keeps the source's way
    and its joints are named. Returns
    {"targets", "joints", "cylinders", "mechanisms", "way_covers", "hoses", "cables", "drums", "left", "notes", "unsure",
    "asked", "tables"}; raises RuntimeError when nothing can go on (nothing was changed then)."""
    r = None
    for r in apply_steps(scene, source, targets, other_way, chunks=False):
        pass
    return r


def apply_steps(scene, source, targets, other_way=None, chunks: bool = True):
    """``apply`` as a generator (task 0835c: 499 copies took 26 s without a word): some targets at a time, yielding the
    result so far after each lot – "done" of "of" targets; the last one is complete. Between two lots the project is
    whole: the targets done have all of their set-up, the others nothing."""
    from . import animation, joint_show, sequence, vessel_motion
    t0 = time.perf_counter()
    found = find(scene, source)
    by_name = {d["name"]: d for d in found["same"]}
    chosen = [by_name[n] for n in dict.fromkeys(targets) if n in by_name]
    if not chosen:
        raise RuntimeError("none of the picked ones is the same as " + label(source) + " any more")
    one = what(scene, source)
    if not _count(one):
        raise RuntimeError(f"{label(source)} has nothing to put on: give it its joints (cylinders, mechanisms, "
                           "cables …) first")
    r = {"label": label(source), "targets": [], "left": list(one["left"]), "notes": [],
         "unsure": [], "asked": [], "tables": [], "done": 0, "of": len(chosen),
         "joints": 0, "cylinders": 0, "mechanisms": 0, "way_covers": 0, "hoses": 0, "cables": 0, "drums": 0}
    gone = [n for n in dict.fromkeys(targets) if n not in by_name]
    if gone:                                    # (ticked, and given joints of its own since the window opened)
        why = dict(found["busy"])
        r["left"] += [f"{x} ({why.get(x, 'not the same any more')})" for x in
                      (label(bpy.data.objects[n]) for n in gone if n in bpy.data.objects)]
    sequence.end_preview(scene)
    r["built"] = animation.has_keys(scene)
    if r["built"]:
        animation.clear_keys(scene)
    here = {o.name: o for o in scene.objects}
    way = ways(scene, source, one["_joints"], [here[d["name"]] for d in chosen])
    size, k = (8 if chunks else len(chosen)), 0
    while k < len(chosen):
        lot = chosen[k:k + size]
        t1 = time.perf_counter()
        with vessel_motion.at_rest(scene), joint_show.paused():
            _put_on(scene, source, one, lot, way, other_way, r)
        k += len(lot)
        r["targets"] += [_shown(d) for d in lot]
        r["done"] = k
        if k >= len(chosen):
            break
        took = max(time.perf_counter() - t1, 0.01)
        size = max(4, min(4 * size, int(size * CHUNK_S / took)))
        yield r
    finish(scene, r)
    r["seconds"] = round(time.perf_counter() - t0, 2)
    LAST["apply"] = dict(r)
    yield r


def finish(scene, r: dict) -> None:
    """After the last lot (or a job stopped between two): the new hoses' shapes, and what looks at the whole project."""
    from . import flex, hover, vessel_motion
    if r["hoses"]:
        with vessel_motion.at_rest(scene):
            flex.forget()
            r["notes"] += flex._rebuild(scene) or []
    try:
        vessel_motion.sync(scene)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: Use this set-up on: vessel motion not synced:", exc)
    hover.clear()
    bpy.context.view_layer.update()
    logic.drop_tree_cache()


def _put_on(scene, source, one, chosen, way, other_way, r) -> None:
    """``one`` (``what``) of ``source`` onto the targets ``chosen`` (rows of ``find``), counted into ``r``."""
    from . import copy, cylinders, linkages, loops
    s = scene.fresing
    src_objs = one["_obs"]
    here = {o.name: o for o in scene.objects}           # (asked by name in bpy.data, each is a walk over the file)
    tgt = [(d, {a: here[b] for a, b in d["map"].items()}) for d in chosen]
    own_chain.ensure_bases(scene)
    values = {j.name: joints.get_value(j) for j in s.joints}
    pose = None
    if not one["_cylinders"] and not one["_mechanisms"]:
        pose = list(src_objs)
        for _d, m in tgt:
            pose += list(m.values())
        for n in one["_joints"]:
            j = joints.find(scene, n)
            if j is not None:
                pose += [j.motion, j.frame]
    with own_chain.cad_pose(scene, pose) as chained:
        if not chained:
            bpy.context.view_layer.update()
        Ws = source.matrix_world.copy()
        jspecs = joints.to_specs(scene, values, only=set(one["_joints"]))
        bases = {}
        for n in one["_joints"]:
            j = joints.find(scene, n)
            bases[n] = j.frame.parent if j is not None and j.frame is not None else None
        cspecs = [cylinders.to_spec(cylinders.find(scene, n)) for n in one["_cylinders"]]
        mspecs = [linkages.to_spec(scene, linkages.find(scene, n)) for n in one["_mechanisms"]]
        lspecs = loops.specs_of(scene, only=set(one["_loops"])) if one["_loops"] else None      # task 0857f
        for sp in jspecs + cspecs + mspecs:
            sp.pop("id", None)              # task 0776: the set-up used on another is another joint / cylinder
        per = []
        for d, m in tgt:
            top = m[source.name]
            T = top.matrix_world @ Ws.inverted()
            worlds = {}
            for sp in jspecs:
                b = bases.get(sp["name"])
                tb = None
                if b is not None and b.name in m:
                    tb = m[b.name]
                elif b is not None and not sp.get("base_joint"):
                    k = _steps_up(source, b)
                    tb = _above(top, k) if k else b
                worlds[sp["name"]] = (tb, tb.matrix_world.copy() if tb is not None else None)
            per.append((d, m, top, T, worlds))
    taken_j = {j.name for j in s.joints}
    all_specs, by_uid = [], joints.PartLookup()
    made = []
    for d, m, top, T, worlds in per:
        rename = namer(label(source), d["label"], d.get("place", ""))
        uids = {copy._uid(o): copy._uid(m[o.name]) for o in src_objs if copy._uid(o) and o.name in m}
        for o in m.values():
            if copy._uid(o):
                by_uid[copy._uid(o)] = o
        from . import joint_sets
        names_j = joint_sets.copied_names(scene, jspecs, rename, taken_j)           # task 0857c
        for n in one["_joints"]:
            if n not in names_j:
                names_j[n] = rename(n, taken_j)
                taken_j.add(names_j[n])
        own = {sp["name"]: dict(sp) for sp in jspecs}
        flipped = set()
        for n, (sign, scale) in way[d["name"]].items():
            if sign is None and d["name"] not in (other_way or {}):
                r["asked"].append(names_j[n])
            if scale is None or (scale != 1.0 and own[n].get("table")):
                r["unsure"].append(names_j[n])
            elif scale != 1.0:
                own[n]["ratio"] = float(own[n].get("ratio", 1.0)) * scale
                _stretch(own[n], scale)
            if sign == -1 or (sign is None and (other_way or {}).get(d["name"])):
                flipped.add(n)
        n_tab = len(r["tables"])
        _turn_round(own, flipped, r)
        r["tables"][n_tab:] = [names_j[n] for n in r["tables"][n_tab:]]
        in_t = {o.name for o in m.values()}
        for sp in own.values():
            old = sp["name"]
            sp["name"] = names_j[old]
            W = T @ build.list_to_mat(sp["world"])
            sp["world"] = build.mat_to_list(W)
            sp["members"] = [uids.get(u, "@-") for u in sp["members"]]
            tb, tbw = worlds.get(old, (None, None))
            if sp.get("base_joint") and sp["base_joint"] in names_j:
                sp["base_joint"] = names_j[sp["base_joint"]]
                sp["base"] = None
            elif sp.get("base_joint"):
                r["notes"].append(f"Joint '{sp['name']}': '{old}' rides on '{sp['base_joint']}' outside "
                                  f"{label(source)} – it sits on its CAD parent on {d['label']}")
                sp["base_joint"], sp["base"] = None, None
            elif tb is not None:
                sp["base"] = copy._uid(tb) if tb.name in in_t else "@" + tb.name
                sp["base_local"] = build.mat_to_list(tbw.inverted() @ W)
            else:
                sp["base"] = None
            if sp.get("follows") and sp["follows"] in names_j:
                sp["follows"] = names_j[sp["follows"]]
            if (sp.get("more") or {}).get("follows2") in names_j:              # task 0857b
                sp["more"] = dict(sp["more"], follows2=names_j[sp["more"]["follows2"]])
            if sp.get("follows") and sp.get("table_owner") and sp.get("table"):
                sp["table_owner"] = copy.next_name(sp["table_owner"], ())
            tags = dict(sp.get("tags") or {})
            tags.pop("fr_cable", None)
            tags.pop("fr_track", None)
            from . import update_motion
            update_motion.copy_pick(tags, uids)
            sp["tags"] = tags
            all_specs.append(sp)
        joint_sets.new_ids(list(own.values()), uids)
        made.append((d, m, top, T, uids, names_j, rename))
    notes = r["notes"]
    if all_specs:
        near = [o for _d, m, *_r in made for o in m.values()]
        near += [b for b in (by_uid.get(sp["base"]) for sp in all_specs if sp.get("base")) if b is not None]
        notes += joints.rebuild_from_specs(scene, all_specs, by_uid, objs=near)
        have = {j.name for j in s.joints}
        r["joints"] += sum(1 for sp in all_specs if sp["name"] in have)
    for d, m, top, T, uids, names_j, rename in made:
        one_t = dict(one, _rename=rename)
        copies = {n: o for n, o in m.items()}
        by_t = joints.PartLookup({copy._uid(o): o for o in m.values() if copy._uid(o)})
        taken = {x.name for x in s.mechanisms}
        ms = []
        for sp in mspecs:
            sp = dict(sp)
            sp["name"] = rename(sp["name"], taken)
            taken.add(sp["name"])
            sp["base"] = uids.get(sp["base"]) if sp.get("base") else None
            sp["links"] = [[uids.get(u, "@-") for u in ln] for ln in sp["links"]]
            sp["joint"] = names_j.get(sp.get("joint") or "", "")
            ms.append(sp)
        if ms:
            n0 = len(s.mechanisms)
            notes += linkages.rebuild_from_specs(scene, ms, by_t)
            r["mechanisms"] += len(s.mechanisms) - n0
        taken = {x.name for x in s.cylinders}
        cs, names_c = [], {}
        for sp in cspecs:
            sp = dict(sp)
            was = sp["name"]
            sp["name"] = names_c[was] = rename(was, taken)
            taken.add(sp["name"])
            for key in ("barrel", "rod", "stages"):
                sp[key] = [uids.get(u, "@-") for u in sp.get(key, [])]
            for key in ("barrel_carrier", "rod_carrier"):
                sp[key] = uids.get(sp[key]) if sp.get(key) else None
            for key in ("frame_world", "pin_world"):
                sp[key] = build.mat_to_list(T @ build.list_to_mat(sp[key]))
            cs.append(sp)
        if cs:
            n0 = len(s.cylinders)
            notes += cylinders.rebuild_from_specs(scene, cs, by_t)
            r["cylinders"] += len(s.cylinders) - n0
        if one.get("_platforms"):                                   # task 0857e: its joints and cylinders stand now
            from . import platforms
            platforms.copy_to(scene, one["_platforms"], uids, by_t, names_j)
        if lspecs:
            notes += loops.copy_to(scene, lspecs, uids, by_t, names_j, names_c)
        if one.get("_swash"):                                       # task 0857g: its closed ring stands now
            from . import swashplate
            swashplate.copy_to(scene, one["_swash"], uids, by_t, names_j)
        n0 = len(s.waycovers)
        copy._covers(scene, one_t, names_j, copies, uids)
        r["way_covers"] += len(s.waycovers) - n0
        n0 = len(s.flex)
        copy._flex(scene, one_t, copies, uids, by_t, build_now=False, strip=False)
        r["hoses"] += len(s.flex) - n0
        one_t["_copies"] = copies
        one_t["_csrc"] = copy._cable_sources(scene, one_t)
        d["_one"] = one_t
    p = {"left": r["left"]}
    for d, *_rest in made:
        notes += copy._cables(scene, d.pop("_one"), p)
    r["cables"] += p.get("cables_made", 0)
    r["drums"] += p.get("drums_made", 0)


# ---------------------------------------------------------------------------------------------------------------------
# the test model (tests, the PC check, the tour)
# ---------------------------------------------------------------------------------------------------------------------

def _named(scene, name: str, instance: str = ""):
    return next((o for o in scene.objects if o.get(build.PROP_NAME) == name
                 and (not instance or o.get(build.PROP_INSTANCE) == instance)), None)


def _child(scene, parent, name: str):
    tree = logic.cached_tree(scene)
    return next((o for o in tree.descendants(parent) if o.get(build.PROP_NAME) == name), None)


def set_up_test_model(scene) -> dict:
    """``test_same_parts.step`` as the owner would set one of each up by hand: WINCH 1's drum (a motor) and its brake
    lever (it follows the drum, a tenth), ROLLER 1's deck roller turning with a cable's speed joint "Deck cable"
    (one metre of cable = 1 / r radians). Returns {"winch", "roller"}: the two sources."""
    import math

    from mathutils import Vector
    winch = _named(scene, "WINCH.ASM", "WINCH 1")
    roller = _named(scene, "ROLLER.ASM", "ROLLER 1")
    if winch is None or roller is None:
        raise RuntimeError("the test model test_same_parts.step is not imported")
    mm = 0.001
    with own_chain.cad_pose(scene, None):
        bpy.context.view_layer.update()
        W = winch.matrix_world.copy()
        drum = _child(scene, winch, "WINCH DRUM")
        lever = _child(scene, winch, "BRAKE LEVER")
        axis = (W.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
        jd = joints.create(scene, "ROTATE", [drum], W @ Vector((0.0, 0.0, 600.0 * mm)), axis, name="Drum")
        jd_name = jd.name
        jb = joints.create(scene, "ROTATE", [lever], W @ Vector((-640.0 * mm, 420.0 * mm, 200.0 * mm)), axis,
                           name="Brake")
        jb_name = jb.name
        R = roller.matrix_world.copy()
        deck_roller = _child(scene, roller, "DECK ROLLER")
        ax_r = (R.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
        jr = joints.create(scene, "ROTATE", [deck_roller], R @ Vector((0.0, 0.0, 400.0 * mm)), ax_r, name="Roller")
        jr_name = jr.name
        cable = joints.create(scene, "SLIDE", [], R @ Vector((0.0, 0.0, 550.0 * mm)),
                              (R.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized(), name="Deck cable",
                              base=build.model_roots(scene)[0], allow_empty=True, stack=False)
        cable_name = cable.name
    jb = joints.find(scene, jb_name)
    jb.use_limits, jb.rot_min, jb.rot_max = True, 0.0, math.radians(20.0)
    joints.set_follows(scene, jb, jd_name, ratio=0.1)
    joints.set_follows(scene, joints.find(scene, jr_name), cable_name, ratio=1.0 / 0.150)
    logic.drop_tree_cache()
    out = {"winch": winch, "roller": roller, "drum": jd_name, "brake": jb_name, "roller_joint": jr_name,
           "cable": cable_name}
    out.update(_set_up_supports(scene))
    return out


def _set_up_supports(scene) -> dict:
    """Task 0787: the carousel's turn ("Carousel", about Z through its centre) and ONE support roller at radius 2 m
    (the one at 0°) turning with it as the owner would type it: ratio −2000 / 120 (its axis points out, so it turns the
    other way). Returns {"support", "support_joint", "carousel"}; nothing when the model has no carousel."""
    from mathutils import Vector
    table = _named(scene, "TURNTABLE")
    sups = [o for o in scene.objects if o.get(build.PROP_NAME) == "SUPPORT.ASM" and o.get(build.PROP_KIND) == "assembly"]
    if table is None or not sups:
        return {}
    root = _root_of(table)
    centre = _cad_place(build.logical_parent(table), root)
    want = centre + Vector((2.0, 0.0, 0.0))
    support = min(sups, key=lambda o: (_cad_place(o, root) - want).length)
    with own_chain.cad_pose(scene, None):
        bpy.context.view_layer.update()
        C = build.logical_parent(table).matrix_world.copy()
        S = support.matrix_world.copy()
        jc = joints.create(scene, "ROTATE", [table], C.translation, (C.to_3x3() @ Vector((0, 0, 1))).normalized(),
                           name="Carousel")
        jc_name = jc.name
        roll = _child(scene, support, "SUPPORT ROLLER")
        js = joints.create(scene, "ROTATE", [roll], S @ Vector((0.0, 0.0, 0.430)),
                           (S.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized(), name="Support")
        js_name = js.name
    joints.set_follows(scene, joints.find(scene, js_name), jc_name, ratio=-2000.0 / 120.0)
    logic.drop_tree_cache()
    return {"support": support, "support_joint": js_name, "carousel": jc_name}
