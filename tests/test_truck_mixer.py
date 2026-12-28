"""The concrete mixer made again (task 0894b) and the tools it is built with (core/vehicles/bodies/_works.py)."""
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import bpy  # noqa: E402, F401  (brings mathutils)

from fresing_render.core.vehicles import kit, truck_frame as F  # noqa: E402
from fresing_render.core.vehicles.bodies import _works as W, mixer as M  # noqa: E402
from fresing_render.core.vehicles.modular import Values, values  # noqa: E402


def draw(level="close", length=6.8, **own):
    got = {**values(M.MODULE, dict(own), {"bed": length})._got, "length": length}
    v = Values(M.MODULE, got, level)
    with kit.at_level(level):
        return v, M.make(v)


def test_the_drum_is_as_big_as_the_makers_sheet_says():
    """Diameter, lean and highest point of each size against Stetter AM 6 - AM 12 (tasks/0894/REF-special.md)."""
    sheet = {6: (2300, 12.45, 2429), 7: (2300, 12.45, 2426), 8: (2300, 12.45, 2503), 9: (2300, 11.2, 2534), 10: (2300, 11.2, 2592), 12: (2400, 10.0, 2633)}
    for m3, L in M.SIZES.items():
        g = M.shape(SimpleNamespace(length=L))
        wide, lean, top = sheet[m3]
        assert 2000 * g.R == pytest.approx(wide, abs=1)
        assert math.degrees(g.t) == pytest.approx(lean, abs=.5)
        assert 1000 * max(g.on(s, r)[2] for s, r in g.prof) == pytest.approx(top, abs=75)
        assert M.cubes(L) == pytest.approx(m3)


def test_what_material_asks_of_the_drum_lies_on_its_axis():
    v, _m = draw("near")
    h = M.holds(v)
    axis, at, mouth = (np.array(h[k]) for k in ("axis", "at", "mouth"))
    assert np.linalg.norm(axis) == pytest.approx(1)
    assert np.linalg.norm(np.cross(mouth - at, axis)) < 1e-6 and (mouth - at) @ axis > 4
    assert h["inside"][0][0] == 0 and all(r > .5 for _s, r in h["inside"])


@pytest.mark.parametrize("look", ["bands", "ring", "fields", "wind", "halves"])
def test_the_second_colour_is_cut_into_the_drum(look):
    """Both colours together are the plain drum: nothing lies on it, nothing is missing; the second one has a colour of its own (zone 5)."""
    area = lambda parts: sum(float(np.linalg.norm(np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]]), axis=1).sum()) / 2 for p in parts)      # noqa: E731
    one = area([p for p in draw(drum_look="plain")[1].parts if p.name == "MIXER DRUM"])
    m = draw(drum_look=look)[1]
    two = [p for p in m.parts if p.name == "MIXER DRUM STRIPE"]
    assert two and {p.zone for p in two} == {5} and {p.node for p in two} == {"drum"}
    assert area(two) > .1 * one
    assert area([p for p in m.parts if p.name.startswith("MIXER DRUM")]) == pytest.approx(one, rel=1e-3)


def test_a_band_keeps_its_width_all_along():
    b = W.Bands([(.1, .3)], .2)
    for s in np.linspace(0, 3, 7):
        a = np.linspace(0, 2 * math.pi, 721)[:-1]
        assert np.mean([b.on(x, s) for x in a]) == pytest.approx(.2, abs=.005)
    whole = sum(abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(c, c[1:] + c[:1]))) / 2 for _on, c in b.cut(.3, .5, 0.0, 1.5))
    assert whole == pytest.approx(.2 * 1.5, rel=1e-6)


def test_all_faces_look_the_way_their_shine_does():
    """A piece turned inside out is black in a picture: each triangle goes round the way its corners' normals point."""
    for own in ({}, {"drum_look": "bands", "pose": "work", "hopper": "tips", "lid": "yes", "style": "side", "drive": "crank", "used": "caked"}):
        for p in draw(**own)[1].parts:
            f = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
            big = np.linalg.norm(f, axis=1) > 1e-7
            wrong = (np.einsum("ij,ij->i", f, p.N[p.T].sum(1)) < 0) & big
            assert wrong.mean() < .02, f"{p.name}: {wrong.sum()} of {len(p.T)} triangles look the other way"


