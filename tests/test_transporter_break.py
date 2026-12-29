"""Task 0889c, the independent tester's checks: modular transporters measured with sums of the tester's own (none of ``slide`` / ``hangs`` / ``STATS``).
A wheel's way comes from the drawn angles or from the drawn instances' world matrices. "Failed" = did so when it was written, with what was wrong then."""
import math
import re

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, transporter as T, transporter_example as X, transporter_ways as W,  # noqa: E402
                                    vehicle_pieces as P, vehicles as V)
from fresing_render.core import drive as D, drive_plan as PL, heavy_drive as H, heavy_ride as R, vehicles as CV  # noqa: E402
from fresing_render.core.vehicles import spmt_frame as F  # noqa: E402

PIVOTS = {"up": (.105, -.235), "lo": (.2989, -1.21), "hinge": (.6, -.905)}


# ------------------------------------------------------------------------------------------------ the tester's own sums

def machine(**k):
    return R.Machine.of(F.FRAME.layout(CV.new("spmt", **k)), PIVOTS)


def piece(points, program, **k):
    return D.Piece(points=np.array(points, float), extra={"program": program}, **k)


def axle(m, arm):
    """(along, down) from the turntable on the bed's top to the axle, for an arm turned by ``arm`` from where it is drawn."""
    d = m.drawn - m.t.r - m.t.hinge
    ax, az = -math.sqrt(m.t.arm ** 2 - d ** 2), -d
    return m.t.ahead + np.cos(arm) * ax + np.sin(arm) * az, -m.t.hinge - np.sin(arm) * ax + np.cos(arm) * az


def slides(m, x, y, h, r):
    """(frames, pairs): degrees between each wheel's step and the way it points; the largest mismatch of rolling and going, m."""
    off = axle(m, r.arm)[0]
    c, s, a = np.cos(h)[:, None], np.sin(h)[:, None], h[:, None] + r.turn
    tx = x[:, None] + c * m.places[:, 0] - s * m.places[:, 1]
    ty = y[:, None] + s * m.places[:, 0] + c * m.places[:, 1]
    go = np.hypot(np.diff(tx, axis=0), np.diff(ty, axis=0)) > 1e-3
    mid, worst, roll = .5 * (a[1:] + a[:-1]), 0.0, 0.0
    for side, turned in ((m.wheel, r.left), (-m.wheel, r.right)):
        dx = np.diff(tx + off * np.cos(a) - side * np.sin(a), axis=0)
        dy = np.diff(ty + off * np.sin(a) + side * np.cos(a), axis=0)
        on, across = dx * np.cos(mid) + dy * np.sin(mid), dy * np.cos(mid) - dx * np.sin(mid)
        worst = np.maximum(worst, np.where(go & (np.hypot(on, across) > 1e-3), np.degrees(np.arctan2(abs(across), abs(on))), 0))
        roll = max(roll, float(np.abs(np.diff(turned, axis=0) * m.t.r - on).max()))
    return worst, roll


def driven(m, pieces, height=1.5, fps=25.0):
    t = PL.plan(D.Drive(H.KIND, pieces=pieces), m.model(), fps, cruise=.7)
    x, y, h = H.calm(t.x, t.y, t.heading)
    return t, x, y, h, R.ride(m, x, y, h, height, fps=fps)


def straight(m, ground, may=0.0, far=50.0, height=1.5):
    """Along +x over ``ground(x)`` at 0.7 m/s."""
    x = np.arange(0.0, far, .028)
    o = np.zeros(len(x))
    return x, R.ride(m, x, o, o, height, (0.0, 0.0), math.tan(math.radians(may)), ground=lambda p, _z: (ground(p[:, 0]), np.zeros(len(p), int)), metres=x)


