"""The kinds of fences, walls and hedges (task 1015f): each at every level, by age, along corners, slopes and gates; the table
"which kinds where"."""

from __future__ import annotations

SECS = 97      # until a run has recorded it (task 1022)

import ast
import json
from pathlib import Path

import numpy as np
import pytest

from fresing_render.core import area_pieces as A
from fresing_render.core import barrier_kinds as BK
from fresing_render.core import extra_pieces as X
from fresing_render.core import road_decks as D
from fresing_render.core import terrain as T

KINDS = tuple(BK.kinds())
OLD = ("hedge", "brick", "stone", "concrete", "wood")
LINE = ((-20.0, 0.0), (10.0, 0.0), (10.0, 20.0))
HERE = Path(BK.__file__).parent


def flat():
    t = T.Terrain.new(60, 60, 1.0)
    t.refresh_all()
    return t


def drawn(t, kind, level=BK.NORMAL, points=LINE, **kw):
    return X.shape(t, X.Barrier(points=points, style=kind, height=kw.pop("height", BK.kinds()[kind].high), id="b", **kw), level)


def tris(s) -> int:
    return int((s.total - 2).sum())


def of(s, *looks):
    """The points of the faces with these looks."""
    at = np.cumsum(s.total) - s.total
    f = np.nonzero(np.isin(s.look, [n for n, k in enumerate(s.looks) if k in looks]))[0]
    i = np.concatenate([np.arange(a, a + n) for a, n in zip(at[f], s.total[f])]) if len(f) else np.zeros(0, int)
    return s.co[s.loops[i.astype(int)]]


def test_the_list_holds_what_was_asked_for_and_the_five_old_ones():
    n = {f: sum(k.family == f for k in BK.kinds().values()) for f in BK.FAMILIES}
    assert n["fence"] >= 16 and n["wall"] >= 10 and n["hedge"] >= 8
    assert set(OLD) <= set(KINDS)                              # (saved places have them)
    names = [k.name for k in BK.kinds().values()]
    assert len(set(names)) == len(names)
    known = {k for k, *_ in BK.looks()}
    assert all(k.post[0] in known and k.about for k in BK.kinds().values())
    files = {f.stem for f in HERE.glob("*.py") if not f.stem.startswith("_")}
    assert len(files) == len(KINDS)                            # one file a kind


@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_at_every_level_new_and_neglected(kind):
    t = flat()
    k = BK.kinds()[kind]
    cost = []
    for level in (BK.FAR, BK.NORMAL, BK.CLOSE):
        for age in (0.0, 1.0):
            s = drawn(t, kind, level, age=age, gates=((12.0, 1.1, "swing", 0.0),))
            assert np.isfinite(s.co).all() and np.isfinite(s.uv).all() and s.loops.max() < len(s.co)
            assert s.tint.shape == s.co.shape and s.tint[:, 0].min() >= -0.01 and s.tint[:, 1].max() <= 1.01
            if not k.ground:                                   # nothing stands far off its line, nor hangs in the air
                q = s.co
                far = np.minimum(np.where((q[:, 0] > -21) & (q[:, 0] < 11), np.abs(q[:, 1]), 9.0), np.where((q[:, 1] > -1.5) & (q[:, 1] < 21), np.abs(q[:, 0] - 10), 9.0))
                assert far.max() < k.wide / 2 + 0.75
            assert -0.8 < s.co[:, 2].min() < 0.05 and k.high * 0.8 < s.co[:, 2].max() < k.high + 0.75
        cost.append(tris(s) / 50.0)
    assert cost[0] < 40 and cost[0] < cost[1] < cost[2]
    assert cost[1] < X.EACH[k.family] * 1.6                    # what ``levels`` reckons with


@pytest.mark.parametrize("kind", KINDS)
def test_the_same_barrier_is_drawn_the_same_and_another_number_differs(kind):
    t = flat()
    a, b, c = (drawn(t, kind, age=0.9, number=n) for n in (1, 1, 2))
    assert np.array_equal(a.co, b.co)
    assert a.co.shape != c.co.shape or not np.allclose(a.co, c.co)


def test_the_years_take_boards_and_lean_posts_and_new_ones_do_not():
    t = flat()
    top = {}
    for age in (0.0, 1.0):
        s = drawn(t, "wood", age=age, points=((-20.0, 0.0), (20.0, 0.0)))
        top[age] = s
    assert tris(top[1.0]) != tris(top[0.0]) and "bw_weed" in top[1.0].looks and "bw_weed" not in top[0.0].looks
    fresh = top[1.0].tint[:, 1]
    boards = of(top[1.0], "bw_larch")
    assert len(boards) and (fresh < 0.2).any() and (fresh > 0.8).any()                    # one put in new between grey ones
    assert np.ptp(top[0.0].tint[:, 1]) < 0.05


