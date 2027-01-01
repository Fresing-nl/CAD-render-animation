"""0890f – loading and unloading a big ship by floating the cargo on and off."""

SECS = 109      # until a run has recorded it (task 1022)

import bpy
import numpy as np
import pytest
from test_ship_scene import app, scene                                 # noqa: F401  (its set-up)

from fresing_render.blender import animation, ship_example as X, ship_moves as S, ship_ways as W

SPLIT_FROM = "test_ship_scene"


def look(sc, f):
    sc.frame_set(int(f))
    bpy.context.view_layer.update()


def box(ob, root=None):
    """(lowest, highest corner) of what a thing shows (not its lamps' beams), on her or in the world."""
    P = np.concatenate([np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices]) for o in (ob, *ob.children_recursive) if o.type == "MESH" and len(o.data.vertices) and not o.hide_render and not o.name.startswith("FR lamp")])
    if root is not None:
        P = np.c_[P, np.ones(len(P))] @ np.array(root.matrix_world.inverted()).T
    return P[:, :3].min(0), P[:, :3].max(0)


def places(sc):
    return {o.name: np.array(o.matrix_world) for o in sc.objects}


def steps(sc):
    return list(animation.active(sc).blocks)


@pytest.mark.parametrize("aboard", [True, False])
def test_float_on(scene, aboard):
    it, load = X.float_on(bpy.context, aboard=aboard)
    root, lim = it.top, S.limits(it.top)
    assert [b.ship_does for b in steps(scene)] == ["SINK", "IN", "SINK"]
    bpy.context.view_layer.update()
    was = places(scene)
    got = X.built(bpy.context)
    assert not got["warnings"], got["warnings"]
    n, tugs = got["frames"], S.help_of(scene, root, "TUG")
    assert len(tugs) == 4 and len(S.help_of(scene, root, "LINE")) == 4 and S.help_of(scene, root, "CRIB")
    deep = max(b.ship_down for b in steps(scene))
    lands, last = S.STATS[it.name]["rides_from"], None
    for f in np.linspace(1, n, 60).astype(int):
        look(scene, f)
        lo, hi = box(load, root)
        world = box(load)[0][2]
        if f < lands:                                                   # afloat: as deep as it lies, never in the deck or its timber
            assert abs(world + S.STATS[it.name]["draught"]) < .05, f
            assert lo[2] > lim.deck + it.crib - .02 or lo[1] > S.layout(root).beam / 2 or hi[1] < -S.layout(root).beam / 2, f
        else:                                                           # it stands on its timber
            assert abs(lo[2] - lim.deck - it.crib) < .03, f
        for t in tugs:                                                  # no tug in the load, none in the ship while she is up
            a, b = box(t)
            c, d = box(load)
            assert not ((a < d - .2).all() and (b > c + .2).all()), (f, t.name)
            if root.matrix_world.translation.z > -lim.deck:
                (p, q), y = box(t, root), S.layout(root).beam / 2
                assert q[1] < -y or p[1] > y, (f, t.name)
        here = load.matrix_world.translation.copy()
        last = here
    look(scene, scene.frame_end)
    assert abs(root.matrix_world.translation.z) < .02 and last.z > lim.deck
    lo, hi = box(load, root)
    x0, x1, y0, y1 = lim.free
    assert lo[0] > x0 - .5 and hi[0] < x1 + .5 and lo[1] > y0 and hi[1] < y1
    look(scene, 500)
    assert abs(root.matrix_world.translation.z + deep) < .05
    animation.clear_keys(scene)
    look(scene, 1)
    now = places(scene)
    for name, m in was.items():
        assert np.abs(now[name] - m).max() < 1e-4, name
    assert all(o.hide_render for o in S.help_of(scene, root, "FILM") + S.help_of(scene, root, "FALLS"))
    assert not any(k in o for o in S.parts(root).values() for k in ("fr_ship_wet", "fr_ship_shine"))


def test_float_on_and_off_again(scene):
    it, load = X.float_on(bpy.context)
    W.float_off(scene, it)
    assert len(steps(scene)) == 6
    got = X.built(bpy.context)
    assert not got["warnings"], got["warnings"]
    look(scene, got["frames"])
    lo, _hi = box(load, it.top)
    beam = S.layout(it.top).beam / 2
    assert (lo[1] > beam or _hi[1] < -beam) and abs(it.top.matrix_world.translation.z) < .02
    rides = S.STATS[it.name]["rides"]
    assert not rides[0] and rides.any() and not rides[-1]


def test_float_off_alone_starts_aboard(scene):
    it, load = X.float_on(bpy.context)
    animation.active(scene).blocks.clear()
    W.float_off(scene, it)
    got = X.built(bpy.context)
    assert not got["warnings"], got["warnings"]
    look(scene, 1)
    lo, hi = box(load, it.top)
    assert abs(lo[2] - S.limits(it.top).deck - it.crib) < .03
    for t in S.help_of(scene, it.top, "TUG"):
        assert abs(box(t, it.top)[0][1]) > 30                          # still away
    look(scene, got["frames"])
    lo, hi = box(load, it.top)
    assert min(abs(lo[1]), abs(hi[1])) > S.layout(it.top).beam / 2


def test_the_pieces_can_be_changed_and_what_cannot_be_is_said(scene):
    it, load = X.float_on(bpy.context)
    b = steps(scene)
    b[0].ship_down = 6.0                                               # not deep enough for the load
    got = X.built(bpy.context)
    assert any("water does not carry it" in w for w in got["warnings"]), got["warnings"]
    steps(scene)[0].ship_down = 40.0
    got = X.built(bpy.context)
    assert any("deeper than she may go" in w for w in got["warnings"])
    look(scene, 500)
    assert it.top.matrix_world.translation.z > -S.limits(it.top).most - .05


def test_a_load_that_is_too_deep_or_too_long_is_refused_in_a_sentence(scene):
    it, load = X.float_on(bpy.context)
    with pytest.raises(ValueError, match="already"):                    # a second time without floating off in between
        W.float_on(scene, it)
    animation.active(scene).blocks.clear()
    n = len(steps(scene))
    it.load_draught = 14.0
    with pytest.raises(ValueError, match="Lies deep"):
        W.float_on(scene, it)
    it.load_draught = 0
    load.scale.x = 4.0
    bpy.context.view_layer.update()
    with pytest.raises(ValueError, match="does not fit"):
        load.location.y -= 100
        W.float_on(scene, it)
    assert len(steps(scene)) == n


def test_what_stands_on_her_goes_along(scene):
    it, _load = X.float_on(bpy.context)
    lim = S.limits(it.top)
    crate = X._box(scene, "Crate", (2, 2, 2), (lim.free[0] + 5, 10, lim.deck + 1), (1, 1, 1, 1))
    far = X._box(scene, "Buoy", (2, 2, 2), (0, 90, 1), (1, 1, 1, 1))
    X.built(bpy.context)
    assert S.STATS[it.name]["aboard"] == ["Crate"]
    look(scene, 500)
    lo, _hi = box(crate, it.top)
    assert abs(lo[2] - lim.deck) < .01 and abs(far.matrix_world.translation.z - 1) < 1e-6