def lowest(m, x, r, ground):
    """How far every drawn tyre is over the ground under it (frames, pairs), m; negative = in the ground."""
    ahead, down = axle(m, r.arm)
    top = r.bed.z[:, None] + r.bed.a[:, None] * m.places[:, 0] + r.bed.b[:, None] * m.places[:, 1]
    at = x[:, None] + m.places[:, 0] + ahead * np.cos(r.turn)
    mid = top + down + ahead * np.cos(r.turn) * r.bed.a[:, None]
    return np.min([mid - m.t.r * math.sqrt(1 - u * u) - ground(at + u * m.t.r) for u in np.linspace(-.95, .95, 21)], axis=0)


def ramp(long, up):
    return lambda x: np.interp(x, [20, 20 + long], [0, up])


# ------------------------------------------------------------------------------------------------------------ the sums

def test_random_ways_every_program_every_train():
    rng, worst = np.random.default_rng(7), {}
    for i in range(18):
        k = dict(lines=int(rng.choice([2, 3, 6, 12, 20])), trains=str(rng.choice(["one", "two", "three"])))
        if k["trains"] != "one":
            k["beside"] = str(rng.choice(["coupled", "apart"]))
        m, program, a, way = machine(**k), list(H.PROGRAMS)[i % len(H.PROGRAMS)], rng.uniform(-3, 3), [np.zeros(2)]
        for _ in range(3):
            way.append(way[-1] + rng.uniform(1.5, 3) * max(np.ptp(m.places[:, 0]) / 2, 6) * np.array([math.cos(a), math.sin(a)]))
            a += rng.uniform(-.5, .5)
        t, x, y, h, r = driven(m, [piece(way, program, reverse=bool(i % 3 == 0))], float(rng.uniform(m.t.low, m.t.high)))
        if any("so tight" in n for n in t.notes):
            continue
        s, roll = slides(m, x, y, h, r)
        assert np.isfinite(r.turn).all() and roll < 1e-3
        worst[program] = max(worst.get(program, 0), float(s.max()))
    assert len(worst) == len(H.PROGRAMS) and max(worst.values()) < .5, worst


@pytest.mark.parametrize("kink", [0.0, 1.0, 1.9, 2.1])
def test_a_small_kink_between_two_pieces(kink):
    # Failed at 1.0 (0.73 deg) and 1.9 (2.10 deg, 58 frames, pairs swing at 193 deg/s): below 2 deg ``prepared`` neither waits nor says a word, and
    # the plan steers the difference away in the first centimetres. 2.1 deg is fine (it stands and turns first).
    a = math.radians(kink)
    m = machine(lines=12)
    t, x, y, h, r = driven(m, [piece([(0, 0), (14, 0)], "along"), piece([(14, 0), (14 + 12 * math.cos(a), 12 * math.sin(a))], "along")])
    s, _roll = slides(m, x, y, h, r)
    quick = np.degrees(np.abs(np.diff(r.turn, axis=0))).max() * 25
    assert s.max() < .5 and quick < 25, f"slides {s.max():.2f} deg, pairs turn {quick:.0f} deg/s, said: {t.notes}"


def test_sideways_there_and_back_again():
    # Failed before it was put right: 3527 deg/s, the wheels roll 177 mm in one frame that they do not go, nothing said (same cause as the kink)
    m = machine(lines=12)
    t, x, y, h, r = driven(m, [piece([(0, 0), (-14, 3), (-28, 0), (-40, -3)], "side_l"), piece([(-40, -3), (-30, -1)], "side_r")])
    s, roll = slides(m, x, y, h, r)
    quick = np.degrees(np.abs(np.diff(r.turn, axis=0))).max() * 25
    assert s.max() < .5 and quick < 25 and roll < 2e-3, f"slides {s.max():.2f}, {quick:.0f} deg/s, roll {1000 * roll:.0f} mm, said: {t.notes}"


