"""Task 0629d: crossings and roundabouts (``core/road_junctions.py``). Written from the brief and the design in
``tasks/0629-roads.md``; ``tests/test_road_junctions_tester.py`` is the independent tester's."""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from fresing_render.core import road_junctions as J
from fresing_render.core import roads as R
from fresing_render.core import terrain as T

GOLDEN = Path(__file__).parent / "data" / "road_junctions_golden.json"
MM = 1e-3
A = [(-60, -8), (0, 0), (60, 6)]
B = [(10, -60), (4, 0), (10, 60)]


def ground(amp=4.0):
    t = T.Terrain.new(192, 192)
    if amp:
        t.hills(amp=amp, scale=60, seed=5, keep_flat=0)
    t.take_dirty()
    return t


def slope(sx, sy):
    t = T.Terrain.new(192, 192)
    n = t.h.shape
    t.base[:] = (sx * np.arange(n[1])[None, :] + sy * np.arange(n[0])[:, None]) * t.step
    t.refresh_areas([t.rect])
    return t


def crossed(t=None, kind="crossing", a="street", b="road"):
    t = t if t is not None else ground()
    R.add(t, R.new(a, A, id="A"))
    R.add(t, R.new(b, B, id="B"), cross=True)
    if kind == "roundabout":
        J.move(t, "Crossing 1", kind=kind)
    return t, J.junctions(t)[0]


def across_seams(t, j, e=1e-6):
    """The largest step (m) between the two sides of every arm's seam, over the whole corridor."""
    g, worst = j.geo(), 0.0
    for a in g.arms:
        o = np.linspace(-(a.half + a.prof.outer + 1.5), a.half + a.prof.outer + 1.5, 601)
        # (a kerb's face is a step ACROSS the road: the few points on it are the same on both sides anyway)
        p, q = a.place(np.full(o.shape, a.m - e), o), a.place(np.full(o.shape, a.m + e), o)
        worst = max(worst, float(np.abs(t.height_fine(p[:, 0], p[:, 1]) - t.height_fine(q[:, 0], q[:, 1])).max()))
    return worst


def as_was(t):
    return R.state(t), t.h.copy()


def same(t, was):
    return R.state(t) == was[0] and np.array_equal(t.h, was[1])


# ---- the golden heights ------------------------------------------------------------------------------------------------

def golden_values(t):
    X, Y = np.meshgrid(np.linspace(-90, 90, 46), np.linspace(-90, 90, 46))
    out = {"grid": t.height_fine(X, Y)}
    for j in J.junctions(t):
        g = j.geo()
        q, k = np.meshgrid(np.linspace(0.3, g.core, 24), np.arange(48) * math.pi / 24)
        out[j.kind] = t.height_fine(g.C[0] + q * np.cos(k), g.C[1] + q * np.sin(k))
    return {k: v.round(7).ravel().tolist() for k, v in out.items()}


def golden():
    """The same two roads as a crossing, then as a roundabout."""
    t, _j = crossed(ground(6.0))
    a = golden_values(t)
    J.move(t, "Crossing 1", kind="roundabout")
    b = golden_values(t)
    return {"crossing": a, "roundabout": b}


def test_golden_heights_do_not_move():
    """A change that moves the ground of a fixed crossing or roundabout fails here. On purpose: write it again with
    ``PYTHONPATH=. python tests/test_road_junctions.py --write`` and say why in the report."""
    want, got = json.loads(GOLDEN.read_text()), golden()
    for kind in ("crossing", "roundabout"):
        assert set(got[kind]) == set(want[kind]) == {"grid", kind}
        for k in got[kind]:
            assert np.allclose(got[kind][k], want[kind][k], rtol=0, atol=1e-6), (kind, k)


# ---- no step -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", J.KINDS)
@pytest.mark.parametrize("pair", (("street", "road"), ("yard", "lane"), ("road", "track"), ("street", "street")))
def test_no_step_at_a_seam(kind, pair):
    t, j = crossed(kind=kind, a=pair[0], b=pair[1])
    assert len(j.geo().arms) == 4
    assert across_seams(t, j) < 1 * MM


@pytest.mark.parametrize("kind", J.KINDS)
def test_on_a_slope(kind):
    t, j = crossed(slope(0.12, 0.05), kind)
    assert across_seams(t, j) < 1 * MM
    g = math.hypot(j.gx, j.gy)
    assert 0.015 < g <= J.TILT[kind] + 1e-9 and j.gx > j.gy > 0
    assert not J.problems(t, j)