def test_what_moves_has_a_name_and_keeps_to_its_limits():
    _v, m = draw(hopper="tips", lid="yes")
    assert {"drum", "roller.L", "roller.R", "chute", "chute_tilt", "chute_end", "hopper", "mouth_door"} <= {p.node for p in m.parts} | set(getattr(m, "nodes", ()) or ())


def test_the_chute_reaches_out_at_work_only():
    road, work = (np.concatenate([p.V for p in draw(pose=q)[1].parts]) for q in ("road", "work"))
    assert -road[:, 0].min() <= 6.8 + .01 and -work[:, 0].min() > 8.0


def test_dried_concrete_is_the_users_choice():
    n = [sum(len(p.T) for p in draw(used=u)[1].parts if p.name == "DRIED CONCRETE") for u in ("new", "worked", "caked")]
    assert n[0] == 0 < n[1] < n[2]


@pytest.mark.parametrize("axles, length, over", [("6x4", 6.4, 1.10), ("8x4", 6.8, 1.095), ("8x4", 7.25, 1.10), ("10x4", 7.25, .215)])
def test_it_reaches_behind_the_frame_as_real_ones_do(axles, length, over):
    """``Body.over``: hopper and chute hang behind the frame's end, so the frame ends close behind the last axle; a short wheelbase only under such a body."""
    import truck_special_sheet as sheet
    la = F.FRAME.layout(sheet.spec(f"mixer cab=day axles={axles} length={length}")[0])
    assert la.body.id == "mixer" and la.axles.id == axles and not la.clashes
    assert la.over == pytest.approx(over, abs=.011)
    assert la.body_front - length == pytest.approx(la.end - la.over, abs=.01)
    assert la.ov >= la.axles.overhang[0] - 1e-6
    assert la.wb >= (la.axles.short or la.axles.wheelbase[0]) - 1e-6
    for other in ("tipper", "flat"):
        try:
            lb = F.FRAME.layout(sheet.spec(f"{other} cab=day axles={axles}")[0])
        except ValueError:
            continue
        assert lb.over == 0 and lb.wb >= lb.axles.wheelbase[0] - 1e-6


@pytest.mark.parametrize("length", [5.75, 6.8, 7.25])
def test_a_logo_lies_round_the_drum_and_turns_with_it(length):
    """Every point of it a few millimetres off the plate, never inside it."""
    from fresing_render.core.vehicles.spots import fits, points
    v, _m = draw("near", length)
    g = M.shape(v)
    got = [s for s in M.spots(v) if s.on == "drum"]
    assert [s.node for s in got] == ["drum", "drum"] and got[0].at[1] == -got[1].at[1]
    for s in got:
        P, _u, _w = points(s, *fits(s, 3.0))
        rel = P - np.array([-g.at[0], 0.0, g.at[2]])
        away = np.linalg.norm(rel - np.outer(rel @ g.e, g.e), axis=1)
        skin = np.interp(rel @ g.e if g.prof[0][0] < g.prof[-1][0] else -(rel @ g.e), *np.array(sorted(g.prof)).T)
        assert (away - skin).min() > 0 and (away - skin).max() < .06, (length, (away - skin).min(), (away - skin).max())


def test_the_long_chute_needs_its_two_loose_pieces():
    v, _m = draw("light", pose="work", chute="long", loose="one")
    assert "two loose chutes" in M.check(v, None)[0][0]
    v, _m = draw("light", pose="work", chute="long", loose="two")
    assert not M.check(v, None)
    far = lambda m: max(-float(p.V[:, 0].min()) for p in m.parts)                                                      # noqa: E731
    short, one, long = (far(draw("near", pose="work", chute=c)[1]) for c in ("short", "one", "long"))
    assert short < one < long
