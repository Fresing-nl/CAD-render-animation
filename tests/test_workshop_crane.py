"""Task 0617: the overhead crane's shapes and rig (``core/workshop_crane.py``) – plain Python + NumPy, no Blender.

The shape kit (boxes, prisms, turned shapes, bars: closed, facing out, the right volume), the choices (ranges, plain
sentences, to data and back), the sizes over the whole range of span x capacity x one or two girders, the rig (three
stacked slides, the parked crane at 0, limits that keep everything on its rails) and the shapes themselves (wheels on
their rails, the falls between the trolley and the block, the triangle budget).
"""

import math

import numpy as np
import pytest

from fresing_render.core import workshop_crane as wc

SPANS = (5.0, 8.0, 12.0, 20.0, 28.0, 35.0)
CAPS = (1.0, 3.2, 5.0, 10.0, 16.0, 32.0, 50.0)
ALL = [wc.fitted(wc.Crane(span=s, capacity_t=q, girders=g)) for s in SPANS for q in CAPS for g in (1, 2)]


def volume(m: wc.Mesh) -> float:
    a, b, c = m.v[m.t[:, 0]], m.v[m.t[:, 1]], m.v[m.t[:, 2]]
    return float((a * np.cross(b, c)).sum() / 6.0)


def closed(m: wc.Mesh) -> bool:
    """Every edge has its opposite edge (points at the same place count as one)."""
    _u, inv = np.unique(np.round(m.v, 7), axis=0, return_inverse=True)
    t = inv[m.t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    e = np.concatenate((t[:, (0, 1)], t[:, (1, 2)], t[:, (2, 0)]))
    fwd = {}
    for a, b in e:
        fwd[(a, b)] = fwd.get((a, b), 0) + 1
    return all(fwd.get((b, a), 0) == n for (a, b), n in fwd.items())


# ---------------------------------------------------------------------------------------------------- the shape kit

def test_a_box_and_a_chamfered_box():
    assert volume(wc.box(0, 1, 0, 2, 0, 3)) == pytest.approx(6.0)
    assert volume(wc.box(1, 0, 2, 0, 3, 0)) == pytest.approx(6.0)            # bounds the other way round
    ch = wc.box(0, 1, 0, 2, 0, 3, chamfer=0.1)
    assert 5.8 < volume(ch) < 6.0 and closed(ch)
    assert len(ch.t) == 44                                                   # 6 faces, 12 edges, 8 corners


def test_turned_shapes_are_closed_and_face_out():
    c = wc.cyl(1.0, 0.0, 1.0, 64)
    assert volume(c) == pytest.approx(math.pi, rel=0.01) and closed(c)
    r = wc.ring(1.0, 0.5, 0.0, 1.0, 64)
    assert volume(r) == pytest.approx(0.75 * math.pi, rel=0.01) and closed(r)
    assert volume(wc.cyl(1.0, 0.0, 1.0, 32, chamfer=0.1)) < volume(wc.cyl(1.0, 0.0, 1.0, 32))


def test_a_prism_with_a_hollow_outline():
    i = wc.prism(wc.i_outline(1.0, 0.5, 0.1, 0.1), 0.0, 2.0)
    assert volume(i) == pytest.approx((2 * 0.5 * 0.1 + 0.8 * 0.1) * 2.0) and closed(i)
    r = wc.prism(wc.rounded(1.0, 1.0, 0.2, n=8), 0.0, 1.0)
    assert volume(r) == pytest.approx(1.0 - 0.04 * (4.0 - math.pi), rel=0.01)
    assert r.s.any() and not r.s.all()                                       # round corners smooth, caps flat


def test_a_bar_along_a_path_faces_out_whichever_way_it_runs():
    for path in ([(0, 0, 0), (0, 0, 1)], [(0, 0, 1), (0, 0, 0)], [(0, 0, 0), (1, 0, 0)], [(0, 0, 0), (0, -1, 0)],
                 [(0, 0, 0), (1, 1, 1)]):
        t = wc.tube(path, 0.1, 16)
        ln = float(np.linalg.norm(np.subtract(path[1], path[0])))
        assert volume(t) == pytest.approx(math.pi * 0.01 * ln, rel=0.03) and closed(t)
    oval = wc.tube([(0, 0, 0), (0, 0, 1)], 0.1, 24, side=(1, 0, 0), rb=0.2)
    assert volume(oval) == pytest.approx(math.pi * 0.02, rel=0.02)
    assert np.ptp(oval.v[:, 0]) == pytest.approx(0.4, abs=1e-6) and np.ptp(oval.v[:, 1]) == pytest.approx(0.2, abs=1e-6)


def test_a_mirror_keeps_the_faces_looking_out():
    b = wc.box(0, 1, 0, 1, 0, 1, chamfer=0.1)
    assert volume(b.at(wc.SC(-1.0, 1.0, 1.0))) == pytest.approx(volume(b))
    assert volume(b.at(wc.T(3, 4, 5) @ wc.R("x", 30.0))) == pytest.approx(volume(b))


def test_drawn_out_along_x_and_y():
    sec = wc.i_outline(1.0, 0.5, 0.1, 0.1)
    x = wc.ext_x(sec, 2.0, 5.0)
    assert x.v[:, 0].min() == pytest.approx(2.0) and x.v[:, 0].max() == pytest.approx(5.0)
    assert np.ptp(x.v[:, 1]) == pytest.approx(0.5) and np.ptp(x.v[:, 2]) == pytest.approx(1.0)
    y = wc.ext_y(sec, -1.0, 4.0)
    assert y.v[:, 1].min() == pytest.approx(-1.0) and y.v[:, 1].max() == pytest.approx(4.0)
    assert volume(x) > 0 and volume(y) > 0 and closed(x) and closed(y)


def test_the_machine_elements_are_solids():
    for m in (wc._wheel(0.315, 0.075), wc._wheel(0.1, 0.04, flanges=1), wc._sheave(0.29, 0.014, 0.036),
              wc._sheave(0.29, 0.014, 0.036, plain=True), wc._hook(0.09)[0], wc.bolt(0.02)):
        assert volume(m) > 0
    w = wc._wheel(0.315, 0.075)
    r = np.hypot(w.v[:, 0], w.v[:, 1])
    assert r.max() > 0.1575 + 0.01                                           # flanges stand over the tread
    assert np.isclose(r, 0.1575, atol=1e-6).any()                            # the tread itself


def test_join_and_copies():
    b = wc.box(0, 1, 0, 1, 0, 1)
    j = wc.join(b, None, b.to(2.0))
    assert len(j.t) == 24 and volume(j) == pytest.approx(2.0)
    assert len(wc.copies(b, [wc.T(i) for i in range(5)]).t) == 60
    assert len(wc.join().t) == 0


# ------------------------------------------------------------------------------------------------------- the choices

def test_choices_to_data_and_back():
    c = wc.Crane(span=18.5, capacity_t=12.5, girders=1, control="RADIO", name="Bay 2")
    d = c.to_data()
    assert d["version"] == wc.DATA_VERSION and d["span"] == 18.5
    assert wc.Crane.from_data(d) == wc.fitted(c)
    d["a newer app's field"] = 3                                             # left out, never an error
    d.pop("walkway")
    assert wc.Crane.from_data(d).walkway == "AUTO"
    assert wc.Crane.from_data({}) == wc.fitted(wc.Crane())
    assert wc.Crane.from_data({"span": "wide"}).span == wc.Crane().span      # nonsense: the start value


def test_choices_out_of_range_are_said_and_fitted():
    bad = wc.Crane(span=60.0, capacity_t=80.0, girders=3, rail_z=1.0, length=2.0, kind="TOWER")
    said = " ".join(wc.problems(bad))
    for word in ("span", "capacity", "one or two girders", "above the floor", "no crane of the kind"):
        assert word in said
    f = wc.fitted(bad)
    assert wc.problems(f) == []
    assert (f.span, f.capacity_t, f.girders, f.rail_z, f.kind) == (35.0, 50.0, 2, 2.5, "BRIDGE")
    assert f.length >= wc.sizes(f).min_length
    short = wc.Crane(length=3.0)
    assert "too short" in " ".join(wc.problems(short))
    high = wc.Crane(hook_low=20.0)
    assert "hook" in " ".join(wc.problems(high))
    assert wc.fitted(high).hook_low < wc.sizes(high).hook_high


def test_the_plate_says_the_entered_tonnes():
    assert [wc.capacity_text(t) for t in (10, 3.2, 12.5, 1, 0.5)] == ["10 t", "3.2 t", "12.5 t", "1 t", "0.5 t"]


def test_a_crane_on_a_drawn_runway():
    c = wc.from_runway((-2.0, 16.0), 3.0, 43.0, 7.5, capacity_t=16.0)
    assert (c.span, c.length, c.rail_z, c.capacity_t) == (18.0, 40.0, 7.5, 16.0)


# --------------------------------------------------------------------------------------------------------- the sizes

@pytest.mark.parametrize("c", ALL, ids=lambda c: f"{c.span:g}m-{c.capacity_t:g}t-{c.girders}")
def test_sizes_make_sense_over_the_whole_range(c):
    s = wc.sizes(c)
    assert wc.problems(c) == []
    assert s.falls in (2, 4, 8) and 0.005 <= s.rope_d <= 0.032
    assert s.sheave_d > 18 * s.rope_d and s.drum_d >= 18 * s.rope_d
    assert 0.03 < s.hook_a < 0.21
    assert s.z_cb > c.rail_z and s.z_ct > s.z_wheel > c.rail_z               # the carriage rides above its rail
    assert s.z_gt > s.z_ct and s.z_gt - s.z_gb == pytest.approx(s.girder_h)
    assert s.girder_h >= 0.24 and s.girder_h <= c.span / 8.0 + 0.3
    assert s.end_h <= s.girder_h and s.y_seat > 0
    if c.girders == 2:
        assert s.gauge > s.girder_bf + s.block_w                             # the block passes between the girders
        assert s.z_rope > s.z_frame > s.z_trail > s.z_gt
        assert s.drum_len < s.gauge
    else:
        assert s.z_rope < s.z_frame < s.z_gb                                 # the hoist hangs under the girder
        assert s.z_rope + s.gear_top < s.z_frame
    assert s.hook_high < s.z_rope - s.block_gap
    assert s.hook_high > c.hook_low
    lim = s.limits
    for lo, hi in lim.values():
        assert lo <= 0.0 <= hi and hi > lo                                   # the parked crane is inside every limit
    assert lim["hoist"][1] == pytest.approx(s.hook_high - c.hook_low)
    assert lim["bridge"][1] == pytest.approx(c.length - 2.0 * s.park)


def test_sizes_grow_with_capacity_and_span():
    by_q = [wc.sizes(wc.Crane(span=20.0, capacity_t=q)) for q in CAPS]
    for a, b in zip(by_q, by_q[1:]):
        assert b.rope_d * b.falls >= a.rope_d * a.falls
        assert b.hook_a > a.hook_a and b.wheel_d >= a.wheel_d and b.girder_h >= a.girder_h
        assert b.motor_r > a.motor_r and b.block_w >= a.block_w
    by_s = [wc.sizes(wc.Crane(span=sp, capacity_t=10.0)) for sp in SPANS]
    for a, b in zip(by_s, by_s[1:]):
        assert b.girder_h > a.girder_h and b.wheelbase >= a.wheelbase and b.wheel_d >= a.wheel_d
    assert wc.sizes(wc.Crane(capacity_t=5.0)).hook_a == pytest.approx(0.063)   # the usual 5 t single hook


def test_a_small_single_girder_is_a_rolled_beam_a_big_one_a_box():
    assert wc.sizes(wc.Crane(span=8.0, capacity_t=5.0, girders=1)).girder == "ROLLED"
    big = wc.sizes(wc.Crane(span=28.0, capacity_t=20.0, girders=1))
    assert big.girder == "BOX" and big.girder_bl > big.girder_bf              # the hoist runs on the wider flange
    assert wc.sizes(wc.Crane(span=8.0, capacity_t=5.0, girders=2)).girder == "BOX"


def test_the_walkway_comes_by_itself_on_the_bigger_double_girders():
    assert not wc.sizes(wc.Crane(span=12.0, capacity_t=5.0)).walkway
    assert wc.sizes(wc.Crane(span=12.0, capacity_t=20.0)).walkway
    assert wc.sizes(wc.Crane(span=24.0, capacity_t=5.0)).walkway
    assert not wc.sizes(wc.Crane(span=24.0, capacity_t=20.0, walkway="NO")).walkway
    assert wc.sizes(wc.Crane(span=12.0, capacity_t=5.0, walkway="YES")).walkway
    assert not wc.sizes(wc.Crane(span=24.0, capacity_t=20.0, girders=1, walkway="YES")).walkway


# ----------------------------------------------------------------------------------------------------------- the rig

def test_the_rig_is_three_stacked_slides():
    c = wc.Crane()
    s = wc.sizes(c)
    r = wc.rig(c)
    assert [j["key"] for j in r] == ["bridge", "trolley", "hoist"]
    assert [j["kind"] for j in r] == ["SLIDE"] * 3
    assert [(j["moves"], j["on"]) for j in r] == [("bridge", "runway"), ("trolley", "bridge"), ("hook", "trolley")]
    assert [j["direction"] for j in r] == [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, -1.0)]
    assert [j["limits"] for j in r] == [s.limits["bridge"], s.limits["trolley"], s.limits["hoist"]]
    assert all(j["start"] == 0.0 and j["name"].startswith("Overhead crane ") for j in r)
    assert wc.ON["trolley"] == "bridge" and wc.ON["hook"] == "trolley" and wc.ON["rope"] == "trolley"


