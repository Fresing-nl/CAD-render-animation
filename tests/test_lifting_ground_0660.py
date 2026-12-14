"""Task 0660: moving a crane was laggy with the lifting plan's drawing on the ground; the drawing gets a button in the
3D view's header, off by default – Blender as a Python module.

The cause (measured, task report): the outlines from above worked out every 0.2 s of a drag – every point of the
crane's parts against 1,440 directions (~0.4 s a look on an AT-500), every obstacle's outline again although it never
moves – and passes over every object of the scene several times a look. Here: the outline is the same (exact) after
thinning, a drag beside a big model costs about what it costs without the drawing, the scene is not passed over while
the crane moves, and with the button off nothing of the drawing is worked out."""

from __future__ import annotations

import math
import os
import types

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402


@pytest.fixture(scope="module")
def registered():
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import lifting as BL, lifting_path as LP, lifting_plan as LPL, lifting_zones as LZ
    from fresing_render.pccheck import lift_drag
    return BL, LP, LPL, LZ, lift_drag


@pytest.fixture(scope="module")
def project(registered):
    """An AT-40 with a made-up 600-part model 14 m beside it (the owner had 1,170 beside an AT-500; the PC check's
    Heavy line runs that size)."""
    BL, LP, LPL, LZ, D = _mods()
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    BL.forget()
    c = D.place_crane(bpy.context, "AT-40")
    yield sc, c
    LZ.DEFER[0] = None


# ---------------------------------------------------------------------------------------------------------------------
# the outline after thinning: the convex outline of all the points, exactly

def test_thinned_outline_holds_every_point():
    from fresing_render.blender import lifting_plan as LPL
    from fresing_render.core import lifting_drawing as LD

    def outside(poly, q):
        P = np.asarray(poly)
        worst = np.zeros(len(q))
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            e = b - a
            worst = np.maximum(worst, -(e[0] * (q[:, 1] - a[1]) - e[1] * (q[:, 0] - a[0])) / np.hypot(*e))
        return float(worst.max())
    rng = np.random.default_rng(3)
    for k in range(60):
        n = int(rng.integers(50, 30000))
        p = [rng.normal(size=(n, 2)) * rng.uniform(0.1, 50, 2),
             rng.uniform(-1, 1, (n, 2)) * [60, 0.8] + [1000, -300],          # a boom: long, thin, far out
             np.round(rng.uniform(-3, 3, (n, 2)), 1)][k % 3]                  # many points on one line
        new = LPL.outline(p)
        assert len(new) >= 3 and outside(new, p) < 1e-4                      # every point in it (0.1 mm)
        old = LD.outline(p)
        assert outside(new, np.asarray(old)) < 1e-4                          # the old one (0.25° steps) inside it
        hull = LD.outline(p[np.unique(np.argmax(p @ np.stack([np.cos(a := np.linspace(0, 2 * math.pi, 64,
                                                                                            endpoint=False)),
                                                                     np.sin(a)]), axis=0))])
        assert outside(new, np.asarray(hull)) < 1e-4
    assert LPL.outline([(0, 0), (1, 0)]) == LD.outline([(0, 0), (1, 0)])     # too few points: as it was


def test_thinning_is_quick():
    import time

    from fresing_render.blender import lifting_plan as LPL
    from fresing_render.core import lifting_drawing as LD
    p = np.random.default_rng(1).normal(size=(30000, 2)) * [30.0, 2.0]

    def best(f):                    # warm calls, best of 3 (task 0536k: the first call's warm-up made the 5x of a cold
        out = []                    # start – it failed whenever another test of the same worker had warmed it)
        for _ in range(4):
            t0 = time.perf_counter()
            f(p)
            out.append(time.perf_counter() - t0)
        return min(out[1:])
    old, thin = best(LD.outline), best(LPL.outline)
    print(f"\n30,000 points: {1000 * old:.0f} ms the old way, {1000 * thin:.1f} ms thinned")
    assert thin < 0.6 * old         # measured warm on 4 cores: ~13 ms against ~32 ms


