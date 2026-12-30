"""The test scene of hulls in moving water (task 0862e): a plain barge with an open hold comes up a river, turns before the quay and
moors – made from boxes, no real ship. Shared by the test tour, the PC check, the tests, the guide's picture and the clip."""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core.words import plural

ANIM = "Barge moors at the quay"
LEVEL = -0.8                      # the river at the quay, m
LONG, BEAM, DRAUGHT, RAIL = 24.0, 6.0, 1.1, 1.0
WIDE, DEEP = 46.0, 3.0            # the river
FALL = 0.04                       # m over its whole length: a slow river
QUAY = 17.0                       # y of the quay's wall
FAR, STOP, END = 42.0, 2.0, 16.0   # x: she comes from there, turns there, ends there
WAY_Y = -7.5                      # y of her way up the river
GAP = 0.8                         # m of water left between her side and the quay
SPEED, TURN = 2.0, 1.4            # m/s up the river, in the turn


def barge_mesh(long=LONG, beam=BEAM, draught=DRAUGHT, rail=RAIL, hold=True) -> tuple:
    """(points, quads) of a barge, bow to +x, z = 0 at her water: a box that narrows to her bow, its bottom cut away under bow and
    stern, an open hold in her."""
    a, b = long / 2, beam / 2
    rows = [(-a, 0.94, 0.25), (-0.44 * long, 1.0, 1.0), (-0.26 * long, 1.0, 1.0), (0.35 * long, 1.0, 1.0),       # x, half beam, depth
            (0.42 * long, 0.92, 0.8), (0.47 * long, 0.76, 0.45), (a, 0.55, 0.1)]
    V, Q = [], []
    for x, w, d in rows:                                            # rail, turn of the bilge, bottom, on both sides
        V += [(x, -w * b, rail), (x, -w * b, -0.75 * d * draught), (x, -0.9 * w * b, -d * draught),
              (x, 0.9 * w * b, -d * draught), (x, w * b, -0.75 * d * draught), (x, w * b, rail)]
    n = len(rows)
    for i in range(n - 1):
        k = 6 * i
        Q += [(k + j, k + j + 1, k + j + 7, k + j + 6) for j in range(5)]
    Q += [(0, 5, 4, 1), (1, 4, 3, 2)]
    k = 6 * (n - 1)
    Q += [(k, k + 1, k + 4, k + 5), (k + 1, k + 2, k + 3, k + 4)]
    deck = [i for i in range(n - 1) if not hold or i != 2]
    Q += [(6 * i, 6 * i + 6, 6 * i + 11, 6 * i + 5) for i in deck if not hold or i not in (1, 3)]
    if hold:
        x0, x1, w, z = rows[2][0], rows[3][0], b - 0.35, -draught + 0.25
        k = len(V)
        V += [(x, y, h) for h in (rail, z) for x, y in ((x0, -w), (x1, -w), (x1, w), (x0, w))]
        Q += [(k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i, k + i) for i in range(4)] + [(k + 4, k + 5, k + 6, k + 7)]
        Q += [(6, 12, k, k + 3, 17, 11), (18, 24, 29, 23, k + 2, k + 1)]                 # the decks before and behind it
        Q += [(12, 18, k + 1, k), (17, k + 3, k + 2, 23)]                                # her side decks along the hold
    return np.array(V), Q


def _paint(name, colour, rough=0.55):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*colour, 1.0)
    b.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*colour, 1.0)
    return m


def _object(scene, name, V, Q, mat, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in V], [], [tuple(q) for q in Q])
    me.update()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.parent = parent
    return ob


def _box(scene, name, lo, hi, mat, parent=None):
    V = [(x, y, z) for z in (lo[2], hi[2]) for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]
    Q = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return _object(scene, name, V, Q, mat, parent)


def barge(scene, at, heading: float, name="Barge", **size):
    """A plain barge at ``at`` (her middle on the water): her hull, and on her deck a wheelhouse and three boxes."""
    V, Q = barge_mesh(**size)
    hull = _object(scene, name, V, Q, _paint("Test barge hull", (0.035, 0.075, 0.13), 0.42))
    a, b = size.get("long", LONG) / 2, size.get("beam", BEAM) / 2
    r = size.get("rail", RAIL)
    white, red = _paint("Test barge house", (0.72, 0.72, 0.68)), _paint("Test barge boxes", (0.42, 0.10, 0.05))
    _box(scene, f"{name} wheelhouse", (-a + 0.05 * 2 * a, -0.55 * b, r), (-a + 0.18 * 2 * a, 0.55 * b, r + 2.3), white, hull)
    for k in range(3):
        x = -0.22 * 2 * a + k * 0.2 * 2 * a
        _box(scene, f"{name} box {k + 1}", (x, -0.55 * b, -0.7), (x + 0.16 * 2 * a, 0.55 * b, r + 0.7), red, hull)
    from . import asset_use, surroundings
    hull[surroundings.PROP_TAG] = asset_use.LIB_PROP                   # (a prop: it can drive)
    hull.matrix_world = Matrix.Translation(Vector(at)) @ Matrix.Rotation(heading, 4, "Z")
    return hull


