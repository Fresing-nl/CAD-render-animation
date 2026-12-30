"""Independent tests of task 0412 (Lifting L7): the printed lift plan (PDF), the 2D drawings per step with their
measurements and the DXF export – written from the brief by a tester who did not write the code.

Modules under test: core/lifting_drawing.py, core/dxf.py, core/pdf.py, core/lifting_sheet.py (pure, hand-made steps
whose answers are worked out by hand) and blender/lifting_plan.py (Blender as a Python module, the AT-40 lifting the
pump skid along a proposed, checked path). The DXF is read back with this file's own tiny reader, the PDF with its own
xref / stream reader and with pdftoppm.

(The brief named the file tests/test_lifting_plan_independent.py; that name is task 0201's independent tests of
8 Lifting plan, so these live here.)"""

from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import zlib

import numpy as np
import pytest

from fresing_render.core import dxf as DX
from fresing_render.core import lifting
from fresing_render.core import lifting_drawing as LD
from fresing_render.core import lifting_path as P
from fresing_render.core import lifting_sheet as LS
from fresing_render.core import pdf as PDF

FORBIDDEN = re.compile(r"\b(" + "|".join(re.escape(w) for w in lifting.FORBIDDEN_WORDS) + r")\b", re.I)
PDFTOPPM = shutil.which("pdftoppm") or ("/usr/local/bin/pdftoppm" if os.path.exists("/usr/local/bin/pdftoppm") else None)
BRIEF_LAYERS = ("CRANE", "LOAD", "OBSTACLES", "ZONE", "PADS", "DIMENSIONS")


# =====================================================================================================================
# hand-made steps

