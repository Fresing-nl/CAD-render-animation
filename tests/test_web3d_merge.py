"""Big models drawn in few calls on the web 3D page (task 0734, ``fr_merge.js``), no Blender.

Still parts are drawn together: one three.js BatchedMesh per look. Every function of the page must work on such a part
and the picture must stay the same. Here, on small made-up pages forced to merge (``merge=1`` in the address):

- every browser test of the part tools (``test_web_tools.py``: card, hover, Measure on faces / edges / holes, Slice and
  its caps, Fade the rest) once more on merged parts;
- the same pixels with and without merging – plain, faded, sliced, hovered, with shadows at every quality level, with
  baked light (vertex light) –;
- a part a slider (lead motion) or an exploded view moves leaves its batch and comes back at rest; a part the
  animation moves is never in one; the Film's labels sit on a merged part;
- a page below ``FRMerge.MIN_MESHES`` meshes is left alone, one at it is merged.

Driven in headless Chromium by ``tools/web_player_probe.js`` (software graphics; ``soft=0`` tests the rest as if it had
a graphics card). GitHub's Linux runner cannot start Chromium (task 0106): there the scripts are checked by node.
"""

import json
import os
import re

import numpy as np
import pytest

from fresing_render.core import web3d, web3d_env as env

import test_web_tools as tw
from test_web_player import VIEWS, browser_test, probe

MERGE_JS = os.path.join(web3d.WEB_DIR, env.MERGE_FILE)
LOOK = {"pbrMetallicRoughness": {"baseColorFactor": [0.5, 0.5, 0.5, 1.0], "metallicFactor": 0.0,
                                 "roughnessFactor": 0.9}}
QUAD = np.array([[-1, 0, -1], [1, 0, -1], [1, 0, 1], [-1, 0, 1]], float)
UP = np.tile(np.array([[0, 127, 0]], np.int8), (4, 1))
TRI = np.array([[0, 2, 1], [0, 3, 2]])
TOP = "orbit=0,1,3"                       # the camera straight down: screen right = +x, screen top = -z


# ---------------------------------------------------------------------------
# pages
# ---------------------------------------------------------------------------

def quads(still=3, animated=False, lead=None, size=1.0, gap=3.0):
    """``still`` up-facing quads on one mesh along x (three's y = 0, x = 0, gap, 2 gap …); ``animated``: one more
    that bobs for 4 s (clip 0); ``lead``: {node: three-translation at 100 %} – one clip (after the animation's) that
    moves those nodes from their place."""
    g = web3d.Gltf()
    look = g.material(LOOK)
    mesh = g.mesh("part", QUAD * size, UP, None, [(look, TRI)], quantize=False)
    at = []
    for k in range(still):
        g.node({"mesh": mesh, "translation": [gap * k, 0.0, 0.0]})
        at.append([gap * k, 0.0, 0.0])
    if animated:
        x = gap * still
        g.node({"mesh": mesh, "translation": [x, 0.0, 0.0]})
        times = np.linspace(0, 4, 9)
        g.animation("Anim", times, [(still, "translation", np.array([[x, 0.5 * np.sin(t), 0.0] for t in times]))])
    if lead:
        g.animation("Lead", np.array([0.0, 1.0]),
                    [(n, "translation", np.array([at[n], np.add(at[n], d)])) for n, d in lead.items()])
    return g.glb()


def lead_block(clip, parts, xview=False):
    name = "Exploded view" if xview else "Lift"
    m = {"name": name, "about": "", "seconds": 1.0, "at": 0.0, "ends": ["0 %", "100 %"],
         "rows": [{"j": 0, "v0": 0.0, "v1": 1.0, "start": 0.0, "end": 100.0, "easing": "LINEAR"}]}
    if xview:
        m["xview"] = name
    return {"t": 0.0, "motions": [m],
            "joints": [{"clip": clip, "lo": 0.0, "hi": 1.0, "apply": 0, "kind": "XVIEW" if xview else "SLIDE",
                        "parts": parts}]}