@pytest.mark.parametrize("percent", [3, 5, 8, 12])
def test_the_tyres_stand_on_a_slope(percent):
    # Failed at 8 (18 mm in the ground) and 12 (28 mm): the ground is asked where the axle stood before the arm swung
    m = machine(lines=8)
    ground = ramp(12.0, .12 * percent)
    x, r = straight(m, ground, 8.0)
    over = lowest(m, x, r, ground)
    assert not r.said and over.max() < .012
    assert over.min() > -.010, f"{-1000 * over.min():.0f} mm in the ground"


@pytest.mark.parametrize("kerb", [.3, .4, .6, -.4, -.6])
def test_over_an_edge_the_bed_does_not_jump(kerb):
    # Failed from +-0.4 on (18 mm in one frame; 122 mm = 3 m/s at 0.6; the stroke is 0.7): the last clip after ``soft`` cuts the calm way off
    _x, r = straight(machine(lines=12), lambda x: np.where(x > 20, kerb, 0.0))
    step = np.abs(np.diff(r.bed.z)).max()
    assert not r.said and step < .008, f"{1000 * step:.0f} mm in one frame"


@pytest.mark.parametrize("lines,long,up", [(12, 10, 1.25), (20, 15, 1.5), (12, 25, 1.25), (20, 10, 1.38)])
def test_the_message_is_right_and_its_advice_helps(lines, long, up):
    # Failed for the last: no lean at all can help there (at best 157 mm hang), yet it says "let the bed lean up to 3.9 deg" – also when 8 deg are allowed
    m, ground = machine(lines=lines), ramp(long, up)
    x, r = straight(m, ground, 0.0, 60.0)
    line, at, mm = re.match(r"line (\d+) runs out of stroke at ([\d.]+) m and hangs up to (\d+) mm ", r.said[0]).groups()
    lean = re.search(r"lean up to ([\d.]+)°", r.said[0])
    # my own: level, the bed must clear the highest pair's ground by ``low``; a pair hangs when its ground lies more than the stroke lower
    g = ground(x[:, None] + m.places[:, 0] + axle(m, r.arm)[0])
    hang = np.ptp(g, axis=1) - (m.t.high - m.t.low)
    assert abs(hang.max() * 1000 - int(mm)) < 25 and abs(x[np.argmax(hang > .004)] - float(at)) < .5
    k = int(np.argmin(np.abs(x - float(at))))
    assert g[k][np.array(m.numbers) == int(line)].min() < g[k].min() + .03
    _x, again = straight(m, ground, float(lean.group(1)) if lean else 8.0, 60.0)
    if lean:
        assert not again.said, f"allowed {lean.group(1)} deg as advised: {again.said}"
    else:                                                       # it says no lean helps: then the most that can be allowed does not either
        assert "leaning does not help" in r.said[0] and again.said


# -------------------------------------------------------------------------------------------------------- in the project

@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def place(ob):
    bpy.context.view_layer.update()
    return np.array(ob.matrix_world)


def built(scene):
    return list(animation.bake(scene, animation.active(scene))["warnings"])


def drawn(top):
    """{which: 4x4} of every wheel piece drawn for this transporter."""
    out = {}
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.is_instance and i.parent is not None and i.parent.original.get(V.PART) == T.WHEELS and P.PIECE in i.object.original:
            o = i.parent.original
            while o.parent is not None:
                o = o.parent
            if o == top:
                out[tuple(i.persistent_id)] = np.array(i.matrix_world)
    return out


def tyres(item):
    """The tyres among them, found while it stands: r above the ground, a wheel's place beside a pair's middle."""
    m, inv = T.machine(item.top)[1], np.linalg.inv(place(item.top))
    at = m.places + np.array(m.middle)
    keys = [k for k, M in drawn(item.top).items() for q in [(inv @ M)[:3, 3]]
            if abs(q[2] - m.t.r) < .03 and ((np.abs(np.abs(at[:, 1] - q[1]) - m.wheel) < .01) & (np.abs(at[:, 0] - q[0]) < .35)).any()]
    assert len(keys) == 2 * len(m.places)
    return keys


