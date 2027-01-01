"""Task 1035e: the shapes of the great bridges – sound meshes, few enough triangles, the free way measured on the shapes, moving parts that hit nothing. No Blender but its
tree of triangles."""

SECS = 18      # until a run has recorded it (task 1022)

import bpy  # noqa: F401  (mathutils comes with it)
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

import bridge_cases as BC
from fresing_render.core import bridge_build as BB
from fresing_render.core import bridge_plan as BP
from fresing_render.core.bridge_members import MATS

MOVES = [n for n in BC.CASES if BC.plan(n).spec.moves]
FIXED = [n for n in BC.CASES if n not in MOVES]


@pytest.mark.parametrize("name", BC.CASES)
def test_every_level_is_a_sound_mesh_and_lighter_than_the_one_before(name):
    p = BC.plan(name)
    n = []
    for level in ("near", "normal", "far"):
        b = BB.build(p, level)
        n.append(b.triangles)
        for d in b.parts.values():
            assert np.isfinite(d["co"]).all() and d["loops"].max() < len(d["co"]) and d["counts"].min() >= 3 and d["counts"].sum() == len(d["loops"])
            assert 0 <= d["mat"].min() and d["mat"].max() < len(MATS) and len(d["mat"]) == len(d["counts"])
        assert b.stands
    assert n[0] > 1.4 * n[1] > 1.4 * 1.4 * n[2]
    assert n[0] < 400_000 and n[2] < 35_000


def test_1400_m_within_what_was_asked():
    p = BC.plan("suspension")
    assert p.span == 1400.0
    assert BB.build(p, "near").triangles < 400_000 and BB.build(p, "far").triangles < 20_000


@pytest.mark.parametrize("name", FIXED)
def test_ships_pass_under_a_fixed_one(name):
    p = BC.plan(name)
    if p.ships is None:
        return
    high, wide = BB.free_way(BB.build(p, "near"))
    a, b = BP.clear_of(p.ships)
    assert high >= a - 0.02 and wide >= b


@pytest.mark.parametrize("name", MOVES)
def test_ships_pass_an_open_one(name):
    p = BC.plan(name)
    b = BB.build(p, "near")
    shut, open_ = BB.free_way(b, 0), BB.free_way(b, 100)
    assert open_[1] >= BP.clear_of(p.ships, True)[1]
    assert open_[0] >= BP.clear_of(p.ships)[0] > shut[0] > 0


@pytest.mark.parametrize("name", MOVES)
def test_barriers_close_before_anything_moves(name):
    b = BB.build(BC.plan(name), "normal")
    bars = [q for q in b.motions if q.part.startswith("barrier")]
    rest = [q for q in b.motions if not q.part.startswith("barrier") and q.steps]
    assert bars and rest
    assert all(q.value(18) == pytest.approx(90.0, abs=0.1) for q in bars) and all(abs(q.value(19)) < 1e-6 for q in rest)
    assert all(q.value(0) == 0 for q in b.motions if q.steps) and all(abs(q.value(100)) > 0.5 for q in rest)


def _tree(d, co):
    k = np.concatenate([[0], np.cumsum(d["counts"])])
    polys = [d["loops"][a:b].tolist() for a, b in zip(k, k[1:])]
    return BVHTree.FromPolygons(co.tolist(), polys), polys


@pytest.mark.parametrize("name", MOVES)
@pytest.mark.parametrize("detail", ["normal", "near"])
def test_what_moves_hits_nothing_on_its_way(name, detail):
    """Bearings and axles touch (at rest, or all the time at the axle itself); nothing else may."""
    b = BB.build(BC.plan(name), detail)
    go = [q.part for q in b.motions if q.kind != "STRETCH"]
    ropes = {q.part for q in b.motions if q.kind == "STRETCH"}
    axle = {("balance", "rods"), ("leaf", "rods")}
    for pc in (30, 45, 60, 80, 100):
        co = BB.posed(b, pc)
        T = {k: _tree(d, co[k]) for k, d in b.parts.items() if k not in ropes}
        for i, a in enumerate(go):
            for c in ["fixed", *go[i + 1:]]:
                u, v = a.split()[0], c.split()[0]
                if (u, v) in axle or (v, u) in axle or u == "barrier" and v == "fixed":
                    continue
                hits = T[a][0].overlap(T[c][0])
                box = lambda k, i: (co[k][T[k][1][i]].min(0), co[k][T[k][1][i]].max(0))         # noqa: E731,B023
                pts = np.array([0.5 * (np.maximum(box(a, x)[0], box(c, y)[0]) + np.minimum(box(a, x)[1], box(c, y)[1])) for x, y in hits]).reshape(-1, 3)
                q = next(m for m in b.motions if m.part == a)
                n, at = np.array(q.axis), np.array(q.at)
                off = np.linalg.norm((pts - at) - ((pts - at) @ n)[:, None] * n, axis=1) if q.kind == "ROTATE" else np.full(len(pts), 9.0)
                far = pts[off > 0.75]
                if u == "span" and q.kind == "ROTATE":      # the ring and the pin it turns on
                    far = far[np.linalg.norm(far[:, :2] - at[:2], axis=1) > 6.0]
                assert len(far) == 0, (pc, a, c, far.min(0).round(2), far.max(0).round(2))


