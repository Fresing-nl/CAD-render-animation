"""Task 0858e, the independent tester's cases, second file: two vessels of the list side by side, a quay, what the load stands on at
the ends of the lift – rows that are green, red or silent where they should not be."""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import sea_winch_scenes as W  # noqa: E402
from ship_rows_scenes import SR, box_on, by  # noqa: E402,F401
from test_lifting_sea import registered  # noqa: E402,F401
from test_lifting_sea_sail import fleet  # noqa: E402
from test_lifting_ship_rows_independent import fill, live  # noqa: E402
from fresing_render.core import lifting as L, lifting_ship as K  # noqa: E402

SPLIT_FROM = "test_lifting_ship_rows_independent"
DECK = 2.5                                                   # m: the barges' deck


def alongside(SR, quay=False, **numbers):
    """Barge Anna with the crane, Berta alongside under its hook, a box that hangs 2.25 m over Berta's deck. ``quay``: Berta is no
    vessel of the list, she stands still. (scene, crane, load, Berta's uid)"""
    from fresing_render.blender import build, vessel_motion as VM, vessel_sail as VS
    sc, _a, b, _quay, _ua, ub = fleet()
    c = W.crane(sc)
    fill(c, **{"speed": 6.0, "accel": 5.0, **numbers})
    c.hs = 1.0
    deck = max((o for o in build.iter_parts(sc) if build.model_root_of(o) == b), key=lambda o: o.dimensions.x)
    at = (np.c_[np.array(deck.bound_box), np.ones(8)] @ np.array(deck.matrix_world).T)[:, :3].min(0)
    b.location.x += -20.0 - at[0]
    b.location.y += 7.5 - at[1]
    if quay:
        VS.remove(sc, ub)
    W.update()
    VM.changed(sc)
    W.update()
    ld = box_on(sc, hoist=2000.0)
    return sc, W.crane(sc), ld, ub


def bottom(sc, ld):
    from fresing_render.blender import lifting_path as LP, vessel_motion as VM
    with VM.at_rest(sc):
        return LP.load_bottom(ld)


def lower_to(sc, c, ld, z):
    from fresing_render.blender import deck_example as DE
    DE.set_to(sc, c, Hoist=2000.0 + 1000.0 * (bottom(sc, ld) - z))
    W.update()
    assert bottom(sc, ld) == pytest.approx(z, abs=0.02)


def propose(sc, point):
    from fresing_render.blender import lifting_path as LP
    pr = LP.propose(sc, point=(*point, DECK))
    assert pr.ok, pr.reason
    return LP


def test_the_crane_beside_the_sea_has_no_ships_rows(SR):
    from fresing_render.blender import lifting_deck as LDK, lifting_path as LP
    sc, c, ld, _ub = alongside(SR, quay=True)
    q = next(o for o in sc.objects if "HULL.001" in o.name)
    LDK.stand_on(sc, c, q)
    W.update()
    c = W.crane(sc)
    rows = LP.live_rows(sc, c, ld, force=True)
    assert SR.stand(sc, c) is None and not {r.id for r in rows} & set(SR.IDS) and SR.sheet(sc, c, ld, rows) is None


