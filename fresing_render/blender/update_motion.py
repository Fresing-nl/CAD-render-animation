"""Model updates: match the picked feature before any old mesh is replaced."""
import json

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
    axes = mesh.axes if isinstance(mesh, build.Outline) else mesh.get("fr_axes", ()) if hasattr(mesh, "get") else ()
    out = []
    for i in range(0, len(axes) - 6, 7):
        p, d = Vector(axes[i:i+3]), Vector(axes[i+3:i+6]).normalized()
        if d.length and (not out or not same(p, d, *out[0])):
            out.append((p, d))
    return out


def same(p, d, q, v):
    return d.cross(v).length < .0001 and (p - q).cross(v).length < TOL


def _faces(outline):
    from .update_losses import _Faces
    if hasattr(outline, "members"):
        return _Faces.merged(outline.arrays, outline.members)
    return _Faces(outline.arrays, outline.mid)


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
            if isinstance(new, build.Outline):
                faces = _faces(new)
                tree = BVHTree.FromPolygons(faces.pos, faces.tri)
            elif hasattr(new, "vertices") and hasattr(new.vertices, "__iter__"):
                tree = BVHTree.FromPolygons([v.co for v in new.vertices], [f.vertices[:] for f in new.polygons])
            else:
                return None, "the picked face changed"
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
    if uid and uid in uids:
        tags[PICK] = uids[uid]
    elif uid:
        tags[CHECK] = "its picked part was outside the copy"


REPORT = "fr_update_motion"


def inventory(scene):
    """Only plain values may cross the dissolution of all the joints."""
    from . import chain_make, joints, update_lanes
    s = scene.fresing

    def uid(ob):
        return ob.get(build.PROP_UID, "") if ob else ""

    rows = []
    for j in s.joints:
        if joints.is_valid(j):
            rows.append(("Joint", j.name, [uid(o) for o in joints.members(j)] +
                         [j.motion.get(PICK, ""), uid(j.frame.parent)], ""))
    for t in s.tracks:
        kind = ("Digging chain" if t.make.what == "CHAIN" else "Track") if chain_make.is_made(t) else "Loop"
        rows.append((kind, t.name, [t.chain_uid] + [w.part_uid for w in t.wheels], t.joint))
    for c in s.cables:
        parts = [c.part_uid, c.a_uid, c.b_uid] + [u for p in c.contacts for u in (p.part_uid, p.carrier_uid)]
        route = update_lanes.route(c)
        if route:
            parts += [p["uid"] for p in update_lanes.clicks(route)]
        rows.append(("Cable", c.name, parts, c.joint))
    for c in s.cylinders:
        rows.append(("Cylinder", c.name, [uid(x.obj) for group in (c.barrel, c.rod, c.stages) for x in group] +
                     [uid(x.parent) for x in (c.frame, c.pin) if x], ""))
    for load in s.lifting.loads:
        for kind, points in (("Lift point", load.points), ("Sling", load.wraps)):
            for i, point in enumerate(points, 1):
                rows.append((kind, f"{i} of {load.name or 'load'}", [uid(point.obj)], ""))
    for m in s.mechanisms:
        rows.append(("Mechanism", m.name, [uid(m.base)] + [uid(r.obj) for link in m.links for r in link.objs], ""))
    for ring in s.loops:
        rows.append(("Closed ring", ring.name, [uid(ring.a), uid(ring.b)], ""))
    for c in s.flex:
        rows.append(("Drag chain" if c.kind == "CHAIN" else "Hose", c.name,
                     [c.part_uid, c.a_uid, c.b_uid] + [p.uid for p in c.clips], ""))
    for lay in s.ground_lays:
        rows.append(("Cable guide", lay.name, [lay.guide_uid], ""))
    for drum in s.spools:
        rows.append(("Drum", drum.name, [drum.part_uid, drum.coil_uid], drum.joint))
    if hasattr(scene, "fresing_measure"):
        for i, item in enumerate(scene.fresing_measure.items, 1):
            rows.append(("Measurement", item.name or str(i), [uid(p.part) for p in item.picks], ""))
    for label in s.callouts:
        rows.append(("Label", label.text, [uid(label.part)], ""))
    for trail in s.trails:
        rows.append(("Trail", trail.name, [trail.part_uid], ""))
    if s.cnc.zero_mode == "POINT" and s.cnc.workpiece_uid:
        rows.append(("CNC", "Work zero", [s.cnc.workpiece_uid], ""))
    for ob in scene.objects:
        if ob.type == "CAMERA" and (ob.get("fr_camera") or ob.parent or ob.data.dof.focus_object or ob.constraints):
            focus = ob.data.dof.focus_object
            targets = [uid(ob.parent), uid(focus)]
            for owner in (ob, focus):
                if owner:
                    targets += [uid(c.target) for c in owner.constraints if hasattr(c, "target")]
            rows.append(("Camera", ob.name, targets, ""))
    for a in s.animations:
        for i, b in enumerate(a.blocks, 1):
            rows.append(("Step", f"{i} of {a.name}", [b.target_uid, b.aim_uid, b.far_uid], b.joint))
    return rows