def page(path, glb, animated=False, lead=None, shadows=False, films=None, lo=(-1.5, -1.5, 0.0), hi=(8.0, 1.5, 0.1)):
    ch = dict(env.default_choice(), shadows=shadows, auto=False, quality="BALANCED", sea=False, haze=False, rain=False)
    st = env.settings(ch, list(lo), list(hi), sky={"kind": "SKY", "sun": env.sun_vector(40, 30)}, plain=not shadows)
    st["views"] = VIEWS
    if lead:
        st["lead"] = lead
    if films:
        st["films"] = films
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(env.page_html("Merge test", glb, st, animated=animated, note="Made with Fresing Render"))
    return str(path)


def grid(nx=9, ny=7):
    return [((i + 0.5) / nx, (j + 0.5) / ny) for j in range(ny) for i in range(nx)]


def pixels(path, steps, query, points=None, size="800x600", **kw):
    """The page's own pixel probes (``probe=``) after the steps, and the merge state: (probe, state, out)."""
    pts = points or grid()
    q = query + "&probe=" + ";".join(f"{x:.4f},{y:.4f}" for x, y in pts)
    out = probe(path, list(steps) + [{"wait": 400}, {"eval": "frPage.probe"},
                                     {"eval": "frPage.drawInfo()"}], query=q, size=size, **kw)
    assert out["ok"], out
    return np.array(out["out"][-2], float), out["out"][-1], out["out"]


def same(a, b, tol=3):
    """Pictures the same: every probe within ``tol`` of 255 per channel (antialiasing on an edge may differ by one)."""
    d = np.abs(np.asarray(a, float) - np.asarray(b, float)).max()
    assert d <= tol, f"pixels differ by up to {d}"


# ---------------------------------------------------------------------------
# no browser
# ---------------------------------------------------------------------------

def test_the_page_carries_the_merge_script_and_nothing_else_grows():
    """The script is in every page; the model's file is the same bytes as before (no part ids are written)."""
    text = open(MERGE_JS, encoding="utf-8").read()
    st = env.settings(env.default_choice(), [0, 0, 0], [1, 1, 1])
    glb = quads()
    html = env.page_html("x", glb, st)
    assert env._inline(env._read(env.MERGE_FILE)) in html
    assert html.index("FRMerge") < html.index("window.frPage = {")            # read before the page uses it
    assert len(text.encode("utf-8")) < 16000, "the merge script stays small: it is in every page"
    assert env.page_glb(html) == glb
    assert re.search(r"MIN_MESHES\s*=\s*600\b", text)


def test_the_merge_script_parses():
    if tw.NODE:
        import subprocess
        subprocess.run([tw.NODE, "--check", MERGE_JS], check=True)


# ---------------------------------------------------------------------------
# the part tools on merged parts: every browser test of test_web_tools once more
# ---------------------------------------------------------------------------

TOOLS = sorted(n for n in dir(tw) if n.startswith("test_") and hasattr(getattr(tw, n), "__wrapped__"))


def test_every_part_tool_test_is_run_on_merged_parts():
    assert len(TOOLS) >= 13, TOOLS


# pages whose parts are never merged, and why (still run: nothing may break with merging on)
NEVER = {"test_cables_drawn_by_the_page_stickers_cut_faces_and_fade":
         "the block carries a sticker and the cable is drawn by the page: neither is merged"}


@pytest.mark.parametrize("name", TOOLS)
def test_part_tools_on_merged_parts(name, tmp_path, monkeypatch):
    seen = []
    plain = tw.probe

    def merged(path, steps, query="soft=0", **kw):
        out = plain(path, list(steps) + [{"eval": "frPage.drawInfo().merge"}],
                    query=(query + "&" if query else "") + "merge=1", **kw)
        seen.append(out["out"].pop())
        return out

    monkeypatch.setattr(tw, "probe", merged)
    getattr(tw, name)(tmp_path)
    if tw._WORKS.get("ok"):
        assert seen, "the test drove a page"
        for m in seen:
            if name in NEVER:
                assert m and m["batched"] == 0, (NEVER[name], m)
            else:
                assert m and m["batches"] >= 1 and m["batched"] >= 2, m     # its parts really were merged


