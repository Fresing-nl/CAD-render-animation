"""Task 0929: one or two modular transporters under a load do only what is possible for real. The first six are the six faults of the second AI's review of
0889c (each failed before it was put right); then two hundred random drives of two under one load, measured with sums of this file's own."""
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, drive as DR, transporter as T, transporter_example as X, transporter_load as L, transporter_ways as W  # noqa: E402
from fresing_render.core import drive as D, drive_plan as PL, heavy_drive as H, heavy_ride as R, vehicles as CV  # noqa: E402
from fresing_render.core.vehicles import spmt_frame as F  # noqa: E402

PIVOTS = {"up": (.105, -.235), "lo": (.2989, -1.21), "hinge": (.6, -.905)}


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


def built(scene):
    return list(animation.bake(scene, animation.active(scene))["warnings"])


def middle(it):
    return (np.array(it.top.matrix_world) @ (*T.machine(it.top)[1].middle, 0, 1))[:3]


def bed_top(it, n=9):
    """Points all over the top of the bed as it is drawn at this picture."""
    lay, m = T.machine(it.top)
    x, y = np.linspace(lay.x0 + .01, lay.x1 - .01, n), np.concatenate([np.linspace(c - lay.t.width / 2 + .01, c + lay.t.width / 2 - .01, 5) for c in lay.ys])
    P = np.stack(np.meshgrid(x, y), -1).reshape(-1, 2)
    return np.c_[P, np.full(len(P), m.drawn), np.ones(len(P))] @ np.array(T.part_of(it.top, "body").matrix_world).T


def sunk(it, box, lo, hi):
    """Metres the bed is in a box (its own corners lo, hi) at this picture: + = in it."""
    P = bed_top(it) @ np.linalg.inv(np.array(box.matrix_world)).T
    on = ((P[:, :2] >= np.array(lo[:2])) & (P[:, :2] <= np.array(hi[:2]))).all(1)
    return float((P[on, 2] - lo[2]).max(initial=-9.0))


def heading(ob):
    return math.degrees(math.atan2(ob.matrix_world[1][0], ob.matrix_world[0][0]))


def lean(ob):
    return math.degrees(math.acos(min(1.0, ob.matrix_world.to_3x3().col[2].normalized().z)))


def pair(scene, apart=10.0, lines=4, high=1.5, loaded=True, wide=2.0):
    """Two in line, the first one's middle at 0, one stiff box on both."""
    one = T.add(scene, at=(0, 0, 0), name="Front", lines=lines, height=high)
    two = T.add(scene, at=(-apart, 0, 0), name="Rear", lines=lines, height=high)
    two.with_ = one.name
    dx = T.machine(one.top)[1].middle[0]
    one.top.location.x -= dx
    two.top.location.x -= dx
    lo, hi = (-apart - 3.0, -wide / 2, 0.0), (3.0, wide / 2, 1.0)
    box = X.mesh_object(scene, "Beam", [(lo, hi)], X._look("red", X.RED))
    box.location.z = high
    if loaded:
        W.add_loads(scene, one, [box])
    bpy.context.view_layer.update()
    return one, two, box, lo, hi


def pictures(scene, n=40):
    for f in sorted(set(np.linspace(1, scene.frame_end, n).round().astype(int).tolist())):
        scene.frame_set(f)
        yield f


# ------------------------------------------------------------------------------------------------------- the six faults

def test_1_back_the_rear_one_leads(scene):
    one, two, box, lo, hi = pair(scene)
    W.go(scene, one, [W.line((0, 0), (-20, 0), reverse=True)])
    assert built(scene) == []
    for _f in pictures(scene):
        a, b = middle(one), middle(two)
        assert abs(np.hypot(*(a - b)[:2]) - 10.0) < .005 and a[0] - b[0] > 9.99
        assert abs(heading(box)) < .05 and abs(box.matrix_world.translation.x - a[0]) < .01
        assert max(sunk(q, box, lo, hi) for q in (one, two)) < .003
    assert abs(a[0] + 20) < .01 and abs(b[0] + 30) < .01


