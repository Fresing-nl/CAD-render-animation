"""Task 0866a: the page itself (fr_ride.js in fr_page.js) puts a hose, a cable or a chain link between two things that move
apart where the Python twin says – in the animation's first loop, in a later one, with the Vessel motion switch off, with a
lead motion's slider moved and in the Film. node runs the script's sums everywhere; the whole page runs in Chromium where
there is one. And a page without such a thing is the page it was."""

import json
import math
import os
import subprocess

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

import ride_page as R  # noqa: E402
import test_flex_drawn as FD  # noqa: E402
import test_web3d_moving as MV  # noqa: E402
import test_web3d_ride_hoses as RH  # noqa: E402

from fresing_render.blender import animation, build, cameras, flex, joints, lead_motions, vessel_motion as VM  # noqa: E402
from fresing_render.core import lead_motions as lm, web3d_env as env, web3d_ride as K  # noqa: E402

registered = RH.registered
WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render", "web")
VESSEL = {"pivot": [3.0, 1.0, 0.5], "heave": [0.1, [[0.4, 0.8, 0.3], [0.1, 1.7, 2.0]]], "roll": [0.0, [[0.05, 0.6, 1.0]]],
          "pitch": [0.01, [[0.03, 0.9, 0.2]]], "ends": [[0, 0, 0], [1, 0, 0]], "hull": [40.0, 12.0]}
SPOTS = ("tubeLines().map(tb => {{ tb.node.updateWorldMatrix(true, false); const e = tb.node.matrixWorld.elements, o = [];"
         " for (let i = 0; i < tb.count; i++) {{ const x = tb.cp[i*3], y = tb.cp[i*3+1], z = tb.cp[i*3+2];"
         " const w = [0,1,2].map(c => e[c]*x + e[4+c]*y + e[8+c]*z + e[12+c]); o.push([w[0], -w[2], w[1]]); }}"
         " return [tb.node.name, o]; }})")


def run_node(code, payload):
    r = subprocess.run([MV.NODE, "-e", code], input=json.dumps(payload), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


@pytest.mark.skipif(MV.NODE is None, reason="node is not installed")
def test_the_script_and_its_twin_give_the_same():
    rng = np.random.default_rng(3)
    node = np.eye(4)
    node[:3, :3] = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]) * 0.5
    node[:3, 3] = (2.0, -1.0, 4.0)
    pts = rng.normal(size=(9, 3)) * 5.0
    w = rng.random((3, 9, 2)) * 0.5
    q = np.round(w * 65535.0)
    cases = [(vessel, on, ts, ta, base, groups) for vessel in (VESSEL, None) for on in (True, False)
             for ts, ta in ((4.0, 4.0), (31.0, 2.5)) for base, groups in (("", ["STILL", "LEVEL"]), ("STILL", ["", "LEVEL"]))]
    code = ("const M=require(%s),F=require(%s);const J=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(J.cases.map(c=>{const D=F.matrices(M,c[0],c[1],c[2],c[3],c[4],c[5]);"
            "const n=J.node;const out={D};"
            "const cp=Float64Array.from(J.pts);const I=J.inv;"
            "const mul=(a,b)=>{const o=[];for(let k=0;k<4;k++)for(let r=0;r<4;r++){let s=0;for(let i=0;i<4;i++)s+=a[i*4+r]*b[k*4+i];"
            "o.push(s);}return o;};F.points(cp,9,D.map(d=>mul(mul(I,d),n)),J.w,1,2,0.25);out.p=Array.from(cp);return out;})));"
            % (json.dumps(os.path.join(WEB, "fr_math.js")), json.dumps(os.path.join(WEB, "fr_ride.js"))))
    got = run_node(code, {"cases": cases, "node": node.T.ravel().tolist(), "inv": np.linalg.inv(node).T.ravel().tolist(),
                          "pts": pts.ravel().tolist(), "w": q.ravel().tolist()})
    mixed = (q[1] * 0.75 + q[2] * 0.25) / 65535.0
    for c, g in zip(cases, got):
        D = K.matrices(*c)
        assert np.abs(np.array(g["D"]).reshape(-1, 4, 4).transpose(0, 2, 1) - D).max() < 1e-9, c
        assert np.abs(np.array(g["p"]).reshape(-1, 3) - K.ride(pts, mixed, node, D)).max() < 1e-9, c
        if c[0] is None or (c[1] and c[2] == c[3]):
            assert np.abs(D - np.eye(4)).max() < 1e-9            # both clocks agree: nothing is moved


def moments(page):
    """[(steps for the page, ts - start, t, on)]: first loop, a later one, switched off, a slider, on again."""
    d = float(page.sc.frame_end - page.sc.frame_start) / 25.0
    return [("frPage.setItem('vessel', true), frPage.setTime(1.3), 0", 1.3, 1.3, True),
            (f"frPage.setTime({3 * d + 0.9}), 0", 3 * d + 0.9, 0.9, True),
            ("frPage.setItem('vessel', false), 0", 3 * d + 0.9, 0.9, False),
            ("frPage.setItem('vessel', true), frPage.setMotion(0, 60), 0", 3 * d + 0.9, None, True),
            (f"frPage.setFilm && frPage.setFilm(true, false), frPage.setTime({2 * d + 2.1}), 0", 2 * d + 2.1, 2.1, True)]


def lead_at(page):
    return float(page.st["lead"]["t"])