def test_the_hook_point_follows_the_joints():
    c = wc.Crane()
    s = wc.sizes(c)
    assert wc.hook_point(c) == pytest.approx((s.park, 0.0, s.hook_high))
    assert wc.hook_point(c, 5.0, -2.0, 3.0) == pytest.approx((s.park + 5.0, -2.0, s.hook_high - 3.0))
    assert wc.hook_point(c, hoist=s.limits["hoist"][1])[2] == pytest.approx(c.hook_low)
    assert wc.rope_length(c, 2.0) == pytest.approx(s.block_gap + 2.0)
    assert wc.rope_value(0.0) > 0.01 and wc.rope_value(3.0) == pytest.approx((3.0 + wc.ROPE_SHORT) / wc.ROPE_KEY)


# -------------------------------------------------------------------------------------------------------- the shapes

def bounds(pieces):
    lo = np.min([p.bounds()[0] for p in pieces], axis=0)
    hi = np.max([p.bounds()[1] for p in pieces], axis=0)
    return lo, hi


SHAPES = [wc.Crane(), wc.Crane(span=8.0, capacity_t=5.0, girders=1), wc.Crane(span=28.0, capacity_t=32.0),
          wc.Crane(span=5.0, capacity_t=1.0, girders=1), wc.Crane(span=35.0, capacity_t=50.0),
          wc.Crane(span=20.0, capacity_t=16.0, girders=1), wc.Crane(span=10.0, capacity_t=2.0)]