# ---------------------------------------------------------------------------------------------------------------------
# the button: a new field, off by default; off = nothing of the drawing worked out

def test_off_by_default_and_off_means_nothing_worked_out(project):
    BL, LP, LPL, LZ, D = _mods()
    sc, c = project
    L = BL.plan(sc)
    assert L.show_ground is False                                     # new project: off
    assert L.show_reach and L.show_zone and L.show_footprint and L.show_outlines   # the ticks keep their defaults
    LZ.forget()
    c0 = dict(LZ.COUNT)
    for _ in range(5):
        assert LZ.drawing(sc) is None
    assert LZ.COUNT["view"] == c0["view"] and LZ.COUNT["outlines"] == c0["outlines"]
    assert LZ._VIEW["data"] is None and LPL._LIVE["data"] is None
    L.show_ground = True
    got = LZ.drawing(sc)
    assert got is not None and got[1]["zone"] and got[2] is not None and got[2]["crane"]
    assert LZ.COUNT["view"] == c0["view"] + 1 and LZ.COUNT["outlines"] == c0["outlines"] + 1
    L.show_ground = True
    L.show_reach = L.show_zone = L.show_footprint = L.show_outlines = False
    assert LZ.drawing(sc) is None                                     # the button on, nothing ticked: nothing
    L.show_reach = L.show_zone = L.show_footprint = L.show_outlines = True
    L.show_ground = False


def test_the_field_has_no_update(registered):
    import inspect
    import re

    from fresing_render.blender import props
    assert props.FRLifting.bl_rna.properties["show_ground"].default is False
    src = inspect.getsource(props)
    block = re.search(r"show_ground: BoolProperty\((.*?)\)\n", src, re.S).group(1)
    assert "update=" not in block                    # the draw reads it (CLAUDE.md 8: update= costs a scene update)


def test_an_older_project_opens_with_it_off(project):
    """A project saved before task 0660 has no value stored for the field: Blender gives its default – off."""
    BL, LP, LPL, LZ, D = _mods()
    sc, c = project
    L = BL.plan(sc)
    L.show_ground = True
    del sc.fresing.lifting["show_ground"]                            # as a project saved without the field
    assert BL.plan(sc).show_ground is False


def test_the_button_in_the_header_only_with_a_crane(project):
    BL, LP, LPL, LZ, D = _mods()
    from fresing_render.blender import ui_header
    sc, c = project
    calls = []

    class Layout:
        def operator(self, op, text="", icon="NONE", depress=False):
            calls.append((op, icon, depress))
            return types.SimpleNamespace()
    ctx = types.SimpleNamespace(area=types.SimpleNamespace(type="VIEW_3D", spaces=types.SimpleNamespace(
        active=types.SimpleNamespace(show_region_ui=True, show_region_toolbar=True)), regions=[]), scene=sc)
    ui_header._draw_header(types.SimpleNamespace(layout=Layout()), ctx)
    got = [x for x in calls if x[0] == "fresing.lifting_ground"]
    assert got == [("fresing.lifting_ground", ui_header.GROUND_ICON, False)]
    BL.plan(sc).show_ground = True
    calls.clear()
    ui_header._draw_header(types.SimpleNamespace(layout=Layout()), ctx)
    assert ("fresing.lifting_ground", ui_header.GROUND_ICON, True) in calls
    BL.plan(sc).show_ground = False
    calls.clear()                                                    # a project without a crane: no button
    empty = types.SimpleNamespace(fresing=types.SimpleNamespace(lifting=types.SimpleNamespace(cranes=[])))
    ui_header._draw_header(types.SimpleNamespace(layout=Layout()), types.SimpleNamespace(area=ctx.area, scene=empty))
    assert not [x for x in calls if x[0] == "fresing.lifting_ground"]
    # the button turns it on and off; the Client view allows it (it changes only what the view draws)
    assert bpy.ops.fresing.lifting_ground() == {"FINISHED"} and BL.plan(sc).show_ground
    assert bpy.ops.fresing.lifting_ground() == {"FINISHED"} and not BL.plan(sc).show_ground
    assert getattr(ui_header.FRESING_OT_lifting_ground, "fr_client_view", "")


