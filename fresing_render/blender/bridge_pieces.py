"""A great bridge in the scene (task 1035e): its objects from ``core.bridge_build``, its looks, and – where it opens – the app's ordinary joints under ONE lead joint
"<name> open" (0 … 100: one degree of its lever is one percent). ``make``, ``set_open``, ``get_open``, ``refresh``, ``remove``. The note: ``tasks/1035/e-API.md``."""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import bridge_build as BB
from ..core import bridge_plan as BP
from . import bridge_looks as LK
from . import build, joints
from . import rail_work_looks as WL
from .maker_doors import _mark, _set_place

TAG, PART, SEEN, KIND = "fr_bridge", "fr_bridge_part", "fr_bridge_detail", "fr_bridge_kind"
WORDS = {"fixed": "bridge", "span": "span"}
OLD = {"steel_arch": "grey", "truss": "green", "suspension": "orange", "swing": "dark", "lift": "green", "bascule": "red", "viaduct": "dark"}
NEW = {"steel_arch": "light", "truss": "light", "suspension": "light", "swing": "light", "lift": "light", "bascule": "blue", "stayed": "light", "draw": "dark"}


def paint_of(p: BP.Plan) -> tuple:
    """The colour of its steel: chosen, else by its kind and age."""
    mapped = str(p.tags.get("bridge:colour") or p.tags.get("colour") or "").strip().lower()
    c = p.edits.get("paint", mapped)
    if isinstance(c, (tuple, list)) and len(c) >= 3:
        return tuple(float(v) for v in c[:3])
    if isinstance(c, str) and c in LK.PAINTS:
        return LK.PAINTS[c]
    # Regional defaults are guesses. A repaint changes the finish independently
    # of the construction (a new coat on riveted iron retains its rivets).
    if p.year < 1955:
        return LK.PAINTS[OLD.get(p.kind, "dark")]
    if p.year < 1990:
        return LK.PAINTS["green" if p.country in ("GB", "US", "CA") else "grey"]
    if p.kind in ("draw", "lift", "swing") and p.country in ("NL", "BE"):
        return LK.PAINTS["blue"]
    return LK.PAINTS[NEW.get(p.kind, "light")]


def _fill(me, d: dict, origin) -> None:
    from .rail_works import fill
    from .rails import _attr
    fill(me, {**d, "co": d["co"] - origin})
    if len(d["co"]):
        on = np.zeros((len(d["co"]), 3), np.float32)
        on[:, :2] = d["on"]
        _attr(me, LK.ON, "FLOAT_VECTOR").data.foreach_set("vector", on.ravel())
    me.update()


def _dress(ob, p: BP.Plan) -> None:
    ob[WL.AGE] = float(np.clip((2026 - p.year) / 90.0, 0.08, 1.0)) if "age" not in p.edits else float(np.clip(p.edits["age"], 0.0, 1.0))
    ob[WL.RUST] = float(p.edits.get("rust", 0.25 * ob[WL.AGE]))
    ob[WL.PAINT] = paint_of(p)
    ob[LK.WIDTH] = p.deck.road
    wet = [o.level for o in p.over if o.kind == "water"]
    ob[LK.WATER] = float(max(wet)) if wet else -1e6
    ob[LK.OPEN] = LK.SHIFT
    ob[LK.LIT] = 1.0 if p.edits.get("lit") else 0.0


def roots(scene) -> list:
    return [ob for ob in scene.objects if ob.get(TAG) and ob.get(build.PROP_ROOT)]


def parts(root) -> dict:
    """{part's name: its object}."""
    return {ob[PART]: ob for ob in root.children_recursive if PART in ob}


def lead(scene, root):
    """The joint that opens it, or None."""
    n = root.get("fr_bridge_lead", "")
    return joints.find(scene, n) if n else None


