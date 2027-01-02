"""Travel, reeving and drum reserve on the joined truck range (1048b)."""

SECS = 61      # until a run has recorded it (task 1022)
from dataclasses import replace
import bpy  # noqa: F401 - provides mathutils

import numpy as np
import pytest

from fresing_render.core import loader_crane_move as L
from fresing_render.core.vehicles import modular
from fresing_render.core.vehicles.cranes import _numbers as N, brick, demount, loader, moving as M, stiff, timber


def crane(kind, size, winch=True):
    module = kind.MODULE
    own = {f.id: modular.first(f) for f in module.fields}
    own["size"] = size
    if "tool" in own:
        own["tool"] = "winch" if winch else "hook"
    mount = "rails" if kind is brick else "rear" if kind is demount else "behind_cab"
    return modular.values(module, own, {"frame_z": 1.03, "crane_at": mount, "bed": 6., "to_rear": -5., "to_board": 0.})


@pytest.mark.parametrize("kind,size", [(kind, size) for kind, sizes in (
    (loader, N.ON_TRUCKS), (demount, N.DEMOUNT), (stiff, N.STIFF)) for size in sizes])
def test_winch_lift(kind, size):
    v = crane(kind, size)
    c = M.crane_of(v)
    parts, hoses, rest = M.bodies(v, "near")
    assert {"drum", "block", "hook"} <= parts.keys() <= rest.keys()
    r = 4.5
    h = L.Heights.flat(-c.frame_z, 20)
    t = L.Thing("Box", -r, 0, -.5, .25, .3, .6, 0, 100)
    to = L.Place(-2, 5, -.8)
    m = L.lift(c, h, L.ready_row(c), t, to)
    st = m.st
    P = M.poses(c, st)
    assert np.allclose((m.load[-1] @ [t.x, t.y, t.z, 1])[:3], [to.x, to.y, to.z], atol=1e-5)
    offset = c.winch.r if c.winch.falls == 1 else 0.
    assert np.allclose(P["block"][:, :2, 3], P["head"][:, :2, 3] + offset * P["head"][:, :2, 0])
    assert np.allclose(P["block"][:, :3, 2], [0, 0, 1])
    i, j = m.marks["there"], m.marks["tight"]
    assert st.drop[i] > st.drop[j] and np.ptp(st.ext[i:j]) < 1e-7
    assert np.ptp(st.a[i:j]) < 1e-7 and np.ptp(st.b[i:j]) < 1e-7
    assert not np.allclose(P["drum"][i], P["drum"][j])
    assert L.is_folded(c, L.fold(c, h, m.last).last)
    with pytest.raises(L.No, match="rope"):
        L.lift(replace(c, stock=1.), h, L.ready_row(c), t, to)


@pytest.mark.parametrize("kind,size", [(kind, size) for kind, sizes in (
    (loader, N.ON_TRUCKS), (timber, N.TIMBER), (brick, N.BRICK), (demount, N.DEMOUNT)) for size in sizes])
def test_plain_hook(kind, size):
    v = crane(kind, size, False)
    c = M.crane_of(v)
    assert "drum" not in M.bodies(v, "near")[0]
    h = L.Heights.flat(-c.frame_z, 20)
    t = L.Thing("Box", -4, 0, -.5, .25, .3, .6, 0, 100)
    m = L.lift(c, h, L.ready_row(c), t, L.Place(-2, 5, -.8))
    assert np.ptp(m.st.b) > .3 and np.allclose(m.st.drop, 0.)


