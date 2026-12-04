"""Task 0412 (Lifting L7) without Blender: the own PDF and DXF writers, the plan and side views of a hand-made lift
with their measurements, the printed plan's pages."""

from __future__ import annotations

import math
import re
import shutil
import subprocess
import zlib

import numpy as np
import pytest

from fresing_render.core import dxf
from fresing_render.core import lifting
from fresing_render.core import lifting_drawing as LD
from fresing_render.core import lifting_path as P
from fresing_render.core import lifting_sheet as LS
from fresing_render.core import pdf


# ---------------------------------------------------------------------------------------------------------------------
# a hand-made lift: an AT crane 10 m east, 5 m north of the origin, its carrier along x, slewed and luffed

def _box(lo, hi, M=np.eye(4)):
    c = np.array([[x, y, z, 1.0] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    return (c @ M.T)[:, :3]


def _rz(a, t=(0.0, 0.0, 0.0)):
    c, s = math.cos(a), math.sin(a)
    M = np.eye(4)
    M[:2, :2] = [[c, -s], [s, c]]
    M[:3, 3] = t
    return M


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    M = np.eye(4)
    M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, -s, s, c
    return M


S, G = (10.0, 5.0), 0.2
NAMES = {(1, 1): "front left", (1, -1): "front right", (-1, 1): "rear left", (-1, -1): "rear right"}


def lift(slew_deg=35.0, luff_deg=55.0, boom=24.0, rope=8.0, title="Slew", wall=True) -> LD.Step:
    T = _rz(0.0, (S[0], S[1], G))
    groups = [LD.Group("Carrier", "carrier", _box((-5, -1.25, 0.4), (5, 1.25, 2.6), T))]
    R = _rz(math.radians(slew_deg), (S[0], S[1], G))
    groups += [LD.Group("Slew", "superstructure", _box((-2.5, -1.2, 2.6), (2.0, 1.2, 4.2), R)),
               LD.Group("Slew", "counterweight", _box((-3.8, -1.3, 2.8), (-2.4, 1.3, 4.0), R))]
    B = R @ np.array([[1, 0, 0, 1.2], [0, 1, 0, 0], [0, 0, 1, 3.6], [0, 0, 0, 1.0]]) @ _ry(math.radians(luff_deg))
    groups.append(LD.Group("Luff", "boom", _box((-0.5, -0.4, -0.4), (boom, 0.4, 0.4), B)))
    tip = (B @ np.array([boom, 0, 0, 1.0]))[:3]
    hook = tip - np.array([0.0, 0.0, rope])
    load = _box(hook - [1.0, 0.8, 4.5], hook + [1.0, 0.8, -2.5])
    groups.append(LD.Group("Skid", "load", load))
    pads = []
    for (sx, sy), n in NAMES.items():
        c = (S[0] + sx * 3.6, S[1] + sy * 3.1)
        f = 180e3 + sx * 40e3
        pads.append({"kind": "pad", "name": n, "corners": [(c[0] - 0.6, c[1] - 0.5), (c[0] + 0.6, c[1] - 0.5),
                                                          (c[0] + 0.6, c[1] + 0.5), (c[0] - 0.6, c[1] + 0.5)],
                     "force": f, "pressure": f / 1.2, "use": f / 1.2 / 200e3,
                     "status": lifting.OK if sx > 0 else lifting.AMBER, "lifted": False})
    obst, near = [], None
    if wall:
        lo, hi = (S[0] + 6, S[1] + 14, G), (S[0] + 14, S[1] + 18, G + 9)
        obst = [LD.Group("Workshop wall", "obstacle", _box(lo, hi))]
        a = load[np.argmax(load[:, 1])]
        b = np.array([a[0], lo[1], a[2]])
        near = {"distance": float(np.linalg.norm(b - a)), "a": tuple(a), "b": tuple(b), "body": "Skid",
                "obstacle": "Workshop wall"}
    return LD.Step(title=title, frame=40.0, slew=S, ground=G, hook=tuple(hook), sheave=tuple(tip), groups=groups,
                   obstacles=obst, nearest=near, required=3.05, pads=pads,
                   zone=[(S[0] - 12, S[1] - 12), (S[0] + 18, S[1] - 12), (S[0] + 18, S[1] + 22), (S[0] - 12, S[1] + 22)],
                   rings=[(22.0, lifting.RED), (18.0, lifting.AMBER)],
                   path=[(S[0] + 5, S[1] - 8, 3.0), tuple(hook), (S[0] + 2, S[1] + 16, 3.0)],
                   readout={"use": 0.62, "status": lifting.OK, "capacity": 9800.0, "gross": 6100.0, "boom": boom,
                            "boom_angle": luff_deg})


def test_measures_by_hand():
    st = lift()
    m = LD.measures(st)
    a, b = math.radians(35.0), math.radians(55.0)
    r = 1.2 + 24.0 * math.cos(b)                         # the boom's foot 1.2 m out, its head 24 m along the boom
    assert m["radius"] == pytest.approx(r, abs=1e-9)
    hook_z = G + 3.6 + 24.0 * math.sin(b) - 8.0
    assert m["hook_height"] == pytest.approx(hook_z - G, abs=1e-9)
    # the tip: the boom's top corner, 0.4 m above its axis at the head
    assert m["tip_height"] == pytest.approx(3.6 + 24.0 * math.sin(b) + 0.4 * math.cos(b) + 0.5 * 0 , abs=0.02)
    assert m["tail_swing"] == pytest.approx(math.hypot(3.8, 1.3), abs=1e-9)
    assert m["spread_long"] == pytest.approx(7.2) and m["spread_trans"] == pytest.approx(6.2)
    fl = next(p for p in m["pads"] if p["name"] == "front left")
    assert fl["size"] == (1.2, 1.0) and fl["force_kN"] == pytest.approx(220.0)
    assert fl["pressure_kPa"] == pytest.approx(220.0 / 1.2)
    assert m["clearance"] == pytest.approx(st.nearest["distance"]) and m["nearest"] == "Workshop wall"
    assert LD.heading_of(st) == pytest.approx([math.cos(a), math.sin(a)])


def test_views_dimensions_and_outlines():
    st = lift()
    pv = LD.plan_view(st, (180.0, 150.0))
    sv = LD.side_view(st, (110.0, 150.0))
    m = pv.measures
    for dr in (pv, sv):
        for name in ("radius", "clearance"):
            d = dr.dim(name)
            assert d is not None and d.value == pytest.approx(m[name])
            assert f"{m[name]:.2f} m" in d.text
    assert sv.dim("hook height").value == pytest.approx(m["hook_height"])
    assert sv.dim("tip height").value == pytest.approx(m["tip_height"])
    assert pv.dim("tail swing").value == pytest.approx(m["tail_swing"])
    assert pv.dim("outrigger spread long").value == pytest.approx(7.2)
    # the radius line really spans slew axis -> hook, and the side view's runs on the ground
    d = pv.dim("radius")
    assert np.linalg.norm(np.subtract(d.p2, d.p1)) == pytest.approx(m["radius"])
    d = sv.dim("radius")
    assert d.p1 == (0.0, 0.0) and d.p2[0] == pytest.approx(m["radius"]) and d.p2[1] == 0.0
    # the plan's boom outline holds every boom point seen from above
    boom = np.asarray(pv.find("boom")[0].pts)
    pts = st.groups[3].points[:, :2] - np.asarray(S)
    from fresing_render.core import lifting_zones as Z
    for p in pts:
        assert Z.inside([tuple(q) for q in boom], p)
    # the scale: the drawing at 1:N fits its box, at the next smaller N it would not
    for dr in (pv, sv):
        lo, hi = dr.bounds()
        span = (hi - lo) * 1000.0 / dr.scale
        assert np.all(span <= np.array(dr.box) - 2 * LD.MARGIN + 1e-6), (dr.view, span, dr.box, dr.scale)
    # mm
    pm = LD.plan_view(st, (180.0, 150.0), units="mm")
    assert pm.dim("radius").text == f"radius {LD.length_text(m['radius'], 'mm')}"
    assert re.match(r"radius \d{1,2} \d{3} mm$", pm.dim("radius").text)


def test_length_text_and_outline():
    assert LD.length_text(12.3456) == "12.35 m" and LD.length_text(12.3456, "mm") == "12 346 mm"
    assert LD.length_text(None) == "–" and LD.length_text(-0.5, "mm") == "-500 mm"
    rng = np.random.default_rng(3)
    p = rng.normal(size=(5000, 2))
    o = np.asarray(LD.outline(p))
    from fresing_render.core import lifting_zones as Z
    exact = Z.hull([tuple(x) for x in p])
    assert abs(Z.polygon_area([tuple(x) for x in o]) - Z.polygon_area(exact)) < 0.01 * Z.polygon_area(exact)
    assert LD.outline([]) == [] and len(LD.outline([(0, 0), (1, 1)])) == 2


def test_dxf_back_to_the_numbers():
    st = lift()
    for dr in (LD.plan_view(st, (180, 150)), LD.side_view(st, (110, 150))):
        text = LD.to_dxf(dr)
        assert text.startswith("  0\nSECTION\n  2\nHEADER\n  9\n$ACADVER\n  1\nAC1009\n") and text.endswith("EOF\n")
        text.encode("ascii")
        ents = dxf.read(text)
        layers = {e["layer"] for e in ents}
        assert {"CRANE", "DIMENSIONS", "NOTES"} <= layers
        # every dimension's words are there, its line as long as the value (mm)
        for d in dr.dims:
            words = dxf.ascii_text(d.text)
            assert any(e["type"] == "TEXT" and e[1] == words for e in ents), words
            if d.text.endswith("(3D)"):                   # a gap seen at a slant: drawn shorter, the words true
                continue
            lines = [e for e in ents if e["type"] == "LINE" and e["layer"] == "DIMENSIONS"]
            u = np.asarray(d.along if d.along is not None else np.subtract(d.p2, d.p1), float)
            u = u / np.linalg.norm(u)
            assert any(abs(abs((np.array([e[11] - e[10], e[21] - e[20]]) / 1000.0) @ u) - d.value) < 1e-3
                       for e in lines), d.name
        crane = [e for e in ents if e["type"] == "POLYLINE" and e["layer"] == "CRANE"]
        assert crane and all(e[70] == 1.0 and len(e["points"]) >= 3 for e in crane)
    assert dxf.ascii_text("a – b × 2 ° ä") == "a - b x 2 %%d ?"


def test_dxf_writer_tables_and_solids(tmp_path):
    w = dxf.Writer({"PADS": (3, "CONTINUOUS")})
    w.solid([(0, 0), (10, 0), (10, 5), (0, 5)], "PADS")
    w.text((1, 2), "R 4.0 m", 2.5, "Dims", "center", 30.0)
    p = w.write(str(tmp_path / "a.dxf"))
    raw = open(p, "rb").read()
    assert b"\r\n" in raw
    e = dxf.read(raw.decode("ascii"))
    sol = e[0]
    assert (sol[10], sol[20], sol[11], sol[21], sol[12], sol[22], sol[13], sol[23]) == (0, 0, 10, 0, 0, 5, 10, 5)
    assert e[1]["layer"] == "DIMS" and e[1][72] == 1.0 and e[1][50] == 30.0
    assert "\nLAYER\n  2\nDIMS\n" in raw.decode("ascii").replace("\r\n", "\n")


def _streams(data: bytes) -> str:
    out = []
    for m in re.finditer(rb"stream\n", data):
        end = data.find(b"\nendstream", m.end())
        try:
            out.append(zlib.decompress(data[m.end():end]).decode("cp1252", errors="replace"))
        except zlib.error:
            pass
    return "\n".join(out)


def _xref_ok(data: bytes) -> int:
    at = int(data[data.rindex(b"startxref") + 10:].split()[0])
    assert data[at:at + 4] == b"xref"
    lines = data[at:].split(b"\n")
    n = int(lines[1].split()[1])
    for i in range(1, n):
        off = int(lines[2 + i][:10])
        assert data[off:].startswith(f"{i} 0 obj".encode())
    return n


def test_pdf_writer():
    d = pdf.Document("T (1) \\ x")
    p = d.page(pdf.A3)
    p.text(10, 10, "Ä (b) \\ – 45°", 9)
    p.circle((50, 50), 10, fill=(1, 0, 0))
    name = d.add_image(bytes(3 * 4 * 2), 4, 2)
    p.image(name, 0, 0, 10, 5)
    with pytest.raises(ValueError):
        d.add_image(b"123", 4, 2)
    data = d.to_bytes()
    assert data.startswith(b"%PDF-1.4") and data.rstrip().endswith(b"%%EOF")
    _xref_ok(data)
    assert b"/MediaBox [0 0 1190.551 841.89]" in data
    s = _streams(data)
    assert "(Ä \\(b\\) \\\\ – 45°) Tj" in s
    assert pdf.text_width("ii", 10) < pdf.text_width("MM", 10)
    assert pdf.wrap("one two three four", pdf.text_width("one two", 8) + 0.01, 8) == ["one two", "three", "four"]


def _info(sample=True, rows=3, steps=3):
    rr = [P.Row("C1", "Crane use", lifting.OK, 0.62, "6.10 t", "9.80 t", "Crane use 62 %.", t=40.0)
          for _ in range(rows)]
    return LS.Info(title="Lift plan – Skid", project="Yard (test)", lift="Lift Skid", crane="AT-40",
                   load="Skid, 6.00 t", rigging="4-leg chain sling", date="2026-11-29", version="0.2.0",
                   lines=[("Crane", "AT-40"), ("Load", "Skid 6.00 t")], rows=rr,
                   notes=[lifting.SAMPLE_MARK, "Not checked by Fresing Render – competent person."], sample=sample,
                   picture=(bytes([200, 210, 220] * 32 * 18), 32, 18))


@pytest.mark.parametrize("paper,box", [("A4", b"841.89 595.276"), ("A3", b"1190.551 841.89")])
def test_sheet_pages(paper, box, tmp_path):
    steps = [lift(slew_deg=a, title=t) for a, t in ((-40.0, "Pick"), (35.0, "Slew"), (80.0, "Lower"))]
    data = LS.sheet_pdf(_info(), steps, paper)
    _xref_ok(data)
    assert data.count(b"/Type /Page ") == 1 + 3
    assert data.count(b"/MediaBox [0 0 " + box + b"]") == 4
    s = _streams(data)
    assert s.count(lifting.SAMPLE_PAGE_MARK) == 4                 # on every page
    for w in ("Checked by", "Prepared with", "Sheet", "4 of 4", "Step 2 of 3: Slew", "Plan view", "Side view",
              "radius " + LD.length_text(LD.measures(steps[1])["radius"]), "1:"):
        assert w in s, w
    for w in lifting.FORBIDDEN_WORDS:
        assert w.lower() not in lifting.without_signoff(s).lower()
    if shutil.which("pdftoppm"):
        f = tmp_path / "s.pdf"
        f.write_bytes(data)
        r = subprocess.run(["pdftoppm", "-r", "20", "-png", str(f), str(tmp_path / "p")], capture_output=True,
                           timeout=60)
        assert r.returncode == 0 and not r.stderr, r.stderr
        assert len(list(tmp_path.glob("p-*.png"))) == 4


def test_long_tables_go_on_to_the_next_page():
    data = LS.sheet_pdf(_info(sample=False, rows=70), [lift(title=f"Step {i}") for i in range(30)], "A4")
    n = data.count(b"/Type /Page ")
    assert n >= 1 + 30 + 2
    s = _streams(data)
    assert "\\(continued\\)" in s and lifting.SAMPLE_PAGE_MARK not in s
    assert f"{n} of {n}" in s
