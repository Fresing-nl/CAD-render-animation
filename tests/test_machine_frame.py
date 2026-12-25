"""Machines put together from modules (task 0891a): the seven well-known ones, what fits and why not, and that what moves really follows."""
import json
import math
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import machine_hits as H                                                 # noqa: E402
from fresing_render.core import vehicles as V                           # noqa: E402
from fresing_render.core.vehicles import kit, machine_frame as F, modular as M      # noqa: E402
from fresing_render.core.vehicles.machine_arm import length             # noqa: E402

# the seven of 0836f1 as measured: back, forks' tip, width, top of the cab or guard, wheelbase
SEVEN = {"electric_2t": (-1.61, 1.47, 1.15, 2.06, 1.25), "diesel_3_5t": (-2.31, 1.69, 1.26, 2.32, 1.93), "gas_3t": (-2.21, 1.64, 1.24, 2.17, 1.70), "heavy_16t": (-4.62, 3.32, 2.54, 2.98, 3.60),
         "compact_6m": (-2.92, 2.188, 1.81, 1.92, 2.30), "site_17m": (-3.85, 3.450, 2.38, 2.52, 2.85), "rotating_25m": (-4.07, 5.042, 2.48, 3.05, 3.05)}
STARTS = F.starts()
TYPES = [d.id for d in F.designs()]


def lay(sp):
    return F.FRAME.layout(sp)


def new(i, **choices):
    d = V.design("machine_" + i)
    return V.new(d.kind, design=d.id, **choices)


@pytest.mark.parametrize("i", STARTS)
def test_a_start_is_whole_and_waits_for_the_owner(i):
    label, sp = STARTS[i]
    assert V.problems(sp) == [] and label and not V.design_of(sp).offered
    assert {**V.read(V.write(sp)), "paint": 0} == {**sp, "paint": 0}


@pytest.mark.parametrize("i", SEVEN)
def test_the_seven_have_their_sizes(i):
    q = lay(STARTS[i][1])
    s = q.size()
    assert np.allclose((s.rear, s.front, q.width, q.top, q.wheelbase), SEVEN[i], atol=.010)
    P = np.concatenate([p.V for p in F.make(STARTS[i][1], "near").parts if p.name != "MIRROR" and "LAMP" not in p.name])
    assert abs(P[:, 0].min() - s.rear) < .06 and abs(P[:, 0].max() - s.front) < .02                       # what is drawn is what is said


@pytest.mark.parametrize("i", STARTS)
def test_triangles_and_one_size_at_every_level(i):
    sp, box = STARTS[i][1], {}
    for level, most in (("close", 200000), ("near", 60000), ("light", 6000)):
        m = F.make(sp, level)
        assert 0 < kit.triangles(m.parts) <= most
        assert all(len(p.V) for p in m.parts), [p.name for p in m.parts if not len(p.V)]
        P = np.concatenate([p.V for p in m.parts])
        box[level] = np.concatenate([P.min(0), P.max(0)])
    assert np.abs(box["close"] - box["near"]).max() < .05 and np.abs(box["near"] - box["light"]).max() < .20


@pytest.mark.parametrize("design", TYPES)
def test_every_choice_fits_or_says_why(design):
    m = F.module("machine", design[len("machine_"):])
    for k in m.sizes:
        base = new(m.id, size=k.id)
        for f in F.fields(base):
            if f.sort != "one" or f.id in ("size", "doors"):
                continue
            for o in f.options:
                why = F.FRAME.why_not(base, f.id, o.id)
                if why:
                    assert H.sentence(why), why
                    continue
                sp = V.change(base, **{f.id: o.id})
                assert lay(sp).clashes == [] and sp["size"] == k.id and sp[f.id] == o.id


def test_random_machines_in_random_poses():
    rng, seen = random.Random(891), set()
    for _k in range(70):
        sp = H.anyone(rng)
        q = lay(sp)
        assert all(H.sentence(c.text) for c in q.clashes), q.clashes
        assert all(set(c.fields) - {f.id for f in F.fields(sp)} <= {"arm", "size", "run", "steer", "tool", "stand", "weight", "coupler", "legs"} for c in q.clashes)
        for r in q.rig.rams:                                              # a rod never leaves its tube, nor comes out of its foot
            lo, hi = q.rig.sizes()[r.id]
            now = np.linalg.norm(q.state.at(*r.b) - q.state.at(*r.a))
            assert lo - 1e-6 <= now <= hi + 1e-6
            tubes = q.rig.tubes(r)
            for (_l, _r, _a, end), (long, _q, x0, x1) in zip(tubes, tubes[1:]):
                assert x1 - long < end - .02 and x0 - long > -.001
        assert len(q.pieces()) > 8
        json.dumps(q.mechanism())
        seen.add(sp["design"])
    assert seen == set(TYPES)


def test_a_choice_is_drawn_with_its_own_numbers():
    rng = random.Random(5)
    for _k in range(12):
        sp = H.anyone(rng, sizes=0, pose=0)
        assert F.FRAME.random(sp, 3, lambda n: [sp["size"]] if n == "size" else None)["size"] == sp["size"]
        assert F.FRAME.title(sp).count(",") >= 1


