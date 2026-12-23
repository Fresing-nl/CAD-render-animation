"""Round 2's pictures: ``render2.py <route none|r1|r2> <engine> <view fall|foot|weir> <WxH> <samples> [frame] [out]``;
``clip`` as the frame renders the 3 s loop (75 frames) as PNGs. Best of nothing: the time printed is one render after
the scene was made ready."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib2 as L                                    # noqa: E402
import bpy                                          # noqa: E402

route, engine, view, size, spp = sys.argv[1:6]
frame = sys.argv[6] if len(sys.argv) > 6 else "40"
out = sys.argv[7] if len(sys.argv) > 7 else f"/tmp/fr2_{route}_{view}.png"
size = tuple(int(v) for v in size.split("x"))
scale = float(os.environ.get("FR2_SCALE", "1"))
a = time.time()
sc, bvh, stones, wn, mesh = L.scene2()
t1 = time.time()
cnt = {}
if route == "r1":
    import r1
    cnt = r1.build(sc, bvh, wn, scale, ("weir",) if view == "weir" else ("fall",))
elif route == "r2":
    import r2
    cnt = r2.build(sc, bvh, wn, view)
t2 = time.time()
L.light2(sc, engine, size, int(spp))
L.look_at(sc, view)
sc.render.image_settings.file_format = "PNG" if out.endswith(("png", "/")) else "JPEG"
sc.render.image_settings.quality = 90
if frame == "clip":
    sc.render.use_persistent_data = True
    first, last = (int(v) for v in os.environ.get("FR2_FRAMES", "1-75").split("-"))
    for f in range(first, last + 1):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(out, f"{f:03d}.png")
        if not os.path.exists(sc.render.filepath):
            bpy.ops.render.render(write_still=True)
else:
    sc.frame_set(int(frame))
    sc.render.filepath = out
    t3 = time.time()
    bpy.ops.render.render(write_still=True)
    print("RESULT", json.dumps(dict(route=route, engine=engine, view=view, size=size, spp=int(spp), site_s=round(t1 - a, 1),
                                    build_s=round(t2 - t1, 1), render_s=round(time.time() - t3, 1), **cnt)))
