"""Study 0808 step 2: the tricks tried in TODAY'S app (its own functions only) on the invented bench, with the error measured.
The clicks are counted from the guide's steps and are in the report."""
import itertools
import sys

from app import *  # noqa: F401,F403
from app import MODELS, Matrix, Vector, build, cylinders, fresh, joints, json, math, np, ob, update
from fresing_render.blender import lead_motions
from fresing_render.core import lead_motions as core

sc = fresh(MODELS / "tricks.step")
s, X, Y, Z = sc.fresing, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
A, P = (lambda n: ob(sc, n + ".ASM")), (lambda n: ob(sc, n))
parts = {o[build.PROP_NAME]: o for o in build.iter_parts(sc)}
bench, out = A("BENCH"), {}
rot = lambda n: P(n).matrix_world.to_quaternion()                         # noqa: E731


def put(**v):
    for n, x in v.items():
        joints.set_value(joints.find(sc, n.replace("_", " ")), x, use_limits=False)
    update()
    update()


# 1  BALL = three rotate joints on one part, each riding on the one before
c = Vector((0, 0, .06))
st = P("STICK")
i = max(range(len(st.data.polygons)), key=lambda k: st.data.polygons[k].area * (abs((st.data.polygons[k].center - (st.matrix_world.inverted() @ c)).length - .03) < 2e-4))
pc = st.matrix_world @ st.data.polygons[i].center
o, d, desc = joints.axis_from_hit(st, i, pc, st.matrix_world.to_3x3() @ st.data.polygons[i].normal)
out["ball_click"] = f"a click on the ball: '{desc}', axis {[round(x, 3) for x in d]}, passes the ball's centre at {1e3 * ((c - o) - (c - o).dot(d) * d).length:.4f} mm"
for n, ax in (("Ball X", X), ("Ball Y", Y), ("Ball Z", Z)):
    joints.create(sc, "ROTATE", [A("STICK")], c, ax, name=n, **({"base": bench} if n == "Ball X" else {}))
tip = P("STICK").matrix_world.inverted() @ Vector((0, 0, .3))
worst = 0
for x, y, z in itertools.product((-60, -20, 0, 35, 80), repeat=3):
    put(Ball_X=math.radians(x), Ball_Y=math.radians(y), Ball_Z=math.radians(z))
    R = Matrix.Rotation(math.radians(x), 3, X) @ Matrix.Rotation(math.radians(y), 3, Y) @ Matrix.Rotation(math.radians(z), 3, Z)
    worst = max(worst, 1e3 * (P("STICK").matrix_world @ tip - (c + R @ Vector((0, 0, .24)))).length)
out["ball_mm"] = worst
# the way between two poses: sliders in step against the one straight swing a hand would make
a = np.radians([(50, 0, 0), (0, 0, 0)])
p, q = np.radians((60, 0, 0)), np.radians((0, 60, 0))
Q = lambda v: (Matrix.Rotation(v[0], 3, X) @ Matrix.Rotation(v[1], 3, Y) @ Matrix.Rotation(v[2], 3, Z)).to_quaternion()      # noqa: E731
out["ball_way_deg"] = max(math.degrees(((Q(p + (q - p) * t) @ Z).angle(Q(p).slerp(Q(q), t) @ Z))) for t in np.linspace(0, 1, 101))
out["ball_stuck"] = "at Ball Y = 90 deg Ball X and Ball Z turn about the same line"
# 2  SCREW = rotate + slide, the slide follows
joints.create(sc, "ROTATE", [A("SCREW NUT")], Vector((.3, 0, .1)), Z, name="Nut turn", base=bench)
joints.set_motor(sc, joints.find(sc, "Nut turn"), True)
joints.create(sc, "SLIDE", [A("SCREW NUT")], Vector((.3, 0, .1)), Z, name="Nut travel")
joints.set_follows(sc, joints.find(sc, "Nut travel"), "Nut turn", ratio=5.0)
z0, e = P("SCREW NUT").matrix_world.translation.z, 0
for t in np.linspace(-6, 6, 49):
    put(Nut_turn=t * 2 * math.pi)
    e = max(e, abs(1e3 * (P("SCREW NUT").matrix_world.translation.z - z0) - 5 * t))
out["screw_mm"] = e
# 3  TWO LEADERS (planetary: ring 72, sun 24 teeth -> carrier = (24 sun + 72 ring) / 96)
zs, zr = 24, 72
for n in ("SUN", "RING"):
    joints.create(sc, "ROTATE", [A(n)], Vector((.6, 0, .05)), Z, name=n.title(), base=bench)
    joints.set_motor(sc, joints.find(sc, n.title()), True)