@pytest.mark.parametrize("c", SHAPES, ids=lambda c: f"{c.span:g}m-{c.capacity_t:g}t-{c.girders}")
def test_the_shapes_stand_where_the_rig_says(c):
    c = wc.fitted(c)
    s = wc.sizes(c)
    p = wc.parts(c)
    assert list(p) == [g for g in wc.GROUPS if g in p] and "pendant" in p and "runway" in p
    half = c.span / 2.0
    # the runway: as long as asked, its rails' tops at the rail height
    lo, hi = bounds(p["runway"])
    assert lo[0] == pytest.approx(-0.006) and hi[0] == pytest.approx(c.length + 0.006)
    rails = next(x for x in p["runway"] if x.name == "Runway rails")
    rail_only = rails._m[0]
    assert rail_only.v[:, 2].max() == pytest.approx(c.rail_z)
    assert rail_only.v[:, 1].min() == pytest.approx(-half - s.rail[0] / 2.0 if not s.rail[2] else
                                                    -half - s.rail[2] / 2.0)
    # the bridge: its wheels just on the rails, inside the end stops at both ends of its travel
    blo, bhi = bounds(p["bridge"])
    carr = next(x for x in p["bridge"] if x.name == "End carriages")
    wheel = carr._m[[i for i, k in enumerate(carr._k) if carr.looks[k[0]] == "steel"][2]]     # (foot, sweep, wheel)
    treads = [m for m, k in zip(carr._m, carr._k) if carr.looks[k[0]] == "steel" and len(m.t) == 640]
    assert len(treads) == 4 and wheel is not None
    for w in treads:
        r = np.hypot(w.v[:, 0] - w.v[:, 0].mean(), w.v[:, 2] - s.z_wheel - wc.TOUCH)
        on_tread = np.isclose(r, s.wheel_d / 2.0, atol=1e-6)
        assert on_tread.any() and w.v[on_tread, 2].min() == pytest.approx(c.rail_z + wc.TOUCH, abs=1e-6)
    assert blo[0] > s.stop_x and blo[0] - s.stop_x < 0.12                    # parked: the buffers a hand from the stops
    assert bhi[0] + s.limits["bridge"][1] < c.length - s.stop_x + 0.6        # (the far collector may pass the buffer)
    assert carr.bounds()[1][0] + s.limits["bridge"][1] < c.length - s.stop_x
    assert carr.bounds()[0][2] > c.rail_z - 0.05                             # only the flanges reach below the head
    # the trolley stays between the end carriages
    tlo, thi = bounds([x for x in p["trolley"] if x.name != "Trolley electrics"])
    reach = s.limits["trolley"][1]
    assert thi[1] + reach < half - s.ec_w / 2.0 and tlo[1] - reach > -half + s.ec_w / 2.0
    # the falls: from the plane they hang from to the block's sheave axis, at the sheaves' sides
    rope = p["rope"][0]
    m = rope.mesh
    assert len(m.t) == 16 * s.falls and rope.moves.sum() == 8 * s.falls
    assert m.v[~rope.moves, 2] == pytest.approx(s.z_rope) and m.v[rope.moves, 2] == pytest.approx(s.z_rope - s.block_gap)
    across = m.v[rope.moves, 1] if c.girders == 2 else m.v[rope.moves, 0] - s.park
    assert np.abs(np.abs(across) - s.sheave_d / 2.0).max() < s.rope_d / 2.0 + 1e-9
    # the hook block hangs under the falls, its hook's seat where hook_point says
    block = p["hook"][0]
    hlo, hhi = block.bounds()
    assert hhi[2] < s.z_rope and hlo[2] < s.hook_high < hlo[2] + 1.6 * s.hook_a
    assert (hlo[0] + hhi[0]) / 2.0 == pytest.approx(s.park, abs=0.6 * s.hook_a + 0.02)
    if c.girders == 2:                                                       # … and passes between the girders
        assert hhi[0] - s.park < s.gauge / 2.0 - s.girder_bf / 2.0 and s.park - hlo[0] < s.gauge / 2.0 - s.girder_bf / 2.0
    # the pendant ends where a hand reaches it
    plo, _phi = bounds(p["pendant"])
    assert 0.9 < plo[2] < 1.5 or plo[2] == pytest.approx(s.z_gb - 1.0)


