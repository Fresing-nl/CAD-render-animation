"""PREP 0613 PROTOTYPE (branch prep/0613-multi-crane-page, never merged): a multi-crane lift on the web 3D page.

0610's tandem lift (two AT-100s "West" / "East", a 12 t beam made as a load box) is exported. The page must hold the
master slider (in the menu, the cranes' phases out of it, the events as stops), the beam, the reeved rope's sheaves
and drum, and every part where Blender has it at each slider position – also the hook blocks, whose "Hook swing"
follows the luff (before this prototype: 0.33 m off, the beam and sheaves not on the page at all) – and each crane's
share bars as a small table the page reads like the drop-down."""

import json
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_multi_app as A  # noqa: E402

from fresing_render.core import lifting_multi as MM  # noqa: E402
from fresing_render.core import web3d as core  # noqa: E402
from fresing_render.core import web3d_env as env  # noqa: E402
from fresing_render.core import web3d_lead as lead  # noqa: E402

registered = A.registered
PARTS_MM = 0.5            # every plain part, hook blocks included
DRUM_MM = 10.0            # a hoist drum turns many times: a read value every 5° (its origin lies off its axis)


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    from fresing_render.blender import lead_motions as LMA, lifting_multi as ML, lifting_multi_table as T, web3d
    sc, _c1, _c2, ld, it = A._two_cranes_and_a_beam()
    lift = ML.core_lift(sc, it, with_motions=False)
    ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    ML.check(sc, it)
    for x in sc.fresing.lead_motions:
        x["position"] = 0.0
    bpy.context.view_layer.update()
    tmp = tmp_path_factory.mktemp("multi_page")
    job = web3d.Job(sc, str(tmp / "multi.glb"), size=256, animation=False, light="LIVE")
    out = job.run()
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    st = env.page_settings(open(out["html"], encoding="utf-8").read())
    return {"sc": sc, "ld": ld, "it": it, "job": job, "out": out, "doc": doc, "binary": binary, "lead": st["lead"],
            "master": LMA.find(sc, it.master), "ML": ML, "T": T, "st": st}


def _places(m, p):
    m["master"].position = p
    bpy.context.view_layer.update()
    pairs = list(m["job"]._nodes)
    want = np.array([np.array(o.matrix_world) for o, _n in pairs])
    k = [x["name"] for x in m["lead"]["motions"]].index(m["master"].name)
    got = lead.page_places(m["doc"], m["binary"], m["lead"], [n for _o, n in pairs], [(k, p)])
    return pairs, np.linalg.norm(got[:, :3, 3] - want[:, :3, 3], axis=1)


def test_the_master_and_its_stops_are_on_the_page(made):
    ms = {x["name"]: x for x in made["lead"]["motions"]}
    mst = ms[made["master"].name]
    assert mst.get("menu", True) and [s["name"] for s in mst["stops"]][:2] == ["Start", "Off the ground"]
    kids = [x for x in made["lead"]["motions"] if x is not mst]
    assert kids and all(x.get("menu") is False for x in kids)
    assert sum(1 for r in mst["rows"] if "m" in r) == len(kids)


def test_the_load_and_the_reeving_are_on_the_page(made):
    names = {o.name for o, _n in made["job"]._nodes}
    assert made["ld"].box.name in names
    assert {"FR head sheaves West", "FR block sheaves East", "FR drum West"} <= names


@pytest.mark.parametrize("p", [10.0, 50.0, 100.0])
def test_the_slings_run_from_the_hooks_to_the_load(made, p):
    """Task 0813: each leg is a line on the page from what hangs in its hook to its lift point, wherever the slider is."""
    from fresing_render.blender import lifting_multi_gear as MG
    from fresing_render.core import web3d_rope
    legs = MG.web_legs(made["sc"])
    ropes = made["st"]["ropes"]
    assert len(legs) == 2 and len(ropes) >= 2 and "ropes_left" not in made["job"].result
    k = [x["name"] for x in made["lead"]["motions"]].index(made["master"].name)
    made["master"].position = p
    bpy.context.view_layer.update()
    legs = MG.web_legs(made["sc"])
    for lg, rd in zip(legs, ropes[-2:]):
        at = lead.page_places(made["doc"], made["binary"], made["lead"], rd["nodes"], [(k, p)])
        got = web3d_rope.points(rd, at)
        assert np.linalg.norm(got - lg.points, axis=1).max() < 2e-3, lg.ob.name


@pytest.mark.parametrize("p", [10.0, 30.0, 50.0, 75.0, 100.0])
def test_every_part_where_blender_has_it(made, p):
    pairs, d = _places(made, p)
    for (o, _n), e in zip(pairs, d):
        lim = DRUM_MM if o.name.startswith("FR drum") else PARTS_MM
        assert e * 1000.0 <= lim, (o.name, e * 1000.0)
    beam = [e for (o, _n), e in zip(pairs, d) if o == made["ld"].box]
    assert beam and beam[0] < 5e-4


def test_followers_are_joints_of_their_own(made):
    js = made["lead"]["joints"]
    fol = [j for j in js if "of" in j]
    assert fol and all(0 <= j["of"] < len(js) for j in fol)


def test_the_share_bars_match_the_drop_down(made):
    lifts = made["lead"]["lifts"]
    assert len(lifts) == 1 and len(json.dumps(lifts)) < 2000
    for p in np.linspace(0.0, 100.0, 201):
        for (c, t, _s, use, g, _st), (c2, kg, u2, g2, _s2) in zip(lead.lift_at(lifts[0], p),
                                                                   made["ML"].readout(made["sc"], made["it"], p)):
            assert c == c2 and abs(t - kg / 1000.0) <= 0.05 and abs(g - g2) <= 0.06
            if use is not None and np.isfinite(u2):
                assert abs(use - u2) <= 0.005


def test_the_page_in_a_browser(made):
    from test_web_player import NODE, _browser_works, probe
    html = made["out"]["html"]
    if not NODE or not _browser_works(os.path.dirname(html)):
        pytest.skip("no browser (GitHub's Linux runners)")
    k = [x["name"] for x in made["lead"]["motions"]].index(made["master"].name)
    o = probe(html, [{"eval": f"frPage.setMotion({k}, 75), frPage.leadState()"}, {"wait": 300},
                     {"eval": "JSON.parse(document.documentElement.dataset.frPlaces || 'null')"}], query="soft=0&places=1")
    assert o["ok"], o
    places = o["out"][2]
    made["master"].position = 75.0
    bpy.context.view_layer.update()
    for ob, node in made["job"]._nodes:
        if str(node) in places and not ob.name.startswith("FR drum"):
            x = np.array(places[str(node)], float)
            g = lead._trs(x[:3], x[3:7], x[7:])
            assert np.linalg.norm(g[:3, 3] - np.array(ob.matrix_world)[:3, 3]) <= PARTS_MM / 1000.0, ob.name