def filmed(scene, item, keys, frames):
    """From the pictures alone: (worst slide in degrees where a wheel goes > 1 mm and the transporter goes, worst roll against way there, mm)."""
    slide, roll, r = 0.0, 0.0, T.machine(item.top)[1].t.r
    for f in frames:
        got = []
        for k in (int(f), int(f) + 1):
            scene.frame_set(k)
            all_ = drawn(item.top)
            got.append((np.array([all_[q] for q in keys]), np.array(item.top.matrix_world)))
        (a, top0), (b, top1) = got
        step = (b - a)[:, :2, 3]
        far = np.hypot(*step.T)
        u = a[:, :2, 1] + b[:, :2, 1] * np.sign((a[:, :3, 1] * b[:, :3, 1]).sum(1))[:, None]
        u /= np.linalg.norm(u, axis=1)[:, None]
        if np.abs(top1 - top0).max() > 1e-4:
            deg = np.degrees(np.arcsin(np.minimum(np.abs((step * u).sum(1)) / np.maximum(far, 1e-9), 1)))
            slide = max(slide, deg[far > 1.5e-3].max(initial=0))
            turned = np.arctan2(np.linalg.norm(np.cross(a[:, :3, 0], b[:, :3, 0]), axis=1), (a[:, :3, 0] * b[:, :3, 0]).sum(1))
            roll = max(roll, 1000 * np.abs(turned * r - far).max())
    return slide, roll


def yard(scene, at=(0.0, 0.0, 0.0), heading=0.0, turned=0.0):
    """Eight lines, two trains; the section on four stands 26 m ahead, turned by ``turned`` more."""
    it = T.add(scene, at=at, heading=heading, lines=8, trains="two", beside="apart", gap=1.5, height=1.4)
    x, y, z = W.last(scene, it)[:3]
    M = Matrix.Translation((x + 26 * math.cos(heading), y + 26 * math.sin(heading), z)) @ Matrix.Rotation(heading + turned, 4, "Z")
    load = X.section(scene, 0, 0, 1.42)
    load.matrix_world = M @ Matrix.Translation((0, 0, 1.42))
    for a in (-4.8, 4.8):
        for b in (-4.7, 4.7):
            X.mesh_object(scene, "Stand", [((-.3, -.4, 0), (.3, .4, 1.42))], X._look("yellow", X.YELLOW)).matrix_world = M @ Matrix.Translation((a, b, 0))
    W.add_loads(scene, it, [load])
    bpy.context.view_layer.update()
    return it, load


@pytest.mark.parametrize("at,heading,turned", [((103.0, -55.0, 0.0), math.pi, 0.0), ((0.0, 0.0, 0.0), 0.0, math.radians(30))])
def test_lifted_from_where_it_stood_and_back(scene, at, heading, turned):
    it, load = yard(scene, at, heading, turned)
    keys, home, top = tyres(it), place(load), place(it.top)
    W.under(scene, it, 6.0)
    W.corner(scene, it, 90, 14.0, 2.0, 6.0)
    assert built(scene) == []
    ways, beds, body = [], [], T.part_of(it.top, "body")
    for f in range(1, scene.frame_end + 1):
        scene.frame_set(f)
        ways.append(np.array(load.matrix_world))
        beds.append(np.array(body.matrix_world))
    ways, beds = np.array(ways), np.array(beds)
    assert np.abs(ways[0] - home).max() < 1e-5
    assert np.linalg.norm(np.diff(ways[:, :3, 3], axis=0), axis=1).max() < .029                 # never a jump: 0.7 m/s
    up = int(np.argmax(ways[:, 2, 3] > home[2, 3] + .14))
    rides = np.linalg.inv(beds[up:]) @ ways[up:]
    assert np.abs(rides - rides[0]).max() < 1e-4                                                  # rigid on the bed
    slide, roll = filmed(scene, it, keys, np.linspace(1, scene.frame_end - 60, 40))
    assert slide < .5 and roll < .5
    animation.clear_keys(scene)
    assert np.abs(place(load) - home).max() < 1e-6 and np.abs(place(it.top) - top).max() < 1e-6