def test_the_surface_of_a_crossing_is_one_plane_and_has_no_kerb_across():
    t, j = crossed()
    g = j.geo()
    rng = np.random.default_rng(3)
    P = g.C + rng.uniform(-g.core, g.core, (6000, 2))
    d, _e, _l = g.field(P[:, 0], P[:, 1])
    on = d < -0.02
    assert on.sum() > 500
    e = np.array([max((np.dot(p - g.C, a.u) for a in g.arms)) for p in P])
    on &= e < min(a.m for a in g.arms) - 0.1
    z = j.z + (P[on] - g.C) @ np.array([j.gx, j.gy])
    assert np.abs(t.height_fine(P[on, 0], P[on, 1]) - z).max() < 1 * MM


def test_a_street_and_a_road_share_the_corner_kerb_that_runs_out():
    t, j = crossed()
    g = j.geo()
    f = g.fillets[0]
    k = np.linspace(0.02, 0.98, 25)
    a0, a1 = math.atan2(f.v1[1], f.v1[0]), math.atan2(f.v2[1], f.v2[0])
    a1 = a0 + (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    th = a0 + k * (a1 - a0)
    P = f.c + (f.rho - 0.05) * np.column_stack([np.cos(th), np.sin(th)])       # 5 cm behind the edge
    up = t.height_fine(P[:, 0], P[:, 1]) - (j.z + (P - g.C) @ np.array([j.gx, j.gy]))
    ends = sorted((up[0], up[-1]))
    assert ends[0] < 0.03 and ends[1] > 0.10                                   # the road's shoulder, the street's kerb


# ---- making them ----------------------------------------------------------------------------------------------------------

def test_a_road_across_another_is_refused_unless_a_crossing_is_asked_for():
    t = ground()
    R.add(t, R.new("street", A, id="A"))
    was = as_was(t)
    with pytest.raises(T.TerrainError, match="crosses 'A'.*need a crossing"):
        R.add(t, R.new("road", B, id="B"))
    assert same(t, was)
    R.add(t, R.new("road", B, id="B"), cross=True)
    j, = J.junctions(t)
    assert j.id == "Crossing 1" and [r.id for r, _i in J.members(t, j)] == ["A", "B"]
    assert not R.problems(t, t.stamp("A")) and not R.problems(t, t.stamp("B")) and not J.problems(t, j)


def test_one_road_over_three_makes_three_crossings():
    t = ground()
    for k, x in enumerate((-45, 0, 45)):
        R.add(t, R.new("lane", [(x, -40), (x, 40)], id=f"L{k}"))
    R.add(t, R.new("road", [(-80, 3), (0, -2), (80, 4)], id="R"), cross=True)
    assert [j.id for j in J.junctions(t)] == ["Crossing 1", "Crossing 2", "Crossing 3"]
    assert max(across_seams(t, j) for j in J.junctions(t)) < 1 * MM


def test_a_crossing_becomes_a_roundabout_and_back():
    t, j = crossed()
    was = t.h.copy()
    j = J.move(t, "Crossing 1", kind="roundabout")
    assert j.id == "Roundabout 1" and t.stamp("Crossing 1") is None
    g = j.geo()
    q = np.array([[g.C[0], g.C[1]]])
    assert t.height_fine(q[:, 0], q[:, 1])[0] - j.z > 0.4                      # the island's mound
    assert sum(a.split is not None for a in g.arms) == 4
    j = J.move(t, "Roundabout 1", kind="crossing")
    assert j.id == "Crossing 1" and np.abs(t.h - was).max() < 1e-6


def test_a_name_the_user_gave_stays():
    t = ground()
    R.add(t, R.new("street", A, id="A"))
    R.add(t, R.new("road", [(0, -60), (0, 0), (0, 60)], id="B"), cross=True)
    j = J.junctions(t)[0]
    with R._change(t):
        j.id = "Village"
    assert J.move(t, "Village", kind="roundabout").id == "Village"


def test_a_roundabout_alone_then_roads_that_end_on_it():
    t = ground()
    j = J.add(t, "roundabout", (0, 0))
    assert not j.geo().arms and J.mesh(t, j) is not None
    R.add(t, R.new("road", [(0, 0), (50, 5)], id="X"))
    R.add(t, R.new("lane", [(-50, 20), (0, 0)], id="Y"))
    assert len(j.geo().arms) == 2 and across_seams(t, j) < 1 * MM
    J.remove(t, j.id)                                                         # two ends are no crossing: it goes
    assert not J.junctions(t)
    ends = [np.array(t.stamp("X").points[0]), np.array(t.stamp("Y").points[-1])]
    assert np.hypot(*(ends[0] - ends[1])) > 4.0 and not t.stamp("X").nodes


def test_five_arms():
    t, j = crossed()
    R.add(t, R.new("lane", [(-50, 46), (-22, 22), j.at], id="C"))
    assert len(j.geo().arms) == 5 and across_seams(t, j) < 1 * MM
    with pytest.raises(T.TerrainError, match="too close together on the roundabout.*larger"):
        J.move(t, j.id, kind="roundabout")
    j = J.move(t, j.id, kind="roundabout", radius=20.0)
    assert len(j.geo().arms) == 5 and across_seams(t, j) < 1 * MM
    m = J.mesh(t, j)
    assert (m["tri_mat"] == J.MAT_WHITE).any()


# ---- refused, in words, and nothing changed -----------------------------------------------------------------------------

def _refused(t, fn, words):
    was = as_was(t)
    with pytest.raises(T.TerrainError, match=words):
        fn()
    assert same(t, was)


def test_an_arm_too_short_is_refused():
    t = ground()
    R.add(t, R.new("street", A, id="A"))
    _refused(t, lambda: R.add(t, R.new("road", [(4, -7), (4, 60)], id="B"), cross=True), "'B' is too short")
    R.add(t, R.new("road", [(4, -16), (4, 60)], id="B"), cross=True)
    _refused(t, lambda: J.move(t, "Crossing 1", kind="roundabout"), "'B' is too short for the roundabout")


def test_two_roundabouts_that_touch_are_refused():
    t = ground()
    J.add(t, "roundabout", (0, 0))
    _refused(t, lambda: J.add(t, "roundabout", (25, 0)), "touch: move them further apart")
    J.add(t, "roundabout", (60, 0))
    _refused(t, lambda: J.move(t, "Roundabout 2", at=(25, 0)), "touch")
    _refused(t, lambda: J.move(t, "Roundabout 2", radius=30.0, at=(38, 0)), "touch")


def test_two_junctions_too_close_on_one_road_are_refused():
    t = ground()
    R.add(t, R.new("street", [(-80, 0), (80, 0)], id="A"))
    R.add(t, R.new("road", [(0, -60), (0, 60)], id="B"), cross=True)
    _refused(t, lambda: R.add(t, R.new("road", [(20, -60), (20, 60)], id="C"), cross=True), "too close together on 'A'")


def test_a_narrow_angle_and_a_side_road_inside_are_refused():
    t = ground()
    R.add(t, R.new("street", A, id="A"))
    _refused(t, lambda: R.add(t, R.new("road", [(-60, -20), (60, 20)], id="B"), cross=True), "30° or more")
    R.add(t, R.new("road", [(0, -60), (0, 60)], id="B"), cross=True)

    def side(x):
        r = R.new("lane", [(x, -50), (x, 3)], id="S")
        r.joins = ("", "A")
        return lambda: R.add(t, r)
    _refused(t, side(12), "inside the crossing")
    side(24)()


def test_a_road_over_a_roundabout_must_end_on_it():
    t = ground()
    J.add(t, "roundabout", (0, 0))
    _refused(t, lambda: R.add(t, R.new("road", [(-60, 6), (60, 7)], id="X"), cross=True), "runs over the roundabout")


@pytest.mark.parametrize("bad", ({"radius": 4.0}, {"radius": 90.0}, {"ring": 2.0}, {"ring": 13.0}, {"corner": 80.0},
                                 {"stops": "some"}, {"kind": "square"}, {"splitters": 1}, {"at": (float("nan"), 0)},
                                 {"roads": ("A",)}, {"colour": 3}))
def test_impossible_settings_are_refused(bad):
    t, j = crossed(kind="roundabout")
    _refused(t, lambda: J.move(t, j.id, **bad), ".")


# ---- changing ------------------------------------------------------------------------------------------------------------

def test_moving_it_takes_the_roads_along_and_the_old_place_comes_back():
    t, j = crossed()
    J.move(t, j.id, at=(8.0, 5.0))
    assert all((8.0, 5.0) in r.points for r in R.roads(t)) and across_seams(t, j) < 1 * MM
    for r in list(R.roads(t)):
        R.remove(t, r.id)
    assert not J.junctions(t)
    assert np.abs(t.h - ground().h).max() < 1e-9


def test_dragging_the_shared_point_moves_the_crossing_and_it_cannot_be_deleted():
    t, j = crossed()
    i = next(i for r, i in J.members(t, j) if r.id == "B")
    R.drag_point(t, "B", i, (6.0, 3.0))
    assert tuple(j.at) == (6.0, 3.0) and (6.0, 3.0) in t.stamp("A").points
    i = next(i for r, i in J.members(t, j) if r.id == "B")
    _refused(t, lambda: R.delete_point(t, "B", i), ".")


def test_removing_one_road_takes_the_crossing_and_leaves_the_other_as_it_was():
    t = ground()
    R.add(t, R.new("street", A, id="A"))
    want = t.h.copy()
    R.add(t, R.new("road", [(0, -60), (0, 0), (0, 60)], id="B"), cross=True)
    R.remove(t, "B")
    assert not J.junctions(t) and not t.stamp("A").nodes and np.abs(t.h - want).max() < 1e-6


def test_a_height_of_its_own_and_following_again():
    t, j = crossed()
    z = j.z
    i = next(i for r, i in J.members(t, j) if r.id == "B")
    R.pin(t, "B", i, z + 1.0)
    assert j.z == pytest.approx(z + 1.0) and not j.follow and across_seams(t, j) < 1 * MM
    R.unpin(t, "B", i)
    assert j.follow and j.z == pytest.approx(z, abs=1e-6)


def test_a_brush_stroke_beside_it_moves_it():
    t, j = crossed()
    z = j.z
    t.base += 2.0
    t.refresh_areas([t.rect])
    for s in t.stamps:
        s.base_changed(t.rect)
    assert "Crossing 1" in R.fit_stale(t) or j.z != z
    assert j.z == pytest.approx(z + 2.0, abs=0.01) and across_seams(t, j) < 1 * MM


def test_state_and_restore():
    t, j = crossed()
    was = as_was(t)
    J.move(t, j.id, kind="roundabout")
    R.move(t, "A", width=8.0)
    R.add(t, R.new("lane", [(-80, 60), (-40, 60)], id="C"))
    R.restore(t, was[0])
    assert R.state(t) == was[0] and np.abs(t.h - was[1]).max() < 1e-9


@pytest.mark.parametrize("kind", J.KINDS)
def test_saved_and_read_back_the_same(kind):
    t, j = crossed(kind=kind)
    u = T.from_store(T.store_text(t))
    k, = J.junctions(u)
    assert k.settings() == j.settings() and R.state(u) == R.state(t)
    assert np.abs(u.h - t.h).max() < 2e-4                                      # (the store keeps heights rounded)
    assert np.array_equal(J.mesh(u, k)["faces"], J.mesh(t, j)["faces"])


def test_the_drive_side_is_the_roads_value():
    """Give-way blocks lie where traffic comes in: left of the arm's middle seen outwards when driving on the right."""
    def side(drive):
        t = ground(0)
        for name, pts in (("A", [(-70, 0), (70, 0)]), ("B", [(0, -70), (0, 70)])):
            r = R.new("road", pts, id=name)
            r.drive = drive
            R.add(t, r, cross=True)
        j = J.move(t, J.junctions(t)[0].id, kind="roundabout")
        m = J.mesh(t, j)
        P = m["co"][np.unique(m["tris"][m["tri_mat"] == J.MAT_WHITE])][:, :2]
        q = np.hypot(P[:, 0], P[:, 1])
        near = (q < j.radius + 0.6) & (P[:, 0] > 0) & (np.abs(P[:, 1]) < 3.4)   # the arm to the east
        return np.sign(P[near, 1].mean())
    assert side("right") == 1.0 and side("left") == -1.0


# ---- the ribbon -------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", J.KINDS)
def test_the_ribbon_lies_on_the_ground_faces_up_and_meets_the_roads_rows(kind):
    t, j = crossed(kind=kind)
    m = J.mesh(t, j)
    V, F, Q = m["co"], m["tris"], m["faces"]
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    assert (n[:, 2] > 0).all()
    c = V[F].mean(axis=1)
    dz = c[:, 2] - R.LIFT - t.height_fine(c[:, 0], c[:, 1])
    assert np.abs(dz[m["tri_mat"] != R.MAT_WALK]).max() < 1 * MM
    n = np.cross(V[Q[:, 1]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 0]])
    assert (n[:, 2] > -1e-9).all()
    # every road's last row at a seam has the junction's points at both edges of its carriageway
    P = V[np.unique(F)]
    rows = {r.id: R.mesh(r, R.roads(t), t)["co"] for r in R.roads(t)}
    for a in j.geo().arms:
        for o in (-a.half, a.half):
            q = a.place(np.array([a.m]), np.array([o]))[0]
            for co in (P, rows[a.road.id]):
                k = np.hypot(*(co[:, :2] - q).T)
                assert k.min() < 1 * MM
            zs = [co[np.hypot(*(co[:, :2] - q).T) < 1 * MM, 2].min() for co in (P, rows[a.road.id])]
            assert abs(zs[0] - zs[1]) < 1 * MM