def _box(lo, hi, n=4):
    """Points on the surface of a box (a grid of n per edge on each face): many points, its corners among them."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    t = np.linspace(0.0, 1.0, n)
    g = np.array([(a, b, c) for a in t for b in t for c in t])
    on = (np.isclose(g, 0) | np.isclose(g, 1)).any(axis=1)
    return lo + g[on] * (hi - lo)


def _frame(heading_deg):
    a = math.radians(heading_deg)
    h = np.array([math.cos(a), math.sin(a), 0.0])
    n = np.array([-math.sin(a), math.cos(a), 0.0])
    return h, n


def _local(pts, origin, h, n):
    """Points given in a local frame (along h, across n, up) -> world."""
    p = np.asarray(pts, float)
    return origin + p[:, :1] * h + p[:, 1:2] * n + p[:, 2:3] * np.array([0.0, 0.0, 1.0])


def _pad(name, centre, h, n, along=1.2, across=0.8, force=200e3, use=0.6, status=lifting.OK, kind="pad", lifted=False):
    c = np.asarray(centre, float)[:2]
    hh, nn = h[:2], n[:2]
    corners = [tuple(c + sa * along / 2 * hh + sb * across / 2 * nn) for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    area = along * across
    return {"kind": kind, "name": name, "corners": [list(map(float, q)) for q in corners], "force": force,
            "pressure": None if force is None else force / area, "use": use, "status": status, "lifted": lifted}


HAND = dict(R=15.0, boom_len=30.0, boom_deg=60.0, pivot_back=1.0, pivot_up=3.0, hook_z=10.0,
            cw=(-5.0, -3.0, 1.4), upper=(-2.5, 1.5, 1.2), spread=(8.0, 7.0))


def hand_step(heading=30.0, slew=(10.0, 20.0), ground=1.0, carrier=None, obstacle=True, units_title="Step A",
              pads=True, load=True):
    """A crane whose answers are known by hand (world m):

    * slew axis at ``slew``, ground at z = ``ground``; the boom's heading ``heading`` degrees from +x;
    * boom: pivot 1 m behind the slew axis, 3 m up; 30 m long at 60 deg: the tip 14 m in front of the slew axis,
      3 + 30 sin 60 = 28.98 m above the ground;
    * hook 15 m from the slew axis (radius 15), 10 m above the ground;
    * superstructure: -2.5 … 1.5 m along, +-1.2 across; counterweight -5 … -3 along, +-1.4 across: tail swing
      sqrt(5^2 + 1.4^2) = 5.1923 m;
    * four pads 8 m apart along the carrier, 7 m across, 1.2 x 0.8 m, 200 kN each (208.33 kPa);
    * a wall whose nearest point is 2.5 m from the boom.
    """
    s = np.array([slew[0], slew[1], ground])
    h, n = _frame(heading)
    hc, nc = _frame(heading if carrier is None else carrier)
    groups = []
    up = np.array([0.0, 0.0, 1.0])
    pivot = s + (-HAND["pivot_back"]) * h + HAND["pivot_up"] * up
    a = math.radians(HAND["boom_deg"])
    tip = pivot + HAND["boom_len"] * (math.cos(a) * h + math.sin(a) * up)
    # the boom: a 0.8 m wide, 1 m deep box from the pivot to the tip
    t = np.linspace(0.0, 1.0, 25)
    w = 0.4
    boom = []
    for tt in t:
        c = pivot + tt * (tip - pivot)
        for sa in (-w, w):
            for zz in (0.0,):
                boom.append(c + sa * n + zz * up)
    boom = np.array(boom)
    groups.append(LD.Group("luff", "boom", boom))
    lo, hi = HAND["upper"][0], HAND["upper"][1]
    groups.append(LD.Group("slew", "superstructure",
                           _local(_box((lo, -HAND["upper"][2], 1.5), (hi, HAND["upper"][2], 3.5)), s, h, n)))
    groups.append(LD.Group("slew", "counterweight",
                           _local(_box((HAND["cw"][0], -HAND["cw"][2], 1.5), (HAND["cw"][1], HAND["cw"][2], 3.0)),
                                  s, h, n)))
    groups.append(LD.Group("carrier", "carrier", _local(_box((-6.0, -1.3, 0.5), (6.0, 1.3, 1.5)), s, hc, nc)))
    hook = s + HAND["R"] * h + (HAND["hook_z"] - 0.0) * up
    groups.append(LD.Group("hoist", "hook", _local(_box((-0.3, -0.3, -0.5), (0.3, 0.3, 0.5)),
                                                    hook + np.array([0, 0, 0.5]), h, n)))
    if load:
        groups.append(LD.Group("Skid", "load", _local(_box((-1.0, -0.8, -3.0), (1.0, 0.8, -1.5)), hook, h, n)))
    st = LD.Step(title=units_title, frame=12.0, slew=(float(s[0]), float(s[1])), ground=float(ground),
                 hook=tuple(map(float, hook)), sheave=tuple(map(float, tip)), groups=groups)
    if pads:
        L, T = HAND["spread"]
        for name, sa, sb in (("front left", 1, 1), ("front right", 1, -1), ("rear left", -1, 1), ("rear right", -1, -1)):
            st.pads.append(_pad(name, s + sa * L / 2 * hc + sb * T / 2 * nc, hc, nc))
    if obstacle:
        # a wall 2.5 m beside the boom's middle (on its left), 4 m long along the boom, 0.3 m thick
        mid = pivot + 0.5 * (tip - pivot)
        wall_near = mid + (w + 2.5) * n
        wall = _local(_box((-2.0, 0.0, -4.0), (2.0, 0.3, 4.0)), wall_near, h, n)
        st.obstacles = [LD.Group("SITE WALL", "obstacle", wall)]
        st.nearest = {"distance": 2.5, "a": tuple(map(float, mid + w * n)), "b": tuple(map(float, wall_near)),
                      "body": "crane", "obstacle": "SITE WALL"}
        st.required = 3.05
    st.zone = [tuple(map(float, s[:2] + q)) for q in ((-12, -12), (25, -12), (25, 25), (-12, 25))]
    st.rings = [(20.0, lifting.RED), (17.0, lifting.AMBER)]
    st.path = [tuple(map(float, hook + d * n)) for d in (0.0, 1.0, 2.0)]
    st.readout = {"radius": HAND["R"], "height": HAND["hook_z"], "use": 0.734, "status": lifting.AMBER,
                  "capacity": 12000.0, "gross": 8808.0, "boom": 30.0, "boom_angle": 60.0}
    return st, dict(slew=s, h=h, n=n, hc=hc, nc=nc, hook=hook, tip=tip, pivot=pivot)


def tip_height():
    a = math.radians(HAND["boom_deg"])
    return HAND["pivot_up"] + HAND["boom_len"] * math.sin(a)


TAIL = math.hypot(5.0, 1.4)


# =====================================================================================================================
# helpers on drawings

def _all_numbers(dr):
    for e in dr.entities():
        for p in e.pts:
            for v in p:
                yield v
        yield e.r
        yield e.h
        yield e.angle
    for d in dr.dims:
        yield d.value


def _dim_line(dr, name):
    """The dimension line itself among the Dim's exploded entities: the longest DIMENSIONS line named so that is
    parallel to the measuring direction."""
    d = dr.dim(name)
    assert d is not None, f"no dimension {name!r}: {[x.name for x in dr.dims]}"
    u = np.asarray(d.along, float) if d.along is not None else np.asarray(d.p2, float) - np.asarray(d.p1, float)
    u = u / np.linalg.norm(u)
    best = None
    for e in d.entities(dr.scale):
        if e.kind != "line" or len(e.pts) != 2:
            continue
        a, b = np.asarray(e.pts[0], float), np.asarray(e.pts[1], float)
        v = b - a
        L = float(np.linalg.norm(v))
        if L < 1e-9:
            if best is None:
                best = (a, b)
            continue
        if abs(abs(float(v @ u)) / L - 1.0) < 1e-6 and (best is None or L > np.linalg.norm(best[1] - best[0])):
            best = (a, b)
    assert best is not None, f"{name}: no dimension line"
    return best, u


def _inside_convex(poly, p, tol):
    """``p`` inside the convex polygon (any orientation) or within ``tol`` of it."""
    q = np.asarray(poly, float)
    n = len(q)
    area = sum(q[i, 0] * q[(i + 1) % n, 1] - q[(i + 1) % n, 0] * q[i, 1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0
    for i in range(n):
        a, b = q[i], q[(i + 1) % n]
        e = b - a
        L = np.linalg.norm(e)
        if L < 1e-12:
            continue
        cross = (e[0] * (p[1] - a[1]) - e[1] * (p[0] - a[0])) / L * sgn
        if cross < -tol:
            return False
    return True


# =====================================================================================================================
# 1. measurements by hand

@pytest.mark.parametrize("heading", [0.0, 30.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0, 359.0])
@pytest.mark.parametrize("slew", [(0.0, 0.0), (10.0, 20.0), (-350.0, 1200.5)])
def test_measures_by_hand(heading, slew):
    st, w = hand_step(heading=heading, slew=slew, ground=1.0, carrier=heading + 17.0)
    m = LD.measures(st)
    assert m["radius"] == pytest.approx(15.0, abs=1e-6)
    assert m["hook_height"] == pytest.approx(10.0, abs=1e-6)
    assert m["tip_height"] == pytest.approx(tip_height(), abs=1e-6)
    assert m["tail_swing"] == pytest.approx(TAIL, abs=1e-6)
    assert m["spread_long"] == pytest.approx(8.0, abs=1e-6)
    assert m["spread_trans"] == pytest.approx(7.0, abs=1e-6)
    pads = {p["name"]: p for p in m["pads"]}
    assert set(pads) == {"front left", "front right", "rear left", "rear right"}
    for p in pads.values():
        assert sorted(p["size"]) == pytest.approx([0.8, 1.2], abs=1e-6)
        assert p["force_kN"] == pytest.approx(200.0)
        assert p["pressure_kPa"] == pytest.approx(200.0 / 0.96, rel=1e-9)
        assert p["use"] == pytest.approx(0.6)
    assert m["use"] == pytest.approx(0.734)
    assert m["clearance"] == pytest.approx(2.5)
    assert m["nearest"] == "SITE WALL"


def test_tail_swing_is_the_furthest_corner_of_superstructure_and_counterweight_only():
    """The boom and the carrier reach further than the counterweight: they are not the tail swing."""
    st, _w = hand_step(heading=200.0)
    st.groups.append(LD.Group("carrier2", "carrier", np.array([[st.slew[0] - 30.0, st.slew[1], 1.0]])))
    assert LD.measures(st)["tail_swing"] == pytest.approx(TAIL, abs=1e-6)
    st.groups = [g for g in st.groups if g.kind != "counterweight"]
    # the superstructure alone: its far corner -2.5 along, 1.2 across
    assert LD.measures(st)["tail_swing"] == pytest.approx(math.hypot(2.5, 1.2), abs=1e-6)


def test_radius_is_horizontal_whatever_the_height():
    st, w = hand_step(heading=45.0, slew=(3.0, -4.0), ground=-2.0)
    st.hook = (st.hook[0], st.hook[1], 500.0)
    m = LD.measures(st)
    assert m["radius"] == pytest.approx(15.0, abs=1e-6)
    assert m["hook_height"] == pytest.approx(502.0, abs=1e-6)


def test_tip_height_above_the_crane_ground_with_a_jib():
    st, w = hand_step(heading=10.0, ground=5.0)
    tip = np.asarray(w["tip"])
    jib = np.array([tip, tip + np.array([4.0, 0.0, 6.0])])
    st.groups.append(LD.Group("jib", "jib", jib))
    assert LD.measures(st)["tip_height"] == pytest.approx(tip_height() + 6.0, abs=1e-6)


def test_hook_right_at_the_slew_axis():
    st, w = hand_step(heading=120.0)
    st.hook = (st.slew[0], st.slew[1], 8.0)
    m = LD.measures(st)
    assert m["radius"] == pytest.approx(0.0, abs=1e-9)
    assert all(math.isfinite(v) for v in _all_numbers(LD.plan_view(st)))
    sv = LD.side_view(st)
    assert all(math.isfinite(v) for v in _all_numbers(sv))
    # the side view still lies in the boom's plane: the boom's tip is 14 m in front of the axis there
    boom = [e for e in sv.ents if e.layer == "CRANE" and e.name == "boom"]
    assert boom, [e.name for e in sv.ents]
    xs = [p[0] for e in boom for p in e.pts]
    assert max(xs) == pytest.approx(HAND["boom_len"] * math.cos(math.radians(60)) - 1.0, abs=0.05)
    assert sv.dim("hook height").value == pytest.approx(8.0 - 1.0, abs=1e-6)


def test_no_pads_no_obstacles_no_load():
    st, _w = hand_step(heading=250.0, obstacle=False, pads=False, load=False)
    m = LD.measures(st)
    assert m["pads"] == [] and m["spread_long"] is None and m["spread_trans"] is None
    assert m["clearance"] is None
    for dr in (LD.plan_view(st), LD.side_view(st)):
        assert all(math.isfinite(v) for v in _all_numbers(dr))
        assert dr.dim("clearance") is None
        assert not [e for e in dr.ents if e.layer == "PADS"]
        _read_dxf(LD.to_dxf(dr))


def test_an_empty_step_draws_and_writes():
    """A crane without any part (empty point sets): measures, both views, the DXF and the sheet still work."""
    st = LD.Step(title="Empty", groups=[LD.Group("x", "boom", np.zeros((0, 3))),
                                        LD.Group("y", "counterweight", np.zeros((0, 3)))],
                 obstacles=[LD.Group("w", "obstacle", np.zeros((0, 3)))])
    m = LD.measures(st)
    assert m["radius"] == 0.0 and m["hook_height"] == 0.0
    for dr in (LD.plan_view(st), LD.side_view(st)):
        assert all(math.isfinite(v) for v in _all_numbers(dr))
        _read_dxf(LD.to_dxf(dr))
    data = LS.sheet_pdf(LS.Info(), [st])
    _check_pdf_structure(data)


def test_tracks_gauge_and_length():
    """Two crawler tracks, each in 8 pieces of 0.75 m (6 m long), 1 m wide, 4.5 m apart (centre to centre), turned
    40 degrees, the crane at (5, -7)."""
    s = np.array([5.0, -7.0])
    h, n = _frame(40.0)
    pads = []
    for side, sgn in (("left", 1.0), ("right", -1.0)):
        for i in range(8):
            c = s + sgn * 2.25 * n[:2] + (-3.0 + 0.375 + i * 0.75) * h[:2]
            pads.append(_pad(f"{side} {i + 1}", c, h, n, along=0.75, across=1.0, force=50e3 + i * 1e3, kind="track"))
    st = LD.Step(title="Crawler", slew=tuple(s), hook=(s[0] + 10.0, s[1], 6.0), pads=pads)
    m = LD.measures(st)
    assert m["track_gauge"] == pytest.approx(4.5, abs=1e-6)
    assert m["track_length"] == pytest.approx(6.0, abs=1e-6)
    dr = LD.plan_view(st)
    for name, val in (("track gauge", 4.5), ("track length", 6.0)):
        (a, b), u = _dim_line(dr, name)
        assert float(np.linalg.norm(b - a)) == pytest.approx(val, abs=1e-6), name


def test_track_length_dimension_spans_a_one_piece_track():
    """A track given as one piece per side (6 m x 1 m): the length measured is 6 m and its dimension line must span
    6 m too."""
    s = np.array([0.0, 0.0])
    h, n = _frame(0.0)
    pads = [_pad("left", s + 2.25 * n[:2], h, n, along=6.0, across=1.0, kind="track"),
            _pad("right", s - 2.25 * n[:2], h, n, along=6.0, across=1.0, kind="track")]
    st = LD.Step(title="Crawler", slew=(0.0, 0.0), hook=(10.0, 0.0, 6.0), pads=pads)
    m = LD.measures(st)
    assert m["track_length"] == pytest.approx(6.0, abs=1e-6)
    (a, b), u = _dim_line(LD.plan_view(st), "track length")
    assert float(np.linalg.norm(b - a)) == pytest.approx(6.0, abs=1e-3)


def test_lifted_pad_and_missing_forces():
    st, _w = hand_step()
    st.pads[0]["force"], st.pads[0]["pressure"], st.pads[0]["lifted"] = 0.0, 0.0, True
    st.pads[1]["force"], st.pads[1]["pressure"] = None, None
    m = LD.measures(st)
    by = {p["name"]: p for p in m["pads"]}
    assert by["front left"]["lifted"] and by["front left"]["force_kN"] == 0.0
    assert by["front right"]["force_kN"] is None and by["front right"]["pressure_kPa"] is None
    dr = LD.plan_view(st)
    words = " ".join(e.text for e in dr.entities() if e.kind == "text")
    assert "lifted off" in words
    LS.sheet_pdf(LS.Info(), [st])


def test_crane_use_and_clearance_absent():
    st, _w = hand_step()
    st.readout = {}
    st.nearest = {"distance": float("inf"), "a": None, "b": None, "obstacle": ""}
    m = LD.measures(st)
    assert m["use"] is None and m["clearance"] is None
    for dr in (LD.plan_view(st), LD.side_view(st)):
        assert all(math.isfinite(v) for v in _all_numbers(dr))


# =====================================================================================================================
# 2. the drawings

@pytest.mark.parametrize("heading", [0.0, 75.0, 160.0, 200.0, 290.0])
def test_dimension_lines_span_the_measured_points(heading):
    st, w = hand_step(heading=heading, slew=(40.0, -12.0), carrier=heading + 90.0)
    s, h, n = w["slew"], w["h"], w["n"]
    pv = LD.plan_view(st)
    m = pv.measures
    # radius: from the slew axis (0, 0) to the hook, along the heading
    (a, b), u = _dim_line(pv, "radius")
    hook2 = (w["hook"] - s)[:2]
    assert abs(abs(float(u @ h[:2])) - 1.0) < 1e-9
    ends = sorted([float(a @ h[:2]), float(b @ h[:2])])
    assert ends == pytest.approx([0.0, 15.0], abs=1e-6)
    assert pv.dim("radius").value == pytest.approx(m["radius"]) == pytest.approx(15.0)
    # tail swing: from the axis to the counterweight's far corner
    (a, b), u = _dim_line(pv, "tail swing")
    assert float(np.linalg.norm(b - a)) == pytest.approx(TAIL, abs=1e-6)
    assert min(np.linalg.norm(a), np.linalg.norm(b)) == pytest.approx(0.0, abs=1e-6)
    # spreads: the pad centres' distances
    centres = {p["name"]: np.mean(np.asarray(p["corners"]), axis=0) - s[:2] for p in st.pads}
    for name, val, pair in (("outrigger spread long", 8.0, ("front left", "rear left")),
                            ("outrigger spread across", 7.0, ("front left", "front right"))):
        d = pv.dim(name)
        assert d.value == pytest.approx(val, abs=1e-6)
        (a, b), u = _dim_line(pv, name)
        assert float(np.linalg.norm(b - a)) == pytest.approx(val, abs=1e-6)
        dirn = centres[pair[0]] - centres[pair[1]]
        dirn = dirn / np.linalg.norm(dirn)
        assert abs(abs(float(u @ dirn)) - 1.0) < 1e-6, name
    # clearance: between the two points of the gap
    (a, b), u = _dim_line(pv, "clearance")
    assert float(np.linalg.norm(b - a)) == pytest.approx(2.5, abs=1e-6)
    # side view
    sv = LD.side_view(st)
    (a, b), u = _dim_line(sv, "radius")
    assert sorted([a[0], b[0]]) == pytest.approx([0.0, 15.0], abs=1e-6)
    (a, b), u = _dim_line(sv, "hook height")
    assert sorted([a[1], b[1]]) == pytest.approx([0.0, 10.0], abs=1e-6)
    (a, b), u = _dim_line(sv, "tip height")
    assert sorted([a[1], b[1]]) == pytest.approx([0.0, tip_height()], abs=1e-6)
    for name, key in (("radius", "radius"), ("hook height", "hook_height"), ("tip height", "tip_height")):
        assert sv.dim(name).value == pytest.approx(sv.measures[key], abs=1e-12)


@pytest.mark.parametrize("heading", [0.0, 90.0, 180.0, 270.0])
def test_spread_dimensions_end_on_real_pads_when_the_outriggers_differ(heading):
    """The rear outriggers only part way out (rear pads 5 m apart, front pads 7 m): wherever the boom points, each
    spread dimension runs between two real pad centres and says their distance."""
    st, w = hand_step(heading=heading, carrier=0.0)
    s = w["slew"]
    hc, nc = w["hc"], w["nc"]
    for p in st.pads:
        if p["name"].startswith("rear"):
            sb = 1.0 if p["name"].endswith("left") else -1.0
            p["corners"] = _pad(p["name"], s - 4.0 * hc + sb * 2.5 * nc, hc, nc)["corners"]
    pv = LD.plan_view(st)
    centres = [np.mean(np.asarray(p["corners"]), axis=0) - s[:2] for p in st.pads]
    for name in ("outrigger spread long", "outrigger spread across"):
        d = pv.dim(name)
        assert d is not None
        (a, b), u = _dim_line(pv, name)
        ends = sorted([float(a @ u), float(b @ u)])
        proj = sorted(float(c @ u) for c in centres)
        # the two ends are the projections of two pad centres that lie on one line along u
        hits = [c for c in centres if min(abs(float(c @ u) - e) for e in ends) < 1e-6]
        on_line = [(c1, c2) for i, c1 in enumerate(hits) for c2 in hits[i + 1:]
                   if abs(abs(float((c2 - c1) @ u)) - (ends[1] - ends[0])) < 1e-6
                   and abs(float((c2 - c1) @ np.array([-u[1], u[0]]))) < 1e-6]
        assert on_line, f"{name} (heading {heading}): its ends {ends} are not two real pads in a row ({proj})"
        assert d.value == pytest.approx(ends[1] - ends[0], abs=1e-6)


@pytest.mark.parametrize("units,expect", [("m", ["radius 15.00 m", "tail swing R 5.19 m", "clear 2.50 m",
                                                   "spread 8.00 m", "spread 7.00 m"]),
                                          ("mm", ["radius 15 000 mm", "tail swing R 5 192 mm", "clear 2 500 mm",
                                                  "spread 8 000 mm", "spread 7 000 mm"])])
def test_dimension_texts_in_m_and_mm(units, expect):
    st, _w = hand_step(heading=33.0)
    pv = LD.plan_view(st, units=units)
    words = [e.text for e in pv.entities() if e.kind == "text"]
    for x in expect:
        assert x in words, (x, words)
    sv = LD.side_view(st, units=units)
    words = [e.text for e in sv.entities() if e.kind == "text"]
    tipw = LD.length_text(tip_height(), units)
    assert f"tip {tipw}" in words and f"hook {LD.length_text(10.0, units)}" in words, words
    assert LD.length_text(12.35, "m") == "12.35 m"
    assert LD.length_text(12.35, "mm") == "12 350 mm"
    assert LD.length_text(0.0004, "mm") == "0 mm"
    assert "nan" not in LD.length_text(float("nan")).lower()


def test_plan_outline_contains_every_crane_point_seen_from_above():
    st, w = hand_step(heading=63.0, slew=(100.0, 50.0))
    pv = LD.plan_view(st)
    s = np.asarray(st.slew)
    polys = [e.pts for e in pv.ents if e.kind == "poly" and e.layer in ("CRANE", "LOAD")]
    assert polys
    for g in st.groups:
        for p in np.asarray(g.points)[:, :2] - s:
            assert any(_inside_convex(q, p, 1e-6) for q in polys), (g.kind, p)


def test_outline_of_a_long_telescopic_boom_holds_all_its_points():
    """A telescopic boom 60 m long in 5 sections whose width steps down by 4 cm each (the outline seen from above
    turns by a fraction of a degree at each step): every point of it must lie inside its drawn outline."""
    sections = []
    x = 0.0
    for i in range(5):
        half = 1.0 - 0.04 * i
        L = 12.0
        for xx in np.linspace(x, x + L, 30):
            for y in (-half, half):
                sections.append((xx, y, 2.0 + 0.3 * xx))
        x += L
    pts = np.array(sections)
    a = math.radians(37.0)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    pts = pts @ R.T
    st = LD.Step(title="Tele", hook=tuple(pts[-1] - np.array([0, 0, 5.0])), groups=[LD.Group("tele", "boom", pts)])
    pv = LD.plan_view(st)
    boom = [e.pts for e in pv.ents if e.kind == "poly" and e.name == "boom"]
    assert len(boom) == 1
    worst = 0.0
    for p in pts[:, :2]:
        if not _inside_convex(boom[0], p, 0.0):
            q = np.asarray(boom[0])
            # distance outside: to the nearest edge
            d = min(_seg_dist(p, q[i], q[(i + 1) % len(q)]) for i in range(len(q)))
            worst = max(worst, d)
    assert worst <= 0.002, f"a point of the boom lies {worst * 1000:.1f} mm outside its drawn outline"


def _seg_dist(p, a, b):
    ab = b - a
    t = float(np.clip((p - a) @ ab / max(ab @ ab, 1e-18), 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * ab)))


@pytest.mark.parametrize("heading", [20.0, 110.0, 250.0])
def test_side_view_is_in_the_booms_plane(heading):
    st, w = hand_step(heading=heading, slew=(-8.0, 3.0), ground=2.0)
    sv = LD.side_view(st)
    boom = [e for e in sv.ents if e.name == "boom"]
    assert len(boom) == 1
    pts = np.asarray(boom[0].pts)
    # across = along the heading from the slew axis, up = above the ground: the boom runs from the pivot (-1, 3)
    # to the tip (14, 28.98)
    tipx = HAND["boom_len"] * math.cos(math.radians(60)) - 1.0
    assert pts[:, 0].max() == pytest.approx(tipx, abs=1e-6)
    assert pts[:, 0].min() == pytest.approx(-1.0, abs=1e-6)
    assert pts[:, 1].max() == pytest.approx(tip_height(), abs=1e-6)
    assert pts[:, 1].min() == pytest.approx(3.0, abs=1e-6)
    hook = [e for e in sv.ents if e.name == "hook" and e.kind == "circle"]
    assert hook and hook[0].pts[0] == pytest.approx((15.0, 10.0), abs=1e-6)
    ground = [e for e in sv.ents if e.name == "ground"]
    assert ground and all(abs(p[1]) < 1e-9 for p in ground[0].pts)


def _fits(dr, box):
    lo, hi = dr.bounds()
    ext = (hi - lo) * 1000.0 / dr.scale
    return ext, np.all(ext <= np.asarray(box, float) + 1e-6)


@pytest.mark.parametrize("box", [(200.0, 150.0), (161.0, 133.0), (60.0, 40.0), (390.0, 220.0)])
@pytest.mark.parametrize("which", ["plan", "side"])
def test_the_scale_fits_the_paper_box(box, which):
    st, _w = hand_step(heading=145.0)
    dr = (LD.plan_view if which == "plan" else LD.side_view)(st, box)
    assert dr.scale in LD.SCALES
    ext, ok = _fits(dr, box)
    assert ok, f"1:{dr.scale}: the drawing is {ext[0]:.1f} x {ext[1]:.1f} mm on paper, the box {box}"
    assert tuple(dr.box) == tuple(box)


@pytest.mark.parametrize("box", [(200.0, 150.0), (161.0, 133.0), (390.0, 220.0)])
def test_the_scale_is_the_largest_drawing_that_fits(box):
    """1:N is the smallest scale of the list that fits: at the next smaller N the views no longer fit the box (less
    its margin round the drawing)."""
    st, _w = hand_step(heading=145.0)
    for view, make, build in (("plan", LD.plan_view, LD._plan), ("side", LD.side_view, LD._side)):
        dr = make(st, box)
        i = LD.SCALES.index(dr.scale)
        if i == 0:
            continue
        smaller = build(st, LD.SCALES[i - 1], "m")
        ext, ok = _fits(smaller, np.asarray(box) - 2 * LD.MARGIN)
        assert not ok, f"{view}: 1:{LD.SCALES[i - 1]} fits ({ext[0]:.1f} x {ext[1]:.1f} mm) but 1:{dr.scale} was picked"


@pytest.mark.parametrize("size", [0.05, 1.0, 400.0, 3000.0])
def test_the_scale_fits_cranes_small_and_large(size):
    """The same crane scaled from a model 5 cm long to one 3 km long: a scale of the list is found that fits the
    box (or the largest the list has)."""
    st, _w = hand_step(heading=10.0)
    k = size / 30.0

    def scaled(p):
        return tuple(np.asarray(p, float) * k)
    st2 = LD.Step(title="S", slew=scaled(st.slew), ground=st.ground * k, hook=scaled(st.hook),
                  groups=[LD.Group(g.name, g.kind, np.asarray(g.points) * k) for g in st.groups],
                  pads=[dict(p, corners=[list(np.asarray(c) * k) for c in p["corners"]]) for p in st.pads])
    for dr in (LD.plan_view(st2, (200.0, 150.0)), LD.side_view(st2, (200.0, 150.0))):
        ext, ok = _fits(dr, (200.0, 150.0))
        assert ok or dr.scale == LD.SCALES[-1], (dr.view, dr.scale, ext)
        assert all(math.isfinite(v) for v in _all_numbers(dr))


def test_draw_pdf_stays_inside_its_box():
    st, _w = hand_step(heading=300.0)
    for make, box in ((LD.plan_view, (10.0, 40.0, 160.0, 130.0)), (LD.side_view, (174.0, 40.0, 113.0, 130.0))):
        dr = make(st, box[2:])
        page = PDF.Page(297.0, 210.0)
        LD.draw_pdf(page, dr, box)
        x0, y0, bw, bh = (v * PDF.MM for v in box)
        xs, ys = [], []
        for op in page.ops:
            toks = op.split()
            if toks and toks[-1] in ("m", "l") and len(toks) == 3:
                xs.append(float(toks[0]))
                ys.append(float(toks[1]))
            elif toks and toks[-1] == "c" and len(toks) == 7:
                xs += [float(toks[i]) for i in (0, 2, 4)]
                ys += [float(toks[i]) for i in (1, 3, 5)]
        tol = 0.5
        assert min(xs) >= x0 - tol and max(xs) <= x0 + bw + tol, (min(xs), max(xs), x0, x0 + bw)
        assert min(ys) >= y0 - tol and max(ys) <= y0 + bh + tol, (min(ys), max(ys), y0, y0 + bh)


def test_a_pad_of_zero_area_draws_without_nan():
    st, _w = hand_step()
    st.pads[0]["corners"] = [st.pads[0]["corners"][0]] * 4
    st.pads[0]["pressure"] = None
    for dr in (LD.plan_view(st), LD.side_view(st)):
        assert all(math.isfinite(v) for v in _all_numbers(dr)), dr.view
    _check_pdf_structure(LS.sheet_pdf(_info(), [st]))


def test_a_broken_point_gives_no_nan_in_the_measures_the_drawing_or_the_pdf():
    """One vertex of the boom is NaN (a broken mesh): the outline already leaves it out; the tip height, the side
    view and the PDF must too (a "nan" in a PDF content stream is no number: readers stop drawing there)."""
    st, _w = hand_step()
    bad = np.asarray(st.groups[0].points).copy()
    bad[3] = (np.nan, np.nan, np.nan)
    st.groups[0] = LD.Group("luff", "boom", bad)
    m = LD.measures(st)
    for k in ("radius", "hook_height", "tip_height", "tail_swing"):
        assert m[k] is None or math.isfinite(m[k]), (k, m[k])
    for dr in (LD.plan_view(st), LD.side_view(st)):
        assert all(math.isfinite(v) for v in _all_numbers(dr)), dr.view
    data = LS.sheet_pdf(_info(), [st])
    d = _check_pdf_structure(data)
    for k, p in enumerate(d["pages"]):
        assert b"nan" not in p["content"].lower(), f"page {k + 1}: 'nan' in its drawing commands"
    _render(data, len(d["pages"]))


# =====================================================================================================================
# 3. DXF – own reader

def _read_dxf(text: str) -> dict:
    """A tiny R12 reader: checks the structure on its way and returns {"header", "tables", "entities"}."""
    assert text.isascii(), "the DXF is not plain ASCII"
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    assert len(lines) % 2 == 0, "group codes and values do not pair up"
    pairs = []
    for i in range(0, len(lines), 2):
        c = lines[i]
        assert re.fullmatch(r"\s*-?\d{1,4}", c), f"line {i + 1}: {c!r} is not a group code"
        code = int(c)
        v = lines[i + 1]
        if 10 <= code <= 59 or 210 <= code <= 239:
            fv = float(v)
            assert math.isfinite(fv), (code, v)
            v = fv
        elif 60 <= code <= 79 or 170 <= code <= 179:
            v = int(v)
        pairs.append((code, v))
    assert pairs[-1] == (0, "EOF"), pairs[-3:]
    sections = {}
    i = 0
    order = []
    while i < len(pairs) - 1:
        assert pairs[i] == (0, "SECTION"), (i, pairs[i])
        assert pairs[i + 1][0] == 2
        name = pairs[i + 1][1]
        order.append(name)
        j = i + 2
        body = []
        while pairs[j] != (0, "ENDSEC"):
            body.append(pairs[j])
            j += 1
        sections[name] = body
        i = j + 1
    assert i == len(pairs) - 1
    assert order[0] == "HEADER" and order[-1] == "ENTITIES" and "TABLES" in order
    assert order.index("TABLES") < order.index("ENTITIES")
    header = {}
    hb = sections["HEADER"]
    k = 0
    while k < len(hb):
        assert hb[k][0] == 9, hb[k]
        var = hb[k][1]
        vals = []
        k += 1
        while k < len(hb) and hb[k][0] != 9:
            vals.append(hb[k])
            k += 1
        header[var] = vals
    tables = {}
    tb = sections["TABLES"]
    k = 0
    while k < len(tb):
        assert tb[k] == (0, "TABLE"), tb[k]
        tname = tb[k + 1][1]
        k += 2
        entries = []
        cur = None
        while tb[k] != (0, "ENDTAB"):
            code, v = tb[k]
            if code == 0:
                cur = {"type": v}
                entries.append(cur)
            elif cur is not None:
                cur.setdefault(code, v)
            k += 1
        tables[tname] = entries
        k += 1
    ents = []
    poly = None
    cur = None
    for code, v in sections["ENTITIES"]:
        if code == 0:
            if v == "VERTEX":
                assert poly is not None, "a VERTEX outside a POLYLINE"
                cur = {"type": v}
                poly["vertices"].append(cur)
                continue
            if v == "SEQEND":
                assert poly is not None, "a SEQEND without its POLYLINE"
                assert len(poly["vertices"]) >= 2, "a POLYLINE with fewer than two vertices"
                poly = None
                cur = {"type": v}
                continue
            assert poly is None, f"{v} inside a POLYLINE before its SEQEND"
            cur = {"type": v}
            ents.append(cur)
            if v == "POLYLINE":
                cur["vertices"] = []
                poly = cur
            continue
        assert code not in cur, f"group code {code} twice in one {cur['type']}"
        cur[code] = v
    assert poly is None, "a POLYLINE without its SEQEND"
    return {"header": header, "tables": tables, "entities": ents, "order": order}


def _hand_dxf(units="m", heading=30.0, **kw):
    st, w = hand_step(heading=heading, **kw)
    pv = LD.plan_view(st, units=units)
    sv = LD.side_view(st, units=units)
    return st, w, pv, sv


def test_dxf_r12_structure():
    st, w, pv, sv = _hand_dxf()
    for dr in (pv, sv):
        d = _read_dxf(LD.to_dxf(dr))
        assert d["header"]["$ACADVER"] == [(1, "AC1009")]
        assert {"LTYPE", "LAYER", "STYLE"} <= set(d["tables"])
        layers = {e[2]: e for e in d["tables"]["LAYER"]}
        for ly in BRIEF_LAYERS:
            assert ly in layers, (ly, list(layers))
        ltypes = {e[2] for e in d["tables"]["LTYPE"]}
        assert "CONTINUOUS" in ltypes
        for ly in layers.values():
            assert ly[6] in ltypes and 1 <= ly[62] <= 255
        styles = {e[2] for e in d["tables"]["STYLE"]}
        for e in d["entities"]:
            assert e[8] in layers, f"{e['type']} on layer {e[8]} which the LAYER table lacks"
            if 6 in e:
                assert e[6] in ltypes
            if e["type"] == "TEXT":
                assert e.get(7, "STANDARD") in styles
                assert e[40] > 0
            assert e["type"] in ("LINE", "POLYLINE", "CIRCLE", "ARC", "TEXT", "SOLID"), e["type"]
        # extents hold every line and vertex
        lo = np.array([d["header"]["$EXTMIN"][0][1], d["header"]["$EXTMIN"][1][1]])
        hi = np.array([d["header"]["$EXTMAX"][0][1], d["header"]["$EXTMAX"][1][1]])
        for e in d["entities"]:
            pts = []
            if e["type"] == "LINE":
                pts = [(e[10], e[20]), (e[11], e[21])]
            elif e["type"] == "POLYLINE":
                pts = [(v[10], v[20]) for v in e["vertices"]]
            for p in pts:
                assert np.all(np.asarray(p) >= lo - 1e-3) and np.all(np.asarray(p) <= hi + 1e-3)


def test_dxf_coordinates_in_mm_and_dimension_texts_match():
    st, w, pv, sv = _hand_dxf(heading=212.0, slew=(55.0, -31.0))
    d = _read_dxf(LD.to_dxf(pv))
    h = w["h"][:2]
    # the hook: a circle on LOAD 15 m from the drawing's 0, 0 along the heading = 15 000 mm
    circles = [e for e in d["entities"] if e["type"] == "CIRCLE" and e[8] == "LOAD"]
    hook = [c for c in circles if np.hypot(c[10] - 15000.0 * h[0], c[20] - 15000.0 * h[1]) < 1e-3]
    assert hook, [(c[10], c[20]) for c in circles]
    # the tail swing circle: 5 192.3 mm round 0, 0
    tail = [e for e in d["entities"] if e["type"] == "CIRCLE" and abs(e[40] - TAIL * 1000.0) < 1e-2]
    assert tail and abs(tail[0][10]) < 1e-6 and abs(tail[0][20]) < 1e-6
    # every pad outline is 1 200 x 800 mm
    pads = [e for e in d["entities"] if e["type"] == "POLYLINE" and e[8] == "PADS"]
    assert len(pads) == 4
    for p in pads:
        q = np.array([(v[10], v[20]) for v in p["vertices"]])
        sides = sorted(np.linalg.norm(np.roll(q, -1, axis=0) - q, axis=1))
        assert sides == pytest.approx([800.0, 800.0, 1200.0, 1200.0], abs=1e-3)
        assert p[70] & 1, "a pad's outline is closed"
    # dimension texts: the numbers equal the measures
    texts = [e[1] for e in d["entities"] if e["type"] == "TEXT" and e[8] == "DIMENSIONS"]
    nums = {}
    for t in texts:
        mt = re.match(r"(radius|tail swing R|spread|clear)\s+([\d.]+) m$", t)
        if mt:
            nums.setdefault(mt.group(1), []).append(float(mt.group(2)))
    assert nums["radius"] == [15.0]
    assert nums["tail swing R"] == [round(TAIL, 2)]
    assert sorted(nums["spread"]) == [7.0, 8.0]
    assert nums["clear"] == [2.5]
    # side view: hook and tip heights in mm
    d = _read_dxf(LD.to_dxf(LD.side_view(st, units="mm")))
    texts = [e[1] for e in d["entities"] if e["type"] == "TEXT" and e[8] == "DIMENSIONS"]
    assert "hook 10 000 mm" in texts and f"tip {round(tip_height() * 1000):,} mm".replace(",", " ") in texts, texts


def test_dxf_dimension_line_lengths_in_mm():
    st, w, pv, sv = _hand_dxf(heading=95.0)
    d = _read_dxf(LD.to_dxf(sv))
    lines = [e for e in d["entities"] if e["type"] == "LINE" and e[8] == "DIMENSIONS"]
    verticals = sorted(round(abs(e[21] - e[20]), 3) for e in lines if abs(e[11] - e[10]) < 1e-6)
    assert 10000.0 in verticals and round(tip_height() * 1000.0, 3) in verticals, verticals


def test_dxf_solid_corner_order():
    w = DX.Writer()
    w.solid([(0, 0), (10, 0), (10, 10), (0, 10)], "X")      # a square, corners in order round it
    w.solid([(0, 0), (10, 0), (5, 8)], "X")                   # a triangle
    d = _read_dxf(w.text_file())
    sq, tri = [e for e in d["entities"] if e["type"] == "SOLID"]
    c = [(sq[10 + k], sq[20 + k]) for k in range(4)]
    # DXF's SOLID: 1-2-4-3 runs round the outline (the "bow tie" order)
    assert [c[0], c[1], c[3], c[2]] == [(0, 0), (10, 0), (10, 10), (0, 10)]
    t = [(tri[10 + k], tri[20 + k]) for k in range(4)]
    assert t[2] == t[3] == (5, 8) and t[0] == (0, 0) and t[1] == (10, 0)
    for e in (sq, tri):
        for k in range(4):
            assert (30 + k) in e


def test_dxf_polyline_nesting_and_closed_flags():
    st, w, pv, sv = _hand_dxf()
    d = _read_dxf(LD.to_dxf(pv))
    polys = [e for e in d["entities"] if e["type"] == "POLYLINE"]
    assert polys
    for p in polys:
        assert p.get(66) == 1, "POLYLINE needs 66 1 (vertices follow)"
        for v in p["vertices"]:
            assert 10 in v and 20 in v
    assert any(p[70] & 1 for p in polys if p[8] == "CRANE")
    hook_path = [p for p in polys if p[8] == "PATH"]
    assert hook_path and not (hook_path[0][70] & 1)


@pytest.mark.parametrize("name", ['Wall – 3×2 m, 90° "Nord" ä/ö (A) \\ back',
                                  "Ünterstützung – Stütze 3",
                                  "x" * 400])
def test_dxf_special_characters_and_long_names(name):
    st, w = hand_step()
    st.obstacles = [LD.Group(name, "obstacle", st.obstacles[0].points)]
    st.nearest = dict(st.nearest, obstacle=name)
    st.title = name
    for dr in (LD.plan_view(st), LD.side_view(st)):
        text = LD.to_dxf(dr, title=name)
        d = _read_dxf(text)
        texts = [e[1] for e in d["entities"] if e["type"] == "TEXT"]
        assert texts
        for t in texts:
            assert t.isascii()
            assert len(t) <= 255, f"a TEXT of {len(t)} characters (R12 takes 255 at most)"
        if name.startswith("Wall"):
            assert any(t.startswith('Wall - 3x2 m, 90%%d "Nord" ?/? (A) \\ back') for t in texts), texts


def test_dxf_percent_signs_in_a_name_are_not_control_codes():
    """AutoCAD reads "%%c", "%%u" … in a TEXT as a symbol / underline: a name holding "%%" must come out as it was
    typed ("%%%" is AutoCAD's own percent sign)."""
    w = DX.Writer()
    w.text((0, 0), "Load 100%%u", 2.5, "NOTES")
    d = _read_dxf(w.text_file())
    t = d["entities"][0][1]
    assert "%%u" not in t.replace("%%%", ""), t


def test_dxf_written_file_is_crlf_ascii(tmp_path):
    w = DX.Writer({"CRANE": (5, "CONTINUOUS")})
    w.line((0, 0), (1000, 0), "CRANE")
    p = w.write(str(tmp_path / "x.dxf"))
    raw = open(p, "rb").read()
    assert raw.decode("ascii")
    assert b"\r\n" in raw and b"\n" not in raw.replace(b"\r\n", b"")
    _read_dxf(raw.decode("ascii"))


# =====================================================================================================================
# 4. PDF – own reader

def _check_pdf_structure(data: bytes) -> dict:
    assert data.startswith(b"%PDF-1."), data[:10]
    assert data.rstrip().endswith(b"%%EOF")
    m = re.search(rb"startxref\s+(\d+)\s+%%EOF\s*$", data)
    assert m, "no startxref"
    xref = int(m.group(1))
    assert data[xref:xref + 4] == b"xref", data[xref:xref + 20]
    head = re.match(rb"xref\s+0\s+(\d+)\s*\n", data[xref:])
    assert head
    n = int(head.group(1))
    pos = xref + head.end()
    rows = [data[pos + 20 * i: pos + 20 * (i + 1)] for i in range(n)]
    for r in rows:
        assert len(r) == 20 and re.fullmatch(rb"\d{10} \d{5} [nf] ?\r?\n?", r), r
    assert rows[0].startswith(b"0000000000 65535 f")
    objs = {}
    for i, r in enumerate(rows[1:], start=1):
        off = int(r[:10])
        assert data[off:].startswith(f"{i} 0 obj".encode()), (i, off, data[off:off + 20])
        end = data.find(b"endobj", off)
        objs[i] = data[off:end]
    tr = data[pos + 20 * n:]
    mt = re.search(rb"trailer\s*<<(.*?)>>\s*startxref", tr, re.S)
    assert mt
    size = int(re.search(rb"/Size\s+(\d+)", mt.group(1)).group(1))
    assert size == n
    root = int(re.search(rb"/Root\s+(\d+)\s+0\s+R", mt.group(1)).group(1))
    assert b"/Type /Catalog" in objs[root]
    # every reference points at an object that exists; every stream's /Length is right
    for i, body in objs.items():
        for ref in re.findall(rb"(\d+) 0 R", body):
            assert int(ref) in objs, (i, ref)
        ms = re.search(rb"/Length (\d+)\s*>>\s*stream\r?\n", body)
        if ms:
            L = int(ms.group(1))
            start = ms.end()
            assert body[start + L:].lstrip().startswith(b"endstream"), f"object {i}: /Length {L} is wrong"
    pages_id = int(re.search(rb"/Pages\s+(\d+)\s+0\s+R", objs[root]).group(1))
    kids = [int(k) for k in re.findall(rb"(\d+) 0 R", re.search(rb"/Kids\s*\[(.*?)\]", objs[pages_id]).group(1))]
    count = int(re.search(rb"/Count\s+(\d+)", objs[pages_id]).group(1))
    assert count == len(kids)
    pages = []
    for k in kids:
        body = objs[k]
        assert b"/Type /Page" in body
        mb = [float(x) for x in re.search(rb"/MediaBox\s*\[([^\]]*)\]", body).group(1).split()]
        cid = int(re.search(rb"/Contents\s+(\d+)\s+0\s+R", body).group(1))
        cb = objs[cid]
        ms = re.search(rb"/Length (\d+)\s*>>\s*stream\r?\n", cb)
        raw = cb[ms.end(): ms.end() + int(ms.group(1))]
        content = zlib.decompress(raw) if b"/FlateDecode" in cb else raw
        pages.append({"mediabox": mb, "content": content, "text": _page_words(content), "body": body})
    return {"pages": pages, "objs": objs}


def _unescape(s: bytes) -> str:
    out = bytearray()
    i = 0
    while i < len(s):
        c = s[i]
        if c == 0x5C and i + 1 < len(s):
            nxt = s[i + 1]
            out.append({ord("n"): 10, ord("r"): 13, ord("t"): 9}.get(nxt, nxt))
            i += 2
            continue
        out.append(c)
        i += 1
    return out.decode("cp1252", errors="replace")


def _page_words(content: bytes) -> list:
    """The strings a page shows (Tj), in order."""
    out = []
    for m in re.finditer(rb"\(((?:\\.|[^\\()])*)\)\s*Tj", content, re.S):
        out.append(_unescape(m.group(1)))
    return out


def _rows(n):
    st = [lifting.OK, lifting.AMBER, lifting.RED, lifting.NOT_CHECKED]
    return [P.Row(id=f"C{i}", title=f"Check number {i}", status=st[i % 4], use=0.01 * i, value=f"{i}.0 t",
                  limit="24.0 t", words=f"Row {i}: the hook load against the chart at this radius, worded at length "
                                        f"so that it wraps onto a second line in its cell.", t=float(i)) for i in range(n)]


def _info(**kw):
    base = dict(title="Lift plan – Skid", project="Pump house", lift="Lift Skid", crane="AT-40", load="Skid, 8.40 t",
                rigging="4-leg sling set, 4 legs (4 taut)", date="2026-11-29 10:15", version="0.2.999",
                lines=[("Crane", "AT-40"), ("Load", "Skid, 8.40 t")], rows=_rows(5), notes=["A note."], units="m")
    base.update(kw)
    return LS.Info(**base)


@pytest.mark.parametrize("paper,size", [("A4", (841.89, 595.28)), ("A3", (1190.55, 841.89))])
def test_pdf_structure_pages_and_mediabox(paper, size):
    steps = [hand_step(heading=a, units_title=f"Step {i}")[0] for i, a in enumerate((0.0, 120.0, 240.0))]
    data = LS.sheet_pdf(_info(), steps, paper)
    d = _check_pdf_structure(data)
    assert len(d["pages"]) == 1 + 3
    for p in d["pages"]:
        assert p["mediabox"][:2] == [0.0, 0.0]
        assert p["mediabox"][2] == pytest.approx(size[0], abs=0.01)
        assert p["mediabox"][3] == pytest.approx(size[1], abs=0.01)


def test_pdf_title_block_and_words_on_every_page():
    steps = [hand_step(heading=a, units_title=f"Step {i}")[0] for i, a in enumerate((10.0, 100.0))]
    info = _info()
    d = _check_pdf_structure(LS.sheet_pdf(info, steps, "A4"))
    n = len(d["pages"])
    for k, p in enumerate(d["pages"]):
        words = " ".join(p["text"])
        for need in ("Project", "Pump house", "Lift Skid", "AT-40", "Skid, 8.40 t", "2026-11-29 10:15", "Approved by",
                     "Prepared with", "Fresing Render", f"{k + 1} of {n}", "Rigging"):
            assert need in words, (k, need)
        assert lifting.SAMPLE_PAGE_MARK not in words
        assert not FORBIDDEN.search(lifting.without_signoff(words)), FORBIDDEN.search(lifting.without_signoff(words))
    first = " ".join(d["pages"][0]["text"])
    for r in info.rows:
        assert r.title in first
    for s in steps:
        assert s.title in first
    for k, s in enumerate(steps):
        words = " ".join(d["pages"][1 + k]["text"])
        assert s.title in words and "Plan view" in words and "Side view" in words
        assert "15.00 m" in words and "10.00 m" in words, words


def test_pdf_sample_mark_on_every_page_also_follow_on_pages():
    steps = [hand_step(heading=float(a), units_title=f"Step {i}")[0] for i, a in enumerate(range(0, 360, 9))]
    assert len(steps) == 40
    info = _info(sample=True, rows=_rows(60), notes=[f"Note {i}: words." for i in range(30)])
    data = LS.sheet_pdf(info, steps, "A4")
    d = _check_pdf_structure(data)
    pages = d["pages"]
    assert len(pages) >= 2 + 40, len(pages)
    cover = len(pages) - 40
    for k, p in enumerate(pages):
        words = " ".join(p["text"])
        assert lifting.SAMPLE_PAGE_MARK in words, f"page {k + 1} has no SAMPLE mark"
        assert f"{k + 1} of {len(pages)}" in words
    cover_words = " ".join(w for p in pages[:cover] for w in p["text"])
    for r in info.rows:
        assert r.title in cover_words, r.title
    for s in steps:
        assert s.title in cover_words, s.title
    for nt in info.notes:
        assert nt in cover_words, nt
    for k in range(40):
        assert f"Step {k + 1} of 40" in " ".join(pages[cover + k]["text"])
    _render(data, len(pages))


def test_pdf_forbidden_words_never_in_the_apps_own_words():
    st, _w = hand_step()
    info = _info(rows=[], notes=[], lines=[])
    d = _check_pdf_structure(LS.sheet_pdf(info, [st]))
    for p in d["pages"]:
        words = " ".join(p["text"])
        assert not FORBIDDEN.search(lifting.without_signoff(words)), FORBIDDEN.search(lifting.without_signoff(words)).group(0)


def test_pdf_special_characters_and_parentheses():
    nasty = 'Proj (A)) \\ (( – 3×2 m 90° ä "q" é ≤ 漢'
    st, _w = hand_step(units_title=nasty)
    info = _info(project=nasty, lift=nasty, crane="AT-40 (sample)", load="Skid \\ 8 t", notes=[nasty],
                 lines=[(nasty, nasty)])
    data = LS.sheet_pdf(info, [st], "A3")
    d = _check_pdf_structure(data)
    words = " ".join(w for p in d["pages"] for w in p["text"])
    assert 'Proj (A)) \\ (( – 3×2 m 90° ä "q" é' in words, words[:400]
    # every content stream's text operators still balance
    for p in d["pages"]:
        c = p["content"]
        assert c.count(b"BT") == c.count(b"ET")
    _render(data, len(d["pages"]))


def test_pdf_picture_of_the_wrong_size_is_refused():
    doc = PDF.Document()
    with pytest.raises(ValueError):
        doc.add_image(b"\x00" * 10, 4, 4)
    st, _w = hand_step()
    with pytest.raises(ValueError):
        LS.sheet_pdf(_info(picture=(b"\x00" * 30, 10, 10)), [st])


def test_pdf_with_a_picture_renders():
    st, _w = hand_step()
    w, h = 64, 40
    rgb = b"".join(bytes((x * 4 % 256, y * 6 % 256, 128)) for y in range(h) for x in range(w))
    data = LS.sheet_pdf(_info(picture=(rgb, w, h)), [st], "A4")
    d = _check_pdf_structure(data)
    assert any(b"/Subtype /Image" in o for o in d["objs"].values())
    assert b"/XObject" in d["pages"][0]["body"]
    _render(data, len(d["pages"]))


def test_pdf_empty_sheet_and_no_steps():
    data = LS.sheet_pdf(LS.Info(), [])
    d = _check_pdf_structure(data)
    assert len(d["pages"]) == 1
    _render(data, 1)


_OPS = {b"q", b"Q", b"cm", b"w", b"J", b"j", b"d", b"RG", b"rg", b"G", b"g", b"m", b"l", b"c", b"h", b"re", b"S",
        b"s", b"f", b"F", b"f*", b"B", b"B*", b"b", b"n", b"W", b"W*", b"BT", b"ET", b"Tf", b"Td", b"TD", b"Tm", b"Tj",
        b"TJ", b"TL", b"Tc", b"Tw", b"Tz", b"T*", b"'", b'"', b"Do", b"gs", b"M", b"i", b"ri", b"Ts", b"Tr"}


def _check_content(data: bytes, pages: int):
    """Without pdftoppm (GitHub's runners): every page's drawing commands read as a PDF reader would read them –
    numbers finite, strings closed, only known operators, q/Q and BT/ET balanced (task 0412)."""
    d = _check_pdf_structure(data)
    assert len(d["pages"]) == pages, (len(d["pages"]), pages)
    # a stream's bytes are its /Length: a compressed stream may end in a byte 13 (\r), which "\r?\nendstream" took
    # away – about one run in 40 failed with "incomplete or truncated stream" (task 0341's full run)
    streams = [zlib.decompress(data[m.end():m.end() + int(re.search(rb"/Length (\d+)", m.group(1)).group(1))]) for m in
               re.finditer(rb"\d+ 0 obj\s*<<((?:(?!endobj).)*?)>>\s*stream\r?\n", data, re.S)
               if data[m.end():m.end() + 1] == b"x" and b"/Image" not in m.group(1)]  # the pages' drawing, not pictures
    assert len(streams) >= pages
    tok = re.compile(rb"\s*(?:(\((?:\\.|[^\\)])*\))|(/[^\s/\[\]()<>]+)|([-+]?(?:\d+\.?\d*|\.\d+))|(\[|\])|([A-Za-z*'\"]+))",
                     re.S)
    for st in streams:
        q = bt = 0
        pos = 0
        while pos < len(st):
            if st[pos:].strip() == b"":
                break
            m = tok.match(st, pos)
            assert m and m.end() > pos, st[pos:pos + 40]
            pos = m.end()
            num, op = m.group(3), m.group(5)
            if num is not None:
                assert math.isfinite(float(num)), num
            if op is not None:
                assert op in _OPS, op
                q += {b"q": 1, b"Q": -1}.get(op, 0)
                bt += {b"BT": 1, b"ET": -1}.get(op, 0)
                assert q >= 0 and bt in (0, 1), (op, q, bt)
        assert q == 0 and bt == 0, (q, bt)


def _render(data: bytes, pages: int):
    if PDFTOPPM is None:                     # GitHub's runners have no poppler: read the drawing commands instead
        _check_content(data, pages)
        return
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "x.pdf")
        open(src, "wb").write(data)
        r = subprocess.run([PDFTOPPM, "-r", "12", "-png", src, os.path.join(tmp, "p")], capture_output=True,
                           text=True, timeout=120)
        assert r.returncode == 0, r.stderr
        assert not r.stderr.strip(), r.stderr
        got = [f for f in os.listdir(tmp) if f.endswith(".png")]
        assert len(got) == pages, (len(got), pages)


