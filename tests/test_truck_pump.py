"""The concrete pump (task 0894h): the arm's numbers, "bring the hose there", the way of unfolding, and what is drawn."""
import math
import re
from dataclasses import replace

import numpy as np
import pytest

pytest.importorskip("bpy")
from fresing_render.core import vehicles as V                                                    # noqa: E402
from fresing_render.core.vehicles import truck_frame as F                                        # noqa: E402
from fresing_render.core.vehicles.modular import Values                                          # noqa: E402
from fresing_render.core.vehicles.bodies import concrete_pump as CP, pump_arm as PA, pump_look as LK, pump_reach as R, pump_stand as PS      # noqa: E402

ALL = [(s, f) for s in PA.SIZES for f in PA.FOLDS]
AXLES = {24: "6x4", 28: "6x4", 36: "8x4", 42: "8x4", 52: "10x4", 60: "12x4"}


def truck(size=42, **own):
    sp, _ = V.change_said(V.new("truck", design="truck_site"), axles=AXLES[size], cab="day")
    sp, _ = V.change_said(sp, body="concrete_pump", body_size=str(size))
    return V.change_said(sp, **{"body_" + k: v for k, v in own.items()})[0]


def site(size=42, fold="both", **more):
    legs = more.pop("legs", "swing")
    return R.Site(size, fold, legs, tuple(g.node for g in PS.legs(size, fold, legs)), hose=3.0, **more)


@pytest.mark.parametrize("size,fold", ALL)
def test_the_arm_is_as_long_as_the_makers_say_and_lies_folded_within_the_truck(size, fold):
    a = PA.arm(size, fold)
    assert abs(a.reach - PA.ALONG.get((size, fold), PA.ALONG[size])) < .15
    assert 3 <= a.n <= 6
    J = a.at(PA.folded(a))
    assert np.allclose(J, a.joints, atol=1e-9)
    S = a.skeleton(PA.folded(a))
    assert max((s[:, 1] + s[:, 2]).max() for s in S) <= PA.TOP + 1e-6
    assert max((s[:, 0] + s[:, 2]).max() for s in S) + PA.TURRET <= PS.length(size, fold) + .05
    # straight out: every joint opens to one line within its limit
    q = a.straight()
    assert (q <= a.most + 1e-6).all() and (q >= -1e-6).all()
    P = a.at(q)
    assert abs(np.hypot(*(P[-1] - P[0])) - a.reach) < 1e-6


@pytest.mark.parametrize("size,fold", ALL)
def test_each_ram_only_grows_while_its_joint_opens(size, fold):
    a = PA.arm(size, fold)
    for k in range(1, a.n):
        L = PA.linkage(a, k)
        assert (np.diff(L.rod) > 0).all(), (size, fold, k)
        assert L.q[0] == 0 and L.q[-1] >= a.most[k] - 1e-6


@pytest.mark.parametrize("size,fold", [(s, PA.FOLDS[i % 3]) for i, s in enumerate(PA.SIZES)] + [(42, "both"), (60, "z")])
def test_the_hose_comes_where_it_is_told_and_unfolds_without_touching(size, fold):
    s, a, rng = site(size, fold), PA.arm(size, fold), np.random.default_rng(size)
    for _ in range(4):
        d, t = rng.uniform(.35, .85) * a.reach, math.radians(rng.choice([-1, 1]) * rng.uniform(60, 120))
        want = (-d * math.cos(t), -d * math.sin(t), rng.uniform(.5, .4 * a.reach))
        p = R.reach(s, want)
        assert np.allclose(R.hose_end(s, p), want, atol=2e-3)
        assert not R.clear(s, p)
        q = np.array(p.q)
        assert (q >= -1e-6).all() and (q <= a.most + 1e-6).all() and abs(p.turn) <= PA.TURN
        way = [R.Pose(0.0, (0.0,) * a.n, 0.0), *(m for _word, part in R.unfold(s, p) for m in part)]
        assert np.allclose(way[-1].q, p.q) and max(way[0].q) == 0 and way[0].turn == 0
        for u, w in zip(way, way[1:]):
            for f in (.25, .5, .75):
                m = R.Pose(u.turn + (w.turn - u.turn) * f, tuple(np.array(u.q) + (np.array(w.q) - u.q) * f), u.hose)
                assert not R.clear(s, m, -.02), (size, fold, m, R.clear(s, m))


