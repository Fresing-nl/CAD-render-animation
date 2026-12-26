"""Task 0837b: pictures of the app's own ship in many paints and set-ups, one Blender for a list of them.

    ~/venv/bin/python tasks/0837/ships.py --out <folder> [--size 960x540] [--quality preview] name:KIND:view:{json} …

``KIND`` DECK | QUAY; ``view`` ``azimuth,height,far,lens,along`` seen from the ship (degrees from her bow, positive to starboard; m
over the water; the distance as a share of her length; mm; where along her it looks, 0 stern … 1 bow); the json = what
``core/ship_setup.from_data`` reads, or ``{"scheme": …}`` alone for a ready one, ``{"random": 7}``, ``{"company": [c1, c2]}``.
"""
import argparse, dataclasses, json, os, sys, time

ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
ap.add_argument("--out", required=True)
ap.add_argument("--size", default="960x540")
ap.add_argument("--quality", default="preview")
ap.add_argument("--things", type=int, default=0)
ap.add_argument("--logo", default="")
ap.add_argument("jobs", nargs="+")
A = ap.parse_args()
sys.path.insert(0, A.repo)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import cameras, render, ship  # noqa: E402
from fresing_render.core import ship_setup as SS  # noqa: E402

sc = bpy.context.scene
s = sc.fresing
bpy.ops.fresing.import_step(filepath=os.path.join(A.repo, "fresing_render", "data", "test_crane_a.step"), quality="normal")
s.use_gpu = False
w, h = (int(v) for v in A.size.split("x"))
s.out_format, s.out_custom_w, s.out_custom_h = "custom", w, h
s.env_detail, s.env_things = "DETAILED", A.things
if A.logo == "own":                                       # the brand kit that comes with the app
    from fresing_render.blender import video  # noqa: E402
    from fresing_render.core import brand  # noqa: E402
    A.logo = os.path.join(video.brand_dir(), brand.SHIPPED_LOGO_REVERSED)
s.brand_logo = A.logo
cam = cameras.add_camera(sc, "ISO", 35.0, "ship")
sc.camera = cam


def setup_of(d):
    st = SS.Setup()
    if "random" in d:
        return SS.random_setup(d["random"])
    if d.get("scheme") in SS.SCHEME:
        st = SS.with_scheme(st, d["scheme"])
    if "company" in d:
        st = dataclasses.replace(SS.company(st, *(SS._c(c) for c in d["company"])), logo=ship.load_logo(s))
    more = SS.to_data(SS.from_data({k: v for k, v in d.items() if k not in ("scheme", "company")}))
    return dataclasses.replace(st, **more)


for job in A.jobs:
    name, kind, view, data = job.split(":", 3)
    t = time.time()
    if s.background != kind:
        s.background = kind
    ship.apply(sc, setup_of(json.loads(data)))
    took = time.time() - t
    hull = ship.hull_of(sc)
    az, up, far, lens, along = (float(v) for v in view.split(","))
    ship.aim(sc, cam, az, up, far, along, lens)
    p = os.path.join(A.out, name + ".png")
    r = render.render_still(sc, s, A.quality, filepath=os.path.abspath(p))
    print("RESULT", name, json.dumps({"change_s": round(took, 2), "render_s": round(r["seconds"], 1), "long": round(hull.length, 1),
                                      "beam": round(hull.beam, 1), "left_out": ship.left_out(sc)}), flush=True)
