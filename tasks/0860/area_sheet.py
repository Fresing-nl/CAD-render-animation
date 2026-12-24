"""The picture sheet of task 0860g: the outdoor pieces' numbers drawn with Cycles (plain colours: the looks come later).

    ~/venv/bin/python tasks/0860/area_sheet.py <folder> [name …]      # one PNG per scene, then area_sheet.jpg

Each piece on level, sloping and stepped ground, then a harbour yard with all of them. ``FAST=1``: a quick draft.
"""

import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]

from fresing_render.core import area_pieces as A  # noqa: E402
from fresing_render.core import area_shapes as H  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402
from fresing_render.core import water as WA  # noqa: E402

FAST = os.environ.get("FAST") == "1"
SLOTS = ((0.17, 0.25, 0.09), (0.40, 0.37, 0.32), (0.30, 0.22, 0.14), (0.52, 0.43, 0.29), (0.33, 0.33, 0.32), (0.10, 0.10, 0.11),
         (0.30, 0.29, 0.28), (0.8, 0.8, 0.82))
GROUNDS = ("level", "slope", "step")


def ground(kind, size=140.0, step=0.5):
    t = T.Terrain.new(size, size, step)
    X, Y = t.grid(t.whole())
    if kind == "slope":
        t.base[:] = 0.09 * X + 0.05 * Y
    elif kind == "step":
        t.base[:] = np.where(X + 0.3 * Y > 0.0, 2.0, 0.0)
    elif kind == "hills":
        t.hills(amp=4.0, scale=55.0, seed=4, keep_flat=0.0)
    t.refresh_all()
    return t


def surface(kind):
    t = ground(kind)
    A.add(t, A.surface(t, ((-16, -10), (15, -10), (15, 3), (5, 3), (5, 12), (-16, 12)), "asphalt", "channel", pitch=9.0,
                       edge="kerb", gaps=((15.5, 6.0),)))
    return dict(t=t, eye=(4, -31, 15), look=(0, 0, 0.5))


def pad(kind):
    t = ground(kind)
    p = A.add(t, A.pad(t, A.rectangle((0, 0), 24, 14, 25)))
    z = p.plane[0]
    return dict(t=t, eye=(12, -34, 17), look=(0, 0, 0.5), box=(A.rectangle((0, 0), 24, 14, 25), z, 5.0))


def quay(kind):
    t = ground(kind)
    q = A.add(t, A.quay(t, ((-44, 4), (-6, 4), (44, -4)), toward=(0, -60), depth=5.0,
                        wall="sheet" if kind == "step" else "concrete", level=-1.0 if kind == "step" else None))
    WA.add_body(t, WA.Lake(id="lake 1", seed=A.berth_point(q), level=q.level))
    return dict(t=t, eye=(-24, -15, 6.5 + q.top), look=(-3, 3, q.top - 1.0))


def fence(kind):
    t = ground(kind)
    A.add(t, A.Fence(points=((-14, -8), (14, -8), (16, 9), (-12, 11)), closed=True, style="palisade" if kind == "slope" else "mesh",
                     gates=((8.0, 5.0, "swing", 0.6), (39.0, 4.0, "slide", 0.5))))
    return dict(t=t, eye=(-9, -24, 8), look=(1, 0, 1.4))


def yard():
    """Everything together: what a list written by rules (0860h) gives."""
    t = ground("hills", 200.0)
    t.base[:] *= 0.45
    t.refresh_all()
    q = A.add(t, A.quay(t, ((-70, -22), (20, -22), (62, -4)), toward=(0, -80), level=-1.4, depth=6.5))
    z = q.top
    A.add(t, A.Surface(outline=((-46, -20.5), (18, -20.5), (18, 14), (-46, 14)), surface="concrete", plane=(z, 0.0, 0.0), drain="channel",
                       fall=0.012, at=(-14, -3), axis=(1.0, 0.0), id="apron"))
    hall = A.rectangle((-20, 33), 40, 18, 0)
    A.add(t, A.pad(t, hall, z=z + 0.6))
    A.add(t, A.surface(t, ((26, 6), (52, 14), (46, 40), (22, 34)), "gravel", at=(26, 6, z), pid="store"))
    A.add(t, A.surface(t, ((6, 16), (17, 16), (17, 46), (6, 46)), "asphalt", edge="kerb", gaps=((5.5, 8.0),), at=(11.5, 16, z), pid="cars"))
    A.add(t, A.Fence(points=((-52, 13), (-52, 50), (58, 50), (58, 12)), gates=((92.0, 6.0, "slide", 0.7), (20.0, 5.0, "slide", 0.8))))
    WA.add_body(t, WA.Lake(id="lake 1", seed=A.berth_point(q), level=q.level))
    for p in A.pieces(t):
        for w in A.problems(t, p.id):
            print(p.id, "·", w)
    return dict(t=t, eye=(-66, -74, 38), look=(-2, 4, 0), box=(hall, z + 0.6, 8.0), wide=True)


SCENES = {f"{i + 1}{'abc'[j]}-{f.__name__}-{k}": (lambda f=f, k=k: f(k)) for i, f in enumerate((surface, pad, quay, fence))
          for j, k in enumerate(GROUNDS)}
SCENES["5-yard"] = yard
CLOSE = {"x-bollard": lambda: dict(quay("level"), eye=(-19, -3.5, 2.6), look=(-13, 4, -0.2)),
         "x-sheet": lambda: dict(quay("step"), eye=(-19, -6, 3.5), look=(-10, 4, 0.6)),
         "x-end": lambda: dict(quay("level"), eye=(-30, -10, 5), look=(-41, 4, -0.5)),
         "x-kerb": lambda: dict(surface("level"), eye=(5, -16, 2.6), look=(0, -9, 0)),
         "x-gate": lambda: dict(fence("slope"), eye=(-8, -14, 1.8), look=(-6, -8, 0.4)),
         "x-slide": lambda: dict(fence("step"), eye=(20, 14, 4.6), look=(15, 6, 2.6))}      # a close look, not on the sheet


