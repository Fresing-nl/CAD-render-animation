"""The test scene of moving water (task 0862b): a pile, a rock and a wheel in the made-up terrain's river. Shared by the test
tour, the PC check, the tests and the guide's picture. The pile and the wheel are the app's own library parts, the wheel drives
through on a Drive step and rolls on its joint; the rock is a plain mesh."""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core.words import plural

R = 0.55                        # the wheel, m
WIDE = 0.36
AT_PILE, AT_ROCK, AT_WHEEL = (-1.0, 22.1), (8.6, 22.7), 3.6     # the river flows along +x there
FROM_Y, TO_Y = 16.6, 28.6
SPEED = 2.0                     # m/s
ANIM = "Wheel through the river"
ROLL = "Wheel roll"


def rock_mesh(seed: int = 3, size=(0.85, 0.7, 0.72)):
    """(points, triangles) of a chipped rock round its middle, m."""
    import bmesh
    bm = bmesh.new()
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
        V = np.array([v.co for v in bm.verts])
        T = np.array([[v.index for v in f.verts] for f in bm.faces])
    finally:
        bm.free()
    rng = np.random.default_rng(seed)
    for _ in range(16):
        n = rng.normal(size=3)
        n /= np.linalg.norm(n)
        V = V - np.clip(V @ n - rng.uniform(0.62, 0.9), 0, None)[:, None] * n * 0.9
    for k, a in ((3.1, .05), (7.3, .025)):
        ph = rng.uniform(0, 6.28, 3)
        V = V * (1 + a * sum(np.sin(k * V[:, i] * 1.3 + k * V[:, (i + 1) % 3] + ph[i]) for i in range(3)))[:, None]
    return V * np.array(size), T


def _rock(scene, t):
    V, T = rock_mesh()
    me = bpy.data.meshes.new("Rock")
    me.from_pydata(V.tolist(), [], T.tolist())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    m = bpy.data.materials.get("Test rock") or bpy.data.materials.new("Test rock")
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0.17, 0.155, 0.135, 1.0)
    b.inputs["Roughness"].default_value = 0.75
    m.diffuse_color = (0.17, 0.155, 0.135, 1.0)
    me.materials.append(m)
    ob = bpy.data.objects.new("Rock", me)
    ob.location = (*AT_ROCK, float(t.height(*AT_ROCK)) + 0.38)
    scene.collection.objects.link(ob)
    return ob


def set_up(scene) -> dict:
    """The terrain with its river, the three things in it with their ticks, the wheel's drive and its animation (not
    built). -> {"pile", "rock", "wheel": objects, "anim": the animation}."""
    from . import animation, drive, joints, maker_terrain, maker_water, moving_water, parts
    maker_terrain.set_up_test(scene)
    t = maker_water.set_up_test(scene)
    foot = float(t.height(*AT_PILE)) - 1.0
    pile = parts.make(scene, "pipe", {"dn": 600, "a": 4600, "run": "straight", "ends": "none"},
                      Matrix.Translation((*AT_PILE, foot)) @ Matrix.Rotation(-math.pi / 2, 4, "Y"), name="Pile")
    wheel = parts.make(scene, "wheel", {"d": 2000 * R, "w": 1000 * WIDE, "style": "truck"},
                       Matrix.Translation((AT_WHEEL, FROM_Y, 3.0)), name="Wheel")
    bpy.context.view_layer.update()
    lie(pile, Vector((*AT_PILE, foot)), upright=True)
    lie(wheel, Vector((AT_WHEEL, FROM_Y, float(t.height(AT_WHEEL, FROM_Y)) + R)), upright=False)
    rock = _rock(scene, t)
    bpy.context.view_layer.update()
    C = middle(wheel)
    joints.create(scene, "ROTATE", parts_of(wheel), C, Vector((-1, 0, 0)), name=ROLL, base=wheel)
    way = [(AT_WHEEL, FROM_Y), (AT_WHEEL, (FROM_Y + TO_Y) / 2), (AT_WHEEL, TO_Y)]
    item = drive.add(scene, wheel, way)
    from ..core import drive_edit as E
    d, _k = E.set_key(drive.read(item), 0, E.SPEED, 0.0, SPEED)
    drive.write(scene, item, d)
    a, b = drive.add_step(scene, item)
    a.name, a.tail, a.fps = ANIM, 1.0, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    r = a.blocks.add()
    r.kind, r.joint, r.start, r.duration, r.easing, r.use_from = "JOINT", ROLL, 0.0, b.duration, "LINEAR", True
    r.to_angle, r.name = (TO_Y - FROM_Y) / R, "The wheel rolls"
    animation.resolve_times(a)
    moving_water.add(scene, [pile, rock, wheel])
    return {"pile": pile, "rock": rock, "wheel": wheel, "anim": a}


