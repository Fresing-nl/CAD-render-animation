"""The picture tiles of the ready-made camera moves (task 0854c): the test crane, and one arrow per move showing the way
the camera takes. Drawn in NumPy (no graphics card, no render), so it gives the same ten pictures on any machine.

    ~/venv/bin/python tools/make_camera_tiles.py          # writes fresing_render/data/camera_tiles/<MOVE>.png

The way is the real one (``core.camera_moves.make`` on the crane's box), pulled a third closer to the crane so the
crane stays large enough to read. The pictures have no background: they stand on the panel in Light and in Dark.
"""

from __future__ import annotations

import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.core import camera_moves as cm  # noqa: E402
from fresing_render.core import lifting_pictures as lp  # noqa: E402

OUT = os.path.join(ROOT, "fresing_render", "data", "camera_tiles")
CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
SIZE, SS = 180, 3                      # pixels of a tile; drawn this many times finer
PITCH = 24.0                           # the watcher looks down this far (degrees, as ``lifting_pictures`` counts it)
YAWS = (35.0, 65.0, 5.0, -35.0, 100.0, 140.0)   # turned: the first one that shows the way long enough
PULL = 0.62                            # how far the camera's way stays from the crane, as a share of the real one
ARROW = (1.0, 0.58, 0.08)              # orange: reads on the light and the dark ground
CRANE_GREY = (0.62, 0.66, 0.72)
PART_BLUE = (0.25, 0.55, 0.95)         # the part a Push in goes to
PART = "TROLLEY"
NAMES = ("ORBIT", "LOOP", "PUSH_IN", "PULL_OUT", "CRANE_UP", "CRANE_DOWN", "HERO", "SLIDE", "TOP_DOWN", "TOP_UP")


class Mesh:
    def __init__(self, verts, tris):
        self.verts, self.tris = np.asarray(verts, float), np.asarray(tris, int)


def crane():
    """(triangles of the crane, of the part) as two ``Mesh``es, world places."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    bpy.context.scene.fresing.out_folder = tempfile.mkdtemp()
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    from fresing_render.blender import build
    bpy.context.view_layer.update()
    got = {False: ([], [], [0]), True: ([], [], [0])}
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or ob.get(build.PROP_KIND) not in build.MODEL_KINDS:
            continue
        me = ob.data
        me.calc_loop_triangles()
        if not len(me.loop_triangles):
            continue
        V = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", V)
        T = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", T)
        W = np.array(ob.matrix_world)
        name, part, up = "", False, ob
        while up is not None:
            part |= str(up.get(build.PROP_NAME, "")).startswith(PART)
            up = up.parent
        verts, tris, n = got[part]
        verts.append(V.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3])
        tris.append(T.reshape(-1, 3) + n[0])
        n[0] += len(verts[-1])
    return tuple(Mesh(np.concatenate(v), np.concatenate(t)) for v, t, _n in (got[False], got[True]))


def tube(points, radius: float, sides: int = 8) -> Mesh:
    """A round tube along ``points``."""
    p = np.asarray(points, float)
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None]
    a = np.cross(d, (0.0, 0.0, 1.0))
    bad = np.linalg.norm(a, axis=1) < 1e-6
    a[bad] = np.cross(d[bad], (0.0, 1.0, 0.0))
    a /= np.linalg.norm(a, axis=1)[:, None]
    b = np.cross(d, a)
    w = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = (np.cos(w)[:, None, None] * a[None] + np.sin(w)[:, None, None] * b[None]) * radius + p[None]
    V = np.transpose(ring, (1, 0, 2)).reshape(-1, 3)
    T = []
    for i in range(len(p) - 1):
        for k in range(sides):
            x, y = i * sides + k, i * sides + (k + 1) % sides
            T += [(x, y, x + sides), (y, y + sides, x + sides)]
    return Mesh(V, T)


def cone(tip, back, radius: float, sides: int = 14) -> Mesh:
    tip, back = np.asarray(tip, float), np.asarray(back, float)
    d = (tip - back) / np.linalg.norm(tip - back)
    a = np.cross(d, (0.0, 0.0, 1.0))
    if np.linalg.norm(a) < 1e-6:
        a = np.cross(d, (0.0, 1.0, 0.0))
    a /= np.linalg.norm(a)
    b = np.cross(d, a)
    w = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = back + radius * (np.cos(w)[:, None] * a + np.sin(w)[:, None] * b)
    V = np.concatenate([ring, [tip, back]])
    T = [(k, (k + 1) % sides, sides) for k in range(sides)] + [((k + 1) % sides, k, sides + 1) for k in range(sides)]
    return Mesh(V, T)


def way(move: str, body: Mesh, part: Mesh):
    """The camera's places along the move, pulled closer to what it looks at."""
    both = np.concatenate([body.verts, part.verts])
    lo, hi = both.min(axis=0), both.max(axis=0)
    model = cm.Subject(lo, hi, points=both)
    target = cm.Subject(part.verts.min(axis=0), part.verts.max(axis=0))
    m = cm.make(cm.Choices(kind=move, rise="DRONE", closeness="CLOSE"), model, target if cm.KINDS[move].part and move != "ORBIT" and move != "LOOP"
                else None, 16.0 / 9.0)
    u = np.linspace(0.0, 1.0, 81 if move != "LOOP" else 121)
    if move == "LOOP":
        u = u * 0.93                                    # (a gap, so the head shows which way it goes round)
    pos = m.path(u)[0] + m.origin
    mid = model.centre
    return mid + (pos - mid) * PULL, (lo, hi)


def turned(pos) -> float:
    """The watcher's turn: from where the way looks longest (a way towards the watcher is a dot), 35 degrees if good."""
    def shown(yaw):
        v = lp._view(pos, (yaw, PITCH))[:, :2]
        return float(np.linalg.norm(np.diff(v, axis=0), axis=1).sum())
    best = max(shown(y) for y in YAWS)
    return next(y for y in YAWS if shown(y) >= 0.93 * best)


def picture(move: str, body: Mesh, part: Mesh) -> np.ndarray:
    pos, (lo, hi) = way(move, body, part)
    size = float(np.linalg.norm(hi - lo))
    length = float(np.linalg.norm(np.diff(pos, axis=0), axis=1).sum())
    head = min(size * 0.20, max(length * 0.3, size * 0.12))
    seg = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pos, axis=0), axis=1))])
    cut = np.searchsorted(seg, seg[-1] - head * 0.7)
    cut = min(max(cut, 2), len(pos) - 1)
    back = pos[max(int(np.searchsorted(seg, seg[-1] - head)), 0)]
    arrow = [(tube(pos[:cut + 1], size * 0.022), ARROW), (cone(pos[-1], back, head * 0.42), ARROW),
             (tube(pos[:3] if length > size * 0.3 else pos[:2], size * 0.045), ARROW)]
    parts = [(body, CRANE_GREY), (part, PART_BLUE if cm.KINDS[move].part and move not in ("ORBIT", "LOOP")
                                  else CRANE_GREY)] + arrow
    P, C = lp.shade(parts, (turned(pos), PITCH))
    return lp.finish(lp.raster(P, C, SIZE * SS), SS)


def main() -> None:
    body, part = crane()
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for name in NAMES:
        data = lp.png_bytes(picture(name, body, part))
        with open(os.path.join(OUT, f"{name}.png"), "wb") as f:
            f.write(data)
        total += len(data)
        print(name, len(data))
    print("together", total, "bytes")
    assert total < 300_000


if __name__ == "__main__":
    main()
