"""Study 0808: the built swashplate film on the app's 3D page. python page.py <folder>"""
import sys

from app import *  # noqa: F401,F403
from app import Path, animation, math, swashplate
from fresing_render.blender import web3d

sc, w, links = swashplate()
a = sc.fresing.animations.add()
a.name = "Page"
for kind, joint, start, dur, v in (("MOTOR", "Rotor", 0, 2.4, 0), ("JOINT", "Height", .2, .9, .036), ("JOINT", "Tilt X", 1.2, .9, 10)):
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration = kind, joint, start, dur
    if kind == "MOTOR":
        b.speed_rpm = 30
    elif joint == "Height":
        b.to_dist = v
    else:
        b.to_angle = math.radians(v)
animation.bake(sc, a)
w.keys(sc.frame_end)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
job = web3d.Job(sc, str(out / "swash.glb"), animation=True, light="LIVE", compress=False)
print(job.run())
print(sorted(p.name for p in out.iterdir()))