def make(scene, plan: BP.Plan, detail: str = "near", collection=None, name: str = ""):
    """The bridge as objects under one root. A plan that cannot be built raises RuntimeError with its sentence."""
    if plan.reason:
        raise RuntimeError(plan.reason)
    from . import clash
    b = BB.build(plan, detail)
    name = name or f"{plan.spec.name} {plan.key}"
    col = collection or scene.collection
    mid = plan.world(np.array([(0.5 * plan.L, 0.0, float(plan.road(0.5 * plan.L)))]))[0]
    root = bpy.data.objects.new(name, None)
    root.empty_display_size = 2.0
    col.objects.link(root)
    uid = f"fr-{plan.name}"
    _mark(root, "assembly", uid, name)
    root[build.PROP_ROOT] = True
    root[build.PROP_UID_SCOPE] = ""
    root[TAG], root[KIND], root[SEEN] = plan.key, plan.kind, detail
    _set_place(root, Matrix.Translation(Vector(mid)))
    clash.leave_out(root)
    mats = LK.materials(plan.edits.get("stone", "stone"))
    moving = {q.part: q for q in b.motions}
    obs = {}
    for k, d in b.parts.items():
        q = moving.get(k)
        at = np.array(q.at) if q is not None else mid          # a moving piece's own point = its axle
        me = bpy.data.meshes.new(f"FR bridge {plan.key} {k}")
        for m in mats:
            me.materials.append(m)
        words = q.words + " " + k.split(" ", 1)[1] if q is not None and " " in k else WORDS.get(k, k)
        ob = bpy.data.objects.new(f"{name} {words.lower()}", me)
        col.objects.link(ob)
        _mark(ob, "part", f"{uid}/{k}", f"{name} {words.lower()}")
        ob[PART] = k
        ob.parent = root
        _set_place(ob, Matrix.Translation(Vector(at - mid)))
        _fill(me, d, at)
        _dress(ob, plan)
        obs[k] = ob
    if b.motions:
        _joints(scene, root, plan, b, obs, name)
    return root


def _joints(scene, root, plan, b, obs, name) -> None:
    turning = [q for q in b.motions if q.kind != "STRETCH" and q.part in obs]
    made = {}
    with joints._batch(scene, objs=[]):
        joints.batch_made(scene, [root, *obs.values()])
        at = turning[0].at
        lj = joints.create(scene, "ROTATE", [], Vector(at), Vector((0, 0, 1)), name=f"{name} open", base=root, ref=root, allow_empty=True, stack=False)
        top = lj.name
        j = joints.find(scene, top)
        j.use_limits = True
        j.rot_min, j.rot_max = 0.0, math.radians(100.0)
        for q in turning:
            base = joints.find(scene, made[q.on]).motion if q.on else root
            j = joints.create(scene, q.kind, [obs[q.part]], Vector(q.at), Vector(q.axis), name=f"{name} {q.part}", base=base, ref=base, stack=False)
            made[q.part] = j.name
            j = joints.find(scene, j.name)
            j.use_limits = False
            joints.set_follows(scene, j, top, ratio=1.0)
            k = 1000.0 if q.kind == "SLIDE" else 1.0
            joints.set_curve(scene, joints.find(scene, made[q.part]), [(x, y * k) for x, y in q.steps])
        motion = joints.find(scene, top).motion
        for q in b.motions:
            if q.kind == "STRETCH" and q.part in obs and q.by in made:       # a rope grows as the span goes
                ob = obs[q.part]
                fc = ob.driver_add("scale", 2)
                joints._scripted(fc, joints.find(scene, made[q.by]).motion, joints.expression(q.per, 1.0))
        for ob in obs.values():                            # its lamps know how far it is open
            fc = ob.driver_add(f'["{LK.OPEN}"]')
            joints._scripted(fc, motion, joints.expression(1.0 / math.radians(100.0), LK.SHIFT))
    root["fr_bridge_lead"] = top


def set_open(scene, root, percent: float) -> float:
    """Open it ``percent`` (0 … 100) – what the one slider does. Returns what it stands at."""
    j = lead(scene, root)
    if j is None:
        return 0.0
    return math.degrees(joints.set_value(j, math.radians(float(np.clip(percent, 0.0, 100.0)))))


def get_open(scene, root) -> float:
    j = lead(scene, root)
    return math.degrees(joints.get_value(j)) if j is not None else 0.0


def refresh(root, plan: BP.Plan, detail: str) -> int:
    """The same bridge seen from nearer or farther: only its meshes are written again. Returns its triangles."""
    b = BB.build(plan, detail)
    have = parts(root)
    if plan.reason or set(b.parts) != set(have):
        raise RuntimeError(plan.reason or "The bridge has other pieces now: make it again.")
    moving = {q.part: q for q in b.motions}
    mid = np.array(root.matrix_basis.translation)
    for k, d in b.parts.items():
        ob = have[k]
        _fill(ob.data, d, np.array(moving[k].at) if k in moving else mid)
        _dress(ob, plan)
    root[SEEN] = detail
    return b.triangles


def remove(scene, root) -> None:
    """Take it away with its joints."""
    obs = [root, *(ob for ob in root.children_recursive)]
    mine = [ob for ob in obs if PART in ob or ob is root]
    names = [j.name for j in scene.fresing.joints if j.frame in obs]
    if names:
        joints.remove_many(scene, names, gone=mine)
    meshes = {ob.data for ob in mine if ob.type == "MESH" and ob.data.users == 1}
    bpy.data.batch_remove([*mine, *meshes])