def test_pdftoppm_renders_a4_and_a3():
    steps = [hand_step(heading=a, units_title=f"Step {i}")[0] for i, a in enumerate((45.0, 225.0))]
    for paper in ("A4", "A3"):
        data = LS.sheet_pdf(_info(sample=True), steps, paper)
        _render(data, 3)


# =====================================================================================================================
# 5. in the app (Blender as a Python module)

def _bpy():
    return pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    """The AT-40 with the pump skid on its hook and a wall, its project saved; nothing proposed yet."""
    bpy = _bpy()
    import sys
    import fresing_render
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import test_lifting_zones_app as A
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    from fresing_render.blender import lifting as BL
    sc, c, ld = A._skid_on_at40()
    d = tmp_path_factory.mktemp("lift app")
    out = d / "outputs"
    out.mkdir()
    sc.fresing.out_folder = str(out)
    hook = BL.hook_world(sc, c)
    A._wall(sc, (hook[0] - 4.0, hook[1] + 6.0, 0.0), (hook[0] + 4.0, hook[1] + 6.4, 6.0), "SITE WALL")
    proj = str(d / "my lift.blend")
    bpy.ops.wm.save_as_mainfile(filepath=proj)
    sc = bpy.context.scene
    yield {"scene": sc, "hook": np.array(hook), "dir": str(d), "proj": proj}
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _app_mods():
    from fresing_render.blender import animation
    from fresing_render.blender import lifting as BL
    from fresing_render.blender import lifting_path as LP
    from fresing_render.blender import lifting_plan as PL
    from fresing_render.blender import lifting_zones as LZ
    return BL, LP, PL, LZ, animation