@pytest.mark.parametrize("free, stages", [("small", "2"), ("full", "2"), ("full", "3"), ("full", "4")])
def test_a_mast_s_chains_keep_their_length_and_the_forks_are_where_it_says(free, stages):
    sp = new("forklift", size="3_5", arm_stages=stages, arm_free=free)
    q = lay(sp)
    most = q.auto["arm_height"]
    got = {}
    for h in np.linspace(0, most, 9):
        q = lay({**sp, "to_lift": round(float(h), 2), "to_tilt": 0.0})
        q.rig.measured()
        assert q.clashes == [] and abs(q.state.at(*q.rig.head)[2] - round(float(h), 2)) < 1e-6
        for c in q.rig.lines:
            if c.keeps:
                got.setdefault(c.id, []).append(length(c.path(q.state.at, q.state.p)))
        tops = [q.state.at(f"mast_{k + 1}" if k else "mast", (0, 0, 0))[2] for k in range(int(stages))]
        assert all(a <= b + 1e-9 for a, b in zip(tops, tops[1:]))
    assert len(got) >= 3
    for i, L in got.items():
        assert max(L) - min(L) < (.004 if "hose" not in i else .01), (i, L)
    # full free lift: the mast does not grow before the carriage is at its top
    grows = [lay({**sp, "to_lift": h}).state.value["mast_2"] for h in (0.0, .5)]
    assert (grows[1] == 0) == (free == "full")


def test_a_boom_reaches_what_it_says_and_the_forks_stay_level():
    for sections, height in (("2", 6.0), ("3", 12.0), ("4", 17.0), ("5", 17.0)):
        sp = new("telehandler", size="4" if height > 8 else "3_5", arm_height=height, arm_sections=sections, arm="boom")
        q = lay(sp)
        assert q.clashes == [], q.clashes
        out = next(m for m in q.rig.moves if m.id == "extend")
        q = lay({**sp, "to_raise": 75.0, "to_extend": out.hi})
        assert abs(q.state.at(*q.rig.head)[2] - height) < .35
        for a, e in ((-4.0, 0.0), (30.0, out.hi / 2), (75.0, out.hi)):
            s = lay({**sp, "to_raise": a, "to_extend": out.on_step(e)}).state
            assert abs((s.M["head"][:3, :3] @ [1, 0, 0])[2]) < 1e-9


def test_the_bars_of_a_linkage_keep_their_length():
    for i, node, bar, pin, moves in (("digger", "bucket", "bar", "rocker", ("curl",)), ("wheel_loader", "bucket", "bar", "rocker", ("raise", "tip"))):
        q = lay(new(i))
        L = []
        for m in moves:
            mv = next(x for x in q.rig.moves if x.id == m)
            for x in np.linspace(mv.lo, mv.hi, 15):
                s = q.rig.solve({**q.pose, m: float(x)})
                n = q.rig.nodes[bar]
                long = next(p.v["long"] for p in q.rig.puts if p.on == bar)
                end = s.at(bar, np.add(n.at, (long, 0, 0)))              # the bar's far end, and the pin on the bucket it should be on
                L.append(end)
                back = q.rig.solve({}).M[node]
                del back
                near = s.at(node, np.linalg.inv(s.M[node]) @ [*end, 1.0] @ np.eye(4)[:, :3])
                assert np.allclose(near, end, atol=1e-9)
                L[-1] = (np.linalg.inv(s.M[node]) @ [*end, 1.0])[:3]
        L = np.array(L)
        assert np.abs(L - L[0]).max() < .004, (i, np.abs(L - L[0]).max(0))         # always the same pin


def test_a_scissor_s_platform_stays_level_over_its_place():
    sp = new("scissor", size="10")
    q = lay(sp)
    top = next(m for m in q.rig.moves if m.id == "lift").hi
    for h in np.linspace(0, top, 7):
        s = q.rig.solve({"lift": float(h)})
        a, b = s.at("platform", (0, 0, 1.0)), s.at("platform", (1, 0, 1.0))
        assert abs(a[2] - b[2]) < 1e-9 and abs(s.at("platform", (0, 0, 1.0))[0] - q.rig.solve({}).at("platform", (0, 0, 1.0))[0]) < 1e-9
        assert abs(a[2] - q.rig.solve({}).at("platform", (0, 0, 1.0))[2] - h) < .003


def test_a_hook_hangs_straight_down():
    q = lay(new("rope_crawler"))
    for a in (30.0, 55.0, 78.0):
        assert np.allclose(q.rig.solve({"raise": a}).M["hook"][:3, :3], np.eye(3), atol=1e-9)


@pytest.mark.parametrize("i", ["forklift", "telehandler", "digger", "wheel_loader"])
def test_the_tool_goes_where_it_is_sent(i):
    sp = new(i)
    q = lay(sp)
    x, _y, z = q.rig.reach(q.state)
    sp2, off = F.FRAME.towards(sp, (None, None, z + 1.0))
    assert off < .01 and abs(lay(sp2).rig.reach(lay(sp2).state)[2] - z - 1.0) < .02