# ---------------------------------------------------------------------------
# the picture stays the same
# ---------------------------------------------------------------------------

@browser_test
def test_still_parts_are_one_call_and_the_same_picture(tmp_path):
    path = page(tmp_path / "q.html", quads(3))
    off, d0, _o = pixels(path, [], "soft=0&merge=0&" + TOP)
    on, d1, _o = pixels(path, [], "soft=0&merge=1&" + TOP)
    auto, d2, _o = pixels(path, [], "soft=0&" + TOP)
    same(off, on)
    assert len({tuple(p) for p in off.tolist()}) >= 2                       # the quads are in the picture
    assert d1["merge"]["batched"] == 3 and d1["merge"]["batches"] == 1 and d1["merge"]["partsIn"] == 3
    assert d1["calls"] == d0["calls"] - 2, (d0["calls"], d1["calls"])
    assert d2["merge"]["batched"] == 0 and "small" in d2["merge"]["why"] and d2["calls"] == d0["calls"]


@browser_test
def test_tools_pictures_the_same_merged(tmp_path):
    """Fade the rest, a slice with its red cut face and the hover light look the same on merged parts."""
    path, _g = tw.write(tmp_path / "tools.html")
    steps = [{"eval": tw.CAM}, {"wait": 300}, {"key": "t"}, {"eval": tw.at("block_top")}]
    out = tw.probe(path, steps)
    bx, by = out["out"][3]
    sx, sy = tw.probe(path, [{"eval": tw.CAM}, {"wait": 300}, {"eval": tw.at("shaft_top")}])["out"][2]
    cases = {
        "plain": [{"eval": tw.CAM}],
        "fade": steps + [{"tap": [bx, by]}],
        "slice": [{"eval": tw.CAM}, {"wait": 300}, {"eval": tw.keep_x(0.3, below=True)}, {"key": "c"}],
        "hover": [{"eval": tw.CAM}, {"wait": 300}, {"key": "i"}, {"move": [sx, sy]}],
    }
    pts = grid(15, 10)
    for what, st in cases.items():
        a, _d0, o0 = pixels(path, st, "soft=0&merge=0", pts, size="900x600")
        b, d1, o1 = pixels(path, st, "soft=0&merge=1", pts, size="900x600")
        assert d1["merge"]["batched"] == 3, (what, d1)
        if what == "fade":                     # the part kept solid is drawn by itself, not also in its batch
            assert d1["merge"]["out"] == 1 and d1["merge"]["shown"] == 2, d1
        same(a, b)
        if what == "slice":
            red = [p for p in b.tolist() if p[0] > 150 and p[1] < 70 and p[2] < 70]
            assert red, "the cut face shows the cap colour on merged parts"


@browser_test
def test_shadows_and_every_quality_level_the_same(tmp_path):
    path = page(tmp_path / "s.html", quads(3, size=0.8), shadows=True)
    for level in ("PHONE", "BALANCED", "BEST"):
        st = [{"eval": f"frPage.setQuality('{level}'), 0"}, {"wait": 500}]
        a, _d0, _o = pixels(path, st, "soft=0&auto=0&merge=0&orbit=0.6,0.7,3")
        b, d1, _o = pixels(path, st, "soft=0&auto=0&merge=1&orbit=0.6,0.7,3")
        assert d1["merge"]["batched"] == 3, d1
        same(a, b, tol=4)


