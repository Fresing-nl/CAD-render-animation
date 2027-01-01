"""What is under a trailer (task 0884d): pieces are repeated and never stretched, legs carry it, steered axles take their parts along, guards close up, and a trailer's own frame does not break the trucks."""

SECS = 41      # until a run has recorded it (task 1022)
import bpy  # noqa: F401 – first: it brings mathutils
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import modular, spec, trailer_frame as F, truck_rig


def trailer(d, **k):
    sp = V.new(spec.design(d).kind, design=d)
    for n, v in k.items():
        sp = V.change(sp, **{n: v})
    return sp


def layout(sp):
    return F.FRAME.layout(sp)


def shapes(sp, level="close", kind=None, module=None):
    """[(piece, model on the trailer)]"""
    return [(p, modular.placed(modular.model_of(p, level, True, F.BUDGET), p)) for p in layout(sp).pieces() if (kind is None or p.kind == kind) and (module is None or p.module.id == module)]


def cloud(got, *names):
    P = [q.V for _p, m in got for q in m.parts if any(q.name == n for n in names)]
    return np.concatenate(P) if P else np.zeros((0, 3))


def count(got, name):
    return sum(q.name == name for _p, m in got for q in m.parts)


def test_a_longer_bed_gets_more_pieces_not_longer_ones():
    seen = []
    for L in (8.0, 10.4, 13.6):
        sp = trailer("semi_flat_long", length=L)
        got = shapes(sp, kind="frame")
        lay, B = layout(sp), np.concatenate([cloud(got, "CROSS BEARER"), cloud(got, "NECK BEARER")])
        assert np.ptp(B[:, 0]) > L - 1.6
        X = np.unique(np.round(B[:, 0], 2))
        assert np.diff(X).max() < .75, L                                # a bearer at least every 0.75 m
        rings = [p for p in lay.pieces() if p.module.id == "rings"]
        long = [np.ptp(cloud([q], "GIRDER FLANGE")[:, 0]) for q in got]
        seen.append((len(X), len(rings), max(long)))
    assert seen[0][0] < seen[1][0] < seen[2][0] and seen[0][2] < seen[1][2] < seen[2][2]


def test_the_beams_have_real_holes_and_stay_the_same_section():
    H = []
    for L in (8.0, 13.6):
        W = cloud(shapes(trailer("semi_flat_long", length=L), kind="frame"), "GIRDER WEB")
        F_ = cloud(shapes(trailer("semi_flat_long", length=L), kind="frame"), "GIRDER FLANGE")
        H.append((round(np.ptp(F_[F_[:, 1] > 0][:, 1]), 4), round(np.ptp(W[W[:, 1] > 0][:, 1]), 4)))
    assert H[0] == H[1] and .10 < H[0][0] < .16 and H[0][1] < .013


@pytest.mark.parametrize("stand", [m.id for m in F.modules("stand") if m.make])
def test_what_it_stands_on_reaches_the_road_and_goes_up(stand):
    for d in [d.id for d in spec.designs_of("", False) if spec.get(d.kind).group == "trailer"]:
        try:
            sp = trailer(d, stand=stand)
        except ValueError:
            continue
        if sp.get("stand") != stand:
            continue
        low = {}
        for legs in ("down", "up"):
            try:
                got = shapes(V.change(sp, legs=legs), kind="legs")
            except ValueError:
                continue
            if not any(len(q.V) for _p, m in got for q in m.parts):                                               # (props are taken along on the neck)
                continue
            P = np.concatenate([q.V for _p, m in got for q in m.parts])
            low[legs] = P[:, 2].min()
        assert abs(low["down"]) < .012, (d, stand)
        assert "up" not in low or low["up"] > .12, (d, stand)
        return
    pytest.fail(f"no trailer takes {stand}")


def test_the_king_pin_is_the_size_of_the_norm():
    """ISO 337: 50.8 mm neck, 84 mm below the plate."""
    got = shapes(trailer("semi_flat_long"), kind="coupling")
    P, S = cloud(got, "KING PIN"), cloud(got, "SKID PLATE")
    assert S[:, 2].min() - P[:, 2].min() == pytest.approx(.084, abs=.003)
    r = np.hypot(P[:, 0] - (P[:, 0].max() + P[:, 0].min()) / 2, P[:, 1])
    z = P[:, 2] - P[:, 2].min()
    assert 2 * r[(z > .015) & (z < .055)].min() == pytest.approx(.0508, abs=.002)


