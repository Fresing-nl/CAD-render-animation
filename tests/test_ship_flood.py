"""The sea over a big ship's deck (task 0890f, round 2): water only where a front has come, from the edges to the middle; never inside her hull; the sea round
her moves. First the numbers, then the drawn sea itself at twenty moments of a film."""

SECS = 143      # until a run has recorded it (task 1022)
import bpy
import numpy as np
import pytest
from test_ship_scene import app, scene                                 # noqa: F401  (its set-up)

from fresing_render.blender import animation, ship_example as X, ship_flood as SF, ship_moves as S, ship_water as SW, surroundings, wading
from fresing_render.core import ship_flood as F, ship_moves as M

SPLIT_FROM = "test_ship_scene"
FPS = 25.0
BOXES = [(-58, -52, 9, 14), (-58, -52, -14, -9)]                         # two towers at the stern


def deck(things=BOXES):
    return F.grid(lambda x: 15.0, lambda x: 15.0, -60.0, 40.0, 70.0, 30.0, 3.0, things)


def down(n=1300, most=8.0, trim=0.0):
    d = M.track(n, 0.0, [(1, 300, most), (500, 800, 0.0)])
    S_ = M.poses(d, np.full(n, np.radians(trim)))
    return S_, M.water(3.0, S_, (-60, 40, -15, 15), FPS)


@pytest.fixture(scope="module")
def level():
    g, (S_, w) = deck(), down()
    return g, S_, w, F.floods(g, S_, w.high, FPS)


def test_the_front_runs_from_the_edges_to_the_middle(level):
    g, S_, w, fl = level
    assert len(fl) == 1
    q, on = fl[0], (g.inside > 0) & g.main & ~g.solid
    assert q.begin > 50 and (q.came[on] >= q.begin).all() and (q.came[on] < q.rise).all()
    row = q.came[:, np.searchsorted(g.x, 0.0)]                            # across her, well away from the stern
    y = np.abs(g.y)
    assert row[(y < 1)].mean() > row[(y > 7) & (y < 9)].mean() + 5 > row[(y > 12) & (y < 14)].mean() + 10
    assert 2 * FPS < row[y < 1].mean() - q.begin < 14 * FPS             # seen for some seconds
    # the speed is the one it says: √(g h), h growing as she sinks
    a, b = np.interp([-13.0, -3.0], g.y, row)
    h = F.over(g, S_)[:, 2][int(a):int(b)].mean()
    assert 10 / ((b - a) / FPS) == pytest.approx(F.QUICK * np.sqrt(F.G * h), rel=.25)


def test_stern_down_it_comes_over_the_stern_first():
    g = deck()
    q = F.floods(g, *(lambda r: (r[0], r[1].high))(down(trim=1.0)), FPS)[0]          # (trim > 0: her stern lower)
    mid = np.abs(g.y) < 2
    aft, fore = (q.came[mid][:, (g.x > a) & (g.x < b)].mean() for a, b in ((-55, -45), (25, 35)))
    assert aft + 2 * FPS < fore


def test_it_goes_round_what_stands_there():
    wall = [(-20, 20, 5, 7)]                                              # along her, 8 m from her side: right behind it the water comes from round its ends or from the other side
    S_, w = down()
    free, shut = (F.floods(deck(t), S_, w.high, FPS)[0].came for t in ((), wall))
    g = deck()
    at = (slice(*np.searchsorted(g.y, (3, 4.5))), slice(*np.searchsorted(g.x, (-5, 5))))
    assert shut[at].mean() > free[at].mean() + 8
    slow = F.floods(g, S_, w.high, FPS, lambda i: F.stood(g, slow=[(-20, 20, -8, 8)]))[0].came
    ok = np.searchsorted(g.y, 0), np.searchsorted(g.x, 0)
    assert slow[ok] > F.floods(g, S_, w.high, FPS)[0].came[ok] + 3


