"""Task 0619: the floor plan's maths and files (``core/plan.py``) – placement, the two-click scale (the study's numbers
on its phone photo of the plan), snaps, a PDF page and its lines, a DXF drawn as a picture, the size offer, and the
app without the PDF wheel."""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pytest

from fresing_render.core import dxf_read, plan as P

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.join(HERE, "..", "tasks", "0571")
PDF = os.path.join(STUDY, "plan", "workshop_plan.pdf")
DXF = os.path.join(STUDY, "plan", "workshop_plan.dxf")
NODES = {"A": (0.0, 0.0), "B": (26.0, 0.0), "C": (40.0, 0.0), "D": (40.0, 22.0), "E": (26.0, 22.0), "F": (0.0, 22.0)}


def test_kind_of_files():
    assert P.kind_of("C:/plans/Hall 3.JPG") == "PICTURE"
    assert P.kind_of("a.png") == P.kind_of("a.tiff") == P.kind_of("a.webp") == "PICTURE"
    assert P.kind_of("plan.PDF") == "PDF" and P.kind_of("plan.dxf") == "DXF"
    with pytest.raises(P.PlanError, match="Save Copy As > DXF"):
        P.kind_of("plan.dwg")
    with pytest.raises(P.PlanError, match="picture"):
        P.kind_of("plan.docx")


def test_placement_round_trip_and_corners():
    p = P.Placement(0.02, math.radians(30), 5.0, -3.0)
    for u, v in ((0, 0), (100, 0), (37.5, -12.25), (2500, 1800)):
        X, Y = p.to_floor(u, v)
        assert p.from_floor(X, Y) == (pytest.approx(u), pytest.approx(v))
    c = p.corners(100, 50)
    assert math.dist(c[0], c[1]) == pytest.approx(2.0) and math.dist(c[1], c[2]) == pytest.approx(1.0)
    q = P.first_placement(2521, 1810, None, centre=(10.0, 4.0))
    assert max(2521, 1810) * q.unit_m == pytest.approx(P.FIRST_LONG_SIDE)
    assert q.to_floor(2521 / 2, 1810 / 2) == (pytest.approx(10.0), pytest.approx(4.0))
    r = P.turned_about(p, math.radians(90), (5.0, -3.0))
    assert r.turn == pytest.approx(p.turn + math.radians(90))
    a = p.to_floor(10, 20)
    b = r.to_floor(10, 20)
    assert math.dist(a, (5.0, -3.0)) == pytest.approx(math.dist(b, (5.0, -3.0)))
    assert P.norm_deg(370) == pytest.approx(10) and P.norm_deg(-190) == pytest.approx(170)


def test_two_clicks_keep_the_first_point_and_straighten():
    p = P.Placement(0.05, math.radians(3.0), 1.0, 2.0)
    a = p.to_floor(100, 100)
    b = p.to_floor(900, 100)                       # a line drawn along the picture's x: 3° off the floor's x
    res = P.two_clicks(p, a, b, 30.0)
    q = res.place
    assert q.to_floor(100, 100) == (pytest.approx(a[0]), pytest.approx(a[1]))
    qb = q.to_floor(900, 100)
    assert math.dist(q.to_floor(100, 100), qb) == pytest.approx(30.0)
    assert qb[1] == pytest.approx(a[1], abs=1e-9)                       # straight along x now
    assert res.turned_deg == pytest.approx(-3.0)
    assert res.clicked_m == pytest.approx(40.0) and res.factor == pytest.approx(0.75)
    # a diagonal line (45°) is far from an axis: the plan is scaled, not turned
    res2 = P.two_clicks(p, p.to_floor(0, 0), p.to_floor(500, 500), 10.0)
    assert res2.turned_deg == 0 and res2.place.turn == p.turn
    # off: never turned
    assert P.two_clicks(p, a, b, 30.0, straighten=False).place.turn == p.turn
    with pytest.raises(P.PlanError, match="on top of each other"):
        P.two_clicks(p, a, a, 30.0)
    with pytest.raises(P.PlanError, match="distance"):
        P.two_clicks(p, a, b, 0.0)


