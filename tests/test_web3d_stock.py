"""Task 0575: the milled block on the web page – the grid of heights read from the cut mesh, the changes frame by frame,
and the page's twin (``fresing_render/web/fr_stock.js``, run by node when it is installed)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess

import numpy as np
import pytest

from fresing_render.core import web3d_env as env
from fresing_render.core import web3d_stock as S

mf = pytest.importorskip("manifold3d")

NODE = shutil.which("node")
STOCK_JS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render", "web",
                        "fr_stock.js")
LO, HI = np.array([-0.04, -0.03, 0.0]), np.array([0.04, 0.03, 0.02])      # a block 80 x 60 x 20 mm


def block():
    return mf.Manifold.cube(tuple((HI - LO).tolist())).translate(tuple(LO.tolist()))


def mesh(m):
    me = m.to_mesh()
    return np.asarray(me.vert_properties)[:, :3].astype(np.float64), np.asarray(me.tri_verts).astype(np.int64)


def pocket(x, y, r, depth):
    """A round pocket (a drilled or milled hole) from the top, ``depth`` deep (through when deeper than the block)."""
    return mf.Manifold.cylinder(depth + 0.01, r, r, 64).translate((x, y, HI[2] - depth))


def slot(x0, x1, y, w, depth):
    return mf.Manifold.cube((x1 - x0, w, depth + 0.01)).translate((x0, y - w / 2, HI[2] - depth))


def grid(cell=0.001):
    return S.grid_for(LO, HI, cell)


def test_grid_spans_the_block_and_stays_small():
    g = grid(0.0005)
    assert (g.xs[0], g.xs[-1], g.ys[0], g.ys[-1]) == (LO[0], HI[0], LO[1], HI[1])
    assert g.dx <= 0.0005 + 1e-12 and g.dy <= 0.0005 + 1e-12
    big = S.grid_for((0, 0, 0), (2.0, 1.0, 0.1))          # a 2 m plate: coarser, never more than MAX_POINTS
    assert big.points <= S.MAX_POINTS and big.dx > S.CELL
    q = g.quantise([LO[2], HI[2], 0.01])
    assert q.tolist() == [0, S.HEIGHT_MAX, round(S.HEIGHT_MAX / 2)]
    assert np.allclose(g.height(q), [LO[2], HI[2], 0.01], atol=(HI[2] - LO[2]) / S.HEIGHT_MAX)


def test_tops_of_a_block_with_a_pocket_and_a_hole_through():
    g = grid()
    v, t = mesh(block() - pocket(-0.02, 0.0, 0.008, 0.005) - pocket(0.02, 0.0, 0.004, 0.05))
    h = S.tops(v, t, g)
    X, Y = np.meshgrid(g.xs, g.ys, indexing="ij")
    in_pocket = np.hypot(X + 0.02, Y) < 0.0075
    in_hole = np.hypot(X - 0.02, Y) < 0.0035
    outside = (np.hypot(X + 0.02, Y) > 0.0085) & (np.hypot(X - 0.02, Y) > 0.0045)
    assert np.allclose(h[in_pocket], HI[2] - 0.005)
    assert np.allclose(h[in_hole], g.z0)                  # nothing above it: the block's bottom
    assert np.allclose(h[outside], HI[2])                 # the edges and corners too (a face covers its edge)
    # a window gives the same heights as the whole grid
    assert np.array_equal(S.tops(v, t, g, 10, 30, 5, 40), h[10:30, 5:40])


def test_tops_takes_a_wall_straight_over_a_point_as_its_top():
    g = grid()                                            # points every 1 mm: x = -0.02 is a point
    v, t = mesh(block() - slot(-0.02, 0.01, 0.0, 0.01, 0.006))
    h = S.tops(v, t, g)
    i = int(np.argmin(np.abs(g.xs + 0.02)))
    j = int(np.argmin(np.abs(g.ys)))
    assert h[i, j] == pytest.approx(HI[2])
    assert h[i + 1, j] == pytest.approx(HI[2] - 0.006)


def test_vertical_axes_only():
    assert S.vertical([[0, 0, 1], [0, 0, -1], [0, 0, 0]])
    assert S.vertical(np.zeros((0, 3)))
    assert not S.vertical([[0, 0, 1], [0.1, 0, 1]])       # a tilted tool (5-axis): not a height over the top


def frames():
    """A block, then a slot milled along x in three steps, then a hole drilled through, then nothing new."""
    cuts = [None, slot(-0.03, -0.01, 0.0, 0.008, 0.004), slot(-0.03, 0.01, 0.0, 0.008, 0.004),
            slot(-0.03, 0.03, 0.0, 0.008, 0.004), pocket(0.0, 0.02, 0.003, 0.05), None]
    m = block()
    out = []
    for c in cuts:
        if c is not None:
            m = m - c
        out.append(mesh(m))
    return out


def recorded(cell=0.001):
    g = grid(cell)
    rec = S.Recorder(g)
    meshes = frames()
    n = [rec.add(v, t) for v, t in meshes]
    return g, rec, meshes, n


def test_recorder_keeps_only_the_changes_and_gives_every_frame_back():
    g, rec, meshes, n = recorded()
    assert n[0] == 0 and n[-1] == 0 and all(k > 0 for k in n[1:5])
    assert rec.frames == len(meshes) and rec.changes == sum(n)
    assert rec.looked < (len(meshes) - 1) * g.points         # only the changed regions were looked at again
    spec, arrays = rec.spec(25), rec.arrays()
    assert len(arrays["fo"]) == rec.frames + 1 and arrays["fo"][1] == 0 and arrays["fo"][-1] == rec.changes
    assert arrays["ev"].dtype == np.uint32 and arrays["h0"].dtype == np.uint16
    for k, (v, t) in enumerate(meshes):
        want = g.quantise(S.tops(v, t, g)).T
        assert np.array_equal(S.heights_at(spec, arrays, k), want), k
    # the slot: 60 x 8 x 4 mm; the hole Ø6 through the 20 mm block (both on the grid's 1 mm cells)
    vol = S.removed_volume(spec, arrays, len(meshes) - 1)
    assert vol == pytest.approx(0.06 * 0.008 * 0.004 + np.pi * 0.003 ** 2 * 0.02, rel=0.15)
    assert S.removed_volume(spec, arrays, 0) == 0.0


def test_frame_at_never_runs_ahead():
    spec = {"n": 10, "fps": 25.0}
    assert [S.frame_at(spec, t) for t in (0.0, 0.039, 0.04, 0.0799, 0.36, 5.0, -1.0)] == [0, 0, 1, 1, 9, 9, 0]


def test_a_change_names_its_point_and_height():
    g, rec, _m, _n = recorded()
    ev = rec.arrays()["ev"]
    cells = ev >> S.HEIGHT_BITS
    assert cells.max() < g.points and (ev & S.HEIGHT_MAX).max() <= S.HEIGHT_MAX
    with pytest.raises(ValueError):
        S.Recorder(S.Grid(0, 0, 1, 1, 0, 1, 1000, 1000))     # more points than 18 bits can name


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_javascript_twin_gives_the_same():
    """fr_stock.js (the page) and core.web3d_stock.heights_at agree, forward, back (the loop) and forward again."""
    g, rec, meshes, _n = recorded()
    spec, arrays = rec.spec(25), rec.arrays()
    order = [0, 2, 3, 5, 1, 4, 4, 0, 5]
    payload = {"spec": spec, "a": {k: v.tolist() for k, v in arrays.items()}, "order": order}
    code = ("const F=require(%s);const J=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            "const a={h0:Uint16Array.from(J.a.h0),ev:Uint32Array.from(J.a.ev),fo:Uint32Array.from(J.a.fo)};"
            "const st=F.make(J.spec,a);const out=[];for(const k of J.order){const ch=st.seek(k);"
            "out.push({k:st.k,h:Array.from(st.h),back:ch===null,n:ch?ch.length:-1,"
            "z:st.z(5),x:st.x(3),y:st.y(4),cut:st.isCut(0)});}"
            "out.push({frames:[0,0.039,0.04,10].map(t=>st.frameAt(t)),dur:st.duration});"
            "console.log(JSON.stringify(out));") % json.dumps(STOCK_JS)
    res = subprocess.run([NODE, "-e", code], input=json.dumps(payload), capture_output=True, text=True, check=True)
    out = json.loads(res.stdout)
    last = 0
    for k, js in zip(order, out):
        assert js["k"] == k
        h = S.heights_at(spec, arrays, k)
        assert np.array_equal(np.array(js["h"]).reshape(g.ny, g.nx), h), k
        assert js["back"] == (k < last)
        if k > last:
            assert js["n"] == int(arrays["fo"][k + 1] - arrays["fo"][last + 1])
        last = k
        assert js["z"] == pytest.approx(float(g.height(h.ravel()[5])))
    assert out[0]["x"] == pytest.approx(g.xs[3]) and out[0]["y"] == pytest.approx(g.ys[4])
    assert out[-1]["frames"] == [S.frame_at(spec, t) for t in (0, 0.039, 0.04, 10)]
    assert out[-1]["dur"] == pytest.approx((spec["n"] - 1) / 25)


def test_page_carries_the_stock_script():
    text = env.page_html("T", b"glb", env.settings(env.default_choice(), [0, 0, 0], [1, 1, 1]))
    assert "FRStock" in text and text.index("FRStock") < text.index("setupStock")
    assert env.STOCK_FILE in env.SCRIPTS
