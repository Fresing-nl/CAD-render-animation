"""1016b – the played crane checks on two or three AT-100s. All hand weights are kg."""
from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

import test_lifting_multi_sets as fixtures  # noqa: E402
from fresing_render.core import lifting_multi as MM, sling_standard as SS  # noqa: E402

registered = fixtures.registered


@pytest.fixture(autouse=True)
def _lift_only(monkeypatch):
    # Skip CAD weld detection on the crane models. It is unrelated to the lift.
    from fresing_render.blender import weld_cad
    monkeypatch.setattr(weld_cad, "after_import", lambda scene, root: "")
    # Exercise the actual table and its refresh. Only the middle sample matters here.
    from fresing_render.blender import lifting_multi_table as table
    monkeypatch.setattr(table, "samples", lambda lift, pr, step: [0., 50., 100.])
    monkeypatch.setattr(table, "REFINE_ROUNDS", 0)


def _company_legs(graph, sizes):
    from test_sling_steel import data
    table = data()
    table["slings"]["chain"]["rows"].append({"grade": 8, "diameter": 20, "wll": 12.5})
    std = SS.read(table, "company")
    legs = [n for n in graph.nodes if n["kind"] == "chain"]
    for node, (kind, dia) in zip(legs, sizes, strict=True):
        row = next(r for r in std.rows[SS.table_kind(kind)] if r.diameter == dia)
        node["kind"] = kind
        stamped = SS.stamp_row(node, kind, row, std)
        node.clear()
        node.update(stamped)


def _played(spreader=False, reverse=False):
    _, _, ML, S = fixtures._mods()
    if spreader:
        g, starts, ends, _ = fixtures.spreader_set()
        _company_legs(g, [("chain", 13)] * 2 + [("wire", 20)] * 2)
    else:
        g, starts, ends = fixtures.straight_set()
        sizes = [("chain", 20), ("wire", 14)]
        _company_legs(g, sizes[::-1] if reverse else sizes)
    sc, ld, it = fixtures._scene(g, ends)
    ld.mass_t = 4.0 if spreader else 4.08
    for r, start in zip(it.cranes, starts):
        S.give_start(it, r.crane, start)
        if not spreader:
            r.limit = 16.0
    S.holds_from_set(sc, it)
    lift = ML.core_lift(sc, it, with_motions=False)
    poses = MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5)
    assert not ML.propose(sc, it, poses).problems
    return sc, ld, it, ML.core_lift(sc, it)


def test_swapping_shared_spreader_starts_invalidates_both_the_bars_and_the_drawing():
    from fresing_render.blender import lifting_multi_gear as gear, lifting_multi_table as table
    _, _, ML, S = fixtures._mods()
    sc, ld, it, lift = _played(spreader=True)
    assert not it.holds and not table.stale(sc, it) and not gear.changed(it, ld)
    assert max(lift.moment(50, exact=True).angle.values()) < 1
    west, east = [r.start for r in it.cranes]
    S.give_start(it, "West", east)
    S.give_start(it, "East", west)
    assert S.holds_from_set(sc, it) == []
    # Each hook is now nearly 6 m across from the other top eye (±3 m), beyond a 3 m leg.
    crossed = ML.core_lift(sc, it).moment(50, exact=True)
    assert all(crossed.row(k, "PLUMB").status == "red" for k in ("West", "East"))
    assert (table.stale(sc, it), gear.changed(it, ld)) == (True, True)
    assert any("Propose again" in w for w in ML.problems(sc, it))
    assert table.refresh_if_stale(sc, it)
    assert not table.stale(sc, it)
    assert {k: status for k, *_, status in table.readout(sc, it, 50)} == {"West": "red", "East": "red"}