def test_the_studys_photo_two_clicks_within_a_tenth_of_a_metre():
    """Study 0571: the plan printed, photographed 1.3° skewed (2521 × 1810 px), clicked on the 40.3 m dimension line's
    ends ±2 px, 40.3 m typed; then the six hall corners clicked ±2 px: within ~0.1 m of the truth (study: median 73 mm,
    max 113 mm)."""
    tr = json.load(open(os.path.join(STUDY, "data", "plan_truth.json")))
    W0, H0 = 2481, 1754                                                  # the clean 150 dpi page
    W1, H1 = tr["photo_size"]
    ang = math.radians(tr["turn_deg"])
    px, S, O = tr["dpi"] / 25.4, 1000.0 / 125.0, (55.0, 75.0)

    def photo_px(p):                                                     # clean page px (y down) -> photo px (y down)
        x, y = p[0] - W0 / 2, p[1] - H0 / 2
        return (x * math.cos(ang) + y * math.sin(ang) + W1 / 2, -x * math.sin(ang) + y * math.cos(ang) + H1 / 2)

    def clean_px(xm, ym):
        return (O[0] + xm * S) * px, (tr["page_mm"][1] - (O[1] + ym * S)) * px

    def native(p):                                                       # photo px (y down) -> native (y up)
        return p[0], H1 - p[1]

    rng = np.random.default_rng(1)
    errs, scales, turns = [], [], []
    for _trial in range(20):
        place = P.first_placement(W1, H1, None, centre=(20.0, 11.0))
        a = native(np.array(photo_px(tr["a"])) + rng.uniform(-2, 2, 2))
        b = native(np.array(photo_px(tr["b"])) + rng.uniform(-2, 2, 2))
        A, B = place.to_floor(*a), place.to_floor(*b)
        res = P.two_clicks(place, A, B, tr["distance_m"])
        q = res.place
        scales.append(q.unit_m)
        turns.append(-math.degrees(q.turn))
        a_true = (-0.15, -5.15)                                          # where the first click's point lies in the hall
        for xm, ym in NODES.values():
            c = native(np.array(photo_px(clean_px(xm, ym))) + rng.uniform(-2, 2, 2))
            got = np.array(q.to_floor(*c)) - np.array(A)
            want = np.array((xm, ym)) - np.array(a_true)
            errs.append(float(np.linalg.norm(got - want)))
    assert min(scales) > 0.0211 and max(scales) < 0.02125                # true 0.02117 m per px
    assert 1.1 < min(turns) and max(turns) < 1.5                         # the photo's 1.3° found and turned back
    assert float(np.median(errs)) < 0.1 and max(errs) < 0.15


def test_snap_ends_middles_and_lines():
    lines = [(0, 0, 10, 0), (10, 0, 10, 5)]
    assert P.snap(lines, (10.2, 0.1), 0.5) == ("end", (10.0, 0.0))
    assert P.snap(lines, (5.1, 0.2), 0.5) == ("middle", (5.0, 0.0))
    k, q = P.snap(lines, (7.0, 0.3), 0.5)
    assert k == "on line" and q == (pytest.approx(7.0), pytest.approx(0.0))
    assert P.snap(lines, (5, 3), 0.5)[0] == "none"
    assert P.snap([], (1, 1), 1)[0] == "none"


def test_a_pdf_page_and_its_lines_line_up():
    pytest.importorskip("pypdfium2")
    assert P.pdf_pages(PDF) == 1
    px, lines = P.pdf_page(PDF, 0)
    assert px.shape == (1754, 2481, 4) and px.dtype == np.uint8
    assert len(lines) > 600
    grey = px[..., :3].mean(-1)
    on_ink = 0
    for x0, y0, x1, y1 in lines:
        xi, yi = int((x0 + x1) / 2), int((y0 + y1) / 2)
        on_ink += grey[max(0, yi - 1):yi + 2, max(0, xi - 1):xi + 2].min() < 200
    assert on_ink > 0.9 * len(lines)                                     # the lines lie on the drawn picture
    # the 40.3 m dimension line's ends are line ends: snapped clicks give the true scale
    tr = json.load(open(os.path.join(STUDY, "data", "plan_truth.json")))
    a = (tr["a"][0], 1754 - tr["a"][1])
    b = (tr["b"][0], 1754 - tr["b"][1])
    ka, sa = P.snap(lines, (a[0] + 3, a[1] - 2), 6)
    kb, sb = P.snap(lines, (b[0] - 2, b[1] + 3), 6)
    assert ka == kb == "end"
    assert 40.3 / math.dist(sa, sb) == pytest.approx(0.02117, abs=2e-5)
    with pytest.raises(P.PlanError, match="1 page"):
        P.pdf_page(PDF, 3)


def test_a_broken_and_a_locked_pdf_are_refused(tmp_path):
    pytest.importorskip("pypdfium2")
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"%PDF-1.7\n this is not a pdf at all")
    with pytest.raises(P.PlanError, match="could not be read"):
        P.pdf_pages(str(bad))
    with pytest.raises(P.PlanError, match="could not be opened"):
        P.pdf_pages(str(tmp_path / "missing.pdf"))


