"""Task 0736: the app's own pictures of the mill set beside the page's (same eye, same angle): Cycles, few samples.

    ~/venv/bin/python tasks/0736/compare.py <out folder>        -> app_outside.png, app_inside.png, app_half.png
    and prints the bytes of the doors' motion both ways (points the page bends / keys for rigid slats and panels)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure  # noqa: E402
import numpy as np  # noqa: E402
from shots import FOV, HALF, VIEWS  # noqa: E402

if __name__ == "__main__":
    import bpy
    import fresing_render
    from mathutils import Vector
    measure.OUT = os.path.abspath(sys.argv[1])
    fresing_render.register()
    sc = measure.scene("mill")
    from fresing_render.blender import lead_motions, maker_doors as MD, maker_doors_motion as DM, web3d_doors as WD
    from fresing_render.core import web3d_keys as K
    lm = lead_motions.find(sc, DM.NAME)
    # -- bytes both ways
    bent = [ob for ob in WD.door_parts(sc) if WD.is_bent(ob)]
    rows = {}
    for pct in np.linspace(0, 100, 41):
        lm.position = float(pct)
        bpy.context.view_layer.update()
        for ob in bent:
            rows.setdefault(ob.name, []).append(WD.drawn_points(ob))
    for ob in bent:
        P = np.array(rows[ob.name])                       # (moments, points, 3)
        z = np.array([v.co.z for v in ob.data.vertices])
        height = 0.077 if ob.modifiers[MD.MOD].node_group.name.startswith("FR door roll") else 0.5
        cut = np.floor((z - z.min()) / height).astype(int)
        total = 0
        for c in np.unique(cut):
            q = P[:, cut == c]
            a, b = q[:, int(np.argmin(z[cut == c]))], q[:, int(np.argmax(z[cut == c]))]
            d = b - a
            yz = np.hypot(d[:, 0], d[:, 1]) * np.sign(d[0, 0] + d[0, 1] + 1e-9)
            ang = np.unwrap(np.arctan2(yz, d[:, 2]))
            quat = np.column_stack([np.sin(ang / 2), 0 * ang, 0 * ang, np.cos(ang / 2)])
            tr = K.node_track(a, quat, reach=0.1, packed=False)
            total += len(tr.keys) * (4 + 12 + 16) + 300   # times, places, turns; ~300 bytes of node + channels as text
        print(f"{ob.name}: {len(z)} points x 12 = {len(z) * 12} bytes, {len(np.unique(cut))} rigid pieces with keys = {total} bytes")
    # -- pictures
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 24, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1100, 650, 50
    cam = bpy.data.objects.new("compare", bpy.data.cameras.new("compare"))
    sc.collection.objects.link(cam)
    cam.data.sensor_fit, cam.data.clip_end = "VERTICAL", 1000.0
    cam.data.angle_y = math.radians(FOV)
    sc.camera = cam
    for name, (eye, at) in VIEWS["mill"].items():
        lm.position = HALF if name == "half" else 0.0
        e, t = (Vector((v[0], -v[2], v[1])) for v in (eye, at))
        cam.location = e
        cam.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler()
        r.filepath = os.path.join(measure.OUT, f"app_{name}.png")
        bpy.ops.render.render(write_still=True)