def draw(name, path):
    import bpy
    s = {**SCENES, **CLOSE}[name]()
    t = s["t"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    def mat(n, colour, rough=0.8, alpha=1.0, metal=0.0):
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*colour, 1)
        b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
        b.inputs["Alpha"].default_value = alpha
        return m, b

    def mesh(n, co, loops, total, mats, index=None, smooth=False):
        me = bpy.data.meshes.new(n)
        me.vertices.add(len(co))
        me.vertices.foreach_set("co", np.asarray(co, np.float32).ravel())
        me.loops.add(len(loops))
        me.loops.foreach_set("vertex_index", np.asarray(loops, np.int32))
        me.polygons.add(len(total))
        me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(total)[:-1]]).astype(np.int32))
        for m in mats:
            me.materials.append(m)
        if index is not None:
            me.polygons.foreach_set("material_index", np.asarray(index, np.int32))
        me.update(calc_edges=True)
        me.polygons.foreach_set("use_smooth", np.full(len(total), smooth))
        ob = bpy.data.objects.new(n, me)
        sc.collection.objects.link(ob)
        return ob
    # the ground, its shares as a colour
    X, Y = t.grid(t.whole())
    ny, nx = X.shape
    a = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
    m, b = mat("ground", (1, 1, 1), 0.95)
    g = mesh("ground", np.stack([X, Y, t.h], -1).reshape(-1, 3), np.stack([a, a + 1, a + nx + 1, a + nx], 1).ravel(),
             np.full(len(a), 4), [m], smooth=True)
    c = np.einsum("kyx,kc->yxc", t.shares, np.array(SLOTS)).reshape(-1, 3)
    at = g.data.attributes.new("c", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    nt = m.node_tree
    n = nt.nodes.new("ShaderNodeAttribute")
    n.attribute_name = "c"
    nt.links.new(n.outputs["Color"], b.inputs["Base Color"])
    # the pieces
    kinds = [mat(k, c, 0.45 if k in ("bollard", "ladder", "fence_steel") else 0.85,
                 {"fence_wire": 0.35, "fence_pales": 0.6}.get(k, 1.0))[0] for k, _w, c in H.KINDS]
    for pid, p in A.sync(t, {}).parts.items():
        r = p.arrays()
        mesh(pid, r["co"], np.arange(len(r["co"])), r["loop_total"], kinds, r["kind"])
    for body in WA.sync(t, {}).bodies if any(isinstance(q, A.Quay) for q in t.stamps) else ():
        rows, cols = body.win
        wet = np.zeros((ny, nx), bool)
        wet[rows, cols] = body.wet
        near = wet[:-1, :-1] | wet[1:, :-1] | wet[:-1, 1:] | wet[1:, 1:]     # (the ground hides what is too much at the shore)
        k = a[near.ravel()]
        w, _b = mat("water", (0.06, 0.13, 0.15), 0.12, 0.88)
        mesh("water", np.stack([X, Y, np.full(X.shape, body.level)], -1).reshape(-1, 3),
             np.stack([k, k + 1, k + nx + 1, k + nx], 1).ravel(), np.full(len(k), 4), [w])
    if "box" in s:                                                # a plain block for the building
        ol, z, h = s["box"]
        co = [(x, y, z + v) for v in (0, h) for x, y in ol]
        w, _b = mat("house", (0.62, 0.66, 0.70), 0.7)
        mesh("house", co, [4, 5, 6, 7] + [k for i in range(4) for k in (i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4)], [4] * 5, [w])
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    from mathutils import Vector
    eye, look = Vector(s["eye"]), Vector(s["look"])
    cam.location, cam.rotation_mode = eye, "QUATERNION"
    cam.rotation_quaternion = (look - eye).to_track_quat("-Z", "Y")
    cam.data.lens, cam.data.clip_end = 32, 1000
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.5, 0.01
    sun.rotation_euler = (math.radians(52), 0, math.radians(-38))
    sc.collection.objects.link(sun)
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.66, 0.80, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = (6 if FAST else 32), True
    sc.view_settings.view_transform = "Standard"
    wide = s.get("wide")
    sc.render.resolution_x, sc.render.resolution_y = (1560, 780) if wide else (520, 340)
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 3 and sys.argv[2] == "--one":
        return draw(sys.argv[3], out / f"{sys.argv[3]}.png")
    names = sys.argv[2:] or list(SCENES)
    todo, run = list(names), []
    while todo or run:                                            # two at a time, each its own program
        while todo and len(run) < 2:
            run.append((todo[0], subprocess.Popen([sys.executable, __file__, str(out), "--one", todo.pop(0)], stdout=subprocess.PIPE,
                                                  text=True)))
        name, p = run.pop(0)
        text = p.communicate()[0]
        print("\n".join(line for line in text.splitlines() if "·" in line and "Fra:" not in line) or name, flush=True)
        assert p.returncode == 0, name
    if names == list(SCENES):
        rows = [[str(out / f"{n}.png") for n in names[i:i + 3]] for i in range(0, 12, 3)]
        cmd = ["convert", "-background", "white"]
        for r in rows:
            cmd += ["(", *r, "+append", ")"]
        subprocess.run([*cmd, str(out / "5-yard.png"), "-append", "-quality", "86", str(out / "area_sheet.jpg")], check=True)


if __name__ == "__main__":
    main()