def test_no_stretch_goes_through_a_gate_and_a_shut_one_has_its_leaf():
    t = flat()
    for kind in KINDS:
        k = BK.kinds()[kind]
        if k.ground:
            continue
        for far_open, kept in ((1.0, True), (0.0, False)):
            s = drawn(t, kind, points=((-20.0, 0.0), (20.0, 0.0)), gates=((10.0, 1.4, "swing", far_open),), age=0.0)
            q = s.co[(np.abs(s.co[:, 0] + 10.0) < 0.45) & (np.abs(s.co[:, 1]) < 0.05) & (s.co[:, 2] > 0.1)]
            if kept or k.leaf == "none":
                assert not len(q), kind
            else:                                              # (a leaf's corners may stand at its ends only: look for its reach)
                x = s.co[(np.abs(s.co[:, 0] + 10.0) < 0.72) & (np.abs(s.co[:, 1]) < 0.06)][:, 0]
                assert np.ptp(x) > 1.2, kind


def test_a_leaf_never_swings_out_over_a_street():
    from fresing_render.core import roads as R
    t = flat()
    t.add_stamp(R.Road(points=((-25.0, 4.0), (25.0, 4.0)), width=5.0, id="road"))
    s = drawn(t, "wood", points=((-20.0, 0.0), (20.0, 0.0)), gates=((10.0, 1.9, "swing", 1.0),), age=0.0)
    assert s.co[:, 1].min() < -1.5 and s.co[:, 1].max() < 0.4


@pytest.mark.parametrize("kind", ("wood", "woven", "post_wire", "brick", "gabion", "dry_stone", "hedge", "iron_low_wall"))
def test_on_a_slope_it_follows_or_steps_and_never_floats(kind):
    t = flat()
    y, x = np.mgrid[0:t.h.shape[0], 0:t.h.shape[1]]
    t.base += (0.2 * x + 0.35 * np.sin(x / 2.5)).astype(t.base.dtype)                       # 1 in 5, with small waves
    t.refresh_all()
    s = drawn(t, kind, points=((-24.0, 1.0), (0.0, 1.0)), age=0.0)
    up = s.co[:, 2] - t.height(s.co[:, 0], s.co[:, 1])
    k = BK.kinds()[kind]
    assert up.max() < k.high + 1.3 and up.min() > -2.2
    for x in np.arange(-22.0, -1.0, 2.0):                      # its foot reaches the ground all along
        assert up[np.abs(s.co[:, 0] - x) < 1.6].min() < 0.12


def test_beech_is_brown_and_hawthorn_bare_in_winter():
    t = flat()
    assert "bw_leaf_brown" in drawn(t, "beech", season="winter").looks and "bw_leaf_beech" in drawn(t, "beech").looks
    assert tris(drawn(t, "hawthorn", season="winter")) < 1.1 * tris(drawn(t, "hawthorn"))          # (twigs cost no more than leaves)
    assert "bw_leaf_thorn" not in drawn(t, "hawthorn", season="winter").looks or len(of(drawn(t, "hawthorn", season="winter"), "bw_leaf_thorn")) < 0.1 * len(
        of(drawn(t, "hawthorn"), "bw_leaf_thorn"))
    assert drawn(t, "conifer", season="winter").looks == drawn(t, "conifer").looks


def test_a_retaining_wall_holds_the_ground_on_its_left_and_the_earth_lies_face_up():
    t = flat()
    st = t.add_stamp(X.Barrier(points=((-20.0, 0.0), (20.0, 0.0)), style="retaining", height=1.5, id="r"))
    z = t.height(np.zeros(4), np.array([-1.0, 0.0, 3.0, 25.0]))
    assert abs(z[0]) < 0.01 and abs(z[1]) < 0.05 and 1.2 < z[2] < 1.5 and abs(z[3]) < 0.01
    assert abs(t.height(np.array([-19.9]), np.array([3.0]))[0]) < 0.2                      # no cliff at its open end
    s = X.shape(t, st)
    p = of(s, "bw_soil").reshape(-1, 3, 3) if (s.total[s.look == s.looks.index("bw_soil")] == 3).all() else of(s, "bw_soil").reshape(-1, 4, 3)
    assert (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 2] > 0).mean() > 0.95
    top = p[..., 2].max()
    assert 1.2 < top <= 1.55
    kept = t.height(np.zeros(1), np.array([3.0]))[0]
    other = X.Barrier(points=((-20.0, -20.0), (20.0, -20.0)), style="brick", id="b")
    t.add_stamp(other)
    assert t.height(np.zeros(1), np.array([3.0]))[0] == kept and other.bank == 0.0