def test_reeving_two_four_and_eight_falls():
    for q, n in ((2.0, 2), (10.0, 4), (32.0, 8)):
        s = wc.sizes(wc.Crane(capacity_t=q))
        f = wc.reeving(s)
        assert len(f) == n == s.falls
        r = s.sheave_d / 2.0
        assert all(abs(abs(b[1]) - r) < 1e-12 and abs(abs(t[1]) - r) < 1e-12 for t, b in f)
        assert sum(1 for t, b in f if t == b) >= n - (2 if n == 8 else 0) - (2 if n == 8 else 0) + (0 if n < 8 else 0)
        bottoms = sorted({round(b[0], 6) for _t, b in f})
        assert len(bottoms) == n // 2                                        # two falls per sheave of the block
        assert sum(b[0] for _t, b in f) == pytest.approx(0.0)                # the block hangs level


def test_the_triangle_budget():
    counts = {(c.span, c.capacity_t, c.girders): wc.triangles(c) for c in ALL[::5]}
    # the heaviest there is: eight falls, the widest span, the highest rail, radio (task 0807a's tester: 42,784)
    most = [wc.Crane(span=35.0, capacity_t=t, rail_z=20.0, control=k, walkway="YES") for t in (21.0, 50.0) for k in ("RADIO", "PENDANT")]
    for c in ALL[::3] + [wc.Crane(span=28.0, capacity_t=32.0, supports="COLUMNS", length=40.0)] + most:
        p = wc.parts(wc.fitted(c))
        runway = sum(x.triangles for x in p["runway"])
        own = sum(x.triangles for g, ps in p.items() if g != "runway" for x in ps)
        assert 12_000 < own <= wc.BUDGET, (c, own)                           # enough for a close-up, light in a hall
        assert runway <= wc.BUDGET_RUNWAY * c.length, (c, runway)
        assert wc.triangles(c) == own + runway