@pytest.mark.parametrize("first,second", [("side_l", "along"), ("spot", "along"), ("along", "side_l")])
def test_two_drive_steps_with_different_programs(scene, first, second):
    # Failed for side_l -> along (pairs swing 90 deg in ~5 frames while it drives off, a wheel rolls 74 mm it does not go) and spot -> along
    # (157 mm), nothing said: a drive starts with its wheels straight whatever the one before left. The same two pieces in ONE drive are right.
    it = T.add(scene, lines=6)
    keys, x = tyres(it), W.last(scene, it)[0]
    if first == "spot":
        W.spot(scene, W.go(scene, it, [piece([(x, 0), (x + 8, 0)], "along")], 0.0), 90)
        W.go(scene, it, [piece([(x + 8, 0), (x + 8, 10)], "along")], 0.0)
    else:
        mid = (x, 10.0) if first == "side_l" else (x + 10.0, 0.0)
        end = (mid[0] + 10.0, mid[1]) if second == "along" else (mid[0], 10.0)
        W.go(scene, it, [piece([(x, 0), mid], first)], 0.0)
        W.go(scene, it, [piece([mid, end], second)], 0.0)
    said = built(scene)
    f = animation.frame_of(animation.active(scene), animation.active(scene).blocks[1].start)
    _slide, roll = filmed(scene, it, keys, range(f - 6, f + 14))
    assert roll < 1.0 or said, f"a wheel rolls {roll:.0f} mm in one frame that it does not go; nothing said"


def test_the_tyres_roll_with_their_axle_when_the_bed_goes_up(scene):
    # Failed before it was put right: the tyre's own turning is counted from the arm, and the arm turns too: bed 1.2 -> 1.8 m, the axle goes 140 mm forwards, the tread runs 361 mm BACK
    it = T.add(scene, lines=2, height=1.2)
    key, r = tyres(it)[0], T.machine(it.top)[1].t.r
    W.bed(scene, it, 1.8, seconds=8.0)
    built(scene)
    went = rolled = 0.0
    was = None
    for f in range(1, scene.frame_end + 1):
        scene.frame_set(f)
        M = drawn(it.top)[key]
        if was is not None:
            went += M[0, 3] - was[0, 3]
            rolled += r * math.atan2(np.cross(was[:3, 0], M[:3, 0]) @ was[:3, 1], was[:3, 0] @ M[:3, 0])
        was = M
    assert abs(rolled - went) < .01, f"the axle goes {1000 * went:.0f} mm, the tyre rolls {1000 * rolled:.0f} mm"


def test_under_pressed_twice_turns_no_load_in_one_frame(scene):
    # Failed before it was put right: with the load on it (20 m on) it whips round 180 deg at 14 deg a frame and drives back over the stands (said: "it turns there at once")
    it, load = yard(scene)
    W.under(scene, it)
    try:
        W.under(scene, it)
    except ValueError:
        return                                                      # words instead: fine
    built(scene)
    ways = []
    for f in range(1, scene.frame_end + 1):
        scene.frame_set(f)
        ways.append(math.atan2(load.matrix_world[1][0], load.matrix_world[0][0]))
    turn = np.degrees(np.abs((np.diff(ways) + math.pi) % (2 * math.pi) - math.pi)).max()
    assert turn < 1, f"{turn:.0f} deg in one frame"