def river(scene, half: float = 90.0) -> object:
    """A wide slow river along +x with a quay on its left bank."""
    from ..core import area_pieces as A
    from ..core import water as W
    from . import maker_terrain as MT
    from . import maker_water
    t = MT.make(scene, 2 * half, 90.0, 0.5, centre=(0.0, 6.0))
    MT.take_the_floor(scene)
    W.add_body(t, W.River(id="river 1", points=((-half + 1, 0.0), (0.0, 0.0), (half - 1, 0.0)),
                          levels=(LEVEL + FALL / 2, LEVEL, LEVEL - FALL / 2), width=WIDE, depth=DEEP, bank=2.0))
    q = A.quay(t, [(-34.0, QUAY), (40.0, QUAY)], (0.0, 0.0), level=LEVEL, top=0.6, depth=0.6 - LEVEL + DEEP, berth=12.0, apron=5.0)
    t.add_stamp(q)
    MT.update(scene)
    maker_water._changed(scene, t)
    # the wall itself: the terrain gives it its ground, a plain face stands before it
    grey, dark = _paint("Test quay", (0.33, 0.32, 0.30), 0.8), _paint("Test quay timber", (0.06, 0.05, 0.045), 0.8)
    _box(scene, "Quay wall", (-34.0, QUAY - 0.05, LEVEL - DEEP - 0.5), (40.0, QUAY + 1.6, 0.66), grey)
    for k in range(10):
        x = -31.0 + 7.6 * k
        _box(scene, f"Quay fender {k + 1}", (x, QUAY - 0.3, LEVEL - 0.6), (x + 0.3, QUAY - 0.05, 0.5), dark)
    return t


def way(beam=BEAM) -> np.ndarray:
    """Up the river along the far bank, a half circle before the quay, alongside with the current: points (x, y)."""
    y1 = QUAY - 0.05 - GAP - beam / 2
    r = (y1 - WAY_Y) / 2
    turn = [(STOP - r * math.sin(a), WAY_Y + r - r * math.cos(a)) for a in np.linspace(0.0, math.pi, 9)]
    return np.array([(FAR, WAY_Y), ((FAR + STOP) / 2, WAY_Y), *turn, (STOP + 7.0, y1), (END, y1)])


def drive_up(scene, hull, beam=BEAM):
    """Her drive along ``way``: slower into the turn, slow alongside. -> (drive, animation)"""
    from ..core import drive as D
    from . import animation, drive
    P = way(beam)
    item = drive.add(scene, hull, P)
    item.radius = 6.0
    n = len(P) - 1
    d = drive.read(item)
    d.pieces[0] = D.Piece(points=P, end_dir=(1.0, 0.0), speed_keys=np.array([(0.0, SPEED), (1.0, SPEED), (3.0, TURN), (n - 3.0, TURN), (n - 1.0, 0.7), (n, 0.5)]))
    drive.write(scene, item, d)
    a, b = drive.add_step(scene, item)
    a.name, a.tail, a.fps = ANIM, 4.0, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    animation.resolve_times(a)
    return item, a


def set_up(scene) -> dict:
    """The river with its quay, the barge with her tick, her drive and its animation (not built)."""
    from . import moving_water
    river(scene)
    hull = barge(scene, (FAR, WAY_Y, LEVEL), math.pi)
    bpy.context.view_layer.update()
    item, a = drive_up(scene, hull)
    moving_water.add(scene, [hull])
    return {"barge": hull, "drive": item, "anim": a}


def camera(scene, name: str = "Tour harbour"):
    from . import cameras
    c = cameras.add_camera(scene, "FRONT", 35.0, name, points=np.array([(-20.0, -6.0, -1.0), (30.0, 18.0, 2.0)]))
    eye, at = Vector((34.0, 30.0, 17.0)), Vector((4.0, 5.0, -0.8))
    c.matrix_world = Matrix.Translation(eye) @ (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    c.data.dof.use_dof = False
    scene.camera = c
    return c


def check(scene) -> str:
    """After Build: one hull in one window that goes along with her, a wave before her bow, no step at the edge (a number each)."""
    from . import moving_water as MW
    from . import moving_water_bench as MB
    rt = MW.runtime(scene)
    if not rt.areas or not rt.hulls:
        raise ValueError("no hull moves the water: " + ("; ".join([*rt.why.values(), *rt.quiet.values(), *rt.left]) or "nothing was laid"))
    keep = scene.frame_current
    try:
        scene.frame_set(int(scene.frame_start) + 200)
        MW.sync(scene)
        a = rt.areas[0]
        gap, n = MB.edge_gap(scene)
        hull = next(p for p in rt.parts if p.size is not None)
        cells = a.patch.nx * a.patch.ny
        high = float(a.patch.surface()[a.patch.Tw < 0.02].max() - LEVEL)
        foam = float(a.pic["foam"].max())
    finally:
        scene.frame_set(keep)
    if len(rt.areas) != 1 or sum(rt.parts[k].size is not None for k in a.things) != 1:
        raise ValueError(f"{plural(len(rt.areas), 'window')} for one hull")
    if not n or gap > 0.1:
        raise ValueError(f"the moving water is {gap:.2f} mm off the river at its edge ({n} points)")
    if not 0.03 < high < 0.5 or foam < 0.1:
        raise ValueError(f"the wave before her bow is {high * 1000:.0f} mm high, the foam {foam:.2f}")
    return (f"{hull.name}: {hull.size.length:.0f} x {hull.size.beam:.0f} m as one hull, {plural(cells, 'cell')} of {a.patch.dx * 100:g} cm that go along "
            f"with her, bow wave {high * 1000:.0f} mm, foam {foam:.2f}, {gap:.3f} mm at the edge")
