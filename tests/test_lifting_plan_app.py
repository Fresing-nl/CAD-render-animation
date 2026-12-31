"""Task 0412 (Lifting L7) in the app – Blender as a Python module: the AT-40 lifting the pump skid along a proposed
path past a wall. The steps drawn (the pick + the end of each step), their numbers against the app's own readout, the
plan's PDF (pages, words, a SAMPLE mark on each page) and the DXF files read back."""

from __future__ import annotations

import os
import sys
import zlib

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_rigging as T  # noqa: E402
import test_lifting_zones_app as A  # noqa: E402

from fresing_render.core import dxf  # noqa: E402
from fresing_render.core import lifting as core  # noqa: E402

registered = T.registered
OUT = os.environ.get("FRESING_PLAN_OUT")


def _mods():
    from fresing_render.blender import lifting as BL, lifting_path as LP, lifting_plan as PL, lifting_zones as LZ
    return BL, LP, PL, LZ


def _pdf_text(data: bytes) -> str:
    """Every page's drawing commands, unpacked (the words are in them)."""
    import re
    return "\n".join(zlib.decompress(m.group(1)).decode("cp1252", errors="replace")
                     for m in re.finditer(rb">>\nstream\n(.*?)\nendstream", data, re.S) if m.group(1)[:1] == b"x")


@pytest.fixture(scope="module")
def lift(tmp_path_factory):
    BL, LP, PL, LZ = _mods()
    sc, c, ld = A._skid_on_at40()
    hook = BL.hook_world(sc, c)
    wall = A._wall(sc, (hook[0] - 4.0, hook[1] + 6.0, 0.0), (hook[0] + 4.0, hook[1] + 6.4, 6.0), "SITE WALL")
    pt = np.array((hook[0] + 3.0, hook[1] - 5.0, 0.0))
    assert LP.propose(sc, point=tuple(pt)).ok
    LP.check(sc)
    d = tmp_path_factory.mktemp("plan") if not OUT else OUT
    yield sc, c, ld, wall, str(d)


def test_steps_and_numbers(lift):
    BL, LP, PL, LZ = _mods()
    from fresing_render.core import lifting_drawing as LD
    from fresing_render.core import lifting_zones as Z
    sc, c, ld, wall, d = lift
    st, words = PL.steps(sc)
    titles = [s.title for s in st]
    assert titles[0] == "Pick" and "Slew" in titles and titles[-1] == "Lower", titles
    assert len(titles) == len(set(titles)) and not any("/" in t[-4:] for t in titles), titles   # 1/6 … 6/6: one step
    frames = [s.frame for s in st]
    assert frames == sorted(frames)
    from fresing_render.blender import lifting_landing                 # the Pick: where the load comes off the ground (0962)
    assert frames[0] == (lifting_landing.span(sc, c)[0] or float(sc.frame_start))
    at, _keys, _f = LP.reader(sc, c)
    rig = BL.rig_of(c)
    ck = LP.checks(sc, c, ld, clearance=False)
    for s in st:
        m = LD.measures(s)
        vals = at(s.frame)
        r, z = rig.radius_height(vals)
        assert m["radius"] == pytest.approx(r, abs=1e-6)
        assert m["hook_height"] == pytest.approx(z, abs=1e-3)              # the crane stands on its ground
        assert m["tip_height"] > m["hook_height"] and m["tail_swing"] > 1.0
        assert m["spread_long"] > m["spread_trans"] > 3.0
        step = LP.at_frame(sc, c, ld, ck, s.frame)
        forces = sorted(round(p.force) for p in Z.footprint(step, vals))
        assert sorted(round(p["force_kN"] * 1000.0) for p in m["pads"]) == forces
        kinds = {g.kind for g in s.groups}
        assert {"carrier", "outrigger", "superstructure", "counterweight", "boom", "hook", "load"} <= kinds, kinds
        assert m["nearest"] == "SITE WALL" and m["clearance"] is not None
    assert "Lift Pump skid" in words