def test_app_1_not_checked_one_step_the_pose_shown(app):
    BL, LP, PL, LZ, animation = _app_mods()
    sc = app["scene"]
    st, words = PL.steps(sc)
    assert len(st) == 1 and st[0].frame is None
    assert "pose shown" in st[0].title.lower()
    c = BL.active_crane(sc)
    ld = BL.active_load(sc)
    ro = BL.readout(sc, c, ld)
    m = LD.measures(st[0])
    assert m["radius"] == pytest.approx(ro.radius, abs=1e-3)
    assert m["hook_height"] == pytest.approx(ro.height, abs=1e-3)
    LP.forget()
    rows = {r.id: r for r in LP.live_rows(sc, force=True)}
    clr = rows.get("CLR")
    assert clr is not None and clr.status != lifting.NOT_CHECKED, clr
    assert m["nearest"] == "SITE WALL" and "SITE WALL" in clr.words
    assert m["clearance"] == pytest.approx(float(clr.value.split()[0]), abs=0.006), (m["clearance"], clr.value)


def test_app_2_tail_swing_from_the_parts_that_slew(app):
    """At the pose shown: the tail swing equals the furthest vertex of what turns with the slew joint itself (not
    the boom), measured from its mesh here."""
    BL, LP, PL, LZ, animation = _app_mods()
    from mathutils import Vector
    sc = app["scene"]
    c = BL.active_crane(sc)
    st, _w = PL.steps(sc)
    m = LD.measures(st[0])
    rig = BL.rig_of(c)
    slew = rig.role["slew"]
    pre = BL.prefix(c)
    s = np.asarray(st[0].slew)
    best = 0.0
    for ob in c.root.children_recursive:
        if ob.type != "MESH" or not LZ._visible(ob):
            continue
        j = LZ.carrier_joint(sc, ob)
        if j is None or j.name != pre + str(slew):
            continue
        for v in ob.data.vertices:
            p = np.array(ob.matrix_world @ Vector(v.co))
            best = max(best, float(np.hypot(*(p[:2] - s))))
    assert best > 1.0
    assert m["tail_swing"] == pytest.approx(best, abs=0.02), (m["tail_swing"], best)


