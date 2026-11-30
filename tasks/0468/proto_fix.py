"""Study 0468 prototype: a joint touches only the parts it affects.

Loaded by ``joint_click.py`` with the option ``fix`` (monkeypatches of the installed app, nothing in the app changed).
Three fixes, each switchable (option ``fix=A,B,C``; ``fix`` alone = all):

A  ``joint_show`` – "what this joint moves" (task 0290): the moved parts are found by name with
   ``bpy.data.objects.get`` – a search of the whole file per name (40 ns per object: 4 ms at 100k objects) – for every
   moved part, three times at EVERY redraw of the 3D view (``_draw``: main, riders, ``_arrow``): moved parts x objects.
   Fix: one name -> object map per file state (one pass, ~30 ms at 80k objects; rebuilt after undo / load / when the
   object count changes), the arrow's size worked out once per show, the panel's "n parts hidden" from the shown lists
   (``hidden_count`` built a parent -> children map of the whole file at every redraw of the joint's panel).

B  ``joints.create`` – the CAD pose for only the chain that matters: today ``cad_pose`` puts EVERY joint to 0, resets
   EVERY free move (a matrix compare per model object, twice), wakes every hidden part, clears the built animation and
   updates the whole scene three times. A new joint's place depends only on its moving parts, its base and the clicked
   part: their parent chains. Fix: only the joints and free moves on those chains are put to their CAD place (and
   back), places are worked out from the parent chain (no scene update needed); only when something on a chain was
   moved is the scene updated once (the old way). The built animation is cleared only when one is built.

C  ``build.ensure_bases`` – a pass over every object at every joint for projects made before 0.2: done once per
   project (a scene flag), not per joint.
"""
from __future__ import annotations

import contextlib
import importlib

import bpy
from mathutils import Matrix

P = None
STATE = {"gen": 0, "map": None, "map_key": None}


def mod(name):
    return importlib.import_module(P + "." + name)


@bpy.app.handlers.persistent
def _bump(*_a):
    STATE["gen"] += 1
    STATE["map"] = None


def name_map():
    """{name: object} of the whole file, made once per file state."""
    objs = bpy.data.objects
    key = (STATE["gen"], len(objs))
    if STATE["map"] is None or STATE["map_key"] != key:
        STATE["map"] = {o.name: o for o in objs}
        STATE["map_key"] = key
    return STATE["map"]


# ---------------------------------------------------------------------------------------------------------------------
# A: joint_show
# ---------------------------------------------------------------------------------------------------------------------

def fix_a():
    js = mod("blender.joint_show")
    build = mod("blender.build")
    from mathutils import Vector

    def _objects(names):
        m = name_map()
        out = []
        for n in names:
            o = m.get(n)
            try:
                if o is not None and o.name == n and o.type == "MESH":
                    out.append(o)
            except ReferenceError:
                STATE["map"] = None
        return out

    real_show = js.show

    def show(scene, kind, name):
        real_show(scene, kind, name)
        js._S["size"] = None                          # the arrow's size: once per show

    def _arrow():
        joints = mod("blender.joints")
        linkages = mod("blender.linkages")
        scene = bpy.context.scene
        s = scene.fresing
        if js._S["kind"] == "joint":
            j = s.joints.get(js._S["name"])
        else:
            m = s.mechanisms.get(js._S["name"])
            j = linkages.input_joint(scene, m) if m is not None else None
        if j is None or j.frame is None:
            return None
        o, d = joints.axis_world(j)
        size = js._S.get("size")
        if size is None:
            size = 0.3
            obs = _objects(js._S["main"])
            if obs:
                mn, mx = build.world_bounds(obs)
                size = max(0.05, 0.35 * (Vector(mx) - Vector(mn)).length)
            js._S["size"] = size
        return o, d, size, j.kind == "ROTATE"

    real_hidden = js.hidden_count

    def hidden_count(scene, j):
        if js._S["kind"] == "joint" and js._S["name"] == j.name:     # the shown joint: its lists are there
            obs = _objects(js._S["main"]) + _objects(js._S["riders"])
            return sum(1 for o in obs if not o.visible_get())
        return real_hidden(scene, j)

    js._objects = _objects
    js.show = show
    js._arrow = _arrow
    js.hidden_count = hidden_count


