"""Model updates: match the picked feature before any old mesh is replaced."""
from mathutils import Vector

from . import build

PICK = "fr_axis_part"
CHECK = "fr_axis_check"
TOL = .00005                         # 0.05 mm, in the part
Z = Vector((0, 0, 1))


def remember(motion, ref):
    """The joint frame and picked part together give the local axis in the CAD pose."""
    motion.pop(CHECK, None)
    motion.pop(PICK, None)
    if getattr(ref, "type", None) == "MESH" and ref.get(build.PROP_UID):
        motion[PICK] = ref[build.PROP_UID]


def lines(mesh):
    """The STEP reader groups faces on one shaft. Only distinguish one line from several here."""
    axes = mesh.get("fr_axes", ()) if mesh is not None else ()
    out = []
    for i in range(0, len(axes) - 6, 7):
        p, d = Vector(axes[i:i+3]), Vector(axes[i+3:i+6]).normalized()
        if d.length and (not out or not same(p, d, *out[0])):
            out.append((p, d))
    return out


def same(p, d, q, v):
    return d.cross(v).length < .0001 and (p - q).cross(v).length < TOL


def fit(local, old, new, picked):
    """Return (new local frame, question). A different line only wins if there was and is just one."""
    p, d = local.translation, (local.to_3x3() @ Z).normalized()
    was = lines(old)
    if not any(same(p, d, q, v) for q, v in was):
        if not picked:
            return None, ""
        if old is not new:
            if new is None or not len(new.polygons):
                return None, "the picked face is gone"
            from mathutils.bvhtree import BVHTree
            tree = BVHTree.FromPolygons([v.co for v in new.vertices], [f.vertices[:] for f in new.polygons])
            _, normal, _, dist = tree.find_nearest(p, TOL)
            if dist is None or normal.cross(d).length > .001:
                return None, "the picked face changed"
        return local, ""
    now = lines(new)
    exact = [(q, v) for q, v in now if same(p, d, q, v)]
    if not now:
        return None, "the round face is gone"
    if len(exact) == 1:
        return local, ""
    if len(now) != 1 or len(was) != 1:
        return None, "the round face has no single match"
    q, v = now[0]
    if v.dot(d) < 0:
        v = -v
    result = d.rotation_difference(v).to_matrix().to_4x4() @ local
    result.translation = q + v * (p - q).dot(v)
    return result, ""


def anchors(specs, old, pairs, root):
    """Return fresh specs. Keep originals for rollback. Never infer a hinge from a door's displacement."""
    by_uid = {r["uid"]: r for r in old}
    paired = {o["uid"]: n for o, n in pairs}
    out = []
    for sp in specs:
        uid = sp["tags"].get(PICK)
        problem = sp["tags"].get(CHECK, "")
        if uid and uid not in by_uid:
            out.append(sp)                            # another model
            continue
        found = []
        # A hole in the frame and the shaft it carried must still agree.
        for key in dict.fromkeys(([uid] if uid else []) + sp["members"]):
            o = by_uid.get(key)
            if o is None or o["kind"] != "part":
                continue
            n = paired.get(key)
            if n is None:
                if key == uid:
                    problem = f"the picked part '{o['name']}' is gone"
                continue
            world = build.list_to_mat(sp.get("world_was", sp["world"]))
            local = (root.matrix_world @ o["mat"]).inverted_safe() @ world
            local, why = fit(local, o["ob"].data, n["ob"].data, uid == key)
            if why:
                problem = f"{why} on '{o['name']}'"
            elif local is not None:
                found.append((key, local))
        if len(found) > 1:
            def line(key, local):
                m = paired[key]["mat"] @ local
                return m.translation, (m.to_3x3() @ Z).normalized()
            first = line(*found[0])
            if any(not same(*first, *line(*other)) for other in found[1:]):
                problem = "the shaft and hole no longer line up"
        if problem:
            sp = dict(sp, axis_question=problem)
        elif found:
            sp = dict(sp, anchor=found[0])
        out.append(sp)
    return out


def copy_pick(tags, uids):
    """The copy must never follow the original shaft on its next update."""
    uid = tags.pop(PICK, None)
    if uid in uids:
        tags[PICK] = uids[uid]
    elif uid:
        tags[CHECK] = "its picked part was outside the copy"