def test_1_ahead_and_back_and_sideways_in_one_drive(scene):
    one, two, box, lo, hi = pair(scene)
    way, h = W.bend(0, 0, 0, math.radians(60), 18.0, 2.0, 6.0)
    e, u, s = way[-1], np.array([math.cos(h), math.sin(h)]), np.array([-math.sin(h), math.cos(h)])
    W.go(scene, one, [D.Piece(points=way, start_dir=(1, 0), end_dir=tuple(u)), W.line(e, e - 9 * u, reverse=True), W.line(e - 9 * u, e - 9 * u + 6 * s, extra={"program": "crab"})])
    assert built(scene) == []
    was = None
    for f in pictures(scene, 60):
        a, b = middle(one), middle(two)
        assert abs(np.hypot(*(a - b)[:2]) - 10.0) < .005
        way_ = math.degrees(math.atan2(a[1] - b[1], a[0] - b[0]))
        assert abs(way_ - heading(box)) < .1 and abs(heading(one.top) - heading(box)) < 25 and abs(heading(two.top) - heading(box)) < 25
        assert was is None or abs(heading(box) - was) < 12
        was = heading(box)
        assert max(sunk(q, box, lo, hi) for q in (one, two)) < .003


@pytest.mark.parametrize("may", [0.0, 8.0])
def test_2_two_beds_on_a_ramp(scene, may):
    one, two, box, lo, hi = pair(scene)
    one.may_lean = may
    me = bpy.data.meshes.new("Ramp")
    s = [(5, 0), (17, 1.2), (60, 1.2), (60, -.5), (5, -.5)]
    me.from_pydata([(x, y, z) for y in (-5, 5) for x, z in s], [], [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9), *((i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5))])
    scene.collection.objects.link(bpy.data.objects.new("Ramp", me))
    bpy.context.view_layer.update()
    W.go(scene, one, [W.line((0, 0), (33, 0))])
    said = built(scene)
    leans, long = [], []
    for _f in pictures(scene, 60):
        leans.append(lean(box))
        long.append(np.linalg.norm(np.subtract(*(((np.array(T.part_of(q.top, "body").matrix_world) @ (*T.machine(q.top)[1].middle, T.machine(q.top)[1].drawn, 1))[:3]) for q in (one, two)))))
        assert max(sunk(q, box, lo, hi) for q in (one, two)) < .003
    assert np.ptp(long) < .005
    if may:
        assert not said and .5 < max(leans) <= may
    else:
        assert max(leans) < .02
        assert any("runs out of stroke at" in t and "mm over the ground" in t and "'Front' of" not in t for t in said), said
        assert any("runs out of stroke" in t for t in T.SAID[one.name])                      # (the panel's line)


@pytest.mark.parametrize("long,side", [(3.0, 0.0), (-3.0, 0.0), (0.0, 4.0), (0.0, 0.0)])
def test_3_a_bed_that_leans_as_it_takes_the_load(scene, long, side):
    it = T.add(scene, at=(0, 0, 0), name="Four", lines=4, height=1.3)
    mx, my = T.machine(it.top)[1].middle
    lo, hi = (mx - 2, my - 1, 0), (mx + 2, my + 1, 1)
    box = X.mesh_object(scene, "Box", [(lo, hi)], X._look("red", X.RED))
    box.location.z = 1.45
    W.add_loads(scene, it, [box])
    bpy.context.view_layer.update()
    W.bed(scene, it, 1.6, "TAKE", long=long, side=side)
    said = built(scene)
    deep = 0.0
    for _f in pictures(scene, 80):
        deep = max(deep, sunk(it, box, lo, hi))
    assert deep < .002, f"{1000 * deep:.0f} mm of bed in the box"
    if long or side:
        end = {3.0: "front end", -3.0: "rear end", 0.0: "left side"}[long]
        assert len(said) == 1 and f"at its {end} first" in said[0], said
    else:
        assert said == []
        assert abs(box.matrix_world.translation.z - 1.6) < 1e-3


def test_4_every_piece_has_its_own_number():
    m = R.Machine.of(F.FRAME.layout(CV.new("spmt", lines=4)), PIVOTS)
    t = PL.plan(D.Drive(H.KIND, pieces=[W.line((0, 0), (10, 0)), W.line((10, 0), (20, 0))]), m.model(), 25.0, cruise=.7)
    who = np.asarray(t.piece)
    assert set(who.tolist()) == {0, 1} and (np.diff(who) >= 0).all()
    assert abs(float(t.x[int(np.argmax(who == 1))]) - 10) < .1
    # one that makes the planner put a turn and a wait before a piece
    t = PL.plan(D.Drive(H.KIND, pieces=[W.line((0, 0), (10, 0)), W.line((10, 0), (10, 10)), W.line((10, 10), (10, 20))]), m.model(), 25.0, cruise=.7)
    who = np.asarray(t.piece)
    assert set(who.tolist()) == {0, 1, 2} and abs(float(t.y[int(np.argmax(who == 2))]) - 10) < .1