@pytest.fixture(scope="module")
def checked(app):
    BL, LP, PL, LZ, animation = _app_mods()
    sc = app["scene"]
    hook = app["hook"]
    pt = np.array((hook[0] + 3.0, hook[1] - 5.0, 0.0))
    assert LP.propose(sc, point=tuple(pt)).ok
    st0, _w = PL.steps(sc)
    LP.check(sc)
    return {"proposed_only": st0}


def test_app_3_proposed_but_not_checked_is_the_pose_shown(app, checked):
    st0 = checked["proposed_only"]
    assert len(st0) == 1 and st0[0].frame is None


def _expected_steps(sc, LP, animation):
    a = LP.path_anim(sc)
    ends = {}
    for b in a.blocks:
        if not b.enabled:
            continue
        label = animation.block_label(b, sc)
        assert label.startswith(LP.PREFIX)
        label = re.sub(r"\s+\d+\s*/\s*\d+(\s+[a-z]+)?$", "", label[len(LP.PREFIX):])
        ends[label] = max(ends.get(label, 0.0), animation.block_end(b))
    return a, sorted(ends.items(), key=lambda kv: kv[1])


def test_app_4_steps_are_the_pick_and_the_end_of_each_step(app, checked):
    BL, LP, PL, LZ, animation = _app_mods()
    sc = app["scene"]
    st, words = PL.steps(sc)
    a, exp = _expected_steps(sc, LP, animation)
    # task 0852m: taking the load and setting it down are on the sheet already, as Pick and as the end of Lower
    assert [lab for lab, _e in exp][0] == "Take the load" and [lab for lab, _e in exp][-1] == "Set down"
    exp = exp[1:-1]
    assert len(exp) >= 2
    assert len(st) == 1 + len(exp), ([s.title for s in st], exp)
    # task 0962: the pick is the frame the load comes off the ground, not the animation's first frame
    from fresing_render.blender import lifting_landing
    assert st[0].title == "Pick" and st[0].frame == pytest.approx(lifting_landing.span(sc, BL.active_crane(sc))[0])
    assert st[0].frame > sc.frame_start
    for s in st[1:]:
        assert not re.search(r"\d+\s*/\s*\d+$", s.title), s.title
    titles = [s.title.lower() for s in st[1:]]
    assert titles == [lab.lower() for lab, _e in exp]
    frames = [s.frame for s in st]
    assert frames == sorted(frames) and len(set(frames)) == len(frames)
    # the last step ends at the set-down (the animation's tail after it is no step)
    fps = animation.fps_of(a)
    assert frames[-1] == pytest.approx(sc.frame_start + exp[-1][1] * fps, abs=0.51)
    assert frames[-1] <= sc.frame_end
    # each step drawn where its joints have arrived: the values there are the step's targets
    at, _keys, _r = LP.reader(sc, BL.active_crane(sc))
    c = BL.active_crane(sc)
    pre = BL.prefix(c)
    for s, (label, end) in zip(st[1:], exp):
        vals = at(s.frame)
        for b in a.blocks:
            lab = re.sub(r"\s+\d+\s*/\s*\d+(\s+[a-z]+)?$", "", animation.block_label(b, sc)[len(LP.PREFIX):])
            if lab != label or animation.block_end(b) < end - 1e-6:
                continue
            name = b.joint[len(pre):]
            from fresing_render.blender import joints
            j = joints.find(sc, b.joint)
            want = math.degrees(b.to_angle) if j.kind == "ROTATE" else b.to_dist * 1000.0
            tol = 0.05 if j.kind == "ROTATE" else 1.0
            assert vals[name] == pytest.approx(want, abs=tol), (s.title, name, vals[name], want)


