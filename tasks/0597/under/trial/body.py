"""Trial: the water body on the app's sea (underwater.water_body)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setup import build
import underwater as U
import bpy
args = dict(a.split("=") for a in sys.argv[1:] if "=" in a)
sea = args.get("sea", "NORTH_SEA"); clarity = float(args.get("clarity", 12)); tag = args.get("tag", "")
sc = build("/tmp/claude-0/s/862836474227/scratchpad/work", sea=sea, clarity=clarity, depth=float(args.get("depth", 10)))
U.water_body(sc, clarity, absorb_red=float(args.get("red", 0)))
if args.get("wall", "1") == "1":
    U.far_wall(sc)
sc.cycles.volume_bounces = 0
U.camera(sc, (0.0, -6.6, -4.2), (3.6, -2.0, -2.9), lens=16)
sc.frame_set(36)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img", f"trial_body_{sea.lower()}_{int(clarity)}{tag}.jpg")
sc.render.filepath = out
t0 = time.perf_counter(); bpy.ops.render.render(write_still=True); print("render s", round(time.perf_counter()-t0, 1))