def seen_on(page, tmp_path, what, expected):
    """``what`` (a JS expression) in the page at every moment, against ``expected(ts, t, on)``."""
    from test_web_player import _browser_works, probe
    if MV.NODE is None or not _browser_works(tmp_path):
        return                                          # (GitHub's Linux runners: the sums are checked by node above)
    ms, steps = moments(page), [{"eval": "frPage.paused = true, frPage.duration"}]
    for js, *_ in ms:
        steps += [{"eval": js}, {"wait": 350}, {"eval": what}]
    got = probe(page.html, steps, query="soft=0")
    assert got["ok"], got
    assert got["out"][0] == pytest.approx(float(page.sc.frame_end - page.sc.frame_start) / 25.0, abs=0.05)
    for (js, late, t, on), have in zip(ms, got["out"][3::3]):
        expected(page.start + late, lead_at(page) if t is None else t, on, have, js)


def with_camera(sc):
    """A Camera step, so that the page has a Film."""
    if sc.camera is None:
        sc.camera = cameras.add_camera(sc, "ISO")
    b = sc.fresing.animations[0].blocks.add()
    b.kind, b.camera_mode, b.start, b.duration, b.camera = "CAMERA", "CUT", 2.0, 0.0, sc.camera


def test_a_hose_between_a_ship_and_a_quay(tmp_path):
    sc, name, a, b = RH.scene_of_two(tmp_path, False)
    from sail_scenes import parts
    house = next(o for o in parts(sc, a) if o.get(build.PROP_NAME) == "WHEELHOUSE")
    joints.create(sc, "SLIDE", [house], house.matrix_world.translation.copy(), Vector((0, 0, 1)), name="House")
    lead_motions.add(sc, "House up", [lm.Row("House", 0.0, 1.0, easing="LINEAR")])
    with_camera(sc)
    animation.bake(sc, sc.fresing.animations[0])
    R.frame(sc, 1)
    page = R.Page(sc, tmp_path, True, True)
    assert page.st["ride"] is True and "fr_ride" in page.text and page.st.get("films")
    ob = flex.find(sc, name).part

    def expected(ts, t, on, have, js):
        line = np.array(dict(have)[page.doc["nodes"][page.nodes[ob.name]]["name"].replace(" ", "_")])
        want = page.line(ob, ts, t, on)[0]
        assert len(line) == len(want) and np.abs(line - want).max() < 1e-3, (js, np.abs(line - want).max())
    seen_on(page, tmp_path, "frPage." + SPOTS.replace("{{", "{").replace("}}", "}"), expected)
    # later and switched off are really other places
    p = [page.line(ob, page.start + x, 1.3, on)[0] for x, on in ((1.3, True), (9.0, True), (9.0, False))]
    assert np.abs(p[0] - p[1]).max() > 0.02 and np.abs(p[1] - p[2]).max() > 0.02


def test_a_chain_between_a_ship_and_a_thing_that_stands(tmp_path):
    sc = FD.load(str(tmp_path), os.path.join(RH.DATA, "test_flex_chains_a.step"))
    MV._chains(sc)
    lead_motions.add(sc, "Z", [lm.Row("Z", 0.0, 0.05, easing="LINEAR")])
    with_camera(sc)
    RH.rough(sc)
    VM.add_marks(sc, [FD.named(sc, "X.ASM")], "STILL")
    VM.sync(sc)
    animation.bake(sc, sc.fresing.animations[0])
    R.frame(sc, 1)
    page = R.Page(sc, tmp_path, True, True)
    links = [r.obj for item in sc.fresing.flex for r in item.links if page.extras(r.obj).get("fr_ride")]
    assert len(links) > 10 and page.st["ride"] is True
    # the ends sit in their brackets, at every moment
    item = next(it for it in sc.fresing.flex if any(r.obj in links for r in it.links))
    pairs = [(item.links[0].obj, item.a_part), (item.links[len(item.links) - 1].obj, item.b_part)]
    for f in (1, 40, 76):
        for later in R.LATER:
            for on in (True, False):
                assert R.seen_rigid(sc, page, pairs, f, later, on) < 0.002, (f, later, on)
    ids = [page.nodes[o.name] for o in links[::5]]

    def expected(ts, t, on, have, js):
        for ob, m in zip(links[::5], have):
            C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)       # Blender's axes -> three's
            got = np.linalg.inv(C) @ np.array(m).reshape(4, 4).T
            want = page.rigid(ob, ts, t, on)
            assert np.abs(got[:3, 3] - want[:3, 3]).max() < 1e-3, (js, ob.name, got[:3, 3], want[:3, 3])
    seen_on(page, tmp_path, f"{json.dumps(ids)}.map(n => {{ const o = frPage.nodes[n]; o.updateWorldMatrix(true, false); "
                            "return o.matrixWorld.elements; })", expected)


def test_a_page_without_such_a_thing_is_what_it_was():
    """fr_ride.js and the lines marked for it are in no other page; without them fr_page.js is main's, byte for byte."""
    st = env.settings(env.default_choice(), [0, 0, 0], [1, 1, 1])
    plain, ridden = env.page_script(st), env.page_script(dict(st, ride=True))
    assert "FRRide" not in plain and env.RIDE_LINE not in plain
    assert "FRRide" in ridden and ridden.count(env.RIDE_LINE) > 20
    text = open(os.path.join(WEB, env.PAGE_FILE), encoding="utf-8").read().splitlines()
    assert not [x for x in text if ("FRRide" in x or "fr_ride" in x) and env.RIDE_LINE not in x]