def test_app_5_each_steps_numbers_are_the_apps_own_readout(app, checked):
    BL, LP, PL, LZ, animation = _app_mods()
    from fresing_render.core import lifting_reach as LR
    from fresing_render.core import lifting_zones as Z
    sc = app["scene"]
    c, ld = BL.active_crane(sc), BL.active_load(sc)
    rig = BL.rig_of(c)
    at, _k, _r = LP.reader(sc, c)
    st, _w = PL.steps(sc)
    # Read the app at the pictured moment. At frame one the bed can still carry the load.
    here, sub = sc.frame_current, sc.frame_subframe
    for s in st:
        sc.frame_set(int(s.frame), subframe=s.frame % 1)
        ck = LP.checks(sc, c, ld, clearance=False)
        vals = at(s.frame)
        r, z = rig.radius_height(vals)
        m = LD.measures(s)
        assert m["radius"] == pytest.approx(r, abs=2e-3), s.title
        assert m["hook_height"] == pytest.approx(z, abs=2e-3), s.title
        ro = LR.readout(rig, vals, ck.charts, BL.setup(sc, c), load_kg=ck.plan.load_kg,
                        contingency=ck.plan.contingency, hook_block_kg=ck.plan.hook_block_kg,
                        rigging_kg=ck.plan.rigging_kg)
        if ro.use is not None:
            assert m["use"] == pytest.approx(ro.use, abs=1e-9), s.title
        fp = {p.name: p for p in Z.footprint(ck, vals)}
        assert {p["name"] for p in m["pads"]} == set(fp), s.title
        for p in m["pads"]:
            assert p["force_kN"] * 1000.0 == pytest.approx(fp[p["name"]].force, rel=1e-6, abs=1.0), (s.title, p["name"])
            if fp[p["name"]].pressure is not None:
                assert p["pressure_kPa"] * 1000.0 == pytest.approx(fp[p["name"]].pressure, rel=1e-6)
    sc.frame_set(here, subframe=sub)