def test_it_leaves_the_edges_first_and_the_middle_last(level):
    g, S_, w, fl = level
    q = fl[0]
    i = np.searchsorted(g.x, 10.0)
    row, y = q.gone[:, i], np.abs(g.y)
    assert row[y < 1].mean() > row[(y > 7) & (y < 9)].mean() > row[(y > 13) & (y < 14.5)].mean()
    vol = F.on_deck(g, q, S_, w.high, FPS)
    late = vol[int(q.rise) + 150:]
    assert vol[:q.begin - 1].max() == 0 and np.diff(late[late > 0]).max() < 1.0


def test_the_sea_round_her_moves_and_comes_to_rest(level):
    g, S_, w, fl = level
    vol = F.on_deck(g, fl[0], S_, w.high, FPS)
    sw = F.swell(g, lambda x: 15.0, S_, [(-52, 9), (-52, -9)], vol, FPS, -60.0, 70.0, 30.0)
    X_, Y = np.meshgrid(sw.x0 + sw.dx * np.arange(sw.nx + 1), sw.y0 + sw.dx * np.arange(sw.ny + 1))
    beside = (np.abs(X_) < 30) & (np.abs(np.abs(Y) - 19) < 3)
    assert sw.at("eta", 80)[beside].mean() > .05                          # she goes down: outwards and up
    late = [sw.at("eta", p)[beside].mean() for p in range(560, 760, 10)]
    assert min(late) < -.05                                               # she comes up: it runs in under her
    assert np.abs(sw.eta).max() <= F.MOST + 1e-6 and np.abs(sw.eta[-1]).max() == 0 == sw.foam[-1].max()
    rim = [np.abs(sw.eta[:, 0]).max(), np.abs(sw.eta[:, -1]).max(), np.abs(sw.eta[:, :, 0]).max(), np.abs(sw.eta[:, :, -1]).max()]
    assert max(rim) == 0                                                  # no seam where the moved sea ends
    corner = (np.abs(X_ + 52) < 4) & (np.abs(Y - 9) < 4)
    assert sw.foam[:, corner].max() > .05


def test_a_ship_that_stays_up_has_no_flood():
    S_, w = down(most=2.0)
    assert F.floods(deck(), S_, w.high, FPS) == []


# ------------------------------------------------------------------------------------------------- the drawn sea

def sea_at(sc, root, f):
    """The sea's points as they are drawn at a picture, on her: (n, 3), and what stands over them."""
    sc.frame_set(int(f))
    ob = wading.sea_object(sc).evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ob.data
    P = np.empty(3 * len(me.vertices), np.float32)
    me.vertices.foreach_get("co", P)
    P = np.c_[P.reshape(-1, 3), np.ones(len(me.vertices))] @ np.array(ob.matrix_world, float).T
    return P @ np.linalg.inv(np.array(root.matrix_world, float)).T, me