@pytest.mark.parametrize("degrees", [90, 37])
def test_onto_a_barge_that_lies_at_an_angle(scene, degrees):
    # Failed at 37: ``_ship`` / ``aboard`` measure in the world's directions: it stops 12.3 m off the barge's middle, the barge goes down 40 of 120 mm, the ramp
    # parts 67 mm from quay and deck, the load jumps 66 mm in a frame. Nothing about it is said.
    M = Matrix.Translation((50, 20, 0)) @ Matrix.Rotation(math.radians(degrees), 4, "Z")
    X.mesh_object(scene, "Quay", [((-40, -14, -3), (12, 14, 0))], X._look("concrete", X.GREY))
    barge = X.mesh_object(scene, "Barge", [((12.6, -8, -2.2), (52.6, 8, .10))], X._look("red", X.RED))
    ramp_ = bpy.data.objects.new("Ramp", bpy.data.meshes.new("Ramp"))
    ends = [(x, q, z) for x, z in ((9.0, .02), (15.2, .14), (9.0, 0.0), (15.2, .10)) for q in (-5.5, 5.5)]
    ramp_.data.from_pydata(ends, [], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
    scene.collection.objects.link(ramp_)
    it = T.add(scene, at=(-8.0, 0, 0), lines=10, trains="two", beside="apart", gap=1.5, height=1.5)
    middle = (*T.machine(it.top)[1].middle, 0.0, 1.0)
    load = X.section(scene, -8.0 + middle[0], 0, 1.5)
    bpy.context.view_layer.update()
    for o in [o for o in scene.objects if o.parent is None]:
        o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update()
    W.add_loads(scene, it, [load])
    it.ship, it.ramp, it.ship_gives = barge, ramp_, .12
    b0, r0 = place(barge), place(ramp_)
    W.bed(scene, it, 1.5, "TAKE", seconds=1.0)
    W.aboard(scene, it)
    built(scene)
    joint, parts = np.array(M) @ (15.2, 0, .10, 1), 0.0
    for f in range(1, scene.frame_end + 1, 40):
        scene.frame_set(f)
        parts = max(parts, abs((np.array(barge.matrix_world) @ np.linalg.inv(b0) @ joint - np.array(ramp_.matrix_world) @ np.linalg.inv(r0) @ joint)[2]))
    scene.frame_set(scene.frame_end)
    off = (np.linalg.inv(np.array(M)) @ np.array(it.top.matrix_world) @ middle)[:2] - (32.6, 0)
    down = (np.array(M) @ (32.6, 0, 0, 1) - np.array(barge.matrix_world) @ np.linalg.inv(b0) @ np.array(M) @ (32.6, 0, 0, 1))[2]
    animation.clear_keys(scene)
    assert np.abs(place(barge) - b0).max() < 1e-6 and np.abs(place(ramp_) - r0).max() < 1e-6
    assert np.hypot(*off) < .05 and abs(down - .12) < .002 and parts < .002, f"{np.hypot(*off):.1f} m off, down {down:.3f}, ramp parts {1000 * parts:.0f} mm"


def test_two_under_one_tank_on_a_quay_of_25_cm(scene):
    # Failed before it was put right: each keeps its own bed level, so the tank tips 0.60 deg with "may lean" 0 on both, nothing said
    _a, first, tank = X.long(scene)
    second = next(i for i in T.items(scene) if i.with_)
    X.mesh_object(scene, "Quay", [((27, -15, -1), (60, 60, .25))], X._look("concrete", X.GREY))
    bpy.context.view_layer.update()
    said, lean, gap = built(scene), 0.0, []
    middle = lambda i: np.array(i.top.matrix_world) @ (*T.machine(i.top)[1].middle, 0, 1)                                       # noqa: E731
    for f in range(1, scene.frame_end + 1, 9):
        scene.frame_set(f)
        lean = max(lean, math.degrees(math.acos(min(1.0, tank.matrix_world[2][2]))))
        gap.append(np.hypot(*(middle(first) - middle(second))[:2]))
    assert np.ptp(gap) < .015
    assert lean < .05 or said, f"the tank leans {lean:.2f} deg"


def test_renamed_in_the_list_its_bed_steps_still_know_it(scene):
    # Failed before it was put right: ``bed_of`` and ``with_`` hold the name and the list lets you change it: the load stays behind ("pick a transporter for it")
    it, load = yard(scene)
    W.under(scene, it, 6.0)
    it.name = "Quay transporter"
    said = built(scene)
    scene.frame_set(scene.frame_end)
    assert said == [] and load.matrix_world[2][3] > 1.5, said


def test_a_part_listed_beside_the_load_it_hangs_on(scene):
    # Failed before it was put right: moved twice, 6 m and 15 cm off the thing it is fixed to, nothing said. (Add selected takes the whole thing; the list's own field does not.)
    it, load = yard(scene)
    box = X.mesh_object(scene, "Box", [((-1, -1, 0), (1, 1, 1))], X._look("red", X.RED))
    box.parent, box.location = load, (0, 0, 3)
    bpy.context.view_layer.update()
    it.loads.add().thing = box
    W.under(scene, it, 6.0)
    before = np.linalg.inv(place(load)) @ place(box)
    said = built(scene)
    scene.frame_set(scene.frame_end)
    assert said or np.abs(np.linalg.inv(np.array(load.matrix_world)) @ np.array(box.matrix_world) - before).max() < 1e-4


def test_a_copy_made_in_the_view_keeps_its_own_wheels(scene):
    # Failed before it was put right: Shift+D shares the hidden table: the first one's bed to 1.8 m puts the copy's wheels 0.30 m through the ground until "Let it drive"
    it = T.add(scene, lines=4)
    for o in scene.objects:
        o.select_set(o == it.top or o in it.top.children_recursive)
    bpy.context.view_layer.objects.active = it.top
    bpy.ops.object.duplicate()
    copy = next(o for o in bpy.context.selected_objects if o.parent is None)
    bpy.context.view_layer.update()
    low = min(M[2, 3] for M in drawn(copy).values())
    it.height = 1.8
    bpy.context.view_layer.update()
    assert abs(min(M[2, 3] for M in drawn(copy).values()) - low) < 1e-3


def test_a_wall_across_the_way_is_not_driven_through_without_a_word(scene):
    # Failed before it was put right: a 0.6 m edge (inside the 0.7 m stroke) is not seen at all: the wheels go through the block, no word. At 0.45 m it climbs it.
    it = T.add(scene, lines=6, height=1.5)
    x = W.last(scene, it)[0]
    X.mesh_object(scene, "Quay", [((x + 10, -20, -1), (x + 60, 20, .6))], X._look("concrete", X.GREY))
    bpy.context.view_layer.update()
    W.go(scene, it, [W.line((x, 0), (x + 30, 0))], 0.0)
    said = built(scene)
    scene.frame_set(scene.frame_end)
    assert said or min(M[2, 3] for M in drawn(it.top).values()) > .6


def test_a_transporter_without_its_wheels_or_load_ends_in_words(scene):
    # Failed before it was put right: deleting the wheels in the view -> Build stops with AttributeError "'NoneType' object has no attribute 'modifiers'"
    it, load = yard(scene)
    W.under(scene, it, 6.0)
    for o in [*load.children_recursive, load]:
        bpy.data.objects.remove(o)
    assert any("has no load" in s for s in built(scene))
    animation.clear_keys(scene)
    bpy.data.objects.remove(T.part_of(it.top, "wheels"))
    built(scene)


def test_odd_input_ends_in_words(scene):
    for k in ({"lines": 0}, {"lines": 1}, {"lines": 10 ** 6}, {"height": 99.0}, {"height": float("nan")}, {"trains": "five"}):
        with pytest.raises(ValueError):
            T.add(scene, **k)
    it = T.add(scene, lines=6)
    x = W.last(scene, it)[0]
    for way in ([(x, 0), (x + 1e-5, 0)], [(x, 0), (x, 0)], [(x, 0), (x + 8, 0), (x, 0)]):
        with pytest.raises((ValueError, RuntimeError)):
            W.go(scene, it, [piece(way, "along")], 0.0)
    with pytest.raises(ValueError):
        W.aboard(scene, it)
    with pytest.raises(ValueError):
        W.under(scene, it)