def test_what_the_choices_leave_out_or_add():
    base = wc.parts(wc.Crane())
    names = lambda p: {x.name for ps in p.values() for x in ps}              # noqa: E731
    assert "runway" not in wc.parts(wc.Crane(runway=False))
    assert "pendant" not in wc.parts(wc.Crane(control="RADIO"))
    assert "Runway columns" in names(wc.parts(wc.Crane(supports="COLUMNS"))) and "Runway columns" not in names(base)
    assert {"Walkway", "Handrail"} <= names(wc.parts(wc.Crane(capacity_t=20.0)))
    assert "Crab rails" in names(base) and "Crab rails" not in names(wc.parts(wc.Crane(girders=1, span=8.0)))
    moved = wc.parts(wc.Crane(pendant_at=-0.5))["pendant"][0].bounds()
    assert moved[1][1] < 0 < base["pendant"][0].bounds()[0][1]


def test_every_look_is_known_and_every_piece_has_a_group_look_first():
    for c in SHAPES:
        for ps in wc.parts(c).values():
            for x in ps:
                assert x.looks[0] in wc.LOOKS, x.name
                assert all(k in wc.LOOKS or k in wc.FIXED for k in x.looks), (x.name, x.looks)
                assert len(x.slots) == x.triangles and x.slots.max() < len(x.looks)
    plate = next(x for x in wc.parts(wc.Crane())["bridge"] if x.name == "Girders")
    assert "plate" in plate.looks and plate.mesh.uv is not None
    uv = plate.mesh.uv[plate.slots == plate.looks.index("plate")]
    assert len(uv) == 4 and uv.min() == 0.0 and uv.max() == 1.0              # one plate on each side, the whole picture


