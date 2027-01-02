"""Supports and lashing under a load on a heavy transporter (task 0889d): core/vehicles/heavy_supports.py, support_shapes.py, heavy_lashing.py, heavy_loads/. No Blender."""

SECS = 24      # until a run has recorded it (task 1022)
import numpy as np
import pytest

pytest.importorskip("bpy")                                            # (mathutils)

from fresing_render.core.vehicles import heavy_lashing as LA, heavy_loads as HL, heavy_supports as S, looks, support_shapes as SS  # noqa: E402


def box(x0, x1, y0, y1, z0, z1):
    c = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return c[np.array(F)]


def shape(*boxes, tonnes=60.0):
    return S.Shape([(box(*b), tonnes / len(boxes)) for b in boxes], tonnes)


def of(kind, **sizes):
    v = HL.new(kind, **sizes)
    parts, w = HL.draw(v, "light"), HL.tonnes(v)
    return S.Shape([(p.V[p.T], w / len(parts)) for p in parts], w)


FLAT = (-5, 5, -1.5, 1.5, 0, 3)


@pytest.mark.parametrize("kind", list(HL.loads()))
@pytest.mark.parametrize("end", ["low", "usual", "high"])
def test_every_load_at_its_smallest_and_largest(kind, end):
    v = HL.new(kind, **{s.id: getattr(s, end) for s in HL.loads()[kind].sizes})
    parts = HL.draw(v, "light")
    assert HL.tonnes(v) > 0 and {p.mat for p in parts} <= set(looks.KEYS)
    for p in parts:
        assert np.isfinite(p.V).all() and p.T.max() < len(p.V), p.name
    assert abs(min(p.V[:, 2].min() for p in parts)) < 5.0


def test_stools_end_at_the_load():
    got = S.plan(shape(FLAT, (-5, -3, -1.5, 1.5, -.6, 0)))
    dz = got.at[2]
    stools = [p for p in got.pieces if p.kind == "stool"]
    assert len(stools) >= 4
    for p in stools:
        x = p.at[0] - got.at[0]
        under = 0.0 if x < -3 else .6                                # (above its lowest point)
        assert abs(p.at[2] + p.size["high"] - (under + dz)) < .006, (x, p.at, p.size)


def test_more_weight_more_lines_and_the_sum_is_right():
    light, heavy = S.plan(shape(FLAT, tonnes=40)), S.plan(shape(FLAT, tonnes=400))
    assert heavy.lay.count > light.lay.count
    for got, t in ((light, 40), (heavy, 400)):
        supports = sum(S.weight(p) for p in got.pieces)
        assert abs(got.per_line()[0] - (got.lay.empty + t + supports) / got.lay.count) < .6
        assert got.per_line()[0] <= got.lay.t.tonnes and "no transport plan" in got.per_line()[1]


def test_the_centre_of_gravity_comes_over_the_middle_of_the_lines():
    sh = shape((-5, 5, -1.5, 1.5, 0, 1), (3, 5, -1.5, 1.5, 1, 6), tonnes=80)
    got = S.plan(sh)
    x = np.mean([q.x for q in got.lay.lines])
    assert abs(got.at[0] + sh.cog[0] - x) < got.lay.t.spacing


def test_a_tube_lies_in_saddles_and_a_box_does_not():
    assert of("monopile").tube() is not None and shape(FLAT).tube() is None
    got = S.plan(of("monopile"))
    assert [p.kind for p in got.pieces].count("saddle") >= 2 and not [p for p in got.pieces if p.kind == "stool"]


@pytest.mark.parametrize("kind", ["stool", "tower", "cross", "along", "saddle", "cradle", "trestle", "stairs"])
def test_each_kind_of_piece_is_drawn_in_the_plans_or_by_itself(kind):
    pieces = []
    for sh, more in ((of("ship_section"), {}), (of("monopile"), {}), (of("monopile"), {"style": "cradles"}), (of("transformer"), {"style": "along"}), (of("ship_section"), {"higher": 3.0})):
        got = S.plan(sh, **more)
        pieces += got.pieces
        pieces += S.stands_under(got.pieces, got.lay, 1.0)[0] if more.get("style") != "along" else []
    found = [p for p in pieces if p.kind == kind]
    if kind == "stairs":  # Added with a click beside the bed, never by the automatic plan.
        found = [S.Piece(kind, (0.0, got.lay.wide / 2 + .42, 0.0), {"high": round(got.lay.height, 3)})]
    assert found, kind
    for p in found[:3]:
        for level in ("near", "light"):
            parts = SS.draw(p, level)
            assert parts and {q.mat for q in parts} <= set(looks.KEYS)
            assert all(np.isfinite(q.V).all() for q in parts)


@pytest.mark.parametrize("how", ["chains", "wires", "straps"])
def test_lines_go_from_an_eye_of_the_bed_and_are_the_same_on_both_sides(how):
    sh = of("monopile") if how == "straps" else of("transformer")
    got = S.plan(sh)
    ties = LA.ties(sh, got, how)
    assert len(ties) >= 2 if how == "straps" else len(ties) >= 4
    eyes = np.array([e[:3] for e in got.lay.eyes()], float)
    for t in ties:
        P = np.asarray(t.points, float)
        assert np.linalg.norm(eyes - P[0], axis=1).min() < (.7 if how == "straps" else .25), "it begins at an eye"
        assert P[:, 2].min() > got.lay.height - .4
        assert LA.draw(t, "near") and LA.draw(t, "light")
    side = [np.sign(np.asarray(t.points)[0][1]) for t in ties]
    if how != "straps":
        assert side.count(1) == side.count(-1)


def test_what_cannot_be_carried_is_said():
    with pytest.raises(ValueError, match="[a-z]{4}"):
        S.plan(shape((-10, 10, -.02, .02, 0, 3)))