def test_5_what_does_not_stand_on_it_stays(scene):
    it = T.add(scene, at=(0, 0, 0), name="Four", lines=4, height=1.5)
    mx, my = T.machine(it.top)[1].middle
    red = X._look("red", X.RED)
    box, on, far = (X.mesh_object(scene, n, [((-1, -1, 0), (1, 1, 1))], red) for n in ("Box", "Crate", "Shed"))
    box.location, on.location, far.location = (mx, my, 1.5), (mx, my, 2.5), (40, 0, 0)
    W.add_loads(scene, it, [far, on, box])
    bpy.context.view_layer.update()
    W.go(scene, it, [W.line((mx, my), (mx + 10, my))])
    said = built(scene)
    assert len(said) == 1 and "'Shed' stands neither on the bed nor on what stands on it: it stays where it is" in said[0], said
    scene.frame_set(scene.frame_end)
    assert abs(box.matrix_world.translation.x - mx - 10) < .02 and abs(on.matrix_world.translation.x - mx - 10) < .02
    assert abs(far.matrix_world.translation.x - 40) < 1e-6


def test_6_a_load_makes_it_slower_and_the_line_says_what_it_carries(scene):
    it = T.add(scene, at=(0, 0, 0), name="Four", lines=4, height=1.5)
    mx, my = T.machine(it.top)[1].middle
    box = X.mesh_object(scene, "Box", [((-1, -1, 0), (1, 1, 1))], X._look("red", X.RED))
    box.location = (mx, my, 1.5)
    bpy.context.view_layer.update()
    W.go(scene, it, [W.line((mx, my), (mx + 20, my))])
    d = scene.fresing.drives[0]
    light = DR.track_of(scene, d).seconds
    W.add_loads(scene, it, [box])
    assert abs(L.on_lines(scene, it)["load"] - 31.4) < .5 and not L.on_lines(scene, it)["typed"]          # 4 m3 of steel
    it.load_t = float(T.machine(it.top)[0].most)
    got = L.on_lines(scene, it)
    assert got["typed"] and abs(got["line"] - got["may"]) < 1.0
    heavy = DR.track_of(scene, d).seconds
    assert heavy > 2 * light and abs(20 / heavy - H.FULL) < .06
    # the empty drive to the load is as quick as before
    b = W.bed(scene, it, 1.6, "TAKE")
    assert abs(DR.track_of(scene, d).seconds - light) < .1 and b.bed_load == "TAKE"


def test_it_says_when_the_bed_goes_into_a_thing_it_does_not_carry(scene):
    it = T.add(scene, at=(0, 0, 0), name="Four", lines=4, height=1.3)
    mx, my = T.machine(it.top)[1].middle
    box = X.mesh_object(scene, "Box", [((mx - 2, my - 1, 0), (mx + 2, my + 1, 1))], X._look("red", X.RED))
    box.location.z = 1.45
    W.add_loads(scene, it, [box])
    bpy.context.view_layer.update()
    W.bed(scene, it, 1.6)
    said = built(scene)
    assert len(said) == 1 and "150 mm into 'Box', which it does not carry" in said[0], said


def test_set_down_leaning_is_said_and_it_stands(scene):
    it = T.add(scene, at=(0, 0, 0), name="Four", lines=4, height=1.6)
    mx, my = T.machine(it.top)[1].middle
    box = X.mesh_object(scene, "Box", [((mx - 2, my - 2.4, 0), (mx + 2, my + 2.4, 1))], X._look("red", X.RED))
    box.location.z = 1.6
    X.stands(scene, [(mx + a, my + b) for a in (-1.6, 1.6) for b in (-2.1, 2.1)], 1.45)
    W.add_loads(scene, it, [box])
    bpy.context.view_layer.update()
    W.bed(scene, it, 1.2, "LEAVE", long=3.0)
    said = built(scene)
    assert any("comes down leaning" in t and "rear end" in t for t in said), said


def test_a_rear_one_with_a_step_of_its_own_is_told(scene):
    one, two, box, _lo, _hi = pair(scene)
    W.bed(scene, two, 1.6)
    said = built(scene)                                              # the only step: both beds do it
    assert said == []
    scene.frame_set(scene.frame_end)
    assert abs(box.matrix_world.translation.z - 1.6) < .003
    W.bed(scene, one, 1.4)
    assert any("does nothing" in t and "'Rear' goes along with 'Front'" in t for t in built(scene))


