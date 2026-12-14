"""0666 B – door geometry in plain Python (core/workshop_doors.py, no Blender).

(a) A hinged leaf opened to its allowed limit (swing up to 180°, no problem named) – how deep does it go into the
    wall's solid beside the opening?  The leaf's hinge sits INSIDE the wall's thickness (y = t/2 - lt/2 - 5 mm).
(b) A sliding gate that ``problems()`` passes: where does the gate (and its rail) end, against the end of the wall?
"""
import math, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
from fresing_render.core import workshop as W
from fresing_render.core import workshop_doors as D


def rot(p, o, axis_z, a):
    x, y, z = p[0] - o[0], p[1] - o[1], p[2]
    a = a * axis_z
    c, s = math.cos(a), math.sin(a)
    return (o[0] + x * c - y * s, o[1] + x * s + y * c, z)


ws = W.example()
print("(a) hinged leaves at their upper limit")
for oid, swing in (("o2", 90.0), ("o2", 150.0), ("o2", 160.0), ("o2", 170.0), ("o2", 180.0), ("o15", 180.0)):
    o = ws.opening(oid)
    o.more = {"swing": swing}
    assert not [p for p in D.problems(ws) if p.where == ("opening", oid)], "a problem was named"
    spec = W.opening_spec(ws, oid)
    m = D.model(spec, D.door_of(o))
    t, wd = spec["thickness"], spec["width"]
    worst = 0.0
    inside_len = 0.0
    for jd in m.joints:
        e = next(e for e in m.empties if e.key == jd.base)
        piece = next(p for p in m.pieces if p.key == jd.moves)
        # follower turns like its leader (ratio 1): same angle
        ang = jd.limits[1]
        for (x, y, z) in piece.part.V:
            p = (x + e.at[0], y + e.at[1], z)
            q = rot(p, jd.origin, jd.direction[2], ang)
            # inside the wall's solid beside the opening: |x| > wd/2 and |y| < t/2
            if abs(q[0]) > wd / 2 + 1e-6 and abs(q[1]) < t / 2 - 1e-6:
                worst = max(worst, t / 2 - abs(q[1]))
                inside_len = max(inside_len, abs(q[0]) - wd / 2)
    print(f"  {oid} {o.kind:7s} swing {swing:5.1f}°: leaf points inside the wall's solid: up to {worst*1000:5.1f} mm "
          f"deep, reaching {inside_len*1000:6.1f} mm along the wall past the opening")
    o.more = {}

print("(b) sliding gate at the end of a wall, just as much wall beside it as problems() asks")
ws = W.example()
o = ws.opening("o1")                     # 5 m wide in wall wAB (26 m), turn it into a sliding gate
o.kind, o.more = "gate", {"style": "sliding", "hand": "left"}
spec = W.opening_spec(ws, "o1")
L = ws.length("wAB")
along_is_x = (spec["along"][0] * spec["inner"][1] - spec["along"][1] * spec["inner"][0]) > 0
to_b = along_is_x                           # hand left = runs to +x
need = o.width + 0.1
o.at = (L - need - o.width / 2 - 0.001) if to_b else (need + o.width / 2 + 0.001)
probs = [p for p in D.problems(ws) if p.where == ("opening", "o1")]
print("  problems named:", [p.text for p in probs])
spec = W.opening_spec(ws, "o1")
m = D.model(spec, D.door_of(o))
jd = m.joints[0]
gate = next(p for p in m.pieces if p.key == "gate")
rail = next(p for p in m.pieces if p.key == "rail")
xs = [v[0] + jd.direction[0] * jd.limits[1] for v in gate.part.V]
far = max(abs(x) for x in xs)
rail_far = max(abs(v[0]) for v in rail.part.V)
beside = L - o.at if to_b else o.at      # from the opening's middle to the wall's end (centre line)
other_t = 0.3                            # the corner wall wBC's thickness (its inner face is t/2 in from the end)
print(f"  wall from opening middle to its end (centre line) {beside:.3f} m; corner wall's inner face at "
      f"{beside - other_t/2:.3f} m")
print(f"  open gate's far end at {far:.3f} m -> {far - (beside - other_t/2):+.3f} m past the corner wall's face")
print(f"  rail's far end at {rail_far:.3f} m -> {rail_far - (beside - other_t/2):+.3f} m past the corner wall's face")