def preview_specs(scene, old, pairs, root):
    """Read the frame at zero, even when the slider is part way along. Leave the pose untouched."""
    from . import joints
    specs = []
    for j in scene.fresing.joints:
        if not joints.is_valid(j):
            continue
        world = joints.chain_world(j.frame)
        specs.append(dict(name=j.name, world=build.mat_to_list(world),
                          members=[ob.get(build.PROP_UID) for ob in joints.members(j)], tags=j.motion))
    return anchors(specs, old, pairs, root)


def different(o, n, memo):
    """Include reshaped faces inside the same bounding box. Read only meshes used by motion."""
    from . import reimport
    if o.get("changed") or o["shape"] != n.get("shape"):
        return True
    a, b = o["ob"].data, n["ob"].data
    if a is b or a is None or b is None:
        return False
    key = a.as_pointer(), b.as_pointer()
    if key not in memo:
        if isinstance(b, build.Outline):
            other = _faces(b)
            import numpy as np
            changed = not np.array_equal(reimport._point_set(a), reimport._point_set(other))
        else:
            changed = reimport._other_points(o["ob"], n["ob"], {})
        memo[key] = changed or lines(a) != lines(b)
    return memo[key]


def assess(rows, old, pairs, specs):
    """The same part matches drive the preview and the applied report."""
    paired = {o["uid"]: n for o, n in pairs}
    gone = {r["uid"] for r in old} - paired.keys()
    moved = {o["uid"] for o, n in pairs if o["mat"] != n["mat"]}
    watched = {u for _, _, deps, _ in rows for u in deps if u}
    memo = {}
    changed = {o["uid"] for o, n in pairs if o["uid"] in watched and different(o, n, memo)}
    names = {r["uid"]: r["name"] for r in old}
    issues = {sp["name"]: sp["axis_question"] for sp in specs if sp.get("axis_question")}
    anchored = {sp["name"]: sp["anchor"][0] for sp in specs if sp.get("anchor")}
    result, joint_status = [], {}
    for kind, name, deps, joint in rows:
        refs = set(filter(None, deps))
        why = ""
        status = joint_status.get(joint, "kept")
        if status == "lost":
            status, why = "look at this", f"joint '{joint}' is gone. Choose its replacement"
        elif status == "look at this":
            why = f"check joint '{joint}' before playing"
        if refs & moved and status == "kept":
            status = "moved along"
        if refs & changed:
            if kind == "Joint" and name in anchored:
                if anchored[name] in changed:
                    status = "moved along"
            else:
                part = names[min(refs & changed)]
                status, why = "look at this", f"'{part}' changed shape. Check its position in the new model"
                if kind in ("Lift point", "Sling"):
                    why = f"'{part}' changed shape. Check the pick in Lifting gear before lifting"
        if refs & gone:
            part = names[min(refs & gone)]
            status, why = "look at this", f"'{part}' is missing. Check its replacement"
            if kind in MAKERS:
                status, why = "lost", "a wheel or block is missing. Make it again"
        if kind == "Joint":
            if name in issues:
                status, why = "look at this", issues[name] + ". Pick its axis again"
            elif deps[:-2] and all(u in gone for u in deps[:-2]):
                status, why = "lost", "its moving parts are gone. Check the new parts"
            elif status == "moved along" and name not in anchored and deps[:-2]:
                status, why = "look at this", "no picked face confirms this move. Check the axis in Motion"
            joint_status[name] = status
        result.append([kind, name, status, why])
    return result


