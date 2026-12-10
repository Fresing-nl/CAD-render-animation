"""T: what a travelling vessel costs in Blender (bpy module, no graphics card) against today's standing one.

Rigs (each a vessel empty + its pivot child, the model roots on the pivot by a Child Of, as blender/vessel_motion.py):
* ``none``: no vessel motion (the model stands);
* ``sine``: today's rig, built with the app's own ``vessel_motion._channel`` (a time driver + one built-in sine
  modifier per wave; North Sea, 124 x 28 m, bow quarter; the terms of 0403's ``spec_motion``);
* ``keys``: a travelling vessel – location x, y, z and rotation x, y, z keyed at Build (LINEAR, one key per frame, no
  driver, nothing in Python at playback, scripts-off safe), 10 kn and a 90° turn;
* ``keys thinned``: the same, thinned to 1 mm / 0.01° (keys.py);
* ``x3``: three vessels (the model on the first, a small model of 60 boxes on the others).

Measured: ms per ``scene.frame_set`` (one change at a time, 60 changes x 3 passes after a warm-up; the median), and the
Build time of writing the keys (median of 5). Small scene = 200 boxes on one root; stress = the PC check's invented
~11,000-part assembly (``work/stress.blend`` from make_stress.py).
taskset -c 1 ~/venv/bin/python tasks/0597/travel/measure_blender.py small|stress -> results/blender_<mode>.json"""
import json, math, os, statistics, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
import numpy as np  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

from common import rows, psi_of, RESULTS, MACHINE, WORK  # noqa: E402
import track as TR, travel, keys as K, vm0403 as V  # noqa: E402

MODE = sys.argv[-1] if sys.argv[-1] in ("small", "stress") else "small"
FPS = 25
R = rows("NORTH_SEA", 45.0)


def vm_app():
    from fresing_render.blender import vessel_motion as VMA
    return VMA


def empty(name, parent=None):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    return ob


def child_of(ob, target):
    con = ob.constraints.new("CHILD_OF")
    con.name = "FR vessel motion"
    con.set_inverse_pending = False
    con.target = target
    con.inverse_matrix = Matrix.Identity(4)


