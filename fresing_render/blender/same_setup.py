"""Use this set-up on… (task 0769, 0757 gap 5): one sub-assembly set up by hand, its set-up put onto the identical
sub-assemblies already in the CAD (a ship with four of the same winch, six of the same deck roller).

**Which are the same** (``find``): a sub-assembly (or a part) with the same parts – the same shapes, as many of each –
each in the same place inside it, wherever it stands and however it is turned. Shapes are compared by their mesh
(points, faces and size to 0.1 mm), places by the CAD matrices from its top down (0.5 mm, 0.06°), so a joint moved, a
free move or a model turned changes nothing. A sub-assembly of the same name that differs is listed as **not the same**
with the part that differs named – nothing is guessed. One whose parts a joint, cylinder or mechanism already moves is
listed as **already set up** and left alone.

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
target's in brackets ("Drum (WINCH 2)"). The results are ordinary joints on the target's part IDs: a model update keeps
them as it keeps a hand set-up.
"""

from __future__ import annotations

import time
from collections import Counter

import bpy
import numpy as np
from mathutils import Matrix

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


def _mesh_key(ob, memo: dict):
    """A part's shape: its mesh's point and face count and its size (0.1 mm) – one look per mesh."""
    me = ob.data if ob.type == "MESH" else None
    if me is None:
        return ("empty",)
    got = memo.get(me.name)
    if got is not None:
        return got
    n = len(me.vertices)
    if n:
        co = np.empty(n * 3, dtype=np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        size = tuple(int(round(v * 1000.0 / SHAPE_MM)) for v in (co.max(axis=0) - co.min(axis=0)))
    else:
        size = (0, 0, 0)
    got = ("mesh", n, len(me.polygons), size)
    memo[me.name] = got
    return got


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
    """{object name: what already moves it} – joints' members, cylinders' parts, mechanisms' links."""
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
    memo: dict = {}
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
            if named:
                miss = next((o for o in src_objs if o is not source and bag[keys[o.name]] < want_bag[keys[o.name]]),
                            None)
                why = (f"'{label(miss)}' has another shape or size there" if miss is not None
                       else "another shape or size")
                out["not_same"].append((label(c), why))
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
            out["busy"].append((label(c), f"{busy} already moves it"))
            continue
        out["same"].append({"name": c.name, "label": label(c), "map": {a: b.name for a, b in pairs.items()}})
    out["same"].sort(key=lambda d: d["label"])
    out["seconds"] = round(time.perf_counter() - t0, 3)
    LAST.clear()
    LAST.update(find=out)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# putting it on
# ---------------------------------------------------------------------------------------------------------------------

def namer(src_label: str, tgt_label: str):
    """The name of a joint (cylinder, …) on the target: the source's name with the target's in it."""
    from . import copy

    def rename(base: str, taken) -> str:
        if src_label and src_label in base:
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
    if r.get("built"):
        lines.append("The built animation was taken off: Build again")
    return lines


def apply(scene, source, targets) -> dict:
    """Put ``source``'s set-up onto each of ``targets`` (names of objects ``find`` gave as the same). One undo step is
    the caller's. Returns {"targets", "joints", "cylinders", "mechanisms", "way_covers", "hoses", "cables", "drums",
    "left", "notes"}; raises RuntimeError when nothing can go on (nothing was changed then)."""
    from . import animation, copy, cylinders, flex, linkages, sequence, vessel_motion
    t0 = time.perf_counter()
    s = scene.fresing
    found = find(scene, source)
    by_name = {d["name"]: d for d in found["same"]}
    chosen = [by_name[n] for n in targets if n in by_name]
    if not chosen:
        raise RuntimeError("none of the picked ones is the same as " + label(source) + " any more")
    one = what(scene, source)
    if not _count(one):
        raise RuntimeError(f"{label(source)} has nothing to put on: give it its joints (cylinders, mechanisms, "
                           "cables …) first")
    r = {"label": label(source), "targets": [d["label"] for d in chosen], "left": list(one["left"]), "notes": [],
         "joints": 0, "cylinders": 0, "mechanisms": 0, "way_covers": 0, "hoses": 0, "cables": 0, "drums": 0}
    sequence.end_preview(scene)
    r["built"] = animation.has_keys(scene)
    if r["built"]:
        animation.clear_keys(scene)
    src_objs = one["_obs"]
    tgt = [(d, {a: bpy.data.objects[b] for a, b in d["map"].items()}) for d in chosen]
    with vessel_motion.at_rest(scene):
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
            rename = namer(label(source), d["label"])
            uids = {copy._uid(o): copy._uid(m[o.name]) for o in src_objs if copy._uid(o) and o.name in m}
            for o in m.values():
                if copy._uid(o):
                    by_uid[copy._uid(o)] = o
            names_j = {}
            for n in one["_joints"]:
                names_j[n] = rename(n, taken_j)
                taken_j.add(names_j[n])
            for sp in jspecs:
                sp = dict(sp)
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
                    sp["base"] = copy._uid(tb) if tb.name in {o.name for o in m.values()} else "@" + tb.name
                    sp["base_local"] = build.mat_to_list(tbw.inverted() @ W)
                else:
                    sp["base"] = None
                if sp.get("follows") and sp["follows"] in names_j:
                    sp["follows"] = names_j[sp["follows"]]
                elif sp.get("follows") and not sp.get("table"):
                    # the same leader outside (a cable's speed): a twin turned the other way round (its axis
                    # points back) must still move with it in the world – the ratio and offset change sign
                    a = build.list_to_mat(sp["world"]).to_3x3().col[2]
                    src_a = (T.inverted().to_3x3() @ a)
                    if a.normalized().dot(src_a.normalized()) < -0.5:
                        sp["ratio"] = -float(sp.get("ratio", 1.0))
                        sp["offset_angle"] = -float(sp.get("offset_angle", 0.0) or 0.0)
                        sp["offset_dist"] = -float(sp.get("offset_dist", 0.0) or 0.0)
                if sp.get("follows") and sp.get("table_owner") and sp.get("table"):
                    sp["table_owner"] = copy.next_name(sp["table_owner"], ())
                tags = dict(sp.get("tags") or {})
                tags.pop("fr_cable", None)
                tags.pop("fr_track", None)
                sp["tags"] = tags
                all_specs.append(sp)
            made.append((d, m, top, T, uids, names_j, rename))
        notes = r["notes"]
        if all_specs:
            near = [o for _d, m, *_r in made for o in m.values()]
            near += [b for b in (by_uid.get(sp["base"]) for sp in all_specs if sp.get("base")) if b is not None]
            notes += joints.rebuild_from_specs(scene, all_specs, by_uid, objs=near)
            r["joints"] = sum(1 for sp in all_specs if joints.find(scene, sp["name"]) is not None)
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
            cs = []
            for sp in cspecs:
                sp = dict(sp)
                sp["name"] = rename(sp["name"], taken)
                taken.add(sp["name"])
                for k in ("barrel", "rod", "stages"):
                    sp[k] = [uids.get(u, "@-") for u in sp.get(k, [])]
                for k in ("barrel_carrier", "rod_carrier"):
                    sp[k] = uids.get(sp[k]) if sp.get(k) else None
                for k in ("frame_world", "pin_world"):
                    sp[k] = build.mat_to_list(T @ build.list_to_mat(sp[k]))
                cs.append(sp)
            if cs:
                n0 = len(s.cylinders)
                notes += cylinders.rebuild_from_specs(scene, cs, by_t)
                r["cylinders"] += len(s.cylinders) - n0
            n0 = len(s.waycovers)
            copy._covers(scene, one_t, names_j, copies, uids)
            r["way_covers"] += len(s.waycovers) - n0
            n0 = len(s.flex)
            copy._flex(scene, one_t, copies, uids, by_t, build_now=False, strip=False)
            r["hoses"] += len(s.flex) - n0
            one_t["_copies"] = copies
            one_t["_csrc"] = copy._cable_sources(scene, one_t)
            d["_one"] = one_t
        if r["hoses"]:
            flex.forget()
            notes += flex._rebuild(scene) or []
        p = {"left": r["left"]}
        for d, *_rest in made:
            notes += copy._cables(scene, d.pop("_one"), p)
        r["cables"], r["drums"] = p.get("cables_made", 0), p.get("drums_made", 0)
        try:
            vessel_motion.sync(scene)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: Use this set-up on: vessel motion not synced:", exc)
    from . import hover
    hover.clear()
    bpy.context.view_layer.update()
    logic.drop_tree_cache()
    r["seconds"] = round(time.perf_counter() - t0, 2)
    LAST["apply"] = {k: v for k, v in r.items()}
    return r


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
    return {"winch": winch, "roller": roller, "drum": jd_name, "brake": jb_name, "roller_joint": jr_name,
            "cable": cable_name}