def test_too_far_and_legs_in_are_said_in_a_sentence():
    s = site()
    with pytest.raises(R.CannotReach, match="Too far"):
        R.reach(s, (0, 60, 2))
    with pytest.raises(R.CannotReach) as e:
        R.reach(R.Site(42, "both", "swing", (), hose=3.0), (0, 20, 2))
    assert "leg" in str(e.value)
    narrow = R.Site(42, "both", "swing", ("front.R", "rear.R"), hose=3.0)
    with pytest.raises(R.CannotReach) as e:
        R.reach(narrow, (0, 20, 2))
    assert str(e.value)[0].isupper()
    R.reach(narrow, (0, -20, 2))


def test_a_wall_and_a_roof_are_kept_clear_of():
    s = site(wall=(15.0, 9.0, 90.0))
    p = R.reach(s, (0, -24.0, 1.5))
    J = s.arm.at(np.array(p.q))
    for u, w in zip(J, J[1:]):
        if (u[0] - 15) * (w[0] - 15) < 0:
            assert u[1] + (w[1] - u[1]) * (15 - u[0]) / (w[0] - u[0]) + s.frame_z > 9.0


@pytest.mark.parametrize("size,fold", ALL)
def test_every_ready_pose_can_be_taken(size, fold):
    for legs in ("swing", "curve"):
        for support in ("full", "left", "right"):
            for pose in ("legs", "unfold", "work", "low", "far", "point"):
                st = CP.stance(size, fold, legs, support, pose, 3.0, None, None, None, None, None, 3.05, 1.06, .12)
                assert not st.why, (legs, support, pose, st.why)
                assert len(st.down) == 4


def test_narrow_support_reaches_over_its_own_side_only():
    v = F.FRAME.layout(truck(42, pose="work", support="left")).body_values()
    st = CP.of(v)
    assert abs(st.pose.turn + 90) < 4 and set(st.out) == {"front.L", "rear.L"} and not st.why
    with pytest.raises(ValueError):
        truck(42, pose="work", support="left", turn=90.0)


def parts(sp, level="near"):
    return F.make(sp, level).parts


def test_the_drawn_arm_stands_where_the_numbers_say():
    """The tip, the pins and the hose's end: drawn places against worked-out ones."""
    sp = truck(42, pose="work")
    lay = F.FRAME.layout(sp)
    st = CP.of(lay.body_values())
    m = F.make(sp, "close")
    mouth = np.concatenate([p.V for p in m.parts if p.name == "HOSE MOUTH"])
    end = R.hose_end(st.site, st.pose)
    got = mouth.mean(0) - [lay.body_front - PA.TURRET, 0, 0]
    assert np.allclose(got, end, atol=.03), (got, end)


@pytest.mark.parametrize("size", list(PA.SIZES))
def test_moving_parts_have_names_limits_and_no_turn_beyond_them(size):
    m = F.make(truck(size), "light")
    names = {p.node for p in m.parts}
    n = PA.arm(size, "both").n
    assert {"turret", "end_hose", *(f"boom_{k + 1}" for k in range(n))} <= names
    assert f"boom_{n + 1}" not in names
    follow = LK.followers(PA.arm(size, "both"))
    assert set(follow) <= {*(d for d in m.doors), *names}
    for node, (leader, q, x) in follow.items():
        assert leader in names and len(q) == len(x) and list(q) == sorted(q)


@pytest.mark.parametrize("own", [{"size": "60", "fold": "z"}, {"size": "60", "fold": "roll", "pose": "work", "used": "caked"}, {"size": "24", "drum": "yes"}])
def test_the_largest_and_the_one_with_a_drum_keep_to_their_triangles(own):
    from fresing_render.core.vehicles import kit
    from fresing_render.core.vehicles.modular import values
    m = CP.MODULE
    L = m.long(own)
    got = {**values(m, own, {"cab_roof": 3.05, "frame_z": 1.06, "gap": .1, "bed": L})._got, "length": L}
    for level, most in (("close", 120000), ("near", 9000), ("light", 1150)):
        v = Values(m, got, level)
        with kit.at_level(level):
            ps = m.make(v).parts
        n = kit.triangles(kit.within(kit.light_only(ps) if level == "light" else ps, {"close": 80000, "near": 9000, "light": 900}[level]))
        assert n <= most, (level, n)