# ---------------------------------------------------------------------------------------------------------------------
# the drag: about as quick with the drawing as without, also beside a big model; no pass over the scene while moving

def test_drag_beside_a_big_model(project):
    BL, LP, LPL, LZ, D = _mods()
    sc, c = project
    LZ.DEFER[0] = True                            # as in the app (a background Blender always passes over the scene)
    alone_off = D.drag(sc, c, ground=False)
    alone_on = D.drag(sc, c, ground=True)
    D.make_beside(sc, placed=600, unique=80)
    big_off = D.drag(sc, c, ground=False)
    big_on = D.drag(sc, c, ground=True)
    for name, r in (("crane alone, off", alone_off), ("crane alone, on", alone_on), ("+ 600 parts, off", big_off),
                    ("+ 600 parts, on", big_on)):
        print(f"\n{name}: {r['ms']:.2f} ms a step (slowest {r['worst']:.0f}), {r['split']}, {r['walks']} passes, "
              f"view {r['views']}, outlines {r['outlines']}")
    assert big_on["walks"] == 0 and alone_on["walks"] == 0 and big_off["walks"] == 0   # none while the crane moves
    assert big_on["views"] >= 1 and big_on["outlines"] >= 1          # it is drawn: worked out as the pose moves
    assert big_off["views"] == 0 and big_off["outlines"] == 0        # off: never
    # the drawing's own work: a few ms a step (it was ~400 ms on the AT-500, ~600 ms beside 1,170 parts)
    assert big_on["split"]["ground"] < 15.0, big_on
    assert big_on["ms"] < 3.0 * max(alone_off["ms"], 2.0) + 10.0, (big_on, alone_off)
    # once the crane stands still, the scene is looked at again (one pass), then the obstacles are worked out
    import time
    time.sleep(LZ.LIVE_STILL + 0.1)
    LP.forget_live()
    w0 = LZ.COUNT["walk"]
    BL.plan(sc).show_ground = True
    LPL._LIVE["at"] = LZ._VIEW["at"] = 0.0
    got = LZ.drawing(sc)
    assert LZ.COUNT["walk"] == w0 + 1
    assert got is not None and len(got[2]["obstacles"]) > 50          # the made-up parts near the crane, outlined
    BL.plan(sc).show_ground = False
    LZ.DEFER[0] = None


def test_a_change_beside_the_crane_is_seen_once_it_stands(project):
    """While the crane moves the rest of the scene waits; once it stood ``LIVE_STILL`` s a look passes over it again
    and sees a part moved meanwhile."""
    import time
    BL, LP, LPL, LZ, D = _mods()
    from fresing_render.blender import joints
    sc, c = project
    LZ.DEFER[0] = True
    LZ.forget()
    j = joints.find(sc, f"{c.name} · Slew")
    with LZ.live_look():
        fp0 = LZ.fingerprint(sc, c, None)
    ob = next(o for o in sc.objects if o.name.startswith("ENGINE PART"))
    ob.location.z += 0.5                                              # a part moved
    joints.set_value(j, joints.get_value(j) + 0.01)                   # … while the crane turns
    bpy.context.view_layer.update()
    with LZ.live_look():
        assert LZ.fingerprint(sc, c, None) == fp0 and LZ.moving()     # not looked at yet
    time.sleep(LZ.LIVE_STILL + 0.05)
    with LZ.live_look():
        assert LZ.fingerprint(sc, c, None) != fp0 and not LZ.moving() # looked at: seen
    assert LZ.fingerprint(sc, c, None) != fp0                         # outside a live look: always looked at
    ob.location.z -= 0.5
    LZ.DEFER[0] = None