def test_no_guard_touches_its_tyre():
    for d, k in (("semi_flat_long", {}), ("semi_curtain_long", {"guards": "wide"}), ("semi_container_long", {}), ("semi_low_ramps", {}), ("trailer_turning_flat", {})):
        sp = trailer(d, **k)
        wheels = [q for q in shapes(sp) if q[0].kind in ("wheel", "wheels")]
        G = cloud([q for q in shapes(sp, kind="shape") if q[0].module.id.startswith("guard")], "MUDGUARD")
        for w in wheels:
            T = cloud([w], "TYRE", "TREAD")
            c, r = (T.max(0) + T.min(0)) / 2, np.ptp(T[:, 2]) / 2
            g = G[(G[:, 1] > T[:, 1].min()) & (G[:, 1] < T[:, 1].max())] if len(G) else G
            if len(g):
                assert np.hypot(g[:, 0] - c[0], g[:, 2] - c[2]).min() > r + .015, d


def test_a_rail_along_the_bed_is_laid_end_to_end():
    for n, name in (("lashing_rail", "LASHING RAIL"), ("tape", "CONTOUR TAPE")):
        P = [cloud([q], name) for q in shapes(trailer("semi_flat_long", edge=[n]), module=n)]
        P = sorted((p[p[:, 1] > 0] for p in P if len(p)), key=lambda p: p[:, 0].min())
        assert len(P) > 3, n
        gaps = [b[:, 0].min() - a[:, 0].max() for a, b in zip(P, P[1:])]
        lengths = [np.ptp(p[:, 0]) for p in P]
        assert max(lengths) - min(lengths) < .002 and min(gaps) > -.002, n


def test_steered_wheels_turn_with_their_own_parts():
    sp = trailer("semi_heavy_flat")
    nodes = {q.node for p, m in shapes(sp) if p.kind in ("axle", "axles", "wheel", "wheels") for q in m.parts}
    names = {q.name for p, m in shapes(sp, kind="axles") for q in m.parts}
    assert len([n for n in nodes if n.startswith("wheel_")]) >= 16 and len(names) > 8


@pytest.mark.parametrize("d", ("semi_flat_long", "semi_container_long", "semi_low_deep", "trailer_turning_flat"))
def test_normal_keeps_the_large_pieces(d):
    c, n = (shapes(trailer(d), lv, "frame") for lv in ("close", "near"))
    big = {q.name for _p, m in c for q in m.parts if len(q.V) and np.ptp(q.V, axis=0).max() > 1.5 and np.sort(np.ptp(q.V, axis=0))[1] > .09 and not any(w in q.name for w in ("HOSE", "PIPE", "CABLE", "WELD", "RIM"))}
    assert big
    for name in big:
        P, Q = cloud(c, name), cloud(n, name)
        assert len(Q) and np.abs(np.r_[P.min(0) - Q.min(0), P.max(0) - Q.max(0)]).max() < .08, name


def test_a_truck_s_rig_does_not_trip_over_the_axles():
    """The truck's own text of its suspension stays whole when a trailer's axle in the same shelf never asked for ``axle_z``."""
    for d in ("truck_town", "truck_long_round"):
        sp = V.new("truck", design=d)
        got = truck_rig.suspension(sp, {})
        assert len(got) == len(V.design_of(sp).frame.layout(sp).xs)


@pytest.mark.parametrize("frame", [m.id for m in F.modules("frame") if m.id not in ("tray", "dolly")])
def test_a_dark_frame_is_dark(frame):
    """Container and heavy frames kept the body's paint whatever was chosen (task 0884a)."""
    for d in [d.id for d in spec.designs_of("", False) if spec.get(d.kind).group == "trailer"]:
        try:
            sp = trailer(d, frame=frame, frame_paint="dark")
        except ValueError:
            continue
        if sp.get("frame") == frame:
            left = {q.name for k in ("frame", "axles") for _p, m in shapes(sp, "near", k) for q in m.parts if q.mat == "body"}
            assert left <= {"SIDE RAIL", "END RAIL"}, frame               # (the rail round a painted bed is the bed's)
            return
    pytest.fail(f"no trailer takes {frame}")
