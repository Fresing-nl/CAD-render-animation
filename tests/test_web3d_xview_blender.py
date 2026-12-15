"""Task 0480g (the owner's pick P3 of study 0480): exploded views as sliders on the web 3D page, Blender as a module.

The test crane with two views (Levels, Radial – one shown at 40 % when the page is made) and a lead motion ("Trolley
out"), and the sequence test's spindle unit with a realistic take-apart (its pieces leave one round after another). The
file must hold one clip per view – tracks only for the parts that move –, the view's name in the clip's extras and the
page's settings a slider per view among the motions; the page's sum of the clips must give Blender's places at every
tested slider position (a realistic view's rounds included), alone and with the lead motion's joint moved too; the
export changes nothing of the project; in the browser the view's slider puts a piece where Blender puts it.
"""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import lead_motions, ops_import, tour, web3d, web3d_xview, xviews  # noqa: E402
from fresing_render.core import lead_motions as lm  # noqa: E402
from fresing_render.core import web3d as core  # noqa: E402
from fresing_render.core import web3d_env as env  # noqa: E402
from fresing_render.core import web3d_lead as lead  # noqa: E402
from fresing_render.core import web3d_xview as xcore  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
SEQ = os.path.join(HERE, "data", "test_sequence.step")
POS_TOL = 5e-4
ROT_TOL = 2e-4


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def _load(path, tmp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def _active(sc, i):
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = i
    xviews._S["quiet"] = False


def _export(sc, tmp, name):
    job = web3d.Job(sc, str(tmp / f"{name}.glb"), size=256, animation=False, light="LIVE")
    out = job.run()
    data = open(out["path"], "rb").read()
    doc, binary = core.read_glb(data)
    st = env.page_settings(open(out["html"], encoding="utf-8").read())
    return {"sc": sc, "job": job, "out": out, "data": data, "doc": doc, "binary": binary, "st": st}


def _fields(sc):
    s = sc.fresing
    return (s.exploded_views_index, [(v.name, v.kind, v.spread, v.target, len(v.parts)) for v in s.exploded_views],
            [(x.name, x.position) for x in s.lead_motions])


@pytest.fixture(scope="module")
def crane(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("xview")
    sc = _load(CRANE_A, tmp)
    from mathutils import Vector

    from fresing_render.blender import joints
    tour._boom_joint(sc)
    trolley = tour._ob(sc, "TROLLEY.ASM")
    joints.create(sc, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=tour._ob(sc, "BOOM.ASM"), name="Trolley")
    lead_motions.add(sc, "Trolley out", [lm.Row("Trolley", 0.0, tour.TROLLEY_RUN, easing="LINEAR")], seconds=3.0)
    sc.fresing.lead_motions[0]["position"] = 0.0
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}          # "Exploded view": Levels
    assert bpy.ops.fresing.xv_new() == {"FINISHED"}
    xviews.active_view(sc).kind = "RADIAL"
    xviews.active_view(sc).name = "Radial"
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    _active(sc, 0)
    xviews.show(sc, 0.4)                                          # the first view stands at 40 % in the app
    bpy.context.view_layer.update()
    before = _fields(sc)
    places = {o.name: np.array(o.matrix_basis) for o in sc.objects}
    m = _export(sc, tmp, "crane")
    m["first"] = sc.fresing.exploded_views[0].name
    m["unchanged"] = (_fields(sc) == before, [o.name for o in sc.objects
                                               if np.abs(np.array(o.matrix_basis) - places[o.name]).max() >= 1e-7])
    m["plain"] = web3d.export(sc, str(tmp / "plain.glb"), size=256, animation=False, lead_motions=False, light="LIVE")
    return m


def nodes(m):
    return list(m["job"]._nodes)


def blender_places(m, view_name, pct, lead_moves=()):
    """Blender's places of every node with the view shown at ``pct`` (and lead motions moved), then back."""
    sc = m["sc"]
    keep = xviews._S.get("shown", 1.0), xviews._S.get("view")
    from fresing_render.blender import joints
    vals = {j.name: joints.get_value(j) for j in sc.fresing.joints}
    xviews.reset(sc)                                   # one view at a time, its plan from the CAD places (the app's
    xviews._S["plan"] = None                           # Client view slider does the same) – as the page was made
    bpy.context.view_layer.update()
    xviews.plan(sc, xviews.view_named(sc, view_name))
    for name, p in lead_moves:
        lead_motions.apply(sc, sc.fresing.lead_motions[name], p, refresh=True)
    xviews.show(sc, pct / 100.0, xviews.view_named(sc, view_name))
    bpy.context.view_layer.update()
    out = np.array([np.array(ob.matrix_world) for ob, _n in nodes(m)], np.float64)
    for name, v in vals.items():
        joints.set_value(joints.find(sc, name), v, use_limits=False)
    xviews.reset(sc)
    xviews._S["plan"] = None
    bpy.context.view_layer.update()
    xviews.show(sc, keep[0], xviews.view_named(sc, keep[1]))
    bpy.context.view_layer.update()
    return out


def page_places(m, moves):
    names = [x["name"] for x in m["st"]["lead"]["motions"]]
    return lead.page_places(m["doc"], m["binary"], m["st"]["lead"], [n for _o, n in nodes(m)],
                            [(names.index(n), p) for n, p in moves])


def close(a, b):
    return np.abs(a[:, :3, 3] - b[:, :3, 3]).max(), np.abs(a[:, :3, :3] - b[:, :3, :3]).max()


def test_one_clip_per_view_only_the_pieces_travel(crane):
    m, st, doc = crane, crane["st"], crane["doc"]
    assert core.problems(m["data"]) == []
    L = st["lead"]
    names = [x["name"] for x in L["motions"]]
    assert names[-2:] == [m["first"], "Radial"] and names[0] == "Trolley out"
    views = [x for x in L["motions"] if x.get("xview")]
    assert [x["ends"] for x in views] == [["Together", "Apart"]] * 2
    assert views[0]["at"] == pytest.approx(40.0) and views[1]["at"] == 0.0       # the view shown when it was made
    xj = [L["joints"][x["rows"][0]["j"]] for x in views]
    assert all(j["kind"] == "XVIEW" and j["lo"] == 0.0 and j["hi"] == 1.0 for j in xj)
    others = [j for j in L["joints"] if j["kind"] != "XVIEW"]
    assert all(a["apply"] < b["apply"] for a in xj for b in others)              # applied first
    for j, x in zip(xj, views):
        anim = doc["animations"][j["clip"]]
        assert anim["extras"]["fr_xview"] == x["name"]
        moving = {c["target"]["node"] for c in anim["channels"]}
        assert 0 < len(moving) == j["parts"] < len(nodes(m))                     # no track for a part left standing
        assert {c["target"]["path"] for c in anim["channels"]} <= {"translation", "rotation"}
    assert doc["extras"]["fr_lead"]["motions"] == L["motions"]
    assert m["out"]["xviews"] == 2 and "2 exploded views as sliders" in m["out"]["text"]
    assert m["unchanged"] == (True, [])                                          # the export changed nothing
    plain = env.page_settings(open(m["plain"]["html"], encoding="utf-8").read())
    assert "lead" not in plain


@pytest.mark.parametrize("which", [0, 1])
def test_each_views_slider_gives_blenders_places(crane, which):
    view = [crane["first"], "Radial"][which]
    for p in (0.0, 25.0, 50.0, 77.7, 100.0):
        dt, dr = close(page_places(crane, [(view, p)]), blender_places(crane, view, p))
        assert dt <= POS_TOL and dr <= ROT_TOL, (view, p, dt, dr)


def test_a_view_mixed_with_a_lead_motion(crane):
    for moves in ([("Trolley out", 100.0), ("Radial", 60.0)], [("Radial", 100.0), ("Trolley out", 50.0)]):
        view = [x for x in moves if x[0] == "Radial"][0][1]
        lead_moves = [x for x in moves if x[0] != "Radial"]
        dt, dr = close(page_places(crane, moves), blender_places(crane, "Radial", view, lead_moves))
        assert dt <= POS_TOL and dr <= ROT_TOL, (moves, dt, dr)


def test_the_size_grows_by_the_clips_only(crane):
    plain, full = crane["plain"]["size"], crane["out"]["size"]
    grow = full - plain
    print(f"crane page: {plain} B without sliders, {full} B with 2 exploded views + 1 lead motion (+{grow} B)")
    assert 0 < grow < 40_000


def test_moments_are_the_windows_ends():
    assert list(xcore.moments([None, (0.2, 0.5), (0.5, 0.9)])) == [0.0, 0.2, 0.5, 0.9, 1.0]
    assert list(xcore.moments([])) == [0.0, 1.0]
    many = [(i / 1000, i / 1000 + 0.0005) for i in range(900)]
    assert len(xcore.moments(many)) == xcore.MOMENTS_MAX + 1
    merged = xcore.merge({"joints": [{"apply": 0}, {"apply": 1}], "motions": [{"name": "a"}], "t": 2.0},
                         [(5, 3, "V", "LEVELS", 0.0)], 0.0)
    assert merged["t"] == 2.0 and merged["joints"][2]["apply"] == -1 and merged["motions"][1]["rows"][0]["j"] == 2


def test_the_page_plays_a_views_slider(crane):
    """The page in headless Chromium: the view's slider at 50 % puts the pieces where Blender puts them."""
    from test_web_player import NODE, _browser_works, probe
    if not NODE or not _browser_works(os.path.dirname(crane["out"]["html"])):
        pytest.skip("no browser (GitHub's Linux runners): the page's sum is checked above in Python")
    names = [x["name"] for x in crane["st"]["lead"]["motions"]]
    k = names.index("Radial")
    steps = [{"eval": "frPage.leadState()"},
             {"eval": f"frPage.setMotion({k}, 50), frPage.leadState()"},
             {"wait": 300},
             {"eval": "JSON.parse(document.documentElement.dataset.frPlaces || 'null')"}]
    out = probe(crane["out"]["html"], steps, query="soft=0&places=1")
    assert out["ok"], out
    o = out["out"]
    assert o[0]["motions"][k]["xview"] == "Radial" and o[1]["on"] is True
    want = blender_places(crane, "Radial", 50.0)
    places, seen = o[3], 0
    for n, (_ob, node) in enumerate(nodes(crane)):
        if str(node) not in places:
            continue
        x = np.array(places[str(node)], np.float64)
        got = lead._trs(x[:3], x[3:7], x[7:])
        assert np.abs(got[:3, 3] - want[n][:3, 3]).max() <= POS_TOL, node
        seen += 1
    assert seen > 0


@pytest.fixture(scope="module")
def spindle(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("xview_real")
    sc = _load(SEQ, tmp)
    unit = next(o for o in sc.objects if o.get("fr_name") == "SPINDLE.UNIT")
    v = sc.fresing.exploded_views.add()
    v.name, v.target, v.kind, v.spread = "Take apart", unit["fr_uid"], "REALISTIC", 1.0
    _active(sc, 0)
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    xviews.reset(sc)
    return _export(sc, tmp, "spindle")


def test_a_realistic_view_keeps_its_rounds_on_the_slider(spindle):
    m = spindle
    view = [x for x in m["st"]["lead"]["motions"] if x.get("xview")]
    assert [x["name"] for x in view] == ["Take apart"]
    assert web3d_xview.STATS["reads"] > 2                       # read at the rounds' ends, not only 0 and 100 %
    for p in (0.0, 15.0, 33.0, 50.0, 66.0, 90.0, 100.0):
        dt, dr = close(page_places(m, [("Take apart", p)]), blender_places(m, "Take apart", p))
        assert dt <= POS_TOL and dr <= ROT_TOL, (p, dt, dr)