def test_app_6_drawings_of_each_step(app, checked):
    BL, LP, PL, LZ, animation = _app_mods()
    sc = app["scene"]
    st, _w = PL.steps(sc)
    u = PL.units(sc)
    for s in st:
        pv, sv = LD.plan_view(s, units=u), LD.side_view(s, units=u)
        for dr in (pv, sv):
            assert all(math.isfinite(v) for v in _all_numbers(dr)), (s.title, dr.view)
            ext, ok = _fits(dr, dr.box)
            assert ok, (s.title, dr.view, dr.scale, ext)
        kinds = {e.name.split(" ")[0] for e in pv.ents if e.layer == "CRANE"}
        assert "boom" in kinds and any(k in kinds for k in ("superstructure", "counterweight")), kinds
        assert [e for e in pv.ents if e.layer == "LOAD" and e.kind == "poly"], "the load is drawn"
        assert [e for e in pv.ents if e.layer == "PADS" and e.kind == "poly"], "the pads are drawn"
        assert [e for e in pv.ents if e.layer == "OBSTACLES"], "the wall is drawn"
        # the crane's points seen from above lie inside its outline
        polys = [e.pts for e in pv.ents if e.kind == "poly" and e.layer in ("CRANE", "LOAD")]
        so = np.asarray(s.slew)
        for g in s.groups:
            for p in np.asarray(g.points)[:, :2] - so:
                assert any(_inside_convex(q, p, 5e-3) for q in polys), (s.title, g.kind, p)
        # the load hangs under the hook and the boom carries the hoist's sheave, at every step
        hook = np.asarray(s.hook)
        load = [g for g in s.groups if g.kind == "load"]
        assert load, s.title
        lp = np.vstack([np.asarray(g.points) for g in load])
        assert float(np.hypot(*(lp[:, :2].mean(axis=0) - hook[:2]))) < 1.0, s.title
        assert lp[:, 2].max() < hook[2] + 0.05, s.title
        if s.sheave is not None:
            boom = [e.pts for e in pv.ents if e.kind == "poly" and e.name == "boom"]
            assert boom and any(_inside_convex(q, np.asarray(s.sheave[:2]) - so, 0.3) for q in boom), s.title
            m = LD.measures(s)
            assert abs(m["tip_height"] - (s.sheave[2] - s.ground)) < 1.5, (s.title, m["tip_height"], s.sheave)
        # the side view's hook height dimension = the hook's height
        assert sv.dim("hook height").value == pytest.approx(LD.measures(s)["hook_height"])