MAKERS = {"Loop": "track_add", "Track": "track_make", "Digging chain": "digging_chain_make"}


def finish(scene, rows, notes, title, lanes):
    """Check what was actually rebuilt, including failures which depend on fitting a new loop."""
    s = scene.fresing
    have = {kind: {x.name for x in items} for kind, items in
            (("Joint", s.joints), ("Loop", s.tracks), ("Track", s.tracks), ("Digging chain", s.tracks), ("Cable", s.cables), ("Cylinder", s.cylinders))}
    have["Mechanism"] = {m.name for m in s.mechanisms}
    have["Closed ring"] = {r.name for r in s.loops}
    have["Hose"] = have["Drag chain"] = {c.name for c in s.flex}
    have["Drum"] = {d.name for d in s.spools}
    have["Cable guide"] = {g.name for g in s.ground_lays}
    for row in rows:
        kind, name, status, why = row
        if kind in have and name not in have[kind]:
            row[2:] = ["lost", "could not be rebuilt. Make it again"]
        elif status == "lost":
            row[2:] = ["look at this", "a part is missing. Check the parts it uses"]
        elif status != "look at this" and any(f"'{name}'" in n for n in notes):
            row[2:] = ["look at this", "check the update note above"]
    scene[REPORT] = json.dumps(dict(title=title, rows=rows, lanes=lanes))


def combine(first, more):
    """Each copy inventories the whole scene. Keep the strongest outcome for each occurrence."""
    from collections import defaultdict, deque
    order = ("kept", "moved along", "look at this", "lost")
    result = list(first)
    where = defaultdict(deque)
    for i, row in enumerate(first):
        where[tuple(row[:2])].append(i)
    for row in more:
        indices = where[tuple(row[:2])]
        if indices:
            i = indices.popleft()
            if order.index(row[2]) > order.index(first[i][2]):
                result[i] = row
        else:
            result.append(row)
    return result


def report(scene):
    try:
        data = json.loads(scene.get(REPORT, "{}"))
        if isinstance(data, dict) and isinstance(data.get("rows"), list):
            return data
    except (ValueError, TypeError):
        pass
    return {}


def draw(layout, context, rows, applied=False, lanes=()):
    from .ui import wrap
    if not rows:
        return
    box = layout.box()
    box.label(text="Motion", icon="DRIVER")
    for index, lane in enumerate(lanes):
        wrap(box, context, f"1 new lane. Give it a route like its neighbour ‘{lane['name']}’?")
        if applied:
            box.operator("fresing.route_new_lane", text="Give it the same route").index = index
    for status in ("lost", "look at this", "moved along", "kept"):
        group = [r for r in rows if r[2] == status]
        if not group:
            continue
        box.label(text=f"{status.capitalize()} ({len(group)})")
        if status in ("kept", "moved along") and len(group) > 8:
            from collections import Counter
            for kind, count in Counter(r[0] for r in group).items():
                box.label(text=f"{kind} × {count}")
            continue
        for kind, name, _, why in group:
            text = f"{kind} ‘{name}’"
            wrap(box, context, f"{text} – {why}" if why else text)
            if applied and kind in MAKERS and status == "lost":
                box.operator("fresing." + MAKERS[kind], text="Make it again")
    if applied:
        for j in context.scene.fresing.joints:
            if j.motion and j.motion.get(CHECK):
                op = box.operator("fresing.joint_pick_axis", text=f"Pick axis for {j.name}", icon="EYEDROPPER")
                op.for_joint = j.name