def test_two_ships_opened_again(SR, tmp_path):
    """Held against the other vessel, saved and opened: the same rows, up to date at every frame."""
    from fresing_render.blender import lifting_path as LP
    sc, c, ld, ub = alongside(SR)
    c.sea_on = "SHIP:" + ub
    W.mode(sc, "ACTIVE")
    LP.use_animation(sc, W.film(sc, 2.0, [(W.P, "Slew", 0.2, 1.5, 10.0)]).name)
    LP.check(sc, c, ld)
    was, now = [r.to_dict() for r in LP.rows(sc)], [r.to_dict() for r in live(sc, ld).values()]
    path = str(tmp_path / "two.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, check_existing=False)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    W.update()
    assert not LP.stale(sc) and [r.to_dict() for r in LP.rows(sc)] == was
    again = [r.to_dict() for r in live(sc, sc.fresing.lifting.loads[0]).values()]
    assert [(r["id"], r["status"], r["value"]) for r in again] == [(r["id"], r["status"], r["value"]) for r in now]
    sc.frame_set(30)
    assert not LP.stale(sc)


def test_a_load_that_just_stands_on_the_other_ship(SR):
    """Off, 20 t/m: lifted off Berta it pulls x 1.5; the row says x 1.02, green."""
    sc, c, ld, _ub = alongside(SR, stiffness=20.0)
    propose(sc, (9.0, 0.0))
    lower_to(sc, c, ld, DECK)
    r = live(sc, ld)["C15"]
    assert "hangs free" not in r.words and r.status != L.OK, (r.value, r.words)


def test_a_load_on_the_other_ship_without_proposed_steps(SR):
    sc, c, ld, _ub = alongside(SR, stiffness=20.0)
    lower_to(sc, c, ld, DECK)
    r = live(sc, ld)["C15"]
    assert r.status != L.OK or "hangs free" not in r.words, (r.value, r.words)


def test_the_other_ship_sails(SR):
    from fresing_render.blender import vessel_sail as VS
    sc, c, ld, ub = alongside(SR, stiffness=20.0, daf=2.5)
    LP = propose(sc, (9.0, 0.0))
    sh = VS.ship(sc, ub)
    VS.set_line(sh, [VS.start_of(sc, sh), (160.0, 30.0), (260.0, 90.0)])
    sh.begins, sh.speed = "SAILING", 8.0
    W.update()
    LP.forget()
    look = SR.Look(sc, c, ld, SR.stand(sc, c))
    under = [look.at_end(e) for e in SR.ends(sc, look.stand, c, ld, LP.path_anim(sc)) if e.on.kind == "SHIP"]
    assert under and look.floor.get("C15") == L.NOT_CHECKED, look.more["C15"]


def test_a_load_on_the_own_deck_with_the_winch_on(SR):
    """The hook goes up and down against that deck as much as the boom's end does; the rows look at the seabed only."""
    sc, c, ld, _ub = alongside(SR, allowed=0.1)
    W.mode(sc, "ACTIVE")
    LP = propose(sc, (9.0, 0.0))
    look = SR.Look(sc, c, ld, SR.stand(sc, c))
    ends = [e for e in SR.ends(sc, look.stand, c, ld, LP.path_anim(sc)) if e.on.kind == "OWN"]
    assert ends and [look.at_end(e) for e in ends] == [None]
    assert look.floor.get("C15") == L.NOT_CHECKED and look.floor.get("C14") == L.NOT_CHECKED, (look.floor, look.more["C14"])


def path_at_ends(SR, LP, sc, c, ld, anim):
    """(look, reader, tips, hooks, the hook's speed per frame, the ends)"""
    look = SR.Look(sc, c, ld, SR.stand(sc, c))
    at, _keys, (_f0, f1) = LP.reader(sc, c)
    with SR.WS.slack(sc):
        tips, hooks, _x = SR.WS._film_places(sc, [look.stand.joint], int(f1))[look.stand.joint.name]
    rope = np.linalg.norm(tips - hooks, axis=1)
    return look, at, tips, hooks, np.abs(np.gradient(rope)) * 25.0, SR.ends(sc, look.stand, c, ld, anim)


def test_the_hoist_speed_is_in_the_lift_off(SR):
    sc, c, ld, _ub = alongside(SR, quay=True, stiffness=20.0, daf=1.42)
    sc.fresing.lifting.path_clearance = 0.5
    LP = propose(sc, (1.5, 10.0))
    LP.check(sc, c, ld)
    r = by(LP.rows(sc))["C15"]
    look, at, tips, hooks, speed, ends = path_at_ends(SR, LP, sc, c, ld, LP.path_anim(sc))
    take = next(e for e in ends if e.which == "take")
    assert take.on.kind == "STILL"
    creep = float(speed[:60].max())                          # as the slings come tight and the load leaves the quay
    assert 0.02 < creep < 0.2
    x = look.lift(at(1.0), tips[0], hooks[0], creep, look.at_end(take))
    true = K.work_out(look.deck, x).factor
    print(r.value, r.status, true)
    assert float(r.value.lstrip("× ")) >= true - 0.02 and r.status == L.RED


def test_the_pull_of_lifting_off_counts_where_it_is_lifted_off(SR):
    sc, c, ld, ub = alongside(SR, stiffness=20.0)
    c.sea_on = "SHIP:" + ub
    W.mode(sc, "ACTIVE")
    LP = propose(sc, (1.5, 10.0))
    LP.check(sc, c, ld)
    r = by(LP.rows(sc))["C15"]
    with SR.WS.slack(sc):
        _t, hooks, _x = SR.WS._film_places(sc, [W.hoist(sc)], int(r.t))[W.hoist(sc).name]
    up = float(hooks[int(r.t) - 1][2] - hooks[0][2])
    print(r.status, r.value, r.t, "hook up by", up)
    assert up < 0.5, (r.status, r.value, r.t, up)


def test_the_sheet_prints_the_speed_of_the_lift_off(SR):
    import re
    sc, c, ld, ub = alongside(SR, stiffness=20.0)
    c.sea_on = "SHIP:" + ub
    W.mode(sc, "ACTIVE")
    live(sc, ld)
    assert "lifted off" not in SR.live_how()["C15"]          # (it hangs 2.25 m over her: nothing is lifted off there)
    lower_to(sc, c, ld, DECK)
    live(sc, ld)
    how = SR.live_how()["C15"]
    pick, mass, stiff = map(float, re.search(r"× ([\d.]+) with ([\d.]+) t on (\d+) t/m", how).groups())
    v = (pick - 1.0) * math.sqrt(9.80665 * mass / stiff)     # 1 + v · √(K / m) / g, turned round
    tail = how.split("lifted off")[1]
    assert any(abs(float(x) - v) < 0.02 for x in re.findall(r"([\d.]+) m/s\b", tail)), (how, v)


# ---- beside the tester's: what the load hangs over at the pose shown (written with the repairs) ----------------------

def test_what_is_under_the_load_at_the_pose_shown(SR):
    """Without any steps: free over Berta, standing on her, and the same over a quay that lies still."""
    for quay in (False, True):
        sc, c, ld, _ub = alongside(SR, quay=quay, stiffness=20.0)
        st = SR.stand(sc, c)
        gap, on = SR.beneath(sc, st, ld)
        assert gap == pytest.approx(bottom(sc, ld) - DECK, abs=0.02) and on.kind == ("STILL" if quay else "SHIP")
        r = live(sc, ld)["C15"]
        assert r.status == L.OK and "hangs free" in r.words
        lower_to(sc, c, ld, DECK)
        r = live(sc, ld)["C15"]
        assert float(r.value.lstrip("× ")) > 1.3 and "the pull at that moment is in it" in r.words, (quay, r.value, r.words)


def test_a_load_that_is_not_on_this_hook_is_not_judged(SR):
    from fresing_render.blender import lifting_path as LP
    sc, c, ld, _ub = alongside(SR)
    ld.hung_on = "another crane"
    LP.forget()
    r = live(sc, ld)["C15"]
    assert r.status == L.NOT_CHECKED and "hangs free" not in r.words


def test_a_crane_moved_to_the_other_ship_after_the_check(SR):
    from fresing_render.blender import build, lifting_deck as LDK, lifting_path as LP, vessel_sail as VS
    sc, c, ld, ub = alongside(SR)
    LP.use_animation(sc, W.film(sc, 2.0, [(W.P, "Slew", 0.2, 1.5, 10.0)]).name)
    LP.check(sc, c, ld)
    assert not LP.stale(sc) and SR.stand(sc, c).uid != ub
    before = SR.sea(sc, SR.stand(sc, c).ship).waves
    berta = VS.ship(sc, ub)
    deck = max((o for o in build.iter_parts(sc) if (VS.ship_of(sc, o) or berta).uid == ub), key=lambda o: o.dimensions.x)
    LDK.stand_on(sc, c, deck)
    W.update()
    c = W.crane(sc)
    assert SR.stand(sc, c).uid == ub and LP.stale(sc), before


def test_a_ship_with_a_list(SR):
    """The rope leans against the crane's own upright: a crane that leans with a ship's list is never green at Rope lean."""
    sc = W.on_deck("CALM")
    c = W.crane(sc)
    fill(c)
    ld = box_on(sc)
    r = live(sc, ld)
    assert r["C12"].status == L.OK and "out of plumb" not in r["C12"].words
    c.root.rotation_euler.x += math.radians(3.0)
    W.update()
    r = live(sc, ld)
    assert r["C12"].status != L.OK and r["C11"].status != L.OK and "3.0° out of plumb" in r["C12"].words, r["C12"].words