@pytest.mark.parametrize("size", N.STIFF)
def test_inner_fall_clears_the_drawn_boom_at_steepest_reach(size):
    from fresing_render.core import loader_crane_hoist as H
    v = crane(stiff, size)
    c = M.crane_of(v)
    parts, hoses, _ = M.bodies(v, "close")
    line = next(h for h in hoses if h.name == "HOIST ROPE")
    st = M.folded(c, 21)
    st.slew[:] = 0.
    st.a[:] = st.b[:] = np.linspace(c.fold[0], H.steepest(c), len(st))
    st.drop[:] = 4.
    poses = M.poses(c, st)
    points = [poses[key] @ np.r_[p, 1.] for key, p in zip(line.on, line.lines[0])]
    falls = [i for i in range(len(points)-1) if {line.on[i], line.on[i+1]} == {"head", "block"}]
    assert len(falls) == c.winch.falls
    for i in falls:
        assert np.allclose(points[i][:, :2], points[i+1][:, :2])
    inside = np.min([points[i][:, 0] for i in falls], axis=0)
    for name in parts:
        if name == "main" or name.startswith("ext"):
            for p in parts[name]:
                if p.name not in ("HEAD CHEEK", "HEAD PIN"):
                    x = poses[name][:, 0, :3] @ p.V.T + poses[name][:, 0, 3:4]
                    assert (x.max(1) + line.r < inside).all(), p.name


def test_reeling_across_layers_preserves_total_line():
    from fresing_render.core import spool
    c = M.crane_of(crane(stiff, "s25"))
    w = c.winch
    st = M.folded(c, 701)
    st.drop[:] = np.linspace(w.short, 17., len(st))
    st.ext[:] = np.linspace(0., 4., len(st))
    st.b[:] = st.a[:] = np.linspace(.1, .7, len(st))
    length, angle, y, radius = M.hoist.winding(c, st)
    assert np.unique(spool.at(M.hoist.path(w), length)[3]).size >= 4
    lead = np.hypot(w.guide-w.drum_x, np.hypot(y-w.lane, radius+w.centre[2]-w.height-w.r))
    total = length + lead + st.ext + w.r*st.b + w.falls*st.drop
    assert np.ptp(total) < 1.e-6
    assert np.ptp(np.diff(angle) / np.diff(length)) > 1.


@pytest.mark.parametrize("at", ["behind_cab", "rear"])
def test_winch_reaches_high_enough_before_taking_the_load(at):
    from test_loader_crane_move import values, yard
    c = M.crane_of(values("xs", at, tool="winch"))
    x = -3.4 if c.behind_cab else 3.4
    t = L.Thing("Pump", x, -c.y_mid, .35, .4, .32, .82, .2, 150)
    m = L.lift(c, yard(c), L.ready_row(c), t, L.Place(x*.3, 4.2, -1.03, 1.1))
    i = m.marks["there"]
    turn = np.flatnonzero(abs(np.diff(m.st.slew[m.marks["leaves"]:])) > 1.e-6)
    j = m.marks["leaves"] + turn[0]
    assert np.ptp(m.st.a[i:j]) < 1.e-7 and np.ptp(m.st.b[i:j]) < 1.e-7
    assert m.st.drop[i] - m.st.drop[j] >= L.OVER


def test_only_trucks_offer_the_moving_rig():
    from fresing_render.core.vehicles import truck_frame, van_frame

    for frame in (truck_frame, van_frame):
        for module in frame.modules("crane"):
            poses = next(f for f in module.fields if f.id == "pose")
            assert any(o.id == "moving" for o in poses.options) == (frame is truck_frame), module.id


@pytest.mark.parametrize("tool", ["hook", "winch", "clamshell"])
def test_ready_pose_stows_the_tool_with_the_folded_arm(tool):
    import crane_through

    v = crane(loader, "m")
    ready = modular.Values(v._module, {**v._got, "tool": tool, "pose": "moving"})
    assert not crane_through.crossings(ready)


def test_stiff_crane_also_needs_room_over_the_bed_when_ready_to_lift():
    from fresing_render.core import vehicles as V

    sp = V.change(V.new("truck", design="truck_site"), axles="6x2", body="container",
                  body_kind="none", crane="stiff", crane_pose="moving")
    assert not V.problems(sp)
    assert any("container" in why for why in V.problems(dict(sp, body_kind="c20")))
