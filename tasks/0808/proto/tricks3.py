"""Study 0808 step 1: the other rows of the table, tried in today's app (its own functions) on the bench. Errors measured."""
import itertools
import sys

from app import *  # noqa: F401,F403
from app import MODELS, Matrix, Vector, fresh, joints, json, math, np, ob, update
import closed
from fresing_render.blender import lead_motions
from fresing_render.core import lead_motions as core

sc = fresh(MODELS / "tricks.step")
s, X, Y, Z = sc.fresing, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
A, P = (lambda n: ob(sc, n + ".ASM")), (lambda n: ob(sc, n))
bench, out, R = A("BENCH"), {}, Matrix.Rotation
T = lambda v: Matrix.Translation(Vector(v))                                # noqa: E731


def mk(asm, *js):
    """Joints on one part, each riding on the one before."""
    for i, (n, k, o, d) in enumerate(js):
        joints.create(sc, k, [A(asm)], Vector(o), Vector(d), name=n, **({"base": bench} if i == 0 else {}))
        if k == "ROTATE":
            joints.set_motor(sc, joints.find(sc, n), True)


def put(**v):
    for n, x in v.items():
        joints.set_value(joints.find(sc, n.replace("_", " ")), x, use_limits=False)
    update()
    update()


def off(name, M0, want, pts):
    M = P(name).matrix_world
    return max(1e3 * (M @ p - want @ M0 @ p).length for p in pts)


pts = [Vector(p) for p in itertools.product((-.05, .05), repeat=3)]
at = lambda c, M: T(c) @ M @ T([-x for x in c])                            # noqa: E731
# cylindrical (turn + slide on one line)
c, M0, e = (.3, 0, .1), P("SCREW NUT").matrix_world.copy(), 0
mk("SCREW NUT", ("Cyl turn", "ROTATE", c, Z), ("Cyl slide", "SLIDE", c, Z))
for a, d in itertools.product((-2, .7, 9), (-.05, .02, .1)):
    put(Cyl_turn=a, Cyl_slide=d)
    e = max(e, off("SCREW NUT", M0, T((0, 0, d)) @ at(c, R(a, 4, "Z")), pts))
out["cylindrical_mm"] = e
# flat (two slides + a turn)
c, M0, e = (.6, 0, .05), P("RING").matrix_world.copy(), 0
mk("RING", ("Flat x", "SLIDE", c, X), ("Flat y", "SLIDE", c, Y), ("Flat turn", "ROTATE", c, Z))
for x, y, a in itertools.product((-.1, .2), (-.05, .1), (-1, 2.5)):
    put(Flat_x=x, Flat_y=y, Flat_turn=a)
    e = max(e, off("RING", M0, T((x, y, 0)) @ at(c, R(a, 4, "Z")), pts))
out["flat_mm"] = e
# pin in a slot (slide along the slot + turn about the pin), gimbal (two turns)
c, M0, e = (.6, 0, .05), P("SUN").matrix_world.copy(), 0
mk("SUN", ("Slot", "SLIDE", c, X), ("Pin", "ROTATE", c, Z))
for x, a in itertools.product((-.03, .04), (-1, 2.5)):
    put(Slot=x, Pin=a)
    e = max(e, off("SUN", M0, T((x, 0, 0)) @ at(c, R(a, 4, "Z")), pts))
out["pin_in_slot_mm"] = e
c, M0, e = (0, 0, .06), P("STICK").matrix_world.copy(), 0
mk("STICK", ("Gimbal outer", "ROTATE", c, X), ("Gimbal inner", "ROTATE", c, Y))
for a, b in itertools.product((-.5, .4), (-.3, 1)):
    put(Gimbal_outer=a, Gimbal_inner=b)
    e = max(e, off("STICK", M0, at(c, R(a, 4, "X") @ R(b, 4, "Y")), pts))
out["gimbal_mm"] = e
# universal joint: a plain 1 : 1 follower against what a real one does
t = np.linspace(0, 2 * math.pi, 721)
for bend in (10, 20, 35):
    want = closed.universal(math.radians(bend), t)
    dev = np.degrees(want - t)
    out[f"universal_1to1_off_deg_at_{bend}"] = float(np.abs(dev - dev[0]).max())
# Geneva wheel with 4 slots as a lead motion: pin wheel 360, the slotted wheel 90 inside a window
j = joints
mk("CAM", ("Pin wheel", "ROTATE", (1, 0, .05), Z))
mk("CARRIER", ("Geneva wheel", "ROTATE", (.6, 0, .09), Z))
n = 4
b = math.pi / n
m = 1 / math.sin(b)
w0, w1 = 50 - 100 * (math.pi / 2 - b) / (2 * math.pi), 50 + 100 * (math.pi / 2 - b) / (2 * math.pi)


def geneva(phi):
    """Angle of the wheel for the pin wheel's angle from its middle (textbook)."""
    q = math.pi / 2 - b
    if abs(phi) >= q:
        return math.copysign(b, phi)
    return math.atan2(math.sin(phi), m - math.cos(phi))


lm = lead_motions.add(sc, "Geneva", rows=[core.Row("Pin wheel", 0, 2 * math.pi, 0, 100, "LINEAR"), core.Row("Geneva wheel", 0, 2 * b, w0, w1, "SMOOTH")])
e = 0
for p in np.linspace(0, 100, 201):
    lead_motions.apply(sc, lm, p)
    e = max(e, abs(math.degrees(j.get_value(j.find(sc, "Geneva wheel")) - (geneva(2 * math.pi * p / 100 - math.pi) + b))))
out["geneva_lead_motion_deg"] = e
# end stop on a follower: does Limits stop it?
put(Pin_wheel=0)
g = j.find(sc, "Geneva wheel")
j.set_motor(sc, g, False)
j.set_follows(sc, g, "Pin wheel", ratio=1.0)
g = j.find(sc, "Geneva wheel")
g.use_limits, g.rot_min, g.rot_max = True, 0.0, math.radians(30)
put(Pin_wheel=math.radians(80))
out["limit_30_on_a_follower_leader_at_80"] = math.degrees(j.get_value(j.find(sc, "Geneva wheel")))
# the ball joint made by clicks: a click on the ball, then the button X in Set-up (it keeps the axis point)
st = P("STICK")
put(Gimbal_outer=0, Gimbal_inner=0)
mid, way = Vector((0, 0, .06)), []
for f in st.data.polygons:
    h = st.matrix_world @ f.center
    if abs((h - mid).length - .03) < 3e-4:
        o, d, _w = j.axis_from_hit(st, f.index, h, st.matrix_world.to_3x3() @ f.normal)
        way.append(1e3 * math.hypot(o.y - mid.y, o.z - mid.z))
out["ball_by_clicks_axis_beside_the_middle_mm"] = [min(way), float(np.median(way)), max(way)]
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out, indent=1))
