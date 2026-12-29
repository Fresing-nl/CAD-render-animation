"""The concrete pump (task 0894h) as it is drawn: the arm, legs, lid and logo stand where the numbers of ``test_truck_pump.py`` say; its triangles."""
import math
from dataclasses import replace

import numpy as np
import pytest

pytest.importorskip("bpy")
from fresing_render.core import vehicles as V                                                    # noqa: E402
from fresing_render.core.vehicles import truck_frame as F                                        # noqa: E402
from fresing_render.core.vehicles.modular import Values                                          # noqa: E402
from fresing_render.core.vehicles.bodies import concrete_pump as CP, pump_arm as PA, pump_look as LK, pump_reach as R      # noqa: E402
from test_truck_pump import truck                                                         # noqa: E402

SPLIT_FROM = "test_truck_pump"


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


@pytest.mark.parametrize("size", [24, 42, 60])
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


@pytest.mark.parametrize("size,pose", [(36, "legs"), (60, "legs"), (42, "unfold"), (60, "work")])
def test_the_lid_opens_only_where_the_arm_leaves_it_room(size, pose):
    st = CP.of(F.FRAME.layout(truck(size, pose=pose)).body_values())
    lid = next(p for p in parts(truck(size, pose=pose)) if p.name == "HOPPER LID")
    up = np.ptp(lid.V[:, 2]) > .6
    assert up == (pose != "legs" and not R.clear(replace(st.site, lid=True), st.pose))
    assert pose != "work" or up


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


@pytest.mark.parametrize("own", [{}, {"legs": "curve"}, {"size": "24", "drum": "yes"}])
def test_in_parts_nothing_of_a_leg_is_missing_from_far_off(own):
    """On the road the beams and feet are hidden in the legs; moved out by their numbers they must be there at every distance."""
    size = int(own.get("size", 42))
    road, out = ({(p.name, p.node) for p in F.make(truck(size, pose=p, **{k: v for k, v in own.items() if k != "size"}), "light", True).parts
                  if p.node.startswith("outrigger") and p.name != "TIMBER"} for p in ("road", "legs"))
    assert road == out and any(n == "LEG BEAM" for n, _ in road) and any(n == "JACK LEG" for n, _ in road)


@pytest.mark.parametrize("level", ["near", "light"])
def test_the_hose_hangs_on_the_pipe_at_every_distance(level):
    ps = [p.V for p in parts(truck(42, pose="work"), level) if p.name in ("HOSE ELBOW", "END HOSE", "CONCRETE PIPE") and p.node in ("end_hose", "boom_5")]
    assert len(ps) == (3 if level == "near" else 2)
    ps.sort(key=lambda V: -V[:, 2].max())
    for a, b in zip(ps, ps[1:]):
        assert np.linalg.norm(a[:, None] - b[None], axis=2).min() < .12