@browser_test
def test_baked_light_the_same_on_merged_parts(tmp_path):
    import test_web3d_light_page as lp
    m = lp.Model()
    lo, hi = lp.texel(0.1), lp.texel(1.0)
    m.vertex(-1.1, [[lo] * 3, [hi] * 3, [hi] * 3, [lo] * 3])
    m.vertex(1.1, [[hi] * 3, [lo] * 3, [lo] * 3, [hi] * 3])
    m.vertex(3.3, [[lo] * 3, [lo] * 3, [hi] * 3, [hi] * 3])
    m.plain(-3.3)
    path = m.page(tmp_path / "light.html", light=lp.ALL)
    pts = [(x, y) for x in np.linspace(0.05, 0.95, 19) for y in (0.4, 0.5, 0.6)]
    out = {}
    for q in ("merge=0", "merge=1"):
        r = lp._read(path, query=lp.TOP + "&" + q, probe=pts)
        out[q] = (np.array(r["probe"], float), r["player"]["merge"])
    same(out["merge=0"][0], out["merge=1"][0])
    assert out["merge=1"][1]["batched"] == 3, out["merge=1"][1]               # the three vertex-lit copies


# ---------------------------------------------------------------------------
# parts that move
# ---------------------------------------------------------------------------

@browser_test
def test_a_part_a_slider_moves_leaves_its_batch_and_comes_back(tmp_path):
    glb = quads(3, lead={0: [0.0, 0.0, 2.6]})                 # quad 0 slides 2.6 m towards the screen's bottom
    path = page(tmp_path / "l.html", glb, lead=lead_block(0, 1), lo=(-1.5, -1.5, 0.0), hi=(7.5, 3.6, 0.1))
    q = "soft=0&merge=1&" + TOP
    st = "frPage.drawInfo().merge"
    out = probe(path, [{"wait": 200}, {"eval": st}, {"eval": "frPage.drawInfo().calls"},
                       {"eval": "frPage.setMotion(0, 100), 0"}, {"wait": 300}, {"eval": st},
                       {"eval": "frPage.drawInfo().calls"},
                       {"eval": "frPage.setMotion(0, 0), 0"}, {"wait": 300}, {"eval": st},
                       {"eval": "frPage.drawInfo().calls"}], query=q, size="800x600")
    assert out["ok"], out
    o = out["out"]
    assert o[1]["batched"] == 3 and o[1]["movable"] == 1 and o[1]["out"] == 0
    assert o[5]["out"] == 1 and o[5]["shown"] == 2 and o[6] == o[2] + 1   # drawn by itself (one call more), not twice
    assert o[9]["out"] == 0 and o[9]["shown"] == 3 and o[10] == o[2]     # back at its place: back in the batch
    # the picture at 0 % and 100 %: nothing left at the old place (the batch hides it), the part at the new one
    path2 = page(tmp_path / "l2.html", glb, lead=lead_block(0, 1), lo=(-1.5, -1.5, 0.0), hi=(7.5, 3.6, 0.1))
    pts = grid(31, 21)
    for pos in (0, 100):
        st2 = [{"eval": f"frPage.setMotion(0, {pos}), 0"}]
        a, _d, _o = pixels(path2, st2, "soft=0&merge=0&" + TOP, pts)
        b, _d, _o = pixels(path2, st2, "soft=0&merge=1&" + TOP, pts)
        same(a, b)


@browser_test
def test_an_exploded_view_takes_its_parts_out_and_back(tmp_path):
    glb = quads(3, lead={0: [0.0, 0.0, -2.0], 2: [0.0, 0.0, 2.0]})
    path = page(tmp_path / "x.html", glb, lead=lead_block(0, 2, xview=True), lo=(-1.5, -3.5, 0.0), hi=(7.5, 3.5, 0.1))
    st = "frPage.drawInfo().merge"
    out = probe(path, [{"wait": 200}, {"eval": st}, {"eval": "frPage.motions.map(m => m.xview)"},
                       {"eval": "frPage.setMotion(0, 60), 0"}, {"wait": 300}, {"eval": st},
                       {"eval": "frPage.setMotion(0, 0), 0"}, {"wait": 300}, {"eval": st}],
                query="soft=0&merge=1&" + TOP, size="800x600")
    assert out["ok"], out
    o = out["out"]
    assert o[1]["batched"] == 3 and o[1]["movable"] == 2 and o[2] == ["Exploded view"]
    assert o[5]["out"] == 2 and o[5]["shown"] == 1 and o[8]["out"] == 0 and o[8]["shown"] == 3
    pts = grid(31, 21)
    st2 = [{"eval": "frPage.setMotion(0, 100), 0"}]
    a, _d, _o = pixels(path, st2, "soft=0&merge=0&" + TOP, pts)
    b, _d, _o = pixels(path, st2, "soft=0&merge=1&" + TOP, pts)
    same(a, b)