def parts_of(root) -> list:
    """The parts of a library part (its mesh objects)."""
    from . import parts
    return [o for o in parts.objects(root).values() if o != root]


def box(ob) -> tuple:
    from . import moving_water
    b = moving_water._box_now(bpy.context.scene, ob)
    return Vector(b[:3]), Vector(b[3:])


def middle(ob) -> Vector:
    lo, hi = box(ob)
    return (lo + hi) / 2


def lie(ob, at: Vector, upright: bool) -> None:
    """Turned so its long way (the pile's) stands, the wheel's axle lies along x; its foot / its middle at ``at``."""
    lo, hi = box(ob)
    size = hi - lo
    k = max(range(3), key=lambda i: size[i]) if upright else min(range(3), key=lambda i: size[i])
    want = 2 if upright else 0
    if k != want:
        ob.matrix_world = Matrix.Rotation(math.pi / 2, 4, "XYZ"[3 - k - want]) @ ob.matrix_world
        bpy.context.view_layer.update()
        lo, hi = box(ob)
    now = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z if upright else (lo.z + hi.z) / 2))
    ob.matrix_world = Matrix.Translation(at - now) @ ob.matrix_world
    bpy.context.view_layer.update()


def camera(scene, name: str = "Tour moving water"):
    """A camera on the bank, over the three things."""
    from . import cameras
    c = cameras.add_camera(scene, "FRONT", 35.0, name, points=np.array([(-3.0, 19.0, 0.0), (10.0, 26.0, 2.0)]))
    eye, at = Vector((9.0, 12.4, 5.6)), Vector((3.7, 22.4, 0.4))
    c.matrix_world = Matrix.Translation(eye) @ (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    c.data.dof.use_dof = False
    scene.camera = c
    return c


def check(scene) -> str:
    """After Build: the water really moved round all three, and it meets the river at the window's edge (a number each)."""
    from . import moving_water as MW
    rt = MW.runtime(scene)
    if not rt.areas:
        raise ValueError("no water moves: " + "; ".join([*rt.why.values(), *rt.left]) or "nothing was laid")
    keep = scene.frame_current
    try:
        f = max(int(scene.frame_end) // 2, 1)
        scene.frame_set(f)
        MW.sync(scene)
        gap, n = edge_gap(scene)
        high = max(moved(x) for x in rt.areas)
        got = sum(len(x.things) for x in rt.areas)
        foam = max(float(x.pic["foam"].max()) for x in rt.areas)
        mud = max(float(x.pic["cloud"].max()) for x in rt.areas)
        band = MW.objects(scene).get("wet")
        wet = len(band.data.vertices) if band is not None else 0
    finally:
        scene.frame_set(keep)
    if not n or gap > 0.1:
        raise ValueError(f"the moving water is {gap:.2f} mm off the river at its edge ({n} points)")
    if high < 0.05:
        raise ValueError(f"the water moves only {high * 1000:.0f} mm up and down")
    if scene.fresing.moving_water.traces and (mud < 0.01 or not wet):
        raise ValueError(f"the wheel stirs up no soil ({mud:.3f} kg/m2) or no part is wet ({wet} points)")
    dx = min(x.patch.dx for x in rt.areas) * 100
    return (f"{plural(got, 'part')} in {plural(len(rt.areas), 'window')} of {dx:g} cm cells, waves over {high * 1000:.0f} mm, foam {foam:.2f}, stirred-up "
            f"soil {mud:.2f} kg/m2, "
            f"{gap:.3f} mm at the edge")


def moved(a) -> float:
    """How far a window's water stands from how it lies without the parts, at most (m)."""
    from ..core import moving_water as core
    from . import maker_terrain, maker_water
    scene = bpy.context.scene
    still = core.lay(maker_terrain.current(scene), maker_water.water(scene), a.win.body, a.win.rect, a.win.dx).picture()
    wet = (a.pic["depth"] > 0.05) & (still["depth"] > 0.05)
    return float(np.abs((a.pic["z"] - still["z"])[wet]).max())


def edge_gap(scene) -> tuple:
    """(the largest step in mm between the moving water and the river's own surface along the windows' borders, points)."""
    from mathutils.bvhtree import BVHTree

    from ..core import water as W
    from . import maker_terrain, maker_water, moving_water as MW
    t, w = maker_terrain.current(scene), maker_water.water(scene)
    worst, n = 0.0, 0
    for a in MW.runtime(scene).areas:
        V, F_, _A = W.surface_mesh(t, w.body(a.win.body))
        tree = BVHTree.FromPolygons(V.tolist(), F_.tolist())
        me = MW.objects(scene)[a.win.body].data
        P = np.empty(len(me.vertices) * 3, np.float32)
        me.attributes["position"].data.foreach_get("vector", P)
        P = P.reshape(-1, 3)
        x0, y0, x1, y1 = a.rect
        e = 1e-4
        inside = (P[:, 0] >= x0 - e) & (P[:, 0] <= x1 + e) & (P[:, 1] >= y0 - e) & (P[:, 1] <= y1 + e)
        on = inside & ((np.abs(P[:, 0] - x0) < e) | (np.abs(P[:, 0] - x1) < e) | (np.abs(P[:, 1] - y0) < e)
                       | (np.abs(P[:, 1] - y1) < e))
        for p in P[on]:
            hit = tree.ray_cast(Vector((float(p[0]), float(p[1]), 100.0)), Vector((0, 0, -1)))[0]
            if hit is not None:
                worst, n = max(worst, abs(hit.z - float(p[2]))), n + 1
    return worst * 1000, n


def compare(scene, n: int = 24, frame: int = 60) -> tuple:
    """([ms per picture on the processor, … on the graphics card when there is one], the largest height between the two in
    mm after ``n`` pictures, why there is no card) for the first window's film from ``frame`` on."""
    import time

    from ..core import moving_water as core
    from . import maker_terrain, maker_water, moving_water as MW
    from . import moving_water_gpu as G
    rt = MW.runtime(scene)
    a = rt.areas[0]
    ps = [rt.parts[k] for k in a.things]
    why = ""
    kinds = [core.Patch]
    try:
        ok, why = G.start()
        if ok:
            ok, why = G.ready()[:2]
        if ok:
            kinds.append(G.CardPatch)
    except Exception as exc:  # noqa: BLE001 - no graphics at all
        why = str(exc)
    ms, Z = [], []
    for cls in kinds:
        p = core.lay(maker_terrain.current(scene), maker_water.water(scene), a.win.body, a.win.rect, a.win.dx, cls=cls,
                     **MW._choices(scene))
        p.start([(q.thing, q.at(frame)) for q in ps])
        p.picture()
        t0 = time.perf_counter()
        for k in range(1, n + 1):
            p.frame([(q.thing, q.at(frame + k)) for q in ps])
            z = p.picture()["z"]
        ms.append((time.perf_counter() - t0) / n * 1000)
        Z.append((np.array(z), np.array(p.picture()["depth"])))
        if getattr(p, "trouble", ""):
            why = p.trouble
    far = 0.0
    if len(Z) > 1:
        wet = (Z[0][1] > 0.05) & (Z[1][1] > 0.05)
        far = float(np.abs(Z[0][0] - Z[1][0])[wet].max()) * 1000
    return ms, far, why