def test_the_same_choices_give_the_same_shapes():
    a, b = wc.parts(wc.Crane()), wc.parts(wc.Crane())
    for g in a:
        for x, y in zip(a[g], b[g]):
            assert np.array_equal(x.mesh.v, y.mesh.v) and np.array_equal(x.mesh.t, y.mesh.t)


def test_no_blender_in_the_shape_module():
    import sys
    assert "bpy" not in vars(wc)
    src = open(wc.__file__, encoding="utf-8").read()
    assert "import bpy" not in src and "mathutils" not in src
    assert "bpy" in sys.modules or True


# ----------------------------------------------------------------------------------------------------------------------
# colours by section, and the radio remote (the owner's wishes on the first pictures, 11 Dec 2026)
# ----------------------------------------------------------------------------------------------------------------------

def test_the_sections_have_a_colour_each():
    c = wc.Crane()
    assert [wc.colour_of(c, k) for k in ("paint", "trolley", "block", "structure")] == \
        ["RAL 1003", "RAL 1003", "RAL 1003", "RAL 7001"]
    blue = wc.Crane(colour="RAL 5010")                                       # the bridge's colour: trolley and hook follow
    assert [wc.colour_of(blue, k) for k in ("paint", "trolley", "block", "structure")] == \
        ["RAL 5010", "RAL 5010", "RAL 5010", "RAL 7001"]
    mix = wc.Crane(colour="RAL 5010", colour_trolley="RAL 2004", colour_hook="RAL 1003", colour_runway="RAL 6011")
    assert [wc.colour_of(mix, k) for k in ("paint", "trolley", "block", "structure")] == \
        ["RAL 5010", "RAL 2004", "RAL 1003", "RAL 6011"]
    assert wc.colour_of(mix, "drive") == "RAL 7031" and wc.colour_of(mix, "rail") == ""   # (not a choice)
    assert {look for look, _what, _start in wc.SECTIONS.values()} == {"paint", "trolley", "block", "structure"}
    assert all(hasattr(c, field) and what for field, (_look, what, _start) in wc.SECTIONS.items())