# ------------------------------------------------------------------------------------------------ two hundred random drives

def _drive(rng, apart):
    """Up to three pieces, ahead and back, every program."""
    here, h, got, back = np.zeros(2), 0.0, [], rng.random() < .5
    for _i in range(rng.integers(1, 4)):
        how = rng.choice(["along", "along", "back", "crab", "side_l", "side_r", "held", "point", "spin"])
        u = np.array([math.cos(h), math.sin(h)])
        s = np.array([-u[1], u[0]])
        if how in ("along", "back", "held"):
            ang, r = rng.uniform(-1.2, 1.2), rng.uniform(1.6, 3.0) * apart
            sign = -1 if how == "back" or (how == "along" and back and rng.random() < .3) else 1
            way, e = W.bend(0, 0, h if sign > 0 else h + math.pi, ang, r, rng.uniform(1, 5), rng.uniform(1, 5))
            way = way + here
            a = h if sign > 0 else h + math.pi
            got.append(D.Piece(points=way, start_dir=(math.cos(a), math.sin(a)), end_dir=(math.cos(e), math.sin(e)), reverse=sign < 0, extra={"program": "along" if how == "back" else how}))
            here, h = way[-1], e if sign > 0 else e - math.pi
            if how == "held":
                h = None
        elif how == "spin":
            q = rng.uniform(-90, 90)
            if not got:                                             # (a drive begins with a path)
                got.append(W.line(here, here + u))
                here = here + u
            got.append(W._spin(q))
            h += math.radians(q)
        elif how == "point":
            q = rng.uniform(10, 40) * rng.choice((-1, 1))
            c = here + s * rng.uniform(1.5, 3) * apart * rng.choice((-1, 1))
            p = H.round_point(here, h, c, q)
            got.append(p)
            here, h = p.points[-1], h + math.radians(q)
        else:
            d = (u * rng.uniform(-6, 6) + s * rng.uniform(2, 8) * rng.choice((-1, 1))) if how == "crab" else s * (1 if how == "side_l" else -1) * rng.uniform(3, 9)
            # (side_l: it goes to its own left, looking where it looked)
            got.append(W.line(here, here + d, extra={"program": "crab"}))
            here = here + d
        if h is None:
            break
    return got


def _ground(rng, kind):
    """(x, y) -> height: a ramp somewhere, or bumps."""
    if kind == 0:
        return lambda x, y: np.zeros(len(x))
    if kind == 1:
        a, c, long, up = rng.uniform(0, 2 * math.pi), rng.uniform(-10, 10), rng.uniform(8, 25), rng.uniform(.2, 1.6)
        return lambda x, y: up * np.clip((x * math.cos(a) + y * math.sin(a) - c) / long, 0, 1)
    w = [(rng.uniform(0, 6.28), rng.uniform(8, 40), rng.uniform(0, 6.28), rng.uniform(.02, .12)) for _ in range(4)]
    return lambda x, y: sum(q * np.sin((x * math.cos(a) + y * math.sin(a)) * 6.28 / lam + p) for a, lam, p, q in w)