@pytest.mark.parametrize("name", [n for n in BC.CASES if n != "aqueduct"])
def test_a_road_is_of_asphalt(name):
    """Failed for the viaduct: its narrow kerb took its road for a footpath."""
    d = BB.build(BC.plan(name), "far").parts["fixed"]
    assert (d["mat"] == MATS.index("asphalt")).any()


def test_paired_suspension_shoes_reach_the_edge_even_at_low_detail():
    """A plate whose inside stops 20 mm outside the steel lip cannot carry a hanger."""
    p = BC.plan("suspension")
    for level in ("near", "normal", "far"):
        d = BB.build(p, level).parts["fixed"]
        x, y, z = d["co"].T
        foot = float(p.road(p.mid)) - .01 * p.deck.road - .18
        # The same plate has vertices in the deck and outboard of the cable axis.
        starts = np.r_[0, d["counts"].cumsum()[:-1]]
        points = d["loops"]
        in_shoe = (abs(x) < .55) & (abs(z - foot) < .22) & (y > p.deck.half - .3)
        face = np.logical_and.reduceat(in_shoe[points], starts)
        assert np.any(face & (np.minimum.reduceat(y[points], starts) < p.deck.half - .02)
                      & (np.maximum.reduceat(y[points], starts) > p.deck.half + .4))


def test_country_changes_near_rail_even_when_road_paint_matches():
    from fresing_render.core import bridge_deck, bridge_members
    def rail(country, fine):
        w = BB.Work(BC.plan("box", country=country), fine)
        m = bridge_members.Mesh(3, fine)
        bridge_deck.railing(w, m, 30, 60, 6, 0, 1)
        return m.data()["co"]
    assert np.array_equal(rail("NL", 0), rail("GB", 0))
    assert not np.array_equal(rail("NL", 2), rail("GB", 2))


def test_both_joint_strips_clear_the_paving_on_a_grade():
    from fresing_render.core import bridge_deck, bridge_members
    p = BC.plan("suspension_old")
    x = p.supports[0]
    m = bridge_members.Mesh(3, 2)
    bridge_deck.expansion(BB.Work(p, 2), m, x, big=True)
    along, across, height = m.data()["co"].T
    for end in (-1, 1):
        outside = (along - x) * end > .39
        up = height - p.road(along) + bridge_deck.FALL * abs(across)
        assert np.min(up[outside]) < 0 < np.max(up[outside])


def test_tower_door_faces_the_landing_on_each_leg(monkeypatch):
    from fresing_render.core import bridge_close
    doors = []
    monkeypatch.setattr(bridge_close, "tower_door", lambda m, sill, up, normal: doors.append((sill, normal)))
    p = BC.plan("stayed_one")
    BB.build(p)
    assert len(doors) == 2
    for sill, normal in doors:
        assert abs(sill[0] - p.supports[1]) < .3
        assert p.deck.half < abs(sill[1]) < p.deck.half + 1
        assert sill[1] * normal[1] < 0


def test_deep_lattice_hangers_reach_the_curved_lower_chord(monkeypatch):
    from fresing_render.core import bridge_members as members
    p = BC.plan("arch_over", edits={"kind": "steel_arch", "lattice": True, "over": True, "rib": 5.8})
    assert not p.reason
    chords, ends = [], []
    original = members.lattice

    def lattice(m, lo, *args, **kwargs):
        chords.append(lo)
        return original(m, lo, *args, **kwargs)

    monkeypatch.setattr(members, "lattice", lattice)
    monkeypatch.setattr(members, "hangers", lambda m, x, y, top, *args: ends.append((x, top)))
    BB.build(p)
    assert len(ends) == 2
    for (x, top), chord in zip(ends, chords):
        assert np.max(abs(np.interp(x, chord[:, 0], chord[:, 2]) - top)) < .1