def test_without_the_pdf_wheel_a_sentence(monkeypatch):
    monkeypatch.setitem(sys.modules, "pypdfium2", None)                   # import pypdfium2 -> ImportError
    monkeypatch.setattr(P, "_HAVE_PDF", [])                                # asked once: ask again here
    assert not P.have_pdf()
    with pytest.raises(P.PlanError, match="PDF part of the app"):
        P.pdf_pages(PDF)
    # pictures and DXF still work
    d = dxf_read.read(DXF)
    assert d.segments


def test_a_dxf_drawn_as_a_picture():
    d = dxf_read.read(DXF)
    walls = d.only(["A-WALL"])
    fr = P.dxf_frame(d.bounds())
    assert fr.px_per_m <= P.DXF_PX_PER_M and max(fr.px_w, fr.px_h) <= P.DXF_PX
    x0, y0, x1, y1 = d.bounds()
    assert fr.u0 < x0 and fr.v0 < y0 and fr.u0 + fr.w > x1 and fr.v0 + fr.h > y1
    img = P.draw_lines(walls, fr, P.layer_colours(d.layer_info))
    assert img.shape == (fr.px_h, fr.px_w, 4)
    dark = img[..., :3].mean(-1) < 0.5
    # every wall line's middle is drawn (rows bottom up: y up)
    for s in walls:
        u, v = ((s[1] + s[3]) / 2 - fr.u0) * fr.px_per_m, ((s[2] + s[4]) / 2 - fr.v0) * fr.px_per_m
        assert dark[int(v) - 1:int(v) + 2, int(u) - 1:int(u) + 2].any()
    assert 0.002 < dark.mean() < 0.1
    # a big site: the picture keeps 4096 px
    big = P.dxf_frame((0, 0, 1500.0, 300.0))
    assert big.px_w <= P.DXF_PX + 1 and big.px_per_m < 3


def test_the_size_offer():
    assert P.offers(4 * 1024 * 1024, 6000, 4000) == []
    off = P.offers(12 * 1024 * 1024, 6000, 4000)
    assert off and off[0][0] == "SMALLER" and "4096 × 2731" in off[0][1]
    assert P.offers(12 * 1024 * 1024, 3000, 2000) == []                    # big file but not many pixels: nothing to win
    assert P.smaller_size(6000, 4000) == (4096, 2731) and P.smaller_size(100, 50) == (100, 50)


def test_dxf_lines_are_drawn_wide_enough_to_see_the_whole_plan():
    """Task 0619: a 40 m hall's picture is 4096 px; lines 2 px wide vanished when the whole plan was in view."""
    import numpy as np
    f = P.dxf_frame((0, 0, 40.3, 22.3))
    assert P.line_px(f) == 5
    img = P.draw_lines([("A", 1, 1, 39, 1), ("B", 20, 0, 20, 20)], f, {"B": (0.7, 0.1, 0.1)})
    col = img[:, int((10 - f.u0) * f.px_per_m), 0]
    assert int((col < 0.5).sum()) == 5                   # one line, 5 px across
    for w in (1, 2, 3, 4):
        im = P.draw_lines([("A", 1, 1, 39, 1)], f, width=w)
        assert int((im[:, 2000, 0] < 0.5).sum()) == w
    x = int((20 - f.u0) * f.px_per_m)
    y = int((10 - f.v0) * f.px_per_m)
    assert np.allclose(img[y, x, :3], (0.7, 0.1, 0.1))  # the second layer keeps its own colour


def test_a_pdf_is_never_held_open_and_a_pdf_without_pages_is_refused(tmp_path):
    """Task 0619's review: PDFium holds a file it opened by path (on Windows the user could not delete or save it
    again) and pypdfium2 leaves a document of 0 pages open. The app reads the bytes itself."""
    pytest.importorskip("pypdfium2")
    import shutil
    path = tmp_path / "plan é.pdf"
    shutil.copy(PDF, path)
    doc = P._pdf(str(path))
    try:
        os.remove(path)                                   # works while the document is open: nothing holds the file
        assert len(doc) >= 1
    finally:
        doc.close()
    empty = tmp_path / "empty.pdf"
    empty.write_bytes(b"%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n2 0 obj << /Type /Pages /Kids [] "
                      b"/Count 0 >> endobj\ntrailer << /Root 1 0 R >>\n%%EOF\n")
    with pytest.raises(P.PlanError) as e:
        P.pdf_pages(str(empty))
    assert "\n" not in str(e.value) and "picture of the plan" in str(e.value)
    os.remove(empty)
