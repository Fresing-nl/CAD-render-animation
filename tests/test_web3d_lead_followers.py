"""Task 0613a: followers on the web 3D page.

A follower (a joint that follows another by a ratio or a table) is a joint of its own on the page: the page works out
its value from its top joint (``of`` + ``k`` / ``c`` or ``xs`` / ``ys``). Before, it was baked into its leader's clip,
which is only right while nothing else moves: a library crane's "Hook swing" follows "Luff" and turns about a point the
telescope moves, so the hook block was up to 0.33 m off with the boom luffed and telescoped.

One AT-40 from the lifting library: "Up and out" luffs (0–60 %) and telescopes (40–100 %); its "Hook swing" follows
"Luff" by a table here (a table follower that rides on the telescope: freed); its "Slew" is made to follow "Luff" by a
ratio – it rides on no page joint the luff does not ride on, so it stays baked into the luff's clip, as before; its
"Hoist" follows an empty joint "Speed" that moves no part itself – baked into its top's clip too (the top is then on
the page with the follower's parts)."""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lead_motions as lm  # noqa: E402
from fresing_render.core import web3d as core  # noqa: E402
from fresing_render.core import web3d_env as env  # noqa: E402
from fresing_render.core import web3d_lead as lead  # noqa: E402

registered = T.registered
PARTS_M = 5e-4                       # every plain part within 0.5 mm of Blender
TABLE_XS = [0.0, math.radians(20.0), math.radians(45.0)]
TABLE_YS = [0.0, math.radians(-18.0), math.radians(-47.0)]


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    from fresing_render.blender import joints, lead_motions, lifting as BL, web3d
    sc = T._new(step=None)
    c = T._crane(sc, "AT-40")
    p = BL.prefix(c)
    luff, tele, slew, hoist = (joints.find(sc, p + n) for n in ("Luff", "Telescope", "Slew", "Hoist"))
    assert None not in (luff, tele, slew, hoist)
    swing = joints.find(sc, p + "Hook swing")
    assert swing is not None and swing.follows == luff.name
    joints.set_follows(sc, swing, "")
    joints.set_table(sc, swing, luff.name, TABLE_XS, TABLE_YS, "test")
    joints.set_follows(sc, slew, luff.name, ratio=0.5)
    o = np.array(hoist.frame.matrix_world.translation)
    speed = joints.create(sc, "SLIDE", [], o, (0.0, 0.0, -1.0), name="Speed", base=c.root, allow_empty=True)
    joints.set_follows(sc, hoist, speed.name, ratio=1.0)
    for j in (luff, tele, slew, hoist, swing):
        joints.set_value(j, 0.0)
    out_m = 0.8 * tele.max_dist if getattr(tele, "max_dist", 0.0) else 4.0
    lead_motions.add(sc, "Up and out", [lm.Row(luff.name, 0.0, math.radians(40.0), 0, 60),
                                        lm.Row(tele.name, 0.0, out_m, 40, 100, "LINEAR")])
    lead_motions.add(sc, "Pay out", [lm.Row("Speed", 0.0, 3.0, easing="LINEAR")], seconds=3.0)
    for x in sc.fresing.lead_motions:
        x["position"] = 0.0
    bpy.context.view_layer.update()
    tmp = tmp_path_factory.mktemp("followers")
    job = web3d.Job(sc, str(tmp / "followers.glb"), size=256, hide_names=False, animation=False, light="LIVE")
    out = job.run()
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    st = env.page_settings(open(out["html"], encoding="utf-8").read())
    return {"sc": sc, "job": job, "out": out, "doc": doc, "binary": binary, "lead": st["lead"],
            "names": {"luff": luff.name, "tele": tele.name, "slew": slew.name, "hoist": hoist.name,
                      "swing": swing.name}}


def _blender(m, name, p):
    from fresing_render.blender import joints, lead_motions
    sc = m["sc"]
    keep = {j.name: joints.get_value(j) for j in sc.fresing.joints}
    lead_motions.apply(sc, sc.fresing.lead_motions[name], p, refresh=True)
    bpy.context.view_layer.update()
    got = np.array([np.array(ob.matrix_world) for ob, _n in m["job"]._nodes], np.float64)
    for n, v in keep.items():
        joints.set_value(joints.find(sc, n), v, use_limits=False)
    bpy.context.view_layer.update()
    return got


