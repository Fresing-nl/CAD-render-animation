"""Run with the project's bpy Python. The camera, waves and public boat are from tasks/0864a/shots.py."""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "0646"))
import scenes
from fresing_render.blender import surroundings as SU, water_edge as E, world
from fresing_render.core import sea as C, water_edge as W

WIDE = ((25.0, 40.0, 3.0), (0.0, 8.0, -4.0), 35.0)


def build():
    scene, _ = scenes.build("quay", "NORTH_SEA", 640, 360, 4)
    scenes._camera(scene, *WIDE)
    scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False
    scene.render.fps = 25
    s = scene.fresing
    s.live_update = False
    s.sea.hs, s.sea.tp = C.wind_sea(5)[:2]
    s.water_edge = s.live_update = True
    world.apply(scene, s)
    scene.frame_set(1)
    sea = next(o for o in SU._objects(scene) if o.get(SU.TAG) == "sea")
    hull = next(o for o in scene.objects if E.ON in o and any("hull" in m.name for m in o.data.materials if m))
    return scene, sea, hull


def probes(hull, level):
    x = np.arange(-19.5, 20.0)
    inv = hull.matrix_world.inverted()
    y = []
    for a in x:
        hit, p, _, _ = hull.ray_cast(inv @ scenes.Vector((a, 50, level)), (0, -1, 0))
        assert hit
        y.append((hull.matrix_world @ p).y)
    return x, np.array(y)


def sample(sea, x, y):
    ob = sea.evaluated_get(bpy.context.evaluated_depsgraph_get())
    X, Y, _ = ob.matrix_world.translation
    values = []
    for a, b in zip(x - X, y - Y):
        hit, p, _, _ = ob.ray_cast((a, b, 40), (0, 0, -1))
        assert hit
        values.append(p.z)
    return values


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    scene, sea, hull = build()
    print(hull.name, hull.matrix_world, list(hull[E.ON]), sea.matrix_world, flush=True)
    x, y = probes(hull, sea.matrix_world.translation.z)
    print(x, y, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "before.blend"))
    water = []
    for f in range(-499, 326):
        scene.frame_set(f)
        water.append(sample(sea, x, y))
        if f % 100 == 0:
            print(f, water[-1][:3], flush=True)
    np.savez(folder / "drawn.npz", x=x, y=y, world=np.array(sea.matrix_world.translation),
             water=water, rows=E.sea_rows(scene.fresing), on=list(hull[E.ON]))


def ragged(folder, x, y, z):
    """Render the old shader's static noise at 40 x n positions, one pixel per probe and height."""
    from mathutils import Matrix

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 1, False
    r.resolution_x, r.resolution_y, r.resolution_percentage = len(x), len(z), 100
    r.filter_size = 0.01
    r.image_settings.file_format, r.image_settings.color_depth = "OPEN_EXR", "32"
    r.filepath = str(folder / "jag.exr")
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", len(z)
    cam.matrix_world = Matrix.Translation((0, 0, 10))
    scene.camera = cam
    mesh = bpy.data.meshes.new("probes")
    pts = [(i + a - len(x) / 2, b * len(z) / 2, 0) for i in range(len(x))
           for a, b in ((0, -1), (1, -1), (1, 1), (0, 1))]
    mesh.from_pydata(pts, [], [range(i, i + 4) for i in range(0, len(pts), 4)])
    positions = mesh.attributes.new("at", "FLOAT_VECTOR", "POINT")
    for i, p in enumerate(positions.data):
        p.vector = (0.9 * x[i // 4], 0.9 * y[i // 4], 0.25 * (z[0] + (pts[i][1] + len(z)/2 - 0.5) * (z[1]-z[0])))
    scene.collection.objects.link(bpy.data.objects.new("probes", mesh))
    mat = bpy.data.materials.new("noise")
    mesh.materials.append(mat)
    mat.use_nodes = True
    b = SU._NB(mat.node_tree)
    noise = b.new("ShaderNodeTexNoise", noise_dimensions="3D")
    b.put(noise.inputs["Vector"], b.new("ShaderNodeAttribute", attribute_name="at").outputs["Vector"])
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1, 2
    em = b.new("ShaderNodeEmission")
    b.put(em.inputs["Color"], noise.outputs[0])
    b.put(mat.node_tree.nodes.get("Material Output").inputs[0], em.outputs[0])
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(r.filepath)
    fac = np.array(img.pixels[:]).reshape(len(z), len(x), img.channels)[..., 0]
    assert np.ptp(fac) > 0.25
    return np.clip((fac - 0.5) * 5, -1, 1)


def diagnose(folder):
    data = np.load(folder / "drawn.npz")
    X, Y, Z = data["world"]
    x, y, water, rows = (data[k] for k in ("x", "y", "water", "rows"))
    _, k, q = data["on"]
    t = np.arange(1, 326)[:, None] / 25
    top = W.reach(list(rows)) * k * q
    # In round 2 the band ends where both Wet and Film are zero. The film can overtop
    # the damp patch, so include all three upper limits, then apply the group's hard cut.
    z = np.arange(-1, 1.6 * top + 0.3, 0.005)
    jag = ragged(folder, x - X, y - Y, z + Z)
    S, C_ = W.swing(x - X, y - Y, t, rows[:W.ROWS])
    soft = 0.1 * top + 0.03
    high = np.maximum(np.maximum(top, k * np.hypot(S, C_) + 1e-6 + soft), k * S + 3 * soft)
    band = np.where(z[:, None] - 0.18 * top * jag < high[:, None, :], z[:, None], -np.inf).max(axis=1)
    peak = np.lib.stride_tricks.sliding_window_view(water, 501, axis=0).max(-1)
    diff = band - peak
    print("k, uniform top, max water", k, top, peak.max())
    print("min, median, 95%, max excess", np.percentile(diff, [0, 50, 95, 100]), "above", (diff > 0).sum())
    print("RMS of old water minus mesh", np.mean((S - water[500:])**2)**0.5)
    print("max at frame and point (zero based)", np.unravel_index(diff.argmax(), diff.shape))
    np.savetxt(folder / "old.csv", np.stack(np.broadcast_arrays(t * 25, x, y, water[500:], peak, band, diff),
               axis=-1).reshape(-1, 7), delimiter=",", fmt="%.5f", header="frame,x,y,drawn,high20,wet,excess")
