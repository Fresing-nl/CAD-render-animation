"""Test tour set "trailers": couple, drive, steer, reverse (task 0884c) – its build and its stops.

The app's own vehicles on an invented yard: two tractors with the same long pole trailer take the same tight corner, one with its axles held
straight and one with axles that steer, each on the strip of ground it needs; a semi-trailer is backed to a dock; a tractor fetches a trailer.
``corner``, ``dock``, ``fetches`` and the checks are shared with the PC check, the tests and the owner's clip."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _check, _look, _shot, _update, stop, tour_set
from .vehicle_ride import side_camera

CORNER, DOCK, FETCH = "Two pole trailers round a corner", "Backed to a dock", "A trailer is fetched"
BESIDE = (34.0, -34.0)                  # the second corner lies there
BEND = 11.0                             # m: the bend's radius at the truck
EASE = 5.0                              # m: from straight on to that radius
DOCK_AT = (0.0, 90.0)                   # the dock's wall, its way out is +x
FETCH_AT = (0.0, -90.0)


def way(at=(0.0, 0.0), run: float = 34.0, off: float = 34.0) -> list:
    """East, a tight bend to the left, north: the steering wheel is turned within ``EASE`` metres, so it need not brake for it."""
    x, y = at
    n, k = 240, 1.0 / BEND
    step = (math.pi / 2 * BEND + EASE) / n
    bend, px, py, turn = [(0.0, 0.0)], 0.0, 0.0, 0.0
    for i in range(n):
        s = (i + 0.5) * step
        turn += k * min(s / EASE, 1.0, (n * step - s) / EASE) * step
        px, py = px + math.cos(turn) * step, py + math.sin(turn) * step
        bend.append((px, py))
    x0 = x + run + BEND - px
    y1 = y + bend[-1][1]
    return [(x, y), (x + run * 0.5, y), (x0 - 4.0, y), (x0 - 1.5, y), *((x0 + u, y + v) for u, v in bend[::20]), (x + run + BEND, y1 + 1.5), (x + run + BEND, y1 + 4.0),
            (x + run + BEND, y + BEND + off * 0.7), (x + run + BEND, y + BEND + off)]


def mesh(scene, name, verts, faces, colour, rough: float = 0.85):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*colour, 1.0)
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree is not None else None
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
    me.materials.append(m)
    return ob


def boxes(scene, name, rows, colour):
    """One mesh of boxes: (x, y, z of the foot, length, width, height)."""
    v, f = [], []
    for x, y, z, a, b, c in rows:
        n = len(v)
        v += [(x + i * a / 2, y + j * b / 2, z + k * c) for i in (-1, 1) for j in (-1, 1) for k in (0, 1)]
        f += [tuple(n + q for q in s) for s in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4))]
    return mesh(scene, name, v, f, colour)


def yard(scene) -> None:
    mesh(scene, "Test yard", [(x, y, 0.0) for x in (-80.0, 130.0) for y in (-125.0, 125.0)], [(0, 2, 3, 1)], (0.085, 0.09, 0.095))


def _vehicle(scene, kind, at, heading=0.0, **choices):
    from .. import vehicles
    return vehicles.add(scene, vehicles.SP.new(kind, **choices), (*at, 0.0), heading, parts=True, lights=False)


def _animation(scene, name):
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = name, 1.5, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return a


def corner(scene, only=(0, 1)):
    """The same truck and trailer twice, on the same bend: held straight, and steering by itself (``only`` = one of them). -> the animation."""
    from .. import combo_room, drive, vehicle_combos as VC
    from ...core import vehicle_combos as C
    a = _animation(scene, CORNER)
    kerb, posts = [], []
    for at, how in [(((0.0, 0.0), C.STIFF), (BESIDE, C.OWN))[k] for k in only]:
        truck = _vehicle(scene, "truck", at, body="tractor")
        trailer = _vehicle(scene, "semi_long", (at[0] - 14.0, at[1]), design="semi_long_pole", length=16.0)
        pair = VC.couple(scene, truck, trailer)
        if how != C.OWN:
            pair.steers = how
        item = drive.add(scene, truck, way(at), 0.0)
        item.speed = 2.8
        b = drive.add_step(scene, item)[1]
        b.start_rule, b.start = "AT", 0.0
        x, y = at[0] + 34.0 + BEND, at[1]
        for side, r in ((1, 4.6), (-1, 4.0)):                       # the road's edges, painted
            way_ = [(px, py + side * r) for px, py in ((at[0] - 18.0, y), (at[0] + 34.0 - (6.0 if side > 0 else 0.0), y))]
            kerb.append(((way_[0][0] + way_[1][0]) / 2, way_[0][1], 0.004, way_[1][0] - way_[0][0], 0.14, 0.002))
            kerb.append((x - side * r, y + BEND + 17.0 + (3.0 if side > 0 else 0.0), 0.004, 0.14, 34.0 + (6.0 if side > 0 else 0.0), 0.002))
        posts += [(x - BEND + 4.95 * math.sin(q), y + BEND - 4.95 * math.cos(q), 0.0, 0.16, 0.16, 2.2) for q in (math.radians(d) for d in (30, 45, 60, 75, 90))]
    boxes(scene, "Test road edges", kerb, (0.75, 0.75, 0.72))
    boxes(scene, "Test posts", posts, (0.75, 0.32, 0.03))
    _update()
    for item in list(drive.items(scene))[-2:]:
        combo_room.make(scene, item)
    return a


def dock(scene):
    """A semi-trailer in front of a loading dock: Back it in. -> the animation."""
    from .. import vehicle_combos as VC
    a = _animation(scene, DOCK)
    x, y = DOCK_AT
    boxes(scene, "Test hall", [(x - 5.0, y, 0.0, 10.0, 34.0, 6.5)], (0.42, 0.45, 0.48))
    boxes(scene, "Test dock doors", [(x + 0.03, y + 7.0 * k, 1.15, 0.06, 2.9, 3.1) for k in (-1, 0, 1)], (0.86, 0.86, 0.84))
    boxes(scene, "Test dock pads", [(x + 0.06, y + 7.0 * k + 1.25 * s, 0.75, 0.12, 0.28, 0.42) for k in (-1, 0, 1) for s in (-1, 1)], (0.03, 0.03, 0.03))
    boxes(scene, "Test dock lines", [(x + 9.0, y + 7.0 * k + s * 1.75, 0.004, 18.0, 0.12, 0.002) for k in (-1, 0, 1) for s in (-1, 1)], (0.8, 0.66, 0.08))
    truck = _vehicle(scene, "truck", (x + 40.0, y + 9.0), body="tractor")
    trailer = _vehicle(scene, "semi_curtain", (x + 28.0, y + 9.0))
    VC.couple(scene, truck, trailer)
    _update()
    VC.back_in(scene, truck, dock=(x + 0.18, y, 0.0))
    return a


def fetches(scene):
    """A tractor drives past a flat trailer that stands on its legs, backs under it, couples and drives off. -> the animation."""
    from .. import drive, vehicle_combos as VC
    a = _animation(scene, FETCH)
    x, y = FETCH_AT
    truck = _vehicle(scene, "truck", (x, y), body="tractor")
    trailer = _vehicle(scene, "semi_flat", (x + 14.0, y - 9.0))
    VC.fetch(scene, truck, trailer)
    px, py = VC.stands_at(scene, truck)[:2]
    item = drive.add(scene, truck, [(px, py), (px + 14.0, py), (px + 30.0, py + 5.0)], 0.0)
    item.speed = 4.0
    drive.add_step(scene, item)
    return a


@tour_set("trailers", "Trailers", added="next", order=268)
def build_trailers(b: Build):
    sc = b.scene
    _look("PRODUCT")
    yard(sc)
    made = {"corner": corner(sc), "dock": dock(sc), "fetch": fetches(sc)}
    _update()
    x, y = DOCK_AT
    u, v = FETCH_AT
    for key, eye, at, lens in (("corner", (108.0, -40.0, 52.0), (44.0, -8.0, 0.0), 30.0), ("dock", (x + 34.0, y - 26.0, 15.0), (x + 15.0, y + 3.0, 1.5), 28.0),
                               ("fetch", (u + 34.0, v - 34.0, 9.0), (u + 19.0, v - 7.0, 1.5), 32.0)):
        side_camera(b, f"Trailers {key}", eye, at, lens)
        made[key].start_shot = _shot(b, f"@trailers_{key}").name


def apart(scene, step: int = 5) -> float:
    """The most any coupled trailer's king pin or eye comes off its truck over the built film (m, level), read from Blender's own frames."""
    import numpy as np

    from .. import vehicle_combos as VC, vehicle_rig as VR
    keep, most = scene.frame_current, 0.0
    try:
        for f in range(1, scene.frame_end + 1, step):
            scene.frame_set(f)
            for c in VC.living(scene):
                a, r = VC.rig_of(scene, c.puller), VC.rig_of(scene, c.trailer)
                if not c.on or VR.spec(r).get("dolly"):
                    continue
                P = np.array(a.top.matrix_world @ VR.frame(a), float) @ [*VC.coupling(a)["at"], 1.0]
                Q = np.array(r.top.matrix_world @ VR.frame(r), float) @ [*VC.hitch(r)["at"], 1.0]
                most = max(most, float(np.hypot(*(P - Q)[:2])))
    finally:
        scene.frame_set(keep)
    return most


def check_corner(scene) -> str:
    from .. import combo_room, drive, vehicle_combos as VC
    items = drive.items(scene)[:2]
    stiff, steered = (combo_room.of(scene, it) for it in items)
    _check(stiff is not None and steered is not None, "a strip of the room it needs is missing")
    a, b = (float(o[combo_room.WIDE]) for o in (stiff, steered))
    _check(a > b + 1.0, f"held straight it needs {a:.2f} m, steered {b:.2f} m")
    red = [any(p.material_index == 2 for p in o.data.polygons) for o in (stiff, steered)]
    _check(red == [True, False], f"red where a post stands: held straight {red[0]}, steered {red[1]}")
    off = apart(scene)
    _check(off < 1e-3, f"a king pin comes {off * 1000:.1f} mm off")
    _check(len(VC.living(scene)) >= 2, "a trailer is not coupled")
    return f"held straight it needs {a:.2f} m and meets a post, steered {b:.2f} m and meets nothing; king pins within {off * 1000:.2f} mm"


def check_dock(scene) -> str:
    import numpy as np

    from .. import vehicle_combos as VC, vehicle_rig as VR
    c = next(c for c in VC.living(scene) if VR.spec(VC.rig_of(scene, c.trailer)) and "urtain" in c.name)
    off = apart(scene)
    _check(off < 1e-3, f"the king pin comes {off * 1000:.1f} mm off")
    keep = scene.frame_current
    try:
        scene.frame_set(scene.frame_end)
        r = VC.rig_of(scene, c.trailer)
        F = np.array(r.top.matrix_world @ VR.frame(r), float)
        rear = F @ [VC._ends(scene, r)[1], 0.0, 0.0, 1.0]
    finally:
        scene.frame_set(keep)
    gap, side, turn = rear[0] - DOCK_AT[0], rear[1] - DOCK_AT[1], math.degrees(math.atan2(F[1, 0], F[0, 0]))
    _check(0.0 < gap < 0.35 and abs(side) < 0.10 and abs(turn) < 1.0, f"its rear stands {gap:.2f} m off, {side:.2f} m beside, turned {turn:.1f}°")
    return f"its rear stands {gap * 100:.0f} cm in front of the wall, {abs(side) * 100:.0f} cm beside the middle, turned {abs(turn):.1f}°"


def check_fetch(scene) -> str:
    import numpy as np

    from .. import joints, vehicle_combos as VC, vehicle_rig as VR
    c = next(c for c in VC.living(scene) if not c.on)
    a, r = VC.rig_of(scene, c.puller), VC.rig_of(scene, c.trailer)
    keep, legs, off = scene.frame_current, VR.joint(scene, r, "legs"), 0.0
    try:
        scene.frame_set(1)
        at, down = np.array(r.top.matrix_world.translation), joints.get_value(legs)
        scene.frame_set(scene.frame_end)
        far, up = float(np.linalg.norm(np.array(r.top.matrix_world.translation) - at)), joints.get_value(legs)
        P = np.array(a.top.matrix_world @ VR.frame(a), float) @ [*VC.coupling(a)["at"], 1.0]
        Q = np.array(r.top.matrix_world @ VR.frame(r), float) @ [*VC.hitch(r)["at"], 1.0]
        off = float(np.hypot(*(P - Q)[:2]))
    finally:
        scene.frame_set(keep)
    _check(far > 10.0, f"the trailer went {far:.1f} m only")
    _check(off < 1e-3, f"the king pin is {off * 1000:.1f} mm off at the end")
    _check(up > down + 0.2, f"its legs stand at {down:.2f} m, then at {up:.2f} m")
    return f"it stood on its legs, was coupled and went {far:.0f} m; legs up by {(up - down) * 100:.0f} cm"


_WHERE = places.where("FRESING_PT_drive") + ", fold Trailer"

stop("trailers_corner", MOTION, "trailers", "A long trailer round a tight corner, stiff and steered",
     "Press Build & play. Two trucks pull the same pole trailer round the same corner. On the left its axles are held straight: the rear cuts the corner, and the strip on "
     "the ground is red where it runs into a post. On the right the axles steer by themselves and it gets round. Blue is where the wheels go, orange what "
     "hangs over them. In the fold Trailer, Its axles says which is which.",
     where=_WHERE, animation=CORNER, play=True, since="next", check=check_corner, auto="clip", order=686)

stop("trailers_dock", MOTION, "trailers", "A semi-trailer backed to a dock",
     "Press Build & play. The truck backs its trailer to the middle door. Only the door was clicked (Back it in…): the app worked out how the truck has to steer. The hoses "
     "behind the cab bend along.",
     where=_WHERE, animation=DOCK, play=True, since="next", check=check_dock, auto="clip", order=687)

stop("trailers_fetch", MOTION, "trailers", "A truck fetches its trailer",
     "Press Build & play. The trailer stands on its legs. The truck drives past, backs under it and couples: the legs go up, the hoses are on, and it drives off with it "
     "(Fetch a trailer…).",
     where=_WHERE, animation=FETCH, play=True, since="next", check=check_fetch, auto="clip", order=688)