def test_the_levels_of_a_place_spend_no_more_than_they_may(monkeypatch):
    t = flat()
    for n in range(8):
        y = -26.0 + 7 * n
        t.add_stamp(X.Garden(outline=((-20, y), (20, y), (20, y + 5)), edges=(((-20, y), (20, y)),), style="hedge", height=1.6, id=f"g{n}"))
    assert set(X.levels(t).values()) == {BK.NORMAL}
    monkeypatch.setattr(X, "MOST", 3 * 40 * 2600)
    got = X.levels(t)
    assert sum(v == BK.NORMAL for v in got.values()) == 3 and got["g3"] == BK.NORMAL and got["g0"] == BK.FAR           # the middle first
    s = X.shape(t, t.stamp("g0"), got["g0"])
    assert s.level == BK.FAR and tris(s) < 2000


def test_the_table_which_kinds_where():
    W = BK.where()
    raw = json.loads((HERE / "where.json").read_text(encoding="utf-8"))
    assert raw == W
    for c, rows in W["countries"].items():
        for place, row in rows.items():
            assert place in W["places"], (c, place)
            assert row and set(row) <= set(KINDS) and all(v > 0 for v in row.values()), (c, place)
    assert set(W["countries"][""]) == set(W["places"]) and set(W["like"].values()) <= set(W["countries"])
    for c in ("NL", "BE", "DE", "DK", "NO", "SE", "GB", "IE", "FR", "ES", "PT", "IT", "PL", "US", "JP", "AU"):                # 1020d's
        assert c in W["countries"]
        for p in W["places"]:
            assert abs(sum(BK.mix(c, p).values()) - 1.0) < 1e-9
    assert BK.mix("CH", "side") == BK.mix("DE", "side") and BK.mix("XX", "back") == BK.mix("", "back")
    got = {BK.pick("GB", "field", q) for q in np.linspace(0, 1, 60)}
    assert got == set(BK.mix("GB", "field"))
    with pytest.raises(ValueError, match="no place"):
        BK.mix("NL", "moon")


def test_the_words_of_the_countries_task_and_of_a_map_name_a_kind():
    for w in ("timber", "iron", "mesh", "wall", "low_wall", "hedge", "lilly_pilly", "beech", "hornbeam", "cypress", "laurel", "privet", "hawthorn",
              "camellia", "spruce", "thuja", "oleander", "lilac", "boxwood", "mixed"):
        assert BK.of_word(w) in KINDS, w
    assert BK.of_word("none") == "" and BK.of_word("low wall", 0.0) != ""
    assert BK.of_map({"fence_type": "chain_link"}, "fence") == "chain_link"
    assert BK.of_map({"wall": "dry_stone"}, "wall") == "dry_stone" and BK.of_map({"wall": "gabion"}, "wall") == "gabion"
    assert BK.of_map({}, "wall") == "" and BK.of_map({"fence_type": "chain_link"}, "wall") == ""


def test_what_a_file_may_not_say():
    for bad in ({"style": "ivory"}, {"age": 2.0}, {"season": "monsoon"}):
        with pytest.raises((A.AreaError, T.TerrainError, ValueError)):
            X.Barrier(**{"points": LINE, "style": "wood", **bad}).check()
    st = X.Barrier(points=LINE, style="ivy", age=0.7, season="winter", number=5, id="i")
    st.check()
    back = T.stamp_from_data(json.loads(json.dumps(st.to_data())))
    assert (back.style, back.age, back.season, back.number) == ("ivy", 0.7, "winter", 5)


def test_an_old_file_without_the_new_words_still_reads():
    d = X.Barrier(points=LINE, style="hedge", id="h").to_data()
    for k in ("age", "season", "number"):
        d.pop(k)
    st = T.stamp_from_data(d)
    assert st.age == BK.AGE and st.season == "summer"


def test_the_kinds_know_no_blender():
    for f in HERE.glob("*.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in n.names] + [getattr(n, "module", "") or ""]
                assert not any(x.split(".")[0] in ("bpy", "mathutils") for x in names), f.name


def test_the_mesh_is_one_of_the_shared_library():
    M = D.Mesh()
    BK.draw(M, X._NO, flat(), LINE, True, "brick", 1.8)
    a = M.arrays()
    assert len(a["co"]) and a["colour"].shape == a["co"].shape