def test_the_pdf(lift):
    BL, LP, PL, LZ = _mods()
    sc, c, ld, wall, d = lift
    st, _w = PL.steps(sc)
    got = PL.write_pdf(sc, os.path.join(d, "plan.pdf"), paper="A3")
    data = open(got["path"], "rb").read()
    assert got["pages"] == 1 + len(st) == data.count(b"/Type /Page ")
    assert data.count(b"/MediaBox [0 0 1190.551 841.89]") == got["pages"]
    text = _pdf_text(data).replace("\\(", "(").replace("\\)", ")")
    marks = text.count(core.SAMPLE_PAGE_MARK)
    assert marks == got["pages"], marks                       # (never the text itself: pytest would diff megabytes)
    want = ("Checked by", "Prepared with", "AT-40", "Pump skid", "Crane use", "Clearance", "Plan view", "Side view",
            "No 3D picture")
    missing = [w for w in want if w not in text]
    assert not missing, missing
    bad = [w for w in core.FORBIDDEN_WORDS if w.lower() in core.without_signoff(text).lower()]
    assert not bad, bad
    assert not got["picture"]
    # the operator writes it next to the project's outputs
    assert bpy.ops.fresing.lifting_plan_sheet("EXEC_DEFAULT", True, show=False) == {"FINISHED"}
    assert os.path.isfile(PL.pdf_path(sc))


def test_the_pdf_names_the_set_and_lists_its_gear(lift):
    """Task 0547: a set from the Lifting gear window is named on the sheet and listed (item, WLL, use %, count)."""
    BL, LP, PL, LZ = _mods()
    from fresing_render.blender import gear_nodes as GN
    from fresing_render.core import lifting_set as LSET
    sc, c, ld, wall, d = lift
    g = LSET.template("4 legs")
    g.extra["name"] = os.environ.get("FRESING_PLAN_GEARNAME", "builtin:CH8-4L-10")   # the library prefix ("builtin:") is never printed
    GN.set_graph(ld, g, "card")
    try:
        got = PL.write_pdf(sc, os.path.join(d, "plan_gear.pdf"))
        text = _pdf_text(open(got["path"], "rb").read()).replace("\\(", "(").replace("\\)", ")")
        for w in ("Lifting gear", "Chain leg 10 mm", "Bow shackle", "weakest"):
            assert w in text, w
        assert "builtin:" not in text
        info = PL.info(sc, c, ld, "x")
        assert info.gear is not None and (info.rigging.startswith("CH8-4L-10 – ") or os.environ.get("FRESING_PLAN_GEARNAME"))
    finally:
        del ld[GN.KEY]


def test_the_dxf_files(lift):
    BL, LP, PL, LZ = _mods()
    sc, c, ld, wall, d = lift
    folder = os.path.join(d, "dxf")
    os.makedirs(folder, exist_ok=True)
    mine = os.path.join(folder, "01 my own notes – plan view.txt")
    open(mine, "w").write("keep")
    old = os.path.join(folder, "07 Old step – side view.dxf")          # an earlier export's file
    open(old, "w").write("0\nEOF\n")
    got = PL.write_dxf(sc, folder)
    assert len(got["files"]) == 2 * got["steps"] and os.path.exists(mine) and not os.path.exists(old)
    for f in got["files"]:
        ents = dxf.read(open(f, encoding="ascii").read())
        layers = {e["layer"] for e in ents}
        assert {"CRANE", "LOAD", "DIMENSIONS"} <= layers, (f, layers)
        if "plan view" in f:
            assert {"PADS", "ZONE", "OBSTACLES"} <= layers
    assert bpy.ops.fresing.lifting_plan_dxf("EXEC_DEFAULT", True, show=False) == {"FINISHED"}
    assert os.path.isdir(PL.dxf_dir(sc))


def test_outlines_and_the_pose_shown(lift):
    BL, LP, PL, LZ = _mods()
    sc, c, ld, wall, d = lift
    PL.forget()
    o = PL.live_outlines(sc)
    assert o is not None and len(o["crane"]) >= 6 and o["load"] and o["obstacles"]
    # the path changed after the check: one step, the pose shown
    a = LP.path_anim(sc)
    a.blocks[0].duration += 0.5
    st, words = PL.steps(sc)
    assert [s.title for s in st] == ["The pose shown"] and "out of date" in words
    a.blocks[0].duration -= 0.5