joints.create(sc, "ROTATE", [A("CARRIER")], Vector((.6, 0, .09)), Z, name="Carrier by sun", base=bench)
joints.create(sc, "ROTATE", [A("CARRIER")], Vector((.6, 0, .09)), Z, name="Carrier by ring")
joints.set_follows(sc, joints.find(sc, "Carrier by sun"), "Sun", ratio=zs / (zs + zr))
joints.set_follows(sc, joints.find(sc, "Carrier by ring"), "Ring", ratio=zr / (zs + zr))
q0, e = rot("CARRIER"), 0
for a_, b_ in itertools.product(np.linspace(-9, 9, 7), repeat=2):
    put(Sun=a_, Ring=b_)
    want = Matrix.Rotation((zs * a_ + zr * b_) / (zs + zr), 3, Z).to_quaternion() @ q0
    e = max(e, math.degrees(rot("CARRIER").rotation_difference(want).angle))
out["two_leaders_deg"] = e
# 4  CAM = a lead motion: cam once round, the follower out and back in windows
joints.create(sc, "ROTATE", [A("CAM")], Vector((1, 0, .05)), Z, name="Cam", base=bench)
joints.set_motor(sc, joints.find(sc, "Cam"), True)
joints.create(sc, "SLIDE", [A("CAM FOLLOWER")], Vector((1.05, 0, .05)), X, name="Follower", base=bench)
# the follower is a roller of 10 mm: where its centre must be = the distance at which it just touches the cam
t = np.linspace(0, 2 * np.pi, 7201)
r = 40 + 10 * (1 - np.cos(t))
cx, cy = r * np.cos(t), r * np.sin(t)


def true_lift(ang):
    """Roller centre on the x axis when the cam stands turned by ang: the outermost touch."""
    ca, sa = math.cos(ang), math.sin(ang)
    x, y = ca * cx - sa * cy, sa * cx + ca * cy
    m = (np.abs(y) < 10) & (x > 0)
    return float((x[m] + np.sqrt(100 - y[m] ** 2)).max()) - 50.0


angs = np.linspace(0, 2 * math.pi, 145)
want = np.array([true_lift(a_) for a_ in angs])
top = want.max() / 1e3
for easing in ("SMOOTH", "LINEAR"):
    rows = [core.Row("Cam", 0, 2 * math.pi, 0, 100, "LINEAR"), core.Row("Follower", 0, top, 0, 50, easing), core.Row("Follower", top, 0, 50, 100, easing)]
    try:
        lm = lead_motions.add(sc, "Cam " + easing, rows=rows)
        got = []
        for a_ in angs:
            lead_motions.apply(sc, lm, 100 * a_ / (2 * math.pi))
            got.append(1e3 * joints.get_value(joints.find(sc, "Follower")))
        out["cam_lead_mm_" + easing] = float(np.abs(np.array(got) - want).max())
    except Exception as ex:                                              # noqa: BLE001
        out["cam_lead_mm_" + easing] = repr(ex)
put(Cam=0.0, Follower=0.0)
joints.set_table(sc, joints.find(sc, "Follower"), "Cam", angs, want / 1e3, "cam:study")
e = 0
for a_ in np.linspace(0, 2 * math.pi, 101):
    put(Cam=a_)
    e = max(e, abs(1e3 * joints.get_value(joints.find(sc, "Follower")) - true_lift(a_)))
out["cam_table_mm"] = e
out["cam_table_twice_round_mm"] = 0
put(Cam=4 * math.pi)
out["cam_table_twice_round_mm"] = 1e3 * joints.get_value(joints.find(sc, "Follower"))
# 5  A-FRAME on two cylinders: one drives, the other follows
joints.create(sc, "ROTATE", [A("A-FRAME")], Vector((1.7, 0, .06)), Y, name="A-frame", base=bench)
cy2 = []
for k, y in ((1, -.25), (2, .25)):
    ba, ro = parts[f"FRAME CYL.{k}.BARREL"], parts[f"FRAME CYL.{k}.ROD"]
    c_, notes = cylinders.create(sc, [ba], [ro], (Vector((2.3, y, .06)), Y, P("BENCH")), (Vector((1.7, y, .46)), Y, P("A-FRAME")), name=f"Frame cylinder {k}")
    cy2.append(c_.name)
out["aframe_drive"] = cylinders.set_mode(sc, s.cylinders[0], "DRIVE")
pins = [(P(f"FRAME CYL.{k}.ROD"), P(f"FRAME CYL.{k}.ROD").matrix_world.inverted() @ Vector((1.7, y, .46)), P("A-FRAME").matrix_world.inverted() @ Vector((1.7, y, .46)))
        for k, y in ((1, -.25), (2, .25))]
e = 0
for a_ in np.linspace(-20, 35, 23):
    put(**{"A-frame": math.radians(a_)})
    e = max(e, *[1e3 * (r_.matrix_world @ p_ - P("A-FRAME").matrix_world @ q_).length for r_, p_, q_ in pins])
out["aframe_mm"] = e
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out, indent=1))