@pytest.mark.parametrize("kind", J.KINDS)
def test_the_ribbon_has_no_overlap_and_no_gap(kind):
    """The area of what is drawn flat = the outline's own (Monte Carlo of ``field``), to 1 %."""
    t, j = crossed(kind=kind)
    g, m = j.geo(), J.mesh(t, j)
    V = m["co"]
    F = m["tris"][m["tri_mat"] != R.MAT_WALK]
    a = V[F]
    p, q = a[:, 1, :2] - a[:, 0, :2], a[:, 2, :2] - a[:, 0, :2]
    drawn = 0.5 * np.abs(p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]).sum()
    rng = np.random.default_rng(1)
    n, h = 200_000, max(x.m for x in g.arms) + 1.0
    P = g.C + rng.uniform(-h, h, (n, 2))
    d, _e, loc = g.field(P[:, 0], P[:, 1])
    on = d < 0
    for x in g.arms:                                                           # cut at the seams
        q = P - g.C
        on &= ~((q @ x.u > x.m) & (np.abs(q @ np.array([-x.u[1], x.u[0]])) < x.half + 1.0))
    if kind == "roundabout":
        on &= np.hypot(*(P - g.C).T) > g.Ri
        for x in g.arms:
            if x.split is not None:
                on &= ~g.on_split(x, P[:, 0], P[:, 1], loc)
    assert drawn == pytest.approx(on.mean() * (2 * h) ** 2, rel=0.015)


