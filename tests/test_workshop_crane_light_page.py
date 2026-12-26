"""Task 0831a: a small workshop crane on the 3D web page – its load chain (a tube there), its trailing cable and the carriers
go along with the film as in the app: the page's twin in Python and a real browser against Blender."""

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix  # noqa: E402

import test_workshop_crane_swing as S  # noqa: E402
from fresing_render.blender import animation, crane_chain  # noqa: E402
from fresing_render.blender import workshop_crane as WC  # noqa: E402
from fresing_render.core import web3d_doors as wd  # noqa: E402
from fresing_render.core import web3d_lead as lead  # noqa: E402
from fresing_render.core import workshop_crane as core  # noqa: E402
from fresing_render.core import workshop_crane_light as light  # noqa: E402

registered = S.registered
FRAMES = (0, 30, 62, 100)
#: the cable's rings are drawn once and slide along: how thin they get where a loop hangs steeper than when it was drawn
CABLE = 0.006


@pytest.fixture(scope="module", params=("LIGHT", "MONORAIL", "GANTRY_CASTORS"))
def page(request, tmp_path_factory):
    from test_web3d_workshop import export
    from fresing_render.blender import cameras, web3d_doors as WD
    sc = S.T._new()
    c = light.start(request.param, hoist="CHAIN")
    root = WC.make(sc, c, at=Matrix.Translation((1, 2, 0)) @ Matrix.Rotation(0.7, 4, "Z"))
    S.update()
    lim = core.sizes(WC.crane_of(root)).limits
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "A", "25", 1.0
    for k, t, d in (("hoist", 0, 1), ("side", 0.5, 2), ("bridge", 1, 1.5), ("trolley", 1.5, 2.0)):
        j = WC.joint(sc, root, k)
        if j is not None:
            b = a.blocks.add()
            b.kind, b.joint, b.start, b.duration, b.to_dist = "JOINT", j.name, t, d, 0.9 * lim[k][1]
    sc.camera = cameras.add_camera(sc, "ISO")
    animation.bake(sc, a)
    sc.frame_set(31)
    sc.fresing.props_detail = "DETAILED"                      # links in the app, a tube on the page
    m = export(sc, tmp_path_factory.mktemp("crane"), animation=True)
    m["fps"] = sc.render.fps / sc.render.fps_base
    m["obs"] = [ob for ob in WC.objects(root).values() if ob.name in m["job"]._bends]
    sc.fresing.props_detail = "LIGHT"
    m["want"] = {}
    for f in FRAMES:
        sc.frame_set(f + 1)
        m["want"][f] = {ob.name: WD.drawn_points(ob) for ob in m["obs"]}
    m["kind"] = request.param
    return m


def test_the_pages_film_takes_chain_and_cable_along(registered, page):
    n = {"LIGHT": 5, "MONORAIL": 3, "GANTRY_CASTORS": 3}[page["kind"]]
    assert len(page["obs"]) == n and not page["problems"]
    node = {ob.name: k for ob, k in page["job"]._nodes}
    main = next(i for i, x in enumerate(page["doc"]["animations"]) if "fr_lead_joint" not in (x.get("extras") or {}))
    far = {}
    for ob in page["obs"]:
        ids = [node[ob.name], node[page["job"]._bends[ob.name].motion.name]]
        still = lead.file_places(page["doc"], ids)
        for f in FRAMES:
            now = lead.clip_places(page["doc"], page["binary"], main, ids, f / page["fps"])
            at = dict(zip(ids, np.where(np.isnan(now), still, now)))
            got = wd.page_points(page["doc"], page["binary"], ids[0], at)
            what = crane_chain.told(ob)["what"]
            d = S._far(page["want"][f][ob.name], got)
            far[what] = max(far.get(what, 0.0), d)
            assert d < (CABLE if what == "feed" else 1.5e-3), (ob.name, f, d)
    assert set(far) == {"chain", "feed", "carry"}


def test_the_same_in_a_browser(registered, page):
    from test_web3d_rope import _browser
    from test_web3d_workshop import DOORS_JS
    from test_web_player import probe
    html = page["out"]["html"]
    _browser(html)
    steps = [{"eval": "frPage.paused = true, 0"}]
    for f in FRAMES:
        steps += [{"eval": f"frPage.setTime({f / page['fps']}), 0"}, {"wait": 300}, {"eval": DOORS_JS}]
    o = probe(html, steps, query="soft=0")
    assert o["ok"], o
    for i, f in enumerate(FRAMES):
        got = o["out"][3 * i + 3]
        want = np.concatenate(list(page["want"][f].values()))
        assert len(got) == len(page["obs"]), list(got)
        assert max(S._far(want, pts) for pts in got.values()) < CABLE, f