@browser_test
def test_a_part_the_animation_moves_is_never_merged(tmp_path):
    path = page(tmp_path / "a.html", quads(2, animated=True), animated=True, lo=(-1.5, -1.5, -0.6), hi=(7.5, 1.5, 0.6))
    out = probe(path, [{"wait": 200}, {"eval": "frPage.drawInfo().merge"},
                       {"eval": "frPage.paused = true, frPage.setTime(1.0), 0"}, {"wait": 300},
                       {"eval": "frPage.nodes[2].position.y"}],
                query="soft=0&merge=1", size="800x600")
    assert out["ok"], out
    m = out["out"][1]
    assert m["parts"] == 3 and m["batched"] == 2 and m["partsIn"] == 2 and m["movable"] == 0
    assert abs(out["out"][4] - 0.5 * np.sin(1.0)) < 0.02          # it still plays
    side = "orbit=0,0.2,3"
    pts = grid(15, 9)
    for t in (0.5, 1.5):
        st = [{"eval": f"frPage.paused = true, frPage.setTime({t}), 0"}]
        a, _d, _o = pixels(path, st, "soft=0&merge=0&" + side, pts)
        b, _d, _o = pixels(path, st, "soft=0&merge=1&" + side, pts)
        same(a, b)


@browser_test
def test_film_labels_sit_on_a_merged_part(tmp_path):
    import test_web3d_film as fm
    film, _p, _q, _v = fm.film_block(extras=True)
    film["labels"]["items"] = [{"node": 0, "at": [0.0, 0.0, 0.0], "w": None, "text": "Still plate"}]
    path = page(tmp_path / "f.html", quads(2, animated=True), animated=True, films=[film],
                lo=(-1.0, -1.0, 0.0), hi=(4.0, 1.0, 0.6))
    steps = [{"eval": "frPage.drawInfo().merge"}]
    for t in (1.0, 2.0):
        steps += [{"eval": f"frPage.paused = true, frPage.setFilm(true, false), frPage.setTime({t}), 0"},
                  {"wait": 250},
                  {"eval": "(function(){var o=frPage.nodes[0], T=frPage.three.T, c=frPage.three.camera;"
                           "var v=new T.Vector3().setFromMatrixPosition(o.matrixWorld).project(c);"
                           "var r=frPage.three.canvas.getBoundingClientRect();"
                           "return [(v.x+1)/2*r.width, (1-v.y)/2*r.height, frPage.filmLabels]})()"}]
    out = probe(path, steps, query="soft=0&merge=1", size="900x600")
    assert out["ok"], out
    assert out["out"][0]["batched"] == 2
    for got in out["out"][3::3]:
        x, y, labels = got
        lab = next(lb for lb in labels if lb["text"] == "Still plate")
        assert abs(lab["anchor"][0] - x) < 1.0 and abs(lab["anchor"][1] - y) < 1.0


# ---------------------------------------------------------------------------
# when to merge
# ---------------------------------------------------------------------------

@browser_test
def test_a_page_drawn_without_a_graphics_card_is_not_merged(tmp_path):
    """Software drawing (here: SwiftShader, as a PC without a graphics card) pays for triangles, not calls."""
    path = page(tmp_path / "w.html", quads(3))
    out = probe(path, [{"wait": 200}, {"eval": "[frPage.warned, frPage.drawInfo().merge]"}], query="", size="800x600")
    assert out["ok"], out
    warned, m = out["out"][1]
    assert warned == "software" and m["batched"] == 0 and m["why"] == "drawn without a graphics card", m
    out = probe(path, [{"wait": 200}, {"eval": "frPage.drawInfo().merge"}], query="merge=1", size="800x600")
    assert out["out"][1]["batched"] == 3                     # the address still asks for it (the Heavy line does)