def read(g, a, P):
    """``a`` of the grid at places, nan outside."""
    u, v = (P[:, 0] - g.x0) / g.dx, (P[:, 1] - g.y0) / g.dx
    ok = (u > 0) & (u < g.nx) & (v > 0) & (v < g.ny)
    u, v = np.clip(u, 0, g.nx - 1e-6), np.clip(v, 0, g.ny - 1e-6)
    i, j = u.astype(int), v.astype(int)
    u, v = u - i, v - j
    return np.where(ok, (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v, np.nan)


def test_twenty_moments_of_a_film(scene):
    it, _load = X.float_on(bpy.context, sea=True)
    root, lay, lim = it.top, S.layout(it.top), S.limits(it.top)
    kept = {}
    real = SF.bake

    def bake(*a, **k):
        kept["got"] = real(*a, **k)
        return kept["got"]
    SF.bake = bake
    try:
        got = X.built(bpy.context)
    finally:
        SF.bake = real
    assert not got["warnings"], got["warnings"]
    g, (q,), sw = kept["got"]
    X_, Y_ = np.meshgrid(g.x, g.y)
    own = np.c_[X_.ravel(), Y_.ravel()]
    # (the plates themselves, from the ship's own drawing, not from the grid the app worked with)
    x0, x1 = float(lay.areas["main"].x0), float(lay.areas["main"].x1)
    towers = SF.things(lay, lim)
    when = np.r_[1, np.linspace(q.begin - 40, q.begin + 170, 11), 500, 900, np.linspace(q.rise + 200, q.rise + 420, 5), got["frames"]].astype(int)
    assert len(when) == 20
    first, wet_share = None, []
    for f in when:
        P, me = sea_at(scene, root, f)
        edge = np.interp(P[:, 0], (xs := np.linspace(x0, x1, 200)), [float(lay.form.edge(x)) for x in xs])
        hull = np.array([float(lay.form.side(x, 0.0)) if lay.form.stern < x < lay.form.bow else 0.0 for x in np.linspace(lay.form.stern, lay.form.bow, 200)])
        hull = np.interp(P[:, 0], np.linspace(lay.form.stern, lay.form.bow, 200), hull, 0, 0)
        on = (P[:, 0] > x0 + 1.5) & (P[:, 0] < x1 - 1) & (np.abs(P[:, 1]) < edge - 1.5)
        for a, b, c, d in towers:
            on &= ~((P[:, 0] > a - 1) & (P[:, 0] < b + 1) & (P[:, 1] > c - 1) & (P[:, 1] < d + 1))
        over = P[:, 2] - lim.deck
        came = read(g, q.came, P)
        wet = on & (over > .01)
        assert (came[wet] <= f + 1).all(), (f, "water where no front has come")
        inner = (np.abs(P[:, 1]) < hull - 3.5) & (P[:, 0] > lay.form.stern + 3.5) & (P[:, 0] < lay.form.bow - 12)
        front = on & (np.abs(came - f) < 3 * FPS)                          # (right before a front the sea waits under her plates)
        assert not (inner & ~wet & ~front & (P[:, 2] > -lim.draught) & (over < -.6)).any(), (f, "the sea inside her hull")
        if wet.any() and first is None:
            first = f
            assert (np.minimum(edge[wet] - np.abs(P[wet, 1]), P[wet, 0] - x0) < 9).all()          # it starts at an edge
        wet_share.append(wet.sum() / max(on.sum(), 1))
        if q.begin + 5 < f < q.rise:                                      # the nodes and the numbers say the same
            sc_S = np.linalg.inv(np.array(S_home(root))) @ np.array(root.matrix_world, float)
            d = F.depth(g, q, sc_S, f, 0.0, FPS, read(sw, sw.at("eta", f), own).reshape(X_.shape))
            say = read(g, d, P)
            sure = on & (np.abs(came - f) > FPS) & np.isfinite(say) & (say > 0)
            if sure.any():
                assert np.percentile(np.abs(say - over)[sure], 95) < .3, f           # (the waves run over it)
    assert first is not None and first < q.begin + 60 and wet_share[0] == 0 and max(wet_share) == 1
    assert any(.1 < s < .9 for s in wet_share[1:12])                       # and it is seen on its way
    SF_mod = [m.name for m in wading.sea_object(scene).modifiers]
    assert "Flood 1" in SF_mod
    assert all(o.children[0].get("fr_we") is not None or any(c.get("fr_we") is not None for c in o.children) for o in S.help_of(scene, root, "TUG"))         # each tug's hull is wet at the water
    assert _load.children[0].get("fr_we") is not None or any(c.get("fr_we") is not None for c in _load.children)
    # what this is there to find: the sea lying over her as it is, as before round 2, stands in her deck's middle before any front
    mod = wading.sea_object(scene).modifiers["Flood 1"]
    mod.show_viewport = False
    P, _me = sea_at(scene, root, q.begin + 60)
    came = read(g, q.came, P)
    assert ((P[:, 2] > lim.deck + .01) & (came > q.begin + 65) & (came < F.NEVER)).any()
    mod.show_viewport = True
    # the film again after the surroundings were made anew: still there
    scene.fresing.sea_state = scene.fresing.sea_state
    surroundings.ensure(scene, scene.fresing, replace=True)
    sea = wading.sea_object(scene)
    assert "Flood 1" in [m.name for m in sea.modifiers] and SF.NODE in sea.data.materials[0].node_tree.nodes
    animation.clear_keys(scene)
    sea = wading.sea_object(scene)
    assert not [m for m in sea.modifiers if m.name.startswith("Flood")] and SF.NODE not in sea.data.materials[0].node_tree.nodes
    assert not S.help_of(scene, root, "FLOOD") and not S.help_of(scene, root, "SWELL")


def S_home(root):
    from fresing_render.blender import transporter as T
    import json
    from mathutils import Matrix
    v = json.loads(root[T.HOME])[:16] if T.HOME in root else None
    return Matrix([v[i:i + 4] for i in range(0, 16, 4)]) if v else root.matrix_world


def test_her_paint_stays_hers(scene):
    """The numbers for the wet are none of the names her paint uses."""
    it, _load = X.float_on(bpy.context)
    own = {o.name: {k: (tuple(v) if hasattr(v, "__len__") and not isinstance(v, str) else v) for k, v in o.items() if k.startswith("fr_ship_")} for o in S.parts(it.top).values()}
    names = {k for d in own.values() for k in d}
    assert not names & {SW.WET, SW.SHINE, SW.SEA, SW.FLAT, SW.HIGH, SW.RUNS}
    X.built(bpy.context)
    animation.clear_keys(scene)
    now = {o.name: {k: (tuple(v) if hasattr(v, "__len__") and not isinstance(v, str) else v) for k, v in o.items() if k.startswith("fr_ship_")} for o in S.parts(it.top).values()}
    assert now == own


def test_first_sea_uses_its_fitted_height_before_the_next_frame(scene):
    """The first flood sync runs before the edge has asked Blender to update the new sea."""
    root = bpy.data.objects.new("Ship", None)
    parent = bpy.data.objects.new("Surroundings", None)
    sea = bpy.data.objects.new("Sea", None)
    for ob in (root, parent, sea):
        scene.collection.objects.link(ob)
    parent.location.z = -5.466667
    sea.parent = parent
    sea.location.z = 2
    SW.first_sea(root, sea)
    bpy.context.view_layer.update()
    assert root[SW.SEA] == sea.matrix_world.translation.z == pytest.approx(-3.466667)
    sea.location.z += .4
    bpy.context.view_layer.update()
    SW.first_sea(root, sea)
    assert root[SW.SEA] == pytest.approx(-3.466667)


def test_a_sea_that_lies_lower_than_the_film_took_it(scene):
    """A sea put there after Build (it may lie metres lower): her deck stays dry where the sea is under it, whatever the film's fronts say."""
    it, _load = X.float_on(bpy.context)
    assert not X.built(bpy.context)["warnings"]
    X.open_sea(scene, 2.0)
    q = SF.json.loads(SF.carriers(scene)[0][0][SF.NUMBERS])[SF.NUMS.index("Begin 1")]
    P, _me = sea_at(scene, it.top, q + 60)
    lim = S.limits(it.top)
    x0, x1, _y0, y1 = lim.free
    out = (np.abs(P[:, 0]) < 40) & (np.abs(P[:, 1]) > 60) & (np.abs(P[:, 1]) < 90)
    assert P[out, 2].mean() < lim.deck - 1
    on = (P[:, 0] > x0 + 2) & (P[:, 0] < x1 - 2) & (np.abs(P[:, 1]) < y1 - 2)
    assert not (P[on, 2] > lim.deck - .3).any()

    # The first sea after Build sets the reference level (PC check motion.big_ships).
    S.check_water(scene)
    sea = wading.sea_object(scene)
    level = sea.matrix_world.translation.z
    assert it.top[SW.SEA] == level
    assert {ob[SW.SEA] for ob in scene.objects if SW.WET in ob} == {level}
    sea.location.z += .4
    bpy.context.view_layer.update()
    SF.sync(scene)
    with pytest.raises(RuntimeError, match="sea level changed"):
        S.check_water(scene)
    sea.location.z -= .4
    bpy.context.view_layer.update()
    S.check_water(scene)