def small_model(name, n, at=(0.0, 0.0)):
    root = empty(name)
    me = bpy.data.meshes.new(name + " box")
    me.from_pydata([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    for i in range(n):
        ob = bpy.data.objects.new(f"{name} part {i}", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = root
        ob.location = (at[0] + (i % 20) * 3.0 - 30.0, at[1] + (i // 20) * 3.0 - 15.0, 2.0)
    return root


def sine_rig(name, scene):
    """Today's rig, with the app's own channel writer (time driver + sine modifiers)."""
    VMA = vm_app()
    mo, _z = V.spec_motion(R, 124.0, 28.0)
    v = empty(name)
    v.rotation_mode = "XYZ"
    VMA._channel(scene, v, "location", 2, 0.0, mo.heave.terms)
    VMA._channel(scene, v, "rotation_euler", 0, 0.0, mo.roll.terms)
    VMA._channel(scene, v, "rotation_euler", 1, 0.0, mo.pitch.terms)
    piv = empty(name + " pivot", v)
    return piv, {"terms": [len(mo.heave.terms), len(mo.roll.terms), len(mo.pitch.terms)]}


def track_of(secs, offset=0.0):
    tr = TR.turn(10 * TR.KNOT, psi_of(0.0), psi_of(90.0), math.radians(1.0), 10.0, secs, FPS, y0=offset)
    n = int(round(secs * FPS)) + 1
    return TR.Track(*(getattr(tr, f)[:n] for f in ("t", "x", "y", "psi", "u", "v", "r")))


INTERP = None


def write_keys(ob, tr, chans, thin):
    """Keys on location / rotation_euler at frames 1 + t * fps (LINEAR)."""
    global INTERP
    ad = ob.animation_data_create()
    act = bpy.data.actions.new(ob.name + " motion")
    ad.action = act
    frames = 1.0 + tr.t * FPS
    n_keys = 0
    for c, vals in chans.items():
        path, idx = ("location" if c.startswith("loc") else "rotation_euler"), "xyz".index(c[-1])
        fc = ob.driver_add if False else None
        fc = ob.keyframe_insert(path, index=idx, frame=1.0) and None
        fcurve = next(f for f in _fcurves(ob) if f.data_path == path and f.array_index == idx)
        fcurve.keyframe_points.clear()
        sel = K.thin(tr.t, vals, K.TOL[c]) if thin else np.arange(len(vals))
        kp = fcurve.keyframe_points
        kp.add(len(sel))
        co = np.empty(2 * len(sel), np.float32)
        co[0::2], co[1::2] = frames[sel], vals[sel]
        kp.foreach_set("co", co)
        if INTERP is None:
            INTERP = kp[0].bl_rna.properties["interpolation"].enum_items["LINEAR"].value
        kp.foreach_set("interpolation", np.full(len(sel), INTERP, np.int32))
        fcurve.update()
        n_keys += len(sel)
    return n_keys


def _fcurves(ob):
    ad = ob.animation_data
    act = ad.action
    try:
        return list(act.fcurves)
    except AttributeError:                       # layered actions (Blender 4.4+): the slot's channel bag
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
        return list(cb.fcurves)


def key_rig(name, secs, thin, offset=0.0):
    v = empty(name)
    v.rotation_mode = "XYZ"
    tr = track_of(secs, offset)
    h, r, p = travel.motion(R, tr, 124.0, 28.0)
    chans = K.channels(tr, h, r, p)
    n = write_keys(v, tr, chans, thin)
    piv = empty(name + " pivot", v)
    return piv, {"keys": n}


def frame_cost(scene, n=60, passes=3):
    scene.frame_set(1)
    for f in range(2, 12):
        scene.frame_set(f)                      # warm-up
    got = []
    for _ in range(passes):
        scene.frame_set(1)
        for f in range(2, 2 + n):
            t = time.perf_counter()
            scene.frame_set(f)
            got.append((time.perf_counter() - t) * 1000)
    return round(statistics.median(got), 3)


def check_moves(scene, ob):
    scene.frame_set(1)
    a = ob.matrix_world.copy()
    scene.frame_set(200)
    b = ob.matrix_world.copy()
    return round((a.translation - b.translation).length, 3)


def fresh():
    if MODE == "stress":
        bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "stress.blend"))
        scene = bpy.context.scene
        roots = [ob for ob in scene.objects if ob.parent is None]
        probe = max(scene.objects, key=lambda o: len(o.name) if o.type == "MESH" else -1)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        roots = [small_model("Model", 200)]
        probe = roots[0].children[0]
    scene.render.fps, scene.render.fps_base = FPS, 1.0
    scene.frame_start, scene.frame_end = 1, 1 + 600 * FPS
    return scene, roots, probe


def setup(kind):
    scene, roots, probe = fresh()
    info = {"objects": len(scene.objects)}
    if kind == "none":
        return scene, info, probe
    many = kind.endswith("x3")
    thin = "thinned" in kind
    rigs = []
    for i in range(3 if many else 1):
        if kind.startswith("sine"):
            piv, inf = sine_rig(f"FR Vessel {i}", scene)
        else:
            piv, inf = key_rig(f"FR Vessel {i}", 600.0, thin, offset=400.0 * i)
        rigs.append(inf)
        if i == 0:
            for rt in roots:
                child_of(rt, piv)
        else:
            child_of(small_model(f"Other {i}", 60), piv)
    info["rigs"] = rigs
    info["objects"] = len(scene.objects)
    return scene, info, probe


out = {"machine": MACHINE, "mode": MODE, "blender": bpy.app.version_string, "frame_change_ms": {}, "setup": {}}
KINDS = ("none", "sine", "keys", "keys thinned", "sine x3", "keys x3", "keys thinned x3")
REPEAT = int(os.environ.get("T_REPEAT", "1"))   # whole set-ups repeated, interleaved; the median per kind
raw = {k: [] for k in KINDS}
for kind in [k for _ in range(REPEAT) for k in KINDS]:
    scene, info, probe = setup(kind)
    raw[kind].append(frame_cost(scene))
    out["frame_change_ms"][kind] = round(statistics.median(raw[kind]), 3)
    out.setdefault("frame_change_ms_each_setup", {})[kind] = raw[kind]
    info["probe_moved_m_frame1_to_200"] = check_moves(scene, probe)
    out["setup"][kind] = info
    print(kind, out["frame_change_ms"][kind], info, flush=True)

# Build: writing the keys of one vessel (60 s and 10 min), median of 5, in an empty file
build = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
for secs in (60.0, 600.0):
    tr = track_of(secs)
    for thin in (False, True):
        def once():
            v = empty("FR build test")
            h, r, p = travel.motion(R, tr, 124.0, 28.0)
            n = write_keys(v, tr, K.channels(tr, h, r, p), thin)
            act = v.animation_data.action
            bpy.data.objects.remove(v)
            bpy.data.actions.remove(act)
            return n
        ts, n = [], 0
        for _ in range(5):
            t0 = time.perf_counter()
            n = once()
            ts.append(time.perf_counter() - t0)
        build[f"{secs:.0f} s {'thinned' if thin else 'every frame'}"] = {"keys": n,
                                                                       "seconds_one_vessel": round(statistics.median(ts), 3)}
out["build_one_vessel_motion_plus_keys"] = build
json.dump(out, open(os.path.join(RESULTS, f"blender_{MODE}.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