def test_the_drum_is_only_on_the_small_one():
    sp = truck(24, drum="yes")
    assert sp["body_drum"] == "yes" and any(p.name == "MIXER DRUM" for p in parts(sp))
    with pytest.raises(ValueError, match="24 m"):
        V.change_said(sp, body_size="52", body_drum="yes")


def test_old_trucks_keep_their_pump():
    """Saved before task 0894h: only ``pose`` was there, and a length of its own."""
    sp = truck(42)
    old = {k: v for k, v in sp.items() if not k.startswith("body_")} | {"body_pose": "work", "body_length": 9.4}
    t = V.read(V.write(old))
    assert t["body"] == "concrete_pump" and t["body_pose"] == "work"


@pytest.mark.parametrize("pose", ["road", "work", "far"])
def test_a_logo_lies_on_what_carries_it(pose):
    """In every pose each place for the logo lies on the skin of its own part."""
    sp = truck(42, pose=pose)
    lay = F.FRAME.layout(sp)
    v = lay.body_values()
    rows = CP.spots(v)
    assert {r.on for r in rows} == {"side", "boom", "hopper"}
    skins = {}
    for p in CP.make(Values(CP.MODULE, dict(v._got), "near")).parts:
        skins.setdefault(p.node, []).append(p.V[p.T].reshape(-1, 3, 3))
    for r in rows:
        T = np.concatenate(skins[r.node])
        at, out = np.array(r.at), np.cross(r.right, r.up)
        assert abs(np.dot(r.right, r.up)) < 1e-6 and abs(np.linalg.norm(out) - 1) < 1e-6
        # a ray from half a metre outside hits the part within 3 cm of the place
        o, d = at + out * .5, -out
        e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
        h = np.cross(d, e2)
        det = (e1 * h).sum(1)
        ok = abs(det) > 1e-12
        f = 1 / np.where(ok, det, 1)
        s_ = o - T[:, 0]
        u = f * (s_ * h).sum(1)
        q = np.cross(s_, e1)
        w = f * (d * q).sum(1)
        t = f * (e2 * q).sum(1)
        hit = t[ok & (u >= -1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6) & (t > 0)]
        assert len(hit) and abs(np.abs(hit - .5).min()) < .03, (pose, r.on, r.node, r.at, sorted(hit)[:3])
        if r.on != "boom":                                                      # nothing in front of it (the pipe runs past the arm's)
            assert hit.min() > .499, (pose, r.on, r.node, float(hit.min()))


def test_near_its_own_drum_it_says_why():
    """(found by the independent tester: a crash)"""
    with pytest.raises(R.CannotReach, match="drum|legs|truck"):
        R.reach(R.Site(24, "roll", "slide"), (-5.82, -1.69, 2.17))


@pytest.mark.parametrize("size,fold", [(24, "roll"), (42, "both"), (60, "z")])
def test_it_never_turns_over_the_side_whose_legs_are_in(size, fold):
    site, a = R.Site(size, fold, out=("front.L", "rear.L")), PA.arm(size, fold)
    done = 0
    for turn in (-179, 179, 177, 174, -174, -90, 3):
        t = math.radians(turn)
        far = .7 * a.reach
        point = (-far * math.cos(t) - R.HOSE_Y * math.sin(t) * -1, -far * math.sin(t) + R.HOSE_Y * math.cos(t), 2.0)
        try:
            p = R.reach(site, point)
        except R.CannotReach as e:
            assert "side" in str(e), e
            continue
        assert math.dist(R.hose_end(site, p), point) < .005
        poses = [q for _w, part in R.unfold(site, p) for q in part]
        assert all(-math.sin(math.radians(q.turn)) >= -R.SMALL_SIDE - 1e-6 for q in poses), turn             # never to the right
        done += 1
    assert done >= 4


