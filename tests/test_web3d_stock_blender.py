"""Task 0575: the web export of a milled block (``blender/web3d_stock.py``) on the test mill of ``test_machining.py``:
a 5 mm deep slot, 50 mm long, milled by an animation. With "Animation in the file" the block's node carries
``extras.fr_stock``: whole at the first frame, the app's own cut (``machining``) at every frame after, the cut faces'
look. Without the animation, or with milling off, nothing is added (the block as at the frame shown)."""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
mf = pytest.importorskip("manifold3d")

from fresing_render.blender import machining, web3d  # noqa: E402
from fresing_render.core import web3d as core  # noqa: E402
from fresing_render.core import web3d_stock as S  # noqa: E402

import test_machining as TM  # noqa: E402  (its module fixture registers the app)

addon = TM.addon
scene = TM.scene
SLOT_VOLUME = (50 * 10 + math.pi * 25) * 5          # mm³: 50 mm long, Ø10, 5 deep


def export(sc, tmp_path, **kw):
    sc.frame_set(sc.frame_start)
    out = web3d.export(sc, str(tmp_path / "m.glb"), page=False, light="LIVE", **kw)
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    holders = [n for n in doc["nodes"] if "fr_stock" in n.get("extras", {})]
    return out, doc, binary, holders


def test_the_milled_block_goes_onto_the_page_cut_frame_by_frame(scene, tmp_path):
    frames = TM.anim(scene, TM.SLOT)
    TM.set_up(scene)
    out, doc, binary, holders = export(scene, tmp_path, animation=True)
    assert len(holders) == 1
    spec = holders[0]["extras"]["fr_stock"]
    a = {k: core.accessor_array(doc, binary, spec[k]).ravel() for k in ("h0", "ev", "fo")}
    a = {"h0": a["h0"].astype(np.uint16), "ev": a["ev"].astype(np.uint32), "fo": a["fo"].astype(np.uint32)}
    assert spec["n"] == frames and spec["fps"] == pytest.approx(scene.render.fps / scene.render.fps_base)
    # the grid spans the 200 x 200 mm block, its heights its 40 mm
    assert spec["x1"] - spec["x0"] == pytest.approx(0.2, abs=5e-4) and spec["z1"] - spec["z0"] == pytest.approx(0.04, abs=5e-4)
    assert S.removed_volume(spec, a, 0) == 0.0
    vol = S.removed_volume(spec, a, spec["n"] - 1) * 1e9
    assert vol == pytest.approx(SLOT_VOLUME, rel=0.06)
    half = S.removed_volume(spec, a, 50) * 1e9                 # frame 51: half way along X
    assert 0.3 * SLOT_VOLUME < half < 0.75 * SLOT_VOLUME
    # the last frame's heights are the app's own mesh at that frame, read on the same grid
    grid = S.Grid.from_spec(spec)
    tl = machining._timeline(scene)
    v, t = tl.mesh_at(float(scene.frame_end))[:2]
    want = grid.quantise(S.tops(v, t, grid)).T
    assert np.array_equal(S.heights_at(spec, a, spec["n"] - 1), want)
    assert spec["cut"] >= 0                                    # the cut faces' look (Milling > Cut faces)
    assert out["stock"]["frames"] == frames and out["stock"]["changes"] == len(a["ev"])


def test_nothing_without_the_animation_or_with_milling_off(scene, tmp_path):
    TM.anim(scene, TM.SLOT)
    TM.set_up(scene)
    _o, _d, _b, holders = export(scene, tmp_path, animation=False)
    assert holders == []
    machining.settings(scene).enabled = False
    _o, _d, _b, holders = export(scene, tmp_path, animation=True)
    assert holders == []
