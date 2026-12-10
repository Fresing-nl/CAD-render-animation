"""Task 0575: the landing page's CNC mill machines a part – the program of ``tools/make_site_web_models.py`` (its tools,
the changes that put every tool back in its pot) and the page it made (``site/media/test_atc.page.html``): its size,
its loop that closes (every moving part, the magazine, the tools), the block whole at the first frame and cut by the
last, and in a headless browser the page's own block at the first, middle and last frame (``?stock=1``)."""

from __future__ import annotations

import json
import os
import re
import sys

import numpy as np
import pytest

from fresing_render.core import web3d, web3d_env as env
from fresing_render.core import web3d_stock as S

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_site_web_models as M  # noqa: E402

PAGE = os.path.join(ROOT, "site", "media", "test_atc.page.html")
BUDGET = 6_000_000                  # the brief's aim for the page (it was 1.73 MB with the tool changes alone)
CM3 = 1e-6


def changes(program: str) -> list[int]:
    return [int(t) for t in re.findall(r"^T(\d+)\s+M6\b", program, re.M)]


def test_the_program_machines_with_the_mills_own_tools():
    prog = M.CUT_PROGRAM
    listed = {int(n): what for n, what in re.findall(r"^\(T(\d+) D=[^)]*- ([^)]*)\)", prog, re.M)}
    assert listed == {1: "flat end mill", 2: "ball end mill", 3: "drill", 4: "face mill", 5: "chamfer mill"}
    assert changes(prog) == [4, 1, 5, 3, 5, 1]
    # each step is named in plain words, and every change is followed by its own length (G43 Hn)
    steps = re.findall(r"^\((\d) - [A-Z]", prog, re.M)
    assert steps == list("1234567")
    for t, h in zip(changes(prog), re.findall(r"G43[^\n]*H(\d+)", prog)):
        assert int(h) == t
    for word in ("FACE MILL", "POCKET", "OUTSIDE", "CHAMFER", "DRILL", "HOLES"):
        assert word in prog
    assert re.search(r"G53 G0 Z0\.\nG53 G0 X0\. Y0\.\nG4 P2\.\nM30", prog)       # up, home, the part shown, end
    assert M.CUT_SECONDS and 60 <= M.CUT_SECONDS <= 90
    assert M.ATC_PROGRAM.count("M6") == 4          # the page before 0575 can still be made (--tool-changes)


def test_every_tool_ends_in_the_pot_it_started_in():
    """The double-arm changer swaps: the new tool leaves its pot, the old one goes into that pot."""
    pots = {t: p for t, p in M.CUT_POCKETS}
    spindle, start, at_arm = 1, dict(pots), None
    for t in changes(M.CUT_PROGRAM):
        p = pots.pop(t)
        pots[spindle] = p
        spindle, at_arm = t, p
    assert spindle == 1 and pots == start
    assert at_arm == M.CUT_START_POT                # the magazine stands where it started


def page_glb():
    if not os.path.exists(PAGE):
        pytest.skip("site/media/test_atc.page.html is not there")
    text = open(PAGE, encoding="utf-8").read()
    return text, *web3d.read_glb(env.page_glb(text))


def stock_of(doc, binary):
    node = next(n for n in doc["nodes"] if "fr_stock" in n.get("extras", {}))
    spec = node["extras"]["fr_stock"]
    arrays = {"h0": web3d.accessor_array(doc, binary, spec["h0"]).ravel().astype(np.uint16),
              "ev": web3d.accessor_array(doc, binary, spec["ev"]).ravel().astype(np.uint32),
              "fo": web3d.accessor_array(doc, binary, spec["fo"]).ravel().astype(np.uint32)}
    return spec, arrays


def test_the_page_is_small_and_names_the_cut():
    text, doc, _b = page_glb()
    assert os.path.getsize(PAGE) < BUDGET
    media = json.load(open(os.path.join(ROOT, "site", "media", "media.json"), encoding="utf-8"))
    card = next(w for w in media["web_models"] if w["id"] == "test_atc")
    assert card["caption"] == M.MODELS["test_atc"]["caption"]
    assert 60 <= card["seconds"] <= 90
    assert "Fresing 400" not in text


