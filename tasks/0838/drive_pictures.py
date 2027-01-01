"""Task 0838d, round 2: the invented boats driven along a line (task 0843b) – in a bend, passing a camera that stands still.

    ~/venv/bin/python tasks/0838/drive_pictures.py <work> <rib|crew> <knots> <bend|pass> <view> <frames: 200 or 200-300[/2]> <out_%.jpg> [width] [samples]

``SEA`` as in ``fast_pictures.py``. A view's numbers are metres x half her length: from where she is at the first frame asked for
(``bend``), from the start (``pass``)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fast_pictures as F  # noqa: E402

S2 = F.S2
WAYS = {"bend": [(60, 0), (120, 0), (170, 12), (200, 45), (208, 90), (208, 140), (208, 220)],
        "pass": [(150, 0), (300, 0), (450, 0)],
        "stop": [(60, 0), (120, 0), (150, 0)]}
VIEWS = {"over": ((-6.0, -9.0, 24.0), (-6.0, -8.9, 0.0), 28.0), "bend": ((9.0, 12.0, 9.0), (-6.0, -7.0, 0.0), 30.0),
         "after": ((-11.0, -18.0, 7.5), (-2.0, -2.0, 0.0), 32.0), "pass": ((15.0, -11.0, 3.2), (27.0, 1.0, -0.4), 24.0),
         "along": ((19.0, -1.2, 2.5), (34.0, 0.4, 0.0), 20.0)}


def main(work, kind, knots, way, view, frames, out, width=960, samples=10):
    import bpy
    from mathutils import Vector
    from fresing_render.blender import animation, build, vessel_sail as VS
    from fresing_render.blender import drive as DR, drive_sea as SEA
    sc = F.scene(work, kind, 0.0)
    sc.fresing.vessel_work.mode = "STILL"
    root = build.model_roots(sc)[0]
    if SEA.vessel_of(sc, root) is None:
        VS.add(sc, [root], "Fast")
    bpy.context.view_layer.update()
    sh = SEA.vessel_of(sc, root)
    h = VS.hull(sc, sh)
    x, y = VS.start_of(sc, sh)
    it = DR.add(sc, root, [(x, y), *[(x + a, y + b) for a, b in WAYS[way]]], kind="vessel", preset="RIB" if kind == "rib" else "CTV")
    it.speed = float(knots) * 1852.0 / 3600.0
    a, _b = DR.add_step(sc, it)
    a.fps, a.tail = "25", 6.0 if way == "stop" else 1.0
    DR.changed(sc, it)
    t = time.time()
    info = animation.bake(sc, a)
    print("build", round(time.time() - t, 1), "s", info.get("frames"), "frames", info.get("warnings"), flush=True)
    span, _, step = frames.partition("/")
    f0, _, f1 = span.partition("-")
    f0, f1 = int(f0), int(f1 or f0)
    eye, at, lens = VIEWS[view]
    hl, z = h.box[0] / 2, h.mid.z
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    top = VS._top(sh).matrix_world.translation if view not in ("pass", "along") else Vector((x, y, z))
    S2.camera(sc, (top.x + eye[0] * hl, top.y + eye[1] * hl, z + eye[2] * hl), (top.x + at[0] * hl, top.y + at[1] * hl, z + at[2] * hl),
              lens=lens)
    from fresing_render.blender import cameras
    cameras.update_pixel_angle(sc)
    S2.cycles(sc, int(width), int(width) * 9 // 16, int(samples))
    if os.environ.get("NOBLUR"):
        sc.render.use_motion_blur = False
    if os.environ.get("EYE"):                               # another camera, relative to her: x,y,z,x,y,z,lens in half lengths
        e = [float(v) for v in os.environ["EYE"].split(",")]
        S2.camera(sc, (top.x + e[0] * hl, top.y + e[1] * hl, z + e[2] * hl), (top.x + e[3] * hl, top.y + e[4] * hl, z + e[5] * hl),
                  lens=e[6])
        cameras.update_pixel_angle(sc)
    print("motion blur", sc.render.use_motion_blur, sc.render.motion_blur_shutter, flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    for f in range(f0, f1 + 1, int(step or 1)):
        sc.frame_set(f)
        p = VS._top(sh).matrix_world.translation
        s = S2.render(sc, out.replace("%", f"{f:04d}"))
        print(f, "she is at", round(p.x, 1), round(p.y, 1), "with", round(float(sc["fr_vw_ahead"]), 1), "kn,", s, "s", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
    print("done")
