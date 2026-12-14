"""Trial: the water body on the app's sea (underwater.water_body)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setup import build
import underwater as U
import bpy
args = dict(a.split("=") for a in sys.argv[1:] if "=" in a)
sea = args.get("sea", "NORTH_SEA"); clarity = float(args.get("clarity", 12)); tag = args.get("tag", "")
sc = build("/tmp/claude-0/s/862836474227/scratchpad/work", sea=sea, clarity=clarity, depth=float(args.get("depth", 10)))
U.water_body(sc, clarity, absorb_red=float(args.get("red", 0)), gradient=args.get("grad", "1") == "1", light_k=float(args.get("lk", 0.3)) or None)
if args.get("caustics", "0") == "1":
    U.caustics(sc)
if args.get("wall", "1") == "1":
    U.far_wall(sc)
sc.cycles.volume_bounces = 0
view = args.get("view", "thr")
if view == "thr":
    U.camera(sc, (0.0, -6.6, -4.2), (3.6, -2.0, -2.9), lens=16)
elif view == "up":
    U.camera(sc, (-3.0, -8.0, -4.6), (4.0, -1.0, -0.2), lens=16)
elif view == "zenith":
    U.camera(sc, (-12.0, -9.0, -2.0), (-12.0, -8.0, 10.0), lens=12)
elif view == "sun":
    U.camera(sc, (-4.0, -22.0, -4.0), (2.0, -4.0, 1.5), lens=16)
elif view == "bed":
    U.camera(sc, (-6.0, -12.0, -5.0), (0.0, -5.0, -9.5), lens=16)
else:
    U.camera(sc, (-1.5, -9.0, -2.4), (5.0, -3.0, 1.2), lens=16)
if "w" in args:
    sc.render.resolution_x, sc.render.resolution_y = int(args["w"]), int(args["w"]) * 9 // 16
if args.get("specks", "0") == "1":
    U.specks(sc)
if args.get("shafts", "0") == "1":
    U.shafts(sc, tuple(sc.camera.matrix_world.translation), strength=float(args.get("ss", 3.0)), cell=float(args.get("cell", 2.5)))
    sc.cycles.volume_step_rate = float(args.get("rate", 1.0))
sc.frame_set(36)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img", f"trial_body_{sea.lower()}_{int(clarity)}_{view}{tag}.jpg")
sc.render.filepath = out
t0 = time.perf_counter(); bpy.ops.render.render(write_still=True); print("render s", round(time.perf_counter()-t0, 1))