@pytest.mark.parametrize("part", range(4))
def test_two_hundred_random_drives_of_two_under_one_load(part):
    """The distance of the two on the load to 5 mm, the load never leans more than allowed, no bed in it – or a word about it."""
    ms = [R.Machine.of(F.FRAME.layout(CV.new("spmt", lines=n)), PIVOTS) for n in (4, 6)]
    seen = {"said": 0, "leans": 0, "back": 0}
    for i in range(50):
        rng = np.random.default_rng(929000 + 1000 * part + i)
        m, m2, apart = ms[rng.integers(2)], ms[rng.integers(2)], float(rng.uniform(10, 26))
        most, ask, kind = float(rng.choice([0, 0, 2, 6])), float(rng.choice([0, 0, .03])), i % 3
        z = _ground(rng, kind)
        pieces = _drive(rng, apart)
        fps = 8.0
        t = PL.plan(D.Drive(H.KIND, pieces=pieces, heading=0.0), m.model(apart=apart), fps, cruise=.7)
        x, y, h = H.calm(t.x, t.y, t.heading, fps)
        n = len(x)
        one = {"item": Item("Front", most), "m": m, "x": x, "y": y, "h": h, "z": np.zeros(n) + float(z(x[:1], y[:1])[0]), "ask": np.tile([1.5, ask, 0.0], (n, 1)), "ship": None, "up": 0.0}
        one["gone"] = T._gone(x, y)
        cast = lambda xy, _from: (z(xy[:, 0], xy[:, 1]), np.zeros(len(xy), int))                      # noqa: E731
        one["ride"] = T._ride(one, cast, fps)
        two = {**one, "item": Item("Rear", 0.0), "m": m2, "at": (float(x[0] - apart), float(y[0]), 0.0), "z": np.zeros(n) + float(z(x[:1] - apart, y[:1])[0])}
        del two["ride"]
        k = type("K", (), {"warnings": []})()
        T._together(k, one, [two], cast, fps)
        said = k.warnings + one["ride"].said
        # the two beds' planes, from the numbers that are drawn
        A, B = (np.stack([q["x"], q["y"], q["ride"].bed.z], -1) for q in (one, two))
        long = np.linalg.norm(A - B, axis=1)
        where = f"part {part}, drive {i} ({kind}, may {most}, {apart:.1f} m)"
        assert np.abs(long - long[0]).max() < .005, f"{where}: {1000 * np.ptp(long):.0f} mm"
        nn = []
        for q in (one, two):
            a, b, c, s = q["ride"].bed.a, q["ride"].bed.b, np.cos(q["h"]), np.sin(q["h"])
            v = np.stack([-(a * c - b * s), -(a * s + b * c), np.ones(n)], -1)
            nn.append(v / np.linalg.norm(v, axis=1)[:, None])
        assert np.degrees(np.arccos(np.clip((nn[0] * nn[1]).sum(1), -1, 1))).max() < .02, where          # one plane …
        assert np.abs(((A - B) * nn[0]).sum(1)).max() < .002, where                                    # … through both: a flat load lies on both
        leans = np.degrees(np.arccos(nn[0][:, 2]))
        assert leans.max() <= max(most, math.degrees(math.atan(ask))) + .02, f"{where}: leans {leans.max():.2f}"
        # every wheel pair on the ground, or it is said
        hangs = max(float(q["ride"].bed.hangs.max()) for q in (one, two))
        assert hangs < .005 or any("stroke" in w for w in said), f"{where}: hangs {1000 * hangs:.0f} mm and nothing is said"
        assert hangs > .0005 or not any("stroke" in w for w in said), f"{where}: nothing hangs, yet {said}"
        # the load never turns by itself: with the line of the two, and no faster than the two drive
        way = np.unwrap(np.arctan2(*(A - B)[:, 1::-1].T))
        for q in (one, two):
            assert np.abs(np.unwrap(q["h"]) - way - round(float((q["h"] - way).mean() / (2 * math.pi))) * 2 * math.pi).max() < math.radians(75), where
        turn, go = np.abs(np.diff(way)), sum(np.hypot(np.diff(q["x"]), np.diff(q["y"])) for q in (one, two))
        assert (turn * apart <= 1.02 * go + 1e-4).all(), where
        assert max(q["ride"].slide for q in (one, two)) < 1.0 or any("beside it" in w for w in said), f"{where}: slides {max(q['ride'].slide for q in (one, two)):.2f}"
        seen["said"] += bool(said)
        seen["leans"] += leans.max() > .1
        seen["back"] += any(p.reverse for p in pieces)
    assert seen["back"] > 5 and seen["leans"] > 3 and seen["said"] < 30, seen


class Item:
    def __init__(self, name, may):
        self.name, self.may_lean = name, may