@pytest.mark.parametrize("size,pose", [(36, "legs"), (60, "legs"), (42, "unfold"), (60, "work")])
def test_the_lid_opens_only_where_the_arm_leaves_it_room(size, pose):
    st = CP.of(F.FRAME.layout(truck(size, pose=pose)).body_values())
    lid = next(p for p in parts(truck(size, pose=pose)) if p.name == "HOPPER LID")
    up = np.ptp(lid.V[:, 2]) > .6
    assert up == (pose != "legs" and not R.clear(replace(st.site, lid=True), st.pose))
    assert pose != "work" or up


def test_sentences_at_the_limit():
    site = R.Site(42, "both")
    for z, y in ((1.0, -37.6), (1.0, -1e30), (-1.0, -20.0)):
        with pytest.raises(R.CannotReach) as e:
            R.reach(site, (0.0, y, z))
        said = str(e.value)
        assert len(said) < 140 and "inf" not in said
        got = [float(c) for c in re.findall(r"[\d.]+(?= m)", said)]
        assert len(got) < 2 or got[0] > got[1], said
    assert R.reach(site, (0.0, -20.0, -1e-9))


@pytest.mark.parametrize("size,own", [(42, {}), (42, {"legs": "curve"}), (24, {"drum": "yes"})])
def test_a_leg_moved_by_its_numbers_stands_where_it_is_drawn(size, own):
    """Every part of a leg, moved from the road by its hinges one on the other (as the app does), comes where "legs out" draws it."""
    road, out = (F.make(truck(size, pose=p, **own), "near") for p in ("road", "legs"))

    def move(node, V):
        h = road.doors.get(node)
        if h is None:
            return V
        if h.how == "slide":
            V = V + np.array(h.far)
        else:
            assert h.how == "z"
            c, s = math.cos(math.radians(h.far)), math.sin(math.radians(h.far))
            V = (V - h.pivot) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]]) + h.pivot
        return move(h.on, V) if h.on else V
    nodes = sorted({p.node for p in road.parts if p.node.startswith("outrigger")})
    assert any("jack" in n for n in nodes)
    for n in nodes:
        a, b = (np.concatenate([p.V for p in m.parts if p.node == n and p.name != "TIMBER"]) for m in (road, out))
        a = move(n, a)
        assert np.abs(a.min(0) - b.min(0)).max() < .01 and np.abs(a.max(0) - b.max(0)).max() < .01, (n, a.min(0) - b.min(0), a.max(0) - b.max(0))


def test_the_hose_does_not_jump_over_a_wall_between_two_steps():
    """60 m: the hose's end moves 1.5 m in a step of 3 degrees; a wall is 35 cm thick (found by the independent tester)."""
    st = R.Site(60, "both", "swing", out=("front.L", "rear.L"), wall=(6.703976910442286, 11.938787108230619, -64.6170455221597), roof=(16.64611448863834, 4.398397347791697, -69.49582947081757), hose=2.0, frame_z=1.06)
    a, b = R.Pose(-55.2, (94.6, 175.8, 99.8, 179.4, 66.9, 213.3), 2.0), R.Pose(-55.2, (94.7, 175.8, 97.6, 179.5, 64.0, 214.2), 2.0)
    assert R.clear(st, a) == R.clear(st, b) == "" and not R._good(st, [a, b]) and not R._good(st, [b], a)
    st, seen = R.Site(60, "roll", "swing", wall=(11.5, 6.4, 90.0), hose=3.0), 0
    at = R.Pose(0.0, (0.0,) * st.arm.n, 0.0)
    for _word, part in R.unfold(st, R.reach(st, (0.0, -27.0, 1.3))):
        for p in part:                                                          # ten places between every two
            u, v = np.array([at.turn, *at.q]), np.array([p.turn, *p.q])
            for t in np.linspace(0, 1, 11)[1:-1]:
                w = u + (v - u) * t
                assert R.clear(st, R.Pose(float(w[0]), tuple(float(c) for c in w[1:]), p.hose)) == ""
                seen += 1
            at = p
    assert seen > 1000
