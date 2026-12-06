import math, sys
sys.path.insert(0, "/home/user/CAD-render-animation")
from fresing_render.core import joint_arrows as A
# a jib on a pin at the origin, turning about z: arm 4 m long along +x, 0.4 m thick; a counter-arm 1 m long along -x
# hanging 1.5 m below the pin (a crane's jib with its counterweight).  The joint's frame stays put (CAD frame).
pts = [(x, y) for x in (-1.0, 4.0) for y in (-0.2, 0.2)] + [(x, y) for x in (-1.0, -0.4) for y in (-1.5, -0.2)]
def ref_at(v):
    c, s = math.cos(v), math.sin(v)
    rot = [(c*x - s*y, s*x + c*y) for x, y in pts]
    xs, ys = [p[0] for p in rot], [p[1] for p in rot]
    centre = ((min(xs)+max(xs))/2, (min(ys)+max(ys))/2, 0.0)   # build.world_bounds -> c["centre"]
    return A.ref_angle(centre) - v                                 # joint_show._ref
for deg in (0, 30, 60, 90):
    print(f"clicked at {deg:3d} deg: limits wedge / now-line drawn turned by {math.degrees(ref_at(math.radians(deg))):6.1f} deg")