@browser_test
def test_merged_from_min_meshes_on(tmp_path):
    def many(n):
        g = web3d.Gltf()
        look = g.material(LOOK)
        mesh = g.mesh("part", QUAD * 0.04, UP, None, [(look, TRI)], quantize=False)
        for k in range(n):
            g.node({"mesh": mesh, "translation": [0.1 * (k % 30), 0.0, 0.1 * (k // 30)]})
        return g.glb()
    res = {}
    for n in (599, 600):
        path = page(tmp_path / f"n{n}.html", many(n), lo=(-0.1, -2.1, 0.0), hi=(3.0, 0.1, 0.01))
        out = probe(path, [{"wait": 200}, {"eval": "[frPage.drawInfo(), FRMerge.MIN_MESHES]"}], query="soft=0",
                    size="800x600")
        assert out["ok"], out
        res[n] = out["out"][1]
    assert res[599][1] == 600
    assert res[599][0]["merge"]["batched"] == 0 and res[599][0]["calls"] >= 599
    assert res[600][0]["merge"]["batched"] == 600 and res[600][0]["calls"] < 10


# ---------------------------------------------------------------------------
# the Heavy line's reader: a page turned with a real clock (core/web3d_turn.py)
# ---------------------------------------------------------------------------

def test_the_readers_websocket_frames_both_ways():
    """Short, 16-bit and 64-bit lengths, masked from us, a ping in between, a reply in two pieces."""
    import socket
    import struct
    import threading

    from fresing_render.core import web3d_turn as wt
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]
    texts = ["x" * 5, "y" * 300, "z" * 70000]
    got = []

    def serve():
        c, _a = srv.accept()
        head = b""
        while b"\r\n\r\n" not in head:
            head += c.recv(4096)
        c.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n")
        buf = b""

        def exact(n):
            nonlocal buf
            while len(buf) < n:
                buf += c.recv(65536)
            out, buf = buf[:n], buf[n:]
            return out
        for _t in texts:
            b0, b1 = exact(2)
            assert b0 == 0x81 and b1 & 0x80                       # one text frame, masked
            n = b1 & 0x7F
            n = struct.unpack(">H", exact(2))[0] if n == 126 else struct.unpack(">Q", exact(8))[0] if n == 127 else n
            mask = exact(4)
            got.append(bytes(b ^ mask[i % 4] for i, b in enumerate(exact(n))).decode())
        c.sendall(bytes([0x89, 0]))                               # a ping: skipped
        reply = ("r" * 200).encode()
        c.sendall(bytes([0x01, 126]) + struct.pack(">H", 100) + reply[:100])          # a first piece
        c.sendall(bytes([0x80, 126]) + struct.pack(">H", 100) + reply[100:])          # the last piece
        c.close()

    th = threading.Thread(target=serve, daemon=True)
    th.start()
    ws = wt._Socket(f"ws://127.0.0.1:{port}/devtools/page/X", 10)
    for t in texts:
        ws.send(t)
    assert ws.recv() == "r" * 200
    th.join(10)
    ws.close()
    srv.close()
    assert got == texts


@browser_test
def test_the_reader_turns_a_page_with_a_real_clock(tmp_path):
    from fresing_render.core import web3d_turn as wt
    path = page(tmp_path / "t.html", quads(3))
    m = wt.turn(path, query="auto=0&merge=1", seconds=1.5, size=(800, 600), timeout=120)
    e = wt.turn(path, query="auto=0&merge=0", seconds=1.5, size=(800, 600), timeout=120)
    assert m["fps"] > 1 and e["fps"] > 1 and not m["errors"]
    assert m["merge"]["batched"] == 3 and m["calls"] == e["calls"] - 2
    assert isinstance(m["software"], bool) and m["gpu"]          # what drew it is named
    assert 0 < m["open_s"] < 60 and m["render_ms"] is not None and m["heap_mb"] > 0