def _page(m, name, p):
    names = [x["name"] for x in m["lead"]["motions"]]
    return lead.page_places(m["doc"], m["binary"], m["lead"], [n for _o, n in m["job"]._nodes],
                            [(names.index(name), p)])


def _labels(m):
    """{joint name: page joint id} – a joint entry's clip carries its name (names are not hidden here)."""
    return {m["doc"]["animations"][e["clip"]]["name"]: k for k, e in enumerate(m["lead"]["joints"])}


def test_followers_are_joints_of_their_own(made):
    ids, js, nm = _labels(made), made["lead"]["joints"], made["names"]
    assert nm["swing"] in ids and nm["slew"] not in ids             # freed / baked into the luff's clip
    sw = js[ids[nm["swing"]]]
    assert sw["of"] == ids[nm["luff"]] and sw["xs"] == pytest.approx(TABLE_XS) and sw["ys"] == pytest.approx(TABLE_YS)
    assert "Speed" in ids and "of" not in js[ids["Speed"]]          # a top that moves nothing itself: as before
    assert nm["hoist"] not in ids


@pytest.mark.parametrize("p", [10.0, 30.0, 50.0, 75.0, 100.0])
def test_up_and_out_gives_blenders_places(made, p):
    want, got = _blender(made, "Up and out", p), _page(made, "Up and out", p)
    off = np.linalg.norm(got[:, :3, 3] - want[:, :3, 3], axis=1)
    worst = int(np.argmax(off))
    assert off[worst] <= PARTS_M, (made["job"]._nodes[worst][0].name, off[worst] * 1000.0)
    assert np.abs(got[:, :3, :3] - want[:, :3, :3]).max() <= 2e-4


def test_a_follower_of_a_joint_that_moves_nothing_stays_in_its_clip(made):
    want, got = _blender(made, "Pay out", 70.0), _page(made, "Pay out", 70.0)
    assert np.linalg.norm(got[:, :3, 3] - want[:, :3, 3], axis=1).max() <= PARTS_M
    hook = [k for k, (o, _n) in enumerate(made["job"]._nodes) if "HOOK BLOCK" in o.name.upper()]
    assert hook
    rest = _page(made, "Pay out", 0.0)
    assert np.linalg.norm(got[hook[0], :3, 3] - rest[hook[0], :3, 3]) > 1.0          # the hook did go down 2.1 m


def test_the_twin_and_the_page_give_the_same_values(made):
    """The page's ``jointValues`` (fr_page.js) and ``core.web3d_lead.with_followers`` in Chromium."""
    from test_web_player import NODE, _browser_works, probe
    html = made["out"]["html"]
    if not NODE or not _browser_works(os.path.dirname(html)):
        pytest.skip("no browser (GitHub's Linux runners)")
    names = [x["name"] for x in made["lead"]["motions"]]
    k = names.index("Up and out")
    o = probe(html, [{"eval": f"frPage.setMotion({k}, 75), frPage.leadState()"}, {"wait": 300},
                     {"eval": "JSON.parse(document.documentElement.dataset.frPlaces || 'null')"}], query="soft=0&places=1")
    assert o["ok"], o
    pos, used = [0.0] * len(names), [0] * len(names)
    pos[k], used[k] = 75.0, 1
    want = lead.with_followers(lead.joint_values(made["lead"]["motions"], pos, used), made["lead"]["joints"])
    got = o["out"][0]["joints"]
    for j, v in want.items():
        assert got[j] is not None and abs(got[j] - v) <= 1e-9, (j, got[j], v)
    places, blender = o["out"][2], _blender(made, "Up and out", 75.0)
    for n, (ob, node) in enumerate(made["job"]._nodes):
        if str(node) in places:
            x = np.array(places[str(node)], float)
            g = lead._trs(x[:3], x[3:7], x[7:])
            assert np.linalg.norm(g[:3, 3] - blender[n][:3, 3]) <= PARTS_M, ob.name