def test_0961_panel_reads_only_and_refreshes_after_edits(scene, monkeypatch):
    from types import SimpleNamespace
    from test_blender import FakeLayout
    from fresing_render.blender import ui_transporter as UI

    front, rear, box, *_ = pair(scene)
    scene.fresing.transporters_index = 0
    labels, errors = [], []
    monkeypatch.setattr(FakeLayout, "label", lambda self, **kw: labels.append(kw.get("text", "")))
    panel = SimpleNamespace(layout=FakeLayout(errors))

    def draw():
        labels.clear()
        with monkeypatch.context() as m:
            m.setattr(L, "on_lines", lambda *_: pytest.fail("the panel worked out the load in draw"))
            UI.FRESING_PT_transporters.draw(panel, bpy.context)
        assert not errors
        return " ".join(labels)

    def refreshed():
        # bpy as a module has no event loop. Run the callback Blender was asked to run.
        assert "Checking the load" in draw()
        assert "km/h" not in draw()
        assert bpy.app.timers.is_registered(UI._refresh)
        bpy.app.timers.unregister(UI._refresh)
        assert UI._refresh() is None
        text = draw()
        assert "Checking the load" not in text and "km/h" in text
        assert not bpy.app.timers.is_registered(UI._refresh)
        return text

    assert "37.6 t per line" in refreshed()
    for _ in range(10):
        assert "37.6 t per line" in draw()
    assert not bpy.app.timers.is_registered(UI._refresh)
    box.scale.z = 1.1
    bpy.context.view_layer.update()
    assert "Checking the load" in draw()
    box.scale.z = 2
    bpy.context.view_layer.update()
    # While the mouse is still dragging, defer the check even if the timer fires.
    with monkeypatch.context() as m:
        m.setattr(L, "on_lines", lambda *_: pytest.fail("weighed during a drag"))
        assert UI._refresh() > 0
    assert "Too much" in refreshed()
    for v in box.data.vertices:
        v.co.z *= .5
    box.data.update()
    bpy.context.view_layer.update()
    assert "37.6 t per line" in refreshed()
    front.load_t = 80
    assert "16.2 t per line" in refreshed()
    box.location.y += 40
    bpy.context.view_layer.update()
    assert "No load yet" in refreshed()
    rear.top.location.y += 40
    bpy.context.view_layer.update()
    assert "'Rear': 26.2 t per line" in refreshed()
    rear.with_ = ""
    assert "No load yet" in refreshed()
    step = W.bed(scene, front, 1.6, "TAKE")
    assert "26.2 t per line" in refreshed()
    step.bed_load = "KEEP"
    assert "No load yet" in refreshed()
    front.loads.clear()
    assert "No load yet" in refreshed()


def test_0961_resized_load(scene):
    it = T.add(scene, at=(0, 0, 0), name="Four", lines=4, height=1.5)
    mx, my = T.machine(it.top)[1].middle
    box = X.mesh_object(scene, "Box", [((-1, -1, 0), (1, 1, 1))], X._look("red", X.RED))
    box.location = (mx, my, 1.5)
    bpy.context.view_layer.update()
    W.add_loads(scene, it, [box])
    W.go(scene, it, [W.line((mx, my), (mx - 20, my), reverse=True)])
    assert built(scene) == []
    first = scene.frame_end
    animation.clear_keys(scene)
    box.scale.z = 6
    bpy.context.view_layer.update()
    panel = L.on_lines(scene, it)
    said = built(scene)
    assert panel["line"] == pytest.approx(53.3), (panel, said, first, scene.frame_end)
    assert scene.frame_end > first and any("53.3" in w for w in said)
    animation.clear_keys(scene)
    it.load_t = 40
    box.scale.z = 8
    bpy.context.view_layer.update()
    assert L.on_lines(scene, it)["line"] == pytest.approx(16.2)
    assert built(scene) == [] and it.load_t == 40


def test_0961_empty_rear_cannot_hide_overload(scene):
    front, rear, box, *_ = pair(scene, loaded=False)
    box.scale.x = .15
    bpy.context.view_layer.update()
    W.add_loads(scene, front, [box])
    front.load_t = 200
    W.go(scene, front, [W.line((0, 0), (-10, 0), reverse=True)])
    said = built(scene)
    scene.frame_set(scene.frame_end)
    assert box.matrix_world.translation.x == pytest.approx(-10, abs=.01)
    got = L.on_lines(scene, rear)
    assert got["line"] == pytest.approx(56.2), (got, said)
    assert got["name"] == "Front" and got["share"] > 1
    assert any("Front" in w and "56.2" in w and "48.8" in w for w in said)


def test_0961_same_beam_on_both_lists(scene):
    front, rear, box, *_ = pair(scene)
    W.add_loads(scene, rear, [box])
    W.go(scene, front, [W.line((0, 0), (-10, 0), reverse=True)])
    assert built(scene) == []
    got = L.on_lines(scene, front)
    assert got["load"] == pytest.approx(251.2), got
    assert got["line"] == pytest.approx(37.6)