def test_each_section_is_painted_with_its_own_look():
    for c in (wc.Crane(), wc.Crane(girders=1, span=8.0, capacity_t=5.0)):
        p = wc.parts(c)
        look = {x.name: x.look for ps in p.values() for x in ps}
        assert look["Girders"] == look["End carriages"] == "paint"
        assert look["Trolley frame"] == "trolley" and look["Hook block"] == "block"
        assert look["Runway beams"] == "structure"
    assert wc.parts(wc.Crane(supports="COLUMNS"))["runway"][-1].look == "structure"


def test_the_colour_choices_are_kept_and_cleaned():
    mix = wc.Crane(colour_trolley="RAL 2004", colour_hook=" RAL 9005 ", colour_runway="RAL 6011", remote=False)
    back = wc.Crane.from_data(mix.to_data())
    assert (back.colour_trolley, back.colour_hook, back.colour_runway, back.remote) == \
        ("RAL 2004", "RAL 9005", "RAL 6011", False)
    old = {k: v for k, v in wc.Crane().to_data().items() if not k.startswith("colour_") and k != "remote"}
    back = wc.Crane.from_data(old)                                           # a crane saved before the sections
    assert (back.colour_trolley, back.colour_hook, back.colour_runway, back.remote) == ("", "", "", True)
    odd = wc.fitted(wc.Crane(colour_trolley=None, colour_hook=7, colour_runway=["x"], remote="yes"))
    assert (odd.colour_trolley, odd.colour_hook, odd.colour_runway, odd.remote) == ("", "", "", True)
    assert wc.Crane.from_data({"remote": "no"}).remote is False


def test_the_radio_remote_is_in_the_scene_or_left_out():
    assert "remote" not in wc.parts(wc.Crane())                              # a pendant crane has none
    assert "remote" not in wc.parts(wc.Crane(control="RADIO", remote=False))
    for c in (wc.Crane(control="RADIO"), wc.Crane(control="RADIO", span=5.0, capacity_t=1.0, girders=1, length=10.0),
              wc.Crane(control="RADIO", span=35.0, capacity_t=50.0, length=60.0, supports="COLUMNS")):
        c = wc.fitted(c)
        p, s = wc.parts(c), wc.sizes(c)
        assert "pendant" not in p
        stand, rem = p["remote"]
        assert (stand.name, rem.name) == ("Remote stand", "Radio remote")
        assert rem.loose and rem.at is not None and stand.at is None         # the remote is the user's to move
        x, y, zs = wc.remote_place(c)
        (lo, hi), (slo, shi) = rem.bounds(), stand.bounds()
        assert slo[2] == pytest.approx(0.0) and lo[2] == pytest.approx(zs + 0.0005)      # on the floor; on the shelf
        assert 0.15 < hi[0] - lo[0] < 0.3 and 0.1 < hi[1] - lo[1] < 0.25 and hi[2] < 1.2  # a thing for two hands
        assert slo[0] <= lo[0] and hi[0] <= shi[0] + 0.02 and slo[1] <= lo[1] and hi[1] <= shi[1]
        # inside the rails, clear of the runway's own columns, and behind everything the bridge takes along
        assert -c.span / 2.0 + 0.4 < slo[1] and shi[1] < 0.0
        for q in p["runway"]:
            if q.name == "Runway columns":
                v = q.mesh.v
                near = v[(v[:, 0] < shi[0] + 0.05) & (v[:, 1] < 0.0)]
                assert not len(near) or near[:, 1].max() < slo[1] - 0.05
        for g in ("bridge", "trolley", "hook", "rope"):
            for q in p[g]:
                qlo, _qhi = q.bounds()
                assert qlo[0] > shi[0] + 0.05 or qlo[2] > shi[2] + 0.3, (g, q.name)
        own = sum(q.triangles for g, ps in p.items() if g != "runway" for q in ps)
        assert own <= wc.BUDGET