# ---------------------------------------------------------------------------------------------------------------------
# B: the CAD pose of the chains only
# ---------------------------------------------------------------------------------------------------------------------

def chain(ob):
    out = []
    while ob is not None:
        out.append(ob)
        ob = ob.parent
    return out


def world_now(ob) -> Matrix:
    """World matrix from the parent chain's own numbers (no scene update needed; no constraints on parts)."""
    M = Matrix.Identity(4)
    for x in reversed(chain(ob)):
        M = M @ x.matrix_parent_inverse @ x.matrix_basis if x.parent is not None else x.matrix_basis.copy()
    return M


def fix_b():
    J = mod("blender.joints")
    build = mod("blender.build")
    animation = mod("blender.animation")
    STATS = STATE.setdefault("b", [])

    @contextlib.contextmanager
    def cad_pose_of(scene, objs):
        """The CAD pose for the parent chains of ``objs`` only. Yields True when the scene had to be updated."""
        on = {}
        for ob in objs:
            for x in chain(ob):
                on[x.name] = x
        motions = {j.motion.name: j for j in scene.fresing.joints if j.motion is not None}
        js = [motions[n] for n in on if n in motions]
        values = {j.name: J.get_value(j) for j in js if not j.follows}
        followers = [j for j in js if j.follows]
        changed = any(abs(v) > 1e-12 for v in values.values()) or bool(followers)
        moved = {}
        for x in on.values():
            if x.get(build.PROP_KIND) in build.MODEL_KINDS and not x.get(build.PROP_ROOT):
                rest = build.rest_basis(x)
                if not J._same(x.matrix_basis, rest):
                    moved[x.name] = x.matrix_basis.copy()
        links = {}
        linkages = mod("blender.linkages")
        for m in scene.fresing.mechanisms:
            for ln in m.links:
                e = ln.empty
                if e is not None and e.name in on:
                    links[e.name] = (tuple(e.location), tuple(e.rotation_euler))
        if links:
            linkages._STATE["cad"] += 1
        if s_baked(scene):
            animation.clear_keys(scene)
            changed = True
        muted = J._mute_couplings(scene, True, only={j.motion.name for j in followers}) if followers else []
        for j in js:
            J.set_value(j, 0.0, use_limits=False)
        for n in moved:
            on[n].matrix_basis = build.rest_basis(on[n])
        for n in links:
            e = on[n]
            e.location = (0.0, 0.0, 0.0)
            e.rotation_euler = (0.0, 0.0, 0.0)
        changed = changed or bool(moved) or bool(links)
        STATS.append({"chain": len(on), "joints on it": len(js), "moved": len(moved), "updated": changed})
        if changed:
            J._update(scene)
        try:
            yield changed
        finally:
            for n, (loc, rot) in links.items():
                on[n].location, on[n].rotation_euler = loc, rot
            if links:
                linkages._STATE["cad"] = max(0, linkages._STATE["cad"] - 1)
            for n, mb in moved.items():
                if n in bpy.data.objects:
                    on[n].matrix_basis = mb
            for j in js:
                if j.name in values and j.motion is not None:
                    J.set_value(j, values[j.name], use_limits=False)
            if muted:
                J._mute_couplings(scene, False, only=muted)
            if changed:
                J._update(scene)

    def s_baked(scene):
        return bool(scene.fresing.anim_baked)

    def _attach(ob, motion, motion_world):
        world = world_now(ob)
        if not isinstance(ob.get(build.PROP_CAD_PARENT), bpy.types.Object):
            if ob.parent is None or ob.parent.get(build.PROP_KIND) in build.JOINT_KINDS:
                raise RuntimeError(f"{ob.name} has no CAD parent")
            ob[build.PROP_CAD_PARENT] = ob.parent
            mod("blender.logic").drop_tree_cache()
        ob.parent = motion
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = motion_world.inverted() @ world
        build.set_mat(ob, build.PROP_REST_BASIS, ob.matrix_basis)

    def create(scene, kind, objs, origin, direction, name="", base=None, ref=None, stack=True, allow_empty=False,
               frame_world=None):
        if J.in_batch(scene):                       # model updates / the demo: the old way
            return REAL["create"](scene, kind, objs, origin, direction, name=name, base=base, ref=ref, stack=stack,
                                  allow_empty=allow_empty, frame_world=frame_world)
        objs = [ob for ob in objs if ob is not None]
        objs = [ob for ob in objs if not any(o is not ob and J._is_cad_ancestor(o, ob) for o in objs)]
        if base is None and stack and objs:
            below, reason = J.stack_info(scene, objs)
            if reason:
                raise RuntimeError(reason)
            if below is not None:
                base = below.motion
        if base is None and objs:
            base = J.default_base(objs)
        reason = J.check_members(scene, objs, base, allow_empty=allow_empty)
        if reason:
            raise RuntimeError(reason)
        if not objs and base is None:
            raise RuntimeError("A joint that moves nothing needs something to sit on")
        s = scene.fresing
        if not scene.get("fr_bases_ok"):            # fix C's scene flag (fix_c), checked here too
            build.ensure_bases(scene)
            scene["fr_bases_ok"] = True
        label = objs[0].get(build.PROP_NAME, objs[0].name) if objs else (name or "Joint")
        name = J.unique_name(scene, name or f"{label} {'rotate' if kind == 'ROTATE' else 'slide'}")
        size = J._model_size(scene) * 0.08
        collection = (base.users_collection[0] if base is not None and base.users_collection
                      else objs[0].users_collection[0])
        ref = ref if ref is not None else base
        ref_world = world_now(ref) if ref is not None else None
        if frame_world is not None:
            local = ref_world.inverted() @ frame_world if ref is not None else frame_world.copy()
        else:
            local = J._local_axis(ref_world, origin, direction)
        with cad_pose_of(scene, [x for x in [*objs, base, ref] if x is not None]):
            for ob in objs:
                other = J.joint_of_object(scene, ob)
                if other is not None:
                    J._remove_member(other, ob)
                    J._detach(ob)
            frame = J._new_empty(f"Joint {name}", "joint_frame", collection, size, "SINGLE_ARROW")
            motion = J._new_empty(f"Joint {name} (motion)", "joint", collection, size * 0.4, "PLAIN_AXES")
            frame.parent = base
            frame.matrix_parent_inverse = Matrix.Identity(4)
            world = J._world_axis(world_now(ref) if ref is not None else None, local)
            base_world = world_now(base) if base is not None else Matrix.Identity(4)
            frame.matrix_basis = base_world.inverted() @ world
            motion.parent = frame
            motion.matrix_parent_inverse = Matrix.Identity(4)
            motion.matrix_basis = Matrix.Identity(4)
            motion.rotation_mode = "XYZ"
            motion[J.VALUE] = 0.0
            J._add_driver(motion, kind)
            try:
                motion.hide_set(True)
            except RuntimeError:
                pass
            j = s.joints.add()
            j["name"] = name
            j["_old_name"] = name
            j.kind = kind
            j.frame = frame
            j.motion = motion
            frame["fr_joint"] = name
            motion["fr_joint"] = name
            for ob in objs:
                _attach(ob, motion, world)
                m = j.members.add()
                m.obj = ob
        J.sync_base(j)
        J.apply_limits(j, J._model_size(scene))
        s.joints_index = len(s.joints) - 1
        return j

    REAL["create"] = J.create
    J.create = create


REAL: dict = {}


# ---------------------------------------------------------------------------------------------------------------------
# C: ensure_bases once per project
# ---------------------------------------------------------------------------------------------------------------------

def fix_c():
    build = mod("blender.build")
    real = build.ensure_bases

    def ensure_bases(scene):
        if scene.get("fr_bases_ok"):
            return 0
        n = real(scene)
        scene["fr_bases_ok"] = True
        return n
    build.ensure_bases = ensure_bases


def install(pkg: str, which: str = "A,B,C") -> list:
    global P
    P = pkg
    for lst in (bpy.app.handlers.undo_post, bpy.app.handlers.redo_post, bpy.app.handlers.load_post):
        if _bump not in lst:
            lst.append(_bump)
    done = []
    for k in which.split(","):
        {"A": fix_a, "B": fix_b, "C": fix_c}[k.strip()]()
        done.append(k.strip())
    return done
