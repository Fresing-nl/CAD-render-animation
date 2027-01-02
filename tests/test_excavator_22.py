"""The excavator of 22 t on tracks (task 0908b): its outline is the real one's, nothing touches or hangs loose in any pose, its large surfaces are even."""

SECS = 245      # until a run has recorded it (task 1022)
import itertools

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import machine_hits as H                                                 # noqa: E402
from fresing_render.core import vehicles as V                           # noqa: E402
from fresing_render.core.vehicles import kit, machine_frame as F, modular as M      # noqa: E402


def new(**choices):
    d = V.design("machine_excavator")
    return V.new(d.kind, design=d.id, **choices)


@pytest.fixture(scope="module")
def close():
    return F.make(new(), "close")


def box(m, *names, only=lambda V: slice(None)):
    P = np.concatenate([p.V for p in m.parts if any(p.name.startswith(n) for n in names)])
    P = P[only(P)]
    return P.min(0), P.max(0)


def test_its_outline_is_the_real_one_s(close):
    """Metres as in the makers' own sheets (tasks/0908/REF-excavators.md and the links on the page): within 30 mm."""
    ring = F.FRAME.layout(new()).plan.ring[0]
    cw, hood, cab = box(close, "COUNTERWEIGHT"), box(close, "HOOD"), box(close, "CAB")
    shoe = box(close, "TRACK SHOE", "TRACK LINK")
    got = {"tail": ring - cw[0][0], "under the counterweight": cw[0][2], "upper part wide": cw[1][1] - cw[0][1], "hood": hood[1][2], "cab": cab[1][2],
           "tracks wide": shoe[1][1] - shoe[0][1], "tracks long": shoe[1][0] - shoe[0][0]}
    real = {"tail": 2.85, "under the counterweight": 1.025, "upper part wide": 2.54, "hood": 2.60, "cab": 2.955, "tracks wide": 2.99, "tracks long": 4.46}
    assert {k: round(got[k] - real[k], 3) for k in real if abs(got[k] - real[k]) > .032} == {}


@pytest.mark.parametrize("raise_", (-45, 0, 30, 55))
def test_nothing_touches_from_end_to_end(raise_):
    bad = {}
    for s, c in itertools.product((-157, -120, -34), (-117, -50, 45)):
        for what, deep in H.hits(F.FRAME.layout({**new(), "to_raise": raise_, "to_stick": s, "to_curl": c})):
            bad.setdefault(what, []).append((round(deep, 3), s, c))
    assert bad == {}


@pytest.mark.parametrize("choices", ({}, {"coupler": "hitch"}, {"arm_pieces": "2"}))
def test_nothing_hangs_in_the_air(choices):
    assert H.loose(F.FRAME.layout(new(**choices))) == []


def test_every_piece_keeps_to_its_triangles():
    """Over its share a piece is thinned by itself, and that spoils how light runs over flat plates."""
    lay = F.FRAME.layout(new())
    k = {"close": 0, "near": 1}
    over = {}
    for level, i in k.items():
        for pc in lay.pieces():
            n = kit.triangles(pc.module.make(pc.v.at(level, False)).parts)
            if n > F.BUDGET[pc.kind][i] * (1.0 if pc.kind != "ram" else 1.05):
                over[level, pc.module.id] = n
    assert over == {}


@pytest.mark.parametrize("name", ("COUNTERWEIGHT", "HOOD", "CAB ROOF", "CAB SIDE", "CAB DOOR", "TANK", "OIL TANK", "TOOL BOX", "DECK"))
def test_light_runs_evenly_over_the_large_surfaces(close, name):
    """The shine's direction is the surface's own: over a large triangle it never leans further than its share of the curve (the rule of task 0885)."""
    worst = 0.0
    for p in close.parts:
        if p.name != name:
            continue
        A = p.V[p.T]
        n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
        size = np.linalg.norm(n, axis=1)
        ok = (size > 2e-4) & (n[:, 2] > -.3 * size)                   # 1 cm² and up, not its underside
        if name == "CAB ROOF":                                        # the wall of the hatch's opening lies out of sight, under the closed hatch
            c, w = A.mean(1), np.abs(n[:, 2]) < .1 * size
            ok &= ~(w & (c[:, 0] > -1.544) & (c[:, 0] < -.906) & (c[:, 1] > .461) & (c[:, 1] < 1.109))
        lean = np.degrees(np.arccos(np.clip(np.einsum("tkj,tj->tk", p.N[p.T[ok]], n[ok] / size[ok, None]), -1, 1)))
        worst = max(worst, float(lean.max(initial=0)))
    assert 0 < worst < 10.0                                            # (a quarter round has ten steps)


def test_what_hangs_stops_before_it_goes_up_into_the_links():
    for tool in ("grab_clam", "grab_peel", "auger", "magnet"):
        for curl in (-117, -60, -10):
            lay = F.FRAME.layout({**new(tool=tool), "to_raise": 20.0, "to_stick": -110.0, "to_curl": curl})
            if not lay.clashes:
                assert [h for h in H.hits(lay) if "LINK" in h[0] or "ROCKER" in h[0]] == [], (tool, curl)


def test_each_shape_is_shared():
    lay = F.FRAME.layout(new())
    assert len({(p.module.id, p.v.key()) for p in lay.pieces()}) < len(lay.pieces())
    assert M.model_of(lay.pieces()[0], "near", False, F.BUDGET) is not None


def test_every_corner_has_a_way_out(close):
    """A corner whose shine points nowhere shows as a dark spot (found in the shared kit, 0908b)."""
    lost = {}
    for m in (close, F.make(new(), "near")):
        for p in m.parts:
            n = np.linalg.norm(p.N[np.unique(p.T)], axis=1)
            if not (n > .9).all():
                lost[p.name] = int((~(n > .9)).sum())
    assert lost == {}


def test_the_handrails_on_the_deck_are_a_choice():
    """The rule of 28 December: what one sees different on real ones can be chosen. The standard draws what it drew."""
    feet = {}
    for q in ("both", "right", "none"):
        lay = F.FRAME.layout(new(body_handrails=q))
        feet[q] = sum(p.name == "RAIL FOOT" for p in F.make(new(body_handrails=q), "close").parts)
        assert H.fittings(lay) == [], q
    assert feet == {"both": 6, "right": 4, "none": 2}