def test_painted_tracks_make_a_painted_crossing():
    t, j = crossed(a="track", b="farm")
    assert not j.ribbon and J.mesh(t, j) is None and across_seams(t, j) < 1 * MM


if __name__ == "__main__":
    if "--write" in sys.argv:
        GOLDEN.write_text(json.dumps(golden()) + "\n")
        print("wrote", GOLDEN)


def test_a_road_that_comes_to_one_roundabout_twice_is_refused_in_words():
    t = T.Terrain.new(192, 192)
    J.add(t, "roundabout", (0, 0))
    with pytest.raises(T.TerrainError, match="twice: draw it as two roads"):
        R.add(t, R.new("street", [(0, 0), (60, 0), (60, 60), (0, 60), (0, 0)], id="Loop"))
    assert not R.roads(t)


def test_a_road_keeps_its_own_heights_under_a_crossing_when_saved():
    """Follow the ground off: the crossing holds the road at its height, the road's own line is kept beside it – also
    through a save – and comes back when the crossing goes."""
    t = T.Terrain.new(192, 192)
    R.add(t, R.new("street", [(-80, 0), (80, 0)], id="A"))
    R.move(t, "A", follow=False, levels=tuple(1.0 + 0.02 * k for k in range(33)))
    was = t.stamp("A").levels
    R.add(t, R.new("road", [(0, -80), (0, 80)], id="B"), cross=True)
    j = J.junctions(t)[0]
    J.move(t, j.id, z=0.2)
    assert t.stamp("A").own == was and t.stamp("A").levels != was
    meta, arrays = t.to_data()
    back = T.Terrain.from_data(json.loads(json.dumps(meta)), arrays)
    assert back.stamp("A").own == was
    R.remove(t, "B")
    assert t.stamp("A").levels == was and t.stamp("A").own == ()
    R.add(t, R.new("road", [(0, -80), (0, 80)], id="B"), cross=True)
    new = tuple(z + 0.1 for z in was)                # new heights of its own while it carries a crossing
    R.move(t, "A", levels=new)
    R.remove(t, "B")
    assert t.stamp("A").levels == pytest.approx(new)