def test_0961_two_hundred_loads_by_hand(scene):
    front, rear, beam, *_ = pair(scene, loaded=False)
    W.add_loads(scene, front, [beam])
    rng = np.random.default_rng(961)
    for i in range(200):
        # Half stand on one bed (alternating ends), half span the pair.
        span = i >= 100
        x = rng.uniform(-7, -3) if span else -10 * (i % 2) + rng.uniform(-1, 1)
        length = 16 if span else 2
        beam.scale.x = length / 16
        beam.location.x = x + 5 * beam.scale.x
        front.load_t = rng.uniform(10, 450) if i % 3 else 0
        bpy.context.view_layer.update()
        weight = front.load_t or length * 2 * 7.85
        back = weight * (-x / 10 if span else i % 2)
        per_line = [(weight - back + 24.8) / 4, (back + 24.8) / 4]
        got = L.on_lines(scene, front)
        assert got["line"] == pytest.approx(max(per_line), abs=.001), (i, x, got)
        assert got["name"] == ("Front" if per_line[0] > per_line[1] else "Rear")
        assert got["load"] == pytest.approx(weight)


def test_0961_take_counts_the_supports_even_after_set_down(scene):
    front, rear, beam, *_ = pair(scene, high=1.3, loaded=False)
    beam.location = (-2, 0, 1.5)
    W.add_loads(scene, front, [beam])
    front.load_t = 300
    X.stands(scene, [(-6, 0), (-4, 0)], 1.5)
    bpy.context.view_layer.update()
    W.bed(scene, front, 1.6, "TAKE")
    W.bed(scene, front, 1.3, "LEAVE")
    said = built(scene)
    got = L.on_lines(scene, rear)
    assert got["name"] == "Rear" and got["line"] == pytest.approx(58.7)
    assert any("Rear" in w and "58.7" in w for w in said), said


def test_0961_lower_rated_bed_can_be_over_with_fewer_tonnes(scene):
    front = T.add(scene, at=(0, 0, 0), name="Front", lines=4, height=1.5)
    rear = T.add(scene, at=(-10, 0, 0), name="Rear", lines=4, height=1.5, type="light")
    rear.with_ = front.name
    for it in (front, rear):
        it.top.location.x -= T.machine(it.top)[1].middle[0]
    beam = X.mesh_object(scene, "Beam", [((-12.8, -1, 0), (3.2, 1, 1))], X._look("red", X.RED))
    beam.location.z = 1.5
    bpy.context.view_layer.update()
    W.add_loads(scene, front, [beam])
    front.load_t = 300
    W.go(scene, front, [W.line((0, 0), (-10, 0), reverse=True)])
    said = built(scene)
    got = L.on_lines(scene, front)
    assert got["name"] == "Front" and got["line"] == pytest.approx(45.2)
    assert any("Rear" in w and "40.0" in w for w in said), (said, got)
    assert "Rear" in L.line_text(got) and got["share"] > 1


def test_0961_separate_piles_and_one_typed_total(scene):
    front, rear, box, *_ = pair(scene, loaded=False)
    box.scale.x = .125
    red = X._look("red", X.RED)
    other, top = [X.mesh_object(scene, name, [((-1, -1, 0), (1, 1, 1))], red) for name in ("Other", "Top")]
    other.location, top.location = (-10, 0, 1.5), (-10, 0, 2.5)
    bpy.context.view_layer.update()
    W.add_loads(scene, front, [box, other, top])
    W.add_loads(scene, rear, [other])
    front.load_t = 270
    W.go(scene, front, [W.line((0, 0), (-10, 0), reverse=True)])
    said = built(scene)
    got = L.on_lines(scene, front)
    assert got["name"] == "Rear" and got["line"] == pytest.approx((180 + 24.8) / 4)
    assert any("Rear" in w and "51.2" in w for w in said)


def test_0961_all_left_behind(scene):
    front, rear, box, *_ = pair(scene)
    W.add_loads(scene, rear, [box])
    W.go(scene, front, [W.line((0, 0), (-10, 0), reverse=True)])
    built(scene)
    animation.clear_keys(scene)
    box.location.y += 40
    bpy.context.view_layer.update()
    said = built(scene)
    scene.frame_set(scene.frame_end)
    assert abs(box.matrix_world.translation.x) < .01
    assert middle(front)[0] == pytest.approx(-10, abs=.01)
    assert len(said) == 1 and "'Beam'" in said[0] and "stays" in said[0], said
    assert any("'Beam'" in w for w in T.SAID[front.name])
    assert L.on_lines(scene, front)["load"] == 0