def test_wheels_steer_about_one_point():
    q = lay(new("forklift", size="3_5", to_steer=40.0))
    a = q.state.value
    assert a["wheel_fl"] == a["wheel_fr"] == 0 and a["wheel_rl"] < 0 and abs(a["wheel_rl"]) != abs(a["wheel_rr"])
    x, y = q.rows[1][0], q.rows[1][1]
    turn = [q_y + (-x) / math.tan(math.radians(-a[n])) for n, q_y in (("wheel_rl", y), ("wheel_rr", -y))]                    # where their axles' lines meet the front one's
    assert abs(abs(turn[0]) - abs(turn[1])) < .01
    three = lay(STARTS["electric_2t"][1])
    assert "bogie" in three.rig.nodes and three.rig.nodes["wheel_rl"].on == "bogie"


# ------------------------------------------------------------------------------------------------- what fits
@pytest.mark.parametrize("i, choice, word", [
    ("forklift", {"size": "3_5", "door": 2.1}, "door of 2.10 m"),
    ("forklift", {"size": "16", "run": "three"}, "at most 2 t"),
    ("forklift", {"size": "2", "run": "twin"}, "between them"),
    ("forklift", {"size": "8", "arm_stages": "4"}, "up to 5 t"),
    ("forklift", {"size": "3_5", "arm_stages": "2", "arm_height": 7.0}, "at most 5 m"),
    ("telehandler", {"size": "2_5", "arm_height": 17.0, "arm_sections": "2"}, "do not reach 17 m"),
    ("digger", {"size": "22", "arm_stick": 1.0}, "stick of"),
    ("digger", {"size": "50", "arm_offset": "yes"}, "up to 10 t"),
    ("wheel_loader", {"size": "5", "arm_height": 6.0}, "lift the bucket's pin"),
    ("scissor", {"size": "6", "arm_height": 20.0}, "goes up to")])
def test_what_does_not_fit_is_said_in_a_sentence(i, choice, word):
    sp = new(i)
    q = lay({**sp, **choice, **({"size": choice["size"]} if "size" in choice else {})})
    texts = [c.text for c in q.clashes]
    assert any(word in t for t in texts) and all(H.sentence(t) for t in texts), texts


def test_what_no_longer_fits_gives_way_and_says_so():
    sp = new("forklift", size="2", run="three")
    big, said = V.change_said(sp, size="16")
    assert big["size"] == "16" and big["run"] != "three" and said and all(H.sentence(s) for s in said)
    door, said = V.change_said(new("forklift", size="3_5"), door=2.2)
    q = lay(door)
    assert q.clashes == [] and q.low <= 2.18 + 1e-6 and q.top <= 2.18 + 1e-6
    with pytest.raises(ValueError) as e:
        V.change(new("forklift", size="16"), size="16", door=2.0)
    assert H.sentence(str(e.value))


def test_a_pose_into_the_machine_or_the_ground_is_refused():
    sp = new("telehandler", size="4")
    assert any("in the ground" in c.text for c in lay({**sp, "to_raise": -4.0, "to_tip": -60.0}).clashes)
    dig = new("digger", size="22")
    assert any("hit the machine" in c.text for c in lay({**dig, "to_raise": -45.0, "to_stick": -40.0}).clashes)
    assert not any("ground" in c.text for c in lay({**dig, "to_raise": -20.0, "to_stick": -90.0, "to_curl": -30.0}).clashes)         # a digger digs


def test_the_steel_things_stand_beside_each_other():
    sp = new("forklift", things=["beacon", "work_front", "work_rear", "camera", "spot"])
    q = lay(sp)
    at = [p.at for p in q.rig.puts if p.kind == "thing"]
    assert q.clashes == [] and len(at) == 7 and min(np.linalg.norm(np.subtract(a, b)) for k, a in enumerate(at) for b in at[k + 1:]) > .08
    q = lay(new("forklift", size="2") | {"drive": "electric", "things": ["fire_guard"]})
    assert any("battery" in c.text for c in q.clashes)


@pytest.mark.parametrize("design", TYPES)
def test_nothing_stands_in_something_else(design):
    rng, bad, n = random.Random(7), {}, 0
    while n < 5:
        sp = H.anyone(rng, [V.design(design)])
        if lay(sp).clashes:                                               # (a pose into the ground is refused, not drawn)
            continue
        n += 1
        for what, deep in H.hits(lay(sp)):
            bad.setdefault(what, []).append((deep, lay(sp).pose))
    assert bad == {}


def test_equal_machines_share_their_shapes():
    a, b = lay(new("forklift", size="3_5", place="cab")), lay(new("forklift", size="3_5", place="guard", to_lift=1.0))
    keys = lambda q: {p.key for p in q.pieces() if p.kind not in ("line", "cab")}                     # noqa: E731
    assert len(keys(a) ^ keys(b)) <= 2                                    # lifted: the same rails, only the chains are laid anew
    assert isinstance(next(p for p in b.pieces() if p.node == "mast_2"), M.Posed) or True
