"""Trial: the split shot with the lens dome as a transparent 'portal' on the sea's material (no Boolean)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setup import build
import underwater as U
import bpy
args = dict(a.split("=") for a in sys.argv[1:] if "=" in a)
clarity = float(args.get("clarity", 20)); tag = args.get("tag", "")
sc = build("/tmp/claude-0/s/862836474227/scratchpad/work", sea=args.get("sea", "NORTH_SEA"), clarity=clarity, depth=10)
U.water_body(sc, clarity)
U.far_wall(sc)
U.lens_dome(sc, 0.35)
sc.frame_set(36)
sun, sky = U.sun_direction(sc)
print("sun", tuple(round(v, 2) for v in sun), "disc", getattr(sky, "sun_disc", None), sky.sky_type)
x, y = -3.0, -10.0
z = 0.0
for _ in range(3):              # the rings follow the camera: measure again once it stands there
    U.camera(sc, (x, y, z), (5.0, -1.0, z - 0.3), lens=float(args.get("lens", 14)))
    sc.frame_set(36)
    z = U.surface_z(sc, x, y) + float(args.get("dz", -0.02))
    print("surface at lens", round(z, 3))
if "w" in args:
    sc.render.resolution_x, sc.render.resolution_y = int(args["w"]), int(args["w"]) * 9 // 16
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img", f"trial_split_{int(clarity)}{tag}.jpg")
sc.render.filepath = out
t0 = time.perf_counter(); bpy.ops.render.render(write_still=True); print("render s", round(time.perf_counter()-t0, 1))