def test_app_7_pdf_next_to_the_outputs_sample_on_every_page(app, checked):
    BL, LP, PL, LZ, animation = _app_mods()
    from fresing_render.blender import render
    sc = app["scene"]
    r = PL.write_pdf(sc)
    assert os.path.dirname(r["path"]) == render.default_output_dir(sc)
    assert os.path.isfile(r["path"]) and r["path"].endswith(".pdf")
    data = open(r["path"], "rb").read()
    d = _check_pdf_structure(data)
    st, _w = PL.steps(sc)
    assert r["steps"] == len(st) and r["pages"] == len(d["pages"])
    assert len(d["pages"]) >= 1 + len(st)
    u = PL.units(sc)
    for k, p in enumerate(d["pages"]):
        words = " ".join(p["text"])
        assert lifting.SAMPLE_PAGE_MARK in words, k
        assert "Approved by" in words and "Prepared with" in words
        assert not FORBIDDEN.search(lifting.without_signoff(words)), (k, FORBIDDEN.search(lifting.without_signoff(words)).group(0))
    cover = len(d["pages"]) - len(st)
    for k, s in enumerate(st):
        words = " ".join(d["pages"][cover + k]["text"])
        assert LD.length_text(LD.measures(s)["radius"], u) in words, (s.title, u)
    _render(data, len(d["pages"]))
    # a path given
    r2 = PL.write_pdf(sc, os.path.join(app["dir"], "given (A3).pdf"), paper="A3")
    d2 = _check_pdf_structure(open(r2["path"], "rb").read())
    assert d2["pages"][0]["mediabox"][2] == pytest.approx(1190.55, abs=0.01)


def test_app_8_dxf_files_one_per_view_per_step_and_a_second_export(app, checked):
    BL, LP, PL, LZ, animation = _app_mods()
    from fresing_render.blender import render
    sc = app["scene"]
    st, _w = PL.steps(sc)
    r = PL.write_dxf(sc)
    folder = r["folder"]
    assert os.path.dirname(folder) == render.default_output_dir(sc)
    assert len(r["files"]) == 2 * len(st)
    u = PL.units(sc)
    for f in r["files"]:
        raw = open(f, "rb").read()
        assert raw.isascii()
        d = _read_dxf(raw.decode("ascii"))
        assert d["header"]["$ACADVER"] == [(1, "AC1009")]
        layers = {e[2] for e in d["tables"]["LAYER"]}
        assert set(BRIEF_LAYERS) <= layers
    # each step's plan view: the radius text and the hook circle in mm
    plans = sorted(f for f in r["files"] if f.endswith("plan view.dxf"))
    assert len(plans) == len(st)
    for f, s in zip(plans, st):
        d = _read_dxf(open(f, encoding="ascii").read())
        m = LD.measures(s)
        texts = [e[1] for e in d["entities"] if e["type"] == "TEXT"]
        assert f"radius {LD.length_text(m['radius'], u)}" in texts, (f, texts)
        hook = np.asarray(s.hook[:2]) - np.asarray(s.slew)
        circ = [e for e in d["entities"] if e["type"] == "CIRCLE" and e[8] == "LOAD"]
        assert any(np.hypot(e[10] - hook[0] * 1000, e[20] - hook[1] * 1000) < 1.0 for e in circ)
    # a second export replaces the first export's drawings, never another file
    own = os.path.join(folder, "my notes.txt")
    own_dxf = os.path.join(folder, "site survey.dxf")
    old = os.path.join(folder, "07 An old step – plan view.dxf")
    for p in (own, own_dxf, old):
        open(p, "w").write("x")
    r2 = PL.write_dxf(sc)
    assert os.path.isfile(own) and os.path.isfile(own_dxf)
    assert not os.path.exists(old)
    left = sorted(f for f in os.listdir(folder) if f.endswith(".dxf"))
    assert sorted(os.path.basename(f) for f in r2["files"]) + ["site survey.dxf"] == sorted(left) or \
        sorted(left) == sorted([os.path.basename(f) for f in r2["files"]] + ["site survey.dxf"])
    assert not [f for f in os.listdir(folder) if f.endswith(".part")]
    # into a folder given
    r3 = PL.write_dxf(sc, os.path.join(app["dir"], "given"))
    assert len(r3["files"]) == 2 * len(st) and all(os.path.isfile(f) for f in r3["files"])


def test_app_9_changed_after_the_check_is_one_step_the_pose_shown(app, checked):
    BL, LP, PL, LZ, animation = _app_mods()
    sc = app["scene"]
    st_before, _w = PL.steps(sc)
    assert len(st_before) > 1
    r_before = PL.write_dxf(sc)
    a = LP.path_anim(sc)
    a.blocks[-1].duration = a.blocks[-1].duration + 1.0
    assert LP.stale(sc)
    st, words = PL.steps(sc)
    assert len(st) == 1 and st[0].frame is None, [s.title for s in st]
    assert "pose shown" in st[0].title.lower()
    r = PL.write_dxf(sc)
    assert len(r["files"]) == 2
    left = [f for f in os.listdir(r["folder"]) if re.match(r"^\d\d .* – (plan|side) view\.dxf$", f)]
    assert sorted(left) == sorted(os.path.basename(f) for f in r["files"]), left
    data = open(PL.write_pdf(sc)["path"], "rb").read()
    d = _check_pdf_structure(data)
    more = sum(1 for pg in d["pages"] if b"\\(continued\\)" in pg["content"])   # task 0691: page 1 may go on
    assert len(d["pages"]) == 2 + more
    a.blocks[-1].duration = a.blocks[-1].duration - 1.0


def test_app_10_the_last_rendered_picture_on_page_one(app, checked):
    """A picture saved by Render image (here a 40 x 24 PNG, red on its top half) goes onto the plan's first page the
    right way up; a missing one gives a sheet without it."""
    import bpy
    BL, LP, PL, LZ, animation = _app_mods()
    sc = app["scene"]
    w, h = 40, 24
    img = bpy.data.images.new("fr test picture", w, h, alpha=False)
    px = np.zeros((h, w, 4), np.float32)
    px[..., 3] = 1.0
    px[h // 2:, :, 0] = 1.0                       # Blender's rows go bottom up: the top half red
    px[: h // 2, :, 2] = 1.0                      # the bottom half blue
    img.pixels.foreach_set(px.ravel())
    path = os.path.join(app["dir"], "last render.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    sc.fresing.last_render = path
    try:
        r = PL.write_pdf(sc, os.path.join(app["dir"], "with picture.pdf"))
        assert r["picture"]
        d = _check_pdf_structure(open(r["path"], "rb").read())
        imgs = [o for o in d["objs"].values() if b"/Subtype /Image" in o]
        assert len(imgs) == 1
        body = imgs[0]
        assert int(re.search(rb"/Width (\d+)", body).group(1)) == w
        assert int(re.search(rb"/Height (\d+)", body).group(1)) == h
        ms = re.search(rb"/Length (\d+)\s*>>\s*stream\r?\n", body)
        raw = zlib.decompress(body[ms.end(): ms.end() + int(ms.group(1))])
        a = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
        assert a[0, 0].tolist() == [255, 0, 0], "the PDF's first row is the picture's top row"
        assert a[-1, 0].tolist() == [0, 0, 255]
        assert b"/XObject" in d["pages"][0]["body"]
        sc.fresing.last_render = os.path.join(app["dir"], "gone.png")
        r = PL.write_pdf(sc, os.path.join(app["dir"], "without picture.pdf"))
        assert not r["picture"]
        _check_pdf_structure(open(r["path"], "rb").read())
    finally:
        sc.fresing.last_render = ""