def test_the_loop_closes():
    """Last frame = first: every channel of the animation ends where it starts (axes, the magazine, the changer's arm,
    the tool copies), and the block is whole again at the seam (the page's frame 0)."""
    _t, doc, binary = page_glb()
    anims = doc.get("animations", [])
    assert anims
    n = 0
    for a in anims:
        hidden = set()                                     # a tool copy hidden at both ends: where it is does not show
        for ch in a["channels"]:
            if ch["target"]["path"] == "scale":
                out = web3d.accessor_array(doc, binary, a["samplers"][ch["sampler"]]["output"])
                if not out[0].any() and not out[-1].any():
                    hidden.add(ch["target"]["node"])
        for ch in a["channels"]:
            if ch["target"]["node"] in hidden:
                continue
            out = web3d.accessor_array(doc, binary, a["samplers"][ch["sampler"]]["output"])
            path = ch["target"]["path"]
            if a["samplers"][ch["sampler"]].get("interpolation") == "CUBICSPLINE":
                out = out.reshape(-1, 3, out.shape[-1])[:, 1]
            first, last = out[0], out[-1]
            if path == "rotation":                         # q and -q are one turn
                assert min(np.abs(first - last).max(), np.abs(first + last).max()) < 1e-3, (a.get("name"), ch)
            else:
                assert np.abs(first - last).max() < 1e-4, (a.get("name"), ch)
            n += 1
    assert n > 10
    spec, arrays = stock_of(doc, binary)
    h0 = S.heights_at(spec, arrays, 0)
    assert np.array_equal(h0, arrays["h0"].reshape(spec["ny"], spec["nx"]))
    assert h0.min() == h0.max()                        # a whole block: one flat top


def test_the_block_is_cut_as_the_program_says():
    """Face 1 mm, pocket 60 x 40 x 5, the outside 150 x 110 R15 7 mm down, four holes Ø6 14 mm, chamfers 1.5 mm:
    about 54 cm³ (on the page's 0.5 mm grid)."""
    _t, doc, binary = page_glb()
    spec, arrays = stock_of(doc, binary)
    assert spec["fps"] == M.FPS and (spec["n"] - 1) / spec["fps"] == pytest.approx(M.CUT_SECONDS, abs=0.1)
    v = [S.removed_volume(spec, arrays, k) / CM3 for k in (0, spec["n"] // 4, spec["n"] // 2, spec["n"] - 1)]
    assert v[0] == 0.0 and 0 < v[1] < v[2] < v[3]
    assert v[3] == pytest.approx(54.0, rel=0.05)
    h = S.heights_at(spec, arrays, spec["n"] - 1)
    z = spec["z0"] + h / S.HEIGHT_MAX * (spec["z1"] - spec["z0"])
    top = spec["z1"]
    centre = z[spec["ny"] // 2, spec["nx"] // 2]
    assert top - centre == pytest.approx(0.006, abs=0.0002)            # the pocket's floor: 1 + 5 mm
    assert top - z[1, 1] == pytest.approx(0.008, abs=0.0002)           # outside the contour: 1 + 7 mm
    assert spec["cut"] >= 0                                            # the cut faces' own look


def _node_frames(spec, arrays, ks):
    """The page's own fr_stock.js run by node (no browser): its heights at frames ``ks`` (sum, cut points)."""
    import shutil
    import subprocess
    node = shutil.which("node")
    assert node, "node is needed for the page's scripts (the web sessions and GitHub's runners have it)"
    js = os.path.join(ROOT, "fresing_render", "web", "fr_stock.js")
    code = ("const F=require(%s);const J=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            "const a={h0:Uint16Array.from(J.a.h0),ev:Uint32Array.from(J.a.ev),fo:Uint32Array.from(J.a.fo)};"
            "const st=F.make(J.spec,a);const out=[];for(const k of J.ks){st.seek(k);let s=0,c=0;"
            "for(let i=0;i<st.h.length;i++){s+=st.h[i];if(st.isCut(i))c++;}out.push({frame:st.k,sum:s,cut:c});}"
            "console.log(JSON.stringify(out));") % json.dumps(js)
    payload = {"spec": spec, "a": {k: v.tolist() for k, v in arrays.items()}, "ks": ks}
    r = subprocess.run([node, "-e", code], input=json.dumps(payload), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_the_page_draws_the_block_cut_at_first_middle_and_last_frame(tmp_path):
    """In headless Chromium (?stock=1: the page writes its block's frame, height sum and cut points); where Chromium
    cannot start (GitHub's Linux runner) the page's own fr_stock.js in node, which the page draws from."""
    import test_web_player as W
    _t, doc, binary = page_glb()
    spec, arrays = stock_of(doc, binary)
    times = (0.0, M.CUT_SECONDS / 2, M.CUT_SECONDS - 0.01)
    ks = [S.frame_at(spec, t) for t in times]
    if W._browser_works(tmp_path):
        seen = []
        for t in times:
            out = W.probe(PAGE, [{"wait": 1500}, {"eval": "document.documentElement.dataset.frStock"}],
                          query=f"t={t}&stock=1&soft=0&paused=1", size="640x400")
            assert out["ok"], out["errors"]
            seen.append(json.loads(out["out"][-1])[0])
    else:
        seen = _node_frames(spec, arrays, ks)
    got = []
    for k, st in zip(ks, seen):
        assert st["frame"] == k
        h = S.heights_at(spec, arrays, k)
        assert st["sum"] == int(h.sum())
        assert st["cut"] == int((h.astype(int) + 1 < arrays["h0"].reshape(h.shape).astype(int)).sum())
        got.append((st["cut"], st["sum"]))
    assert got[0][0] == 0 < got[1][0]                  # whole at the start; the facing touches every point early
    assert got[0][1] > got[1][1] > got[2][1]           # lower and lower