def test_the_sheet_words_0500(lift):
    """0483 B7 row 6: the title as Unicode, the boom + chart row per step, one step count, whole frames, a clearance
    that is a number or says how far it looked – never a bare dash."""
    import re
    BL, LP, PL, LZ = _mods()
    sc, c, ld, wall, d = lift
    st, words = PL.steps(sc)
    n_steps = sum(1 for s in st if s.kind == "step")
    assert st[0].kind == "pick" and n_steps == len(st) - 1
    assert f"{n_steps} step" in words and "frames" in words and ".0" not in words
    for s in st:
        assert s.readout["boom"] and s.readout["row"] and s.readout["chart"], s.readout
        assert s.searched and s.searched > 0
    got = PL.write_pdf(sc, os.path.join(d, "plan0500.pdf"))
    data = open(got["path"], "rb").read()
    m = re.search(rb"/Title <([0-9A-F]+)>", data)
    assert m and bytes.fromhex(m.group(1).decode()).decode("utf-16-be").lstrip("﻿") == "Lift plan – Pump skid"
    text = _pdf_text(data).replace("\\(", "(").replace("\\)", ")")
    assert f"of {n_steps}:" in text and f"of {len(st)}:" not in text
    assert "Boom, chart row" in text and "Œ" not in text
    assert not re.search(r"Frame \d+\.\d", text)
    assert "set for this plan" in text and "from power lines up to 50 kV" not in text.split("Clearance needed:")[-1][:200]


def test_the_outputs_in_the_projects_units_0536k(lift):
    """Task 0536k: with the project's Units for outputs Imperial, the PDF (checks, steps, pads, data), the DXF files
    (inches, their header says so – the same drawing as the metric one) and the HTML sheet speak ft / lb / kip / psi;
    "As my units" again: metric as before."""
    import re
    BL, LP, PL, LZ = _mods()
    from fresing_render.blender import units_choice as UC
    from fresing_render.core import lifting_drawing as LD
    from fresing_render.core import units as U
    sc, c, ld, wall, d = lift
    metric = PL.write_dxf(sc, os.path.join(d, "dxf metric"))
    before = _pdf_text(open(PL.write_pdf(sc, os.path.join(d, "plan metric.pdf"))["path"], "rb").read())
    UC.set_output(U.Choice(U.IMPERIAL, decimal="."))
    try:
        assert PL.units(sc).unit("distance").key == "ft_in"           # task 0705: Imperial's distances
        text = _pdf_text(open(PL.write_pdf(sc, os.path.join(d, "plan ft.pdf"))["path"], "rb").read())
        text = text.replace("\\(", "(").replace("\\)", ")")
        assert "Lengths in ft + in · masses in lb · forces in kip · ground pressure in psi" in text
        assert re.search(r"\d\"", text) and re.search(r"\d lb\b", text) and re.search(r"\d psi\b", text)
        assert re.search(r"Shackle [\d\u00a0 .]+ lb", text) and " t per leg" not in text   # the rigging's words
        bad = re.findall(r".{12}\d (?:t|m|mm|kN|kPa)\)? Tj", text)
        assert not bad, bad[:6]
        got = PL.write_dxf(sc, os.path.join(d, "dxf ft"))
        assert len(got["files"]) == len(metric["files"])
        for fm, fi in zip(sorted(metric["files"]), sorted(got["files"])):
            tm, ti = open(fm, encoding="ascii").read(), open(fi, encoding="ascii").read()
            assert "$INSUNITS\n 70\n1\n" in ti.replace("\r\n", "\n") and "lengths in in" in ti
            assert "$INSUNITS\n 70\n4\n" in tm.replace("\r\n", "\n") and "lengths in mm" in tm
            a = [e for e in dxf.read(tm) if e["type"] == "CIRCLE"]
            b = [e for e in dxf.read(ti) if e["type"] == "CIRCLE"]
            assert len(a) == len(b)
            # the marks (the hook 1 mm on paper, the path's points 0.8 mm) go with the sheet's own scale, and longer
            # texts in ft + in may need the next one (1:200 -> 1:250, task 0807b); every other circle is a real size
            ka, kb = (next(e[40] * f for e in es if e["layer"].endswith("LOAD")) for es, f in ((a, 1.0), (b, 25.4)))
            assert any(ka == pytest.approx(n, rel=1e-4) for n in LD.SCALES) and kb in (
                pytest.approx(ka, rel=1e-4), pytest.approx(next((n for n in LD.SCALES if n > ka * 1.001), 0), rel=1e-4))
            for ea, eb in zip(a, b):
                mark = ea[40] <= ka * 1.001
                assert eb[40] * 25.4 == pytest.approx(ea[40] * (kb / ka if mark else 1.0), rel=1e-5, abs=3e-3)
        page = open(LZ.plan_sheet(sc, os.path.join(d, "sheet ft.html")), encoding="utf-8").read()
        assert "Lengths in ft" in page and "radius (ft)" in page and " kPa" not in page
    finally:
        UC.set_output(None)
    after = _pdf_text(open(PL.write_pdf(sc, os.path.join(d, "plan metric 2.pdf"))["path"], "rb").read())
    strip = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d")
    assert strip.sub("", after) == strip.sub("", before)
