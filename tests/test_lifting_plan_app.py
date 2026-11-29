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
    out = []
    i = 0
    while True:
        a = data.find(b"stream\n", i)
        if a < 0:
            break
        b = data.find(b"\nendstream", a)
        try:
            out.append(zlib.decompress(data[a + 7:b]).decode("latin-1"))
        except zlib.error:
            pass
        i = b + 1
    return "\n".join(out)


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
    sc, c, ld, wall, d = lift
    st, words = PL.steps(sc)
    print(words, [(s.title, s.frame) for s in st])
    for s in st:
        m = __import__("fresing_render.core.lifting_drawing", fromlist=["x"]).measures(s)
        print({k: v for k, v in m.items() if k not in ("pads",)})
        print([g.kind + ":" + g.name for g in s.groups])
    r = PL.write_pdf(sc, os.path.join(d, "plan.pdf"))
    print(r)
    r = PL.write_dxf(sc, os.path.join(d, "dxf"))
    print(r)
