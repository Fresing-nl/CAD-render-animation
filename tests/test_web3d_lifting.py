"""Task 0735: the lifting gear on the web 3D page.

What hangs between hook and load – shackles, slings and chains, a sling round a part, spreaders, own gear, the box loads
and crane mats – goes on the page and moves with it. Six lifts (``lifting_page_scenes``) are compared with Blender at
five places of their slider: every page point of every piece within 1 mm, in the Python twin of the page and in a real
browser; the looks, what is hidden, an exploded view, a built animation with its Film, two lifts in one
project, the level of detail of a sling and the travel check."""

from __future__ import annotations

import json
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lifting_page_scenes as L  # noqa: E402
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import web3d as core  # noqa: E402
from fresing_render.core import web3d_env as env  # noqa: E402
from fresing_render.core import web3d_lead as lead  # noqa: E402

registered = T.registered
MM = 1e-3
PLACES = [10.0, 30.0, 50.0, 75.0, 100.0]


def export(sc, folder, name="page.glb", **kw) -> dict:
    from fresing_render.blender import web3d
    kw = {"size": 256, "light": "LIVE", "hide_names": False, **kw}
    job = web3d.Job(sc, os.path.join(str(folder), name), **kw)
    out = job.run()
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    st = env.page_settings(open(out["html"], encoding="utf-8").read())
    return {"sc": sc, "job": job, "out": out, "doc": doc, "binary": binary, "st": st}


def node_of(m, ob):
    return next((n for o, n in m["job"]._nodes if o == ob), None)


def mesh_of(m, node) -> tuple:
    """(the glTF mesh, its points in the node's own metres) – with the child that turns 16-bit points into metres."""
    nd, off, scale = m["doc"]["nodes"][node], np.zeros(3), 1.0
    if "mesh" not in nd:
        nd = m["doc"]["nodes"][nd["children"][0]]
        off, scale = np.asarray(nd.get("translation", [0, 0, 0]), float), float(nd.get("scale", [1.0])[0])
    mesh = m["doc"]["meshes"][nd["mesh"]]
    pts = [core.accessor_array(m["doc"], m["binary"], p["attributes"]["POSITION"]) for p in mesh["primitives"][:1]]
    return mesh, pts[0].astype(np.float64) * scale + off


def put(M, p) -> np.ndarray:
    return p @ M[:3, :3].T + M[:3, 3]


def nearest(a, b) -> float:
    """The largest distance from a point of ``a`` to the closest of ``b``."""
    from mathutils.kdtree import KDTree
    kd = KDTree(len(b))
    for i, v in enumerate(b):
        kd.insert(v, i)
    kd.balance()
    return max(kd.find(v)[2] for v in a)


@pytest.fixture(scope="module")
def step(tmp_path_factory):
    return L.make_step(tmp_path_factory.mktemp("lifting_page_step"))


@pytest.fixture(scope="module", params=list(L.MAKERS))
def lift(request, tmp_path_factory, step):
    sc, ld, slider = L.MAKERS[request.param](step)
    L.set_slider(sc, slider, 0.0)
    m = export(sc, tmp_path_factory.mktemp("lifting_page"))
    m.update(ld=ld, slider=slider, what=request.param, gear=L.gear(sc))
    m["k"] = [x["name"] for x in m["st"]["lead"]["motions"]].index(slider)
    m["nodes"] = [node_of(m, o) for o in m["gear"]]
    m["want"] = {}
    for p in PLACES:                                         # Blender's places once, for Python and the browser
        L.set_slider(sc, slider, p)
        m["want"][p] = [np.array(o.matrix_world) for o in m["gear"]]
        if p == 50.0:
            m["drawn"] = [L.shown_points(o) for o in m["gear"]]
    L.set_slider(sc, slider, 0.0)
    return m




def test_every_piece_is_on_the_page_once_with_its_name(lift):
    assert all(n is not None for n in lift["nodes"]), [o.name for o, n in zip(lift["gear"], lift["nodes"]) if n is None]
    assert len({o.name for o, _n in lift["job"]._nodes}) == len(lift["job"]._nodes)
    names = [lift["doc"]["nodes"][n]["extras"]["fr_card"] for n in lift["nodes"]]     # what a click says
    assert not [n for n in names if n.startswith("FR ")]
    kinds = {"points": ("Shackle", "Sling", "Master link"), "wraps": ("Wrap",),
             "wraps_spreader": ("Wrap", "Spreader", "Sling", "Master link"),
             "wraps_across": ("Wrap", "Spreader", "Sling", "Master link"),
             "own": ("Load box", "Shackle", "Sling", "Master link", "Spreader"),
             "two_cranes": ("Load box", "Multi spreader", "Multi gear")}[lift["what"]]
    assert {k for k in kinds if any(n.startswith(k) for n in names)} == set(kinds)
    assert core.problems(open(lift["out"]["path"], "rb").read()) == []


def test_a_piece_is_drawn_as_blender_draws_it(lift):
    """The page's points against Blender's own drawing (its modifiers on) half way along the slider."""
    got = lead.page_places(lift["doc"], lift["binary"], lift["st"]["lead"], lift["nodes"], [(lift["k"], 50.0)])
    for ob, n, M, want in zip(lift["gear"], lift["nodes"], got, lift["drawn"]):
        near = put(M, mesh_of(lift, n)[1])
        both = L.own_points(ob, lift["want"][50.0][lift["gear"].index(ob)])     # near and far faces of a sling
        assert nearest(near, both) <= MM, ob.name
        if len(want) == len(both):
            assert nearest(want, near) <= MM, ob.name


@pytest.mark.parametrize("p", PLACES)
def test_every_piece_where_blender_has_it(lift, p):
    got = lead.page_places(lift["doc"], lift["binary"], lift["st"]["lead"], lift["nodes"], [(lift["k"], p)])
    for ob, n, M, W in zip(lift["gear"], lift["nodes"], got, lift["want"][p]):
        pts = mesh_of(lift, n)[1]
        d = np.linalg.norm(put(M, pts) - put(W, pts), axis=1).max()
        assert d <= MM, (ob.name, p, d * 1000)


def test_the_lift_really_moves(lift):
    for a, b in zip(lift["want"][10.0], lift["want"][100.0]):
        assert np.linalg.norm(a[:3, 3] - b[:3, 3]) > 0.3


GEAR_JS = """(() => { const out = {}, want = %s, g = frPage.gltf; g.scene.updateMatrixWorld(true);
  g.scene.traverse(o => { const a = g.parser.associations.get(o); if (!a || a.nodes == null || !(a.nodes in want)) return;
    let mesh = null; o.traverse(c => { if (!mesh && c.isMesh) mesh = c; });
    const p = mesh.geometry.attributes.position, v = mesh.position.clone(), r = [];
    for (const i of want[a.nodes]) { v.fromBufferAttribute(p, i).applyMatrix4(mesh.matrixWorld);
      r.push([+v.x.toFixed(5), +v.y.toFixed(5), +v.z.toFixed(5)]); }
    out[a.nodes] = r; }); return out; })()"""


def test_every_piece_in_a_browser(lift):
    from test_web3d_rope import _browser
    from test_web_player import probe
    html = lift["out"]["html"]
    _browser(html)
    pick = {}
    for n in lift["nodes"]:
        c = len(mesh_of(lift, n)[1])
        pick[n] = [0, c // 3, c // 2, c - 1]
    steps = []
    for p in PLACES:
        steps += [{"eval": f"frPage.setMotion({lift['k']}, {p}), 0"}, {"wait": 300}, {"eval": GEAR_JS % json.dumps(pick)}]
    o = probe(html, steps, query="soft=0")
    assert o["ok"], o
    for i, p in enumerate(PLACES):
        got = o["out"][3 * i + 2]
        assert len(got) == len(set(lift["nodes"]))
        for ob, n, W in zip(lift["gear"], lift["nodes"], lift["want"][p]):
            g = np.array(got[str(n)], float)
            g = np.stack([g[:, 0], -g[:, 2], g[:, 1]], axis=1)                  # three's y up -> Blender's z up
            want = put(W, mesh_of(lift, n)[1][pick[n]])
            assert np.linalg.norm(g - want, axis=1).max() <= MM, (ob.name, p)


# ---------------------------------------------------------------------------------------------------------------------
# looks, detail, what is hidden

def _material(m, ob, slot=0) -> dict:
    mesh, _p = mesh_of(m, node_of(m, ob))
    return m["doc"]["materials"][mesh["primitives"][slot]["material"]]


def test_the_slings_keep_their_capacity_colour(lift):
    if lift["what"] not in ("wraps", "wraps_spreader"):      # no textile slings in this lift
        return
    from fresing_render.blender import finishes
    from fresing_render.core.ral import srgb_to_linear
    for ob in (o for o in lift["gear"] if o.name.startswith("FR wrap")):
        mesh, _p = mesh_of(lift, node_of(lift, ob))
        mats = [lift["doc"]["materials"][p["material"]] for p in mesh["primitives"]]
        assert len(mats) == len({s.material.name for s in ob.material_slots if s.material.name[3:] in
                                 {x["name"].removesuffix(" (worn)") for x in mats}})                    # cloth, pads: one look each
        cloth = next(s.material for s in ob.material_slots if "sling #" in s.material.name)
        want = [srgb_to_linear(c) for c in finishes.web_numbers(cloth)["color"][:3]]
        got = next(x for x in mats if x["name"].removesuffix(" (worn)").endswith(cloth.name[-7:]))["pbrMetallicRoughness"]["baseColorFactor"]
        assert got[:3] == pytest.approx(want, abs=0.02), "nearly new: the colour with a breath of dust (task 0921a)"
        rgb = np.array(list(bytes.fromhex(cloth.name[-6:])))                    # the same colour channel leads
        assert int(np.argmax(got[:3])) == int(np.argmax(rgb))


def test_the_export_leaves_the_project_as_it_was(lift):
    from fresing_render.blender import web3d_drawn
    assert not [me for me in bpy.data.meshes if me.name.startswith(web3d_drawn.COPY)]
    for ob in lift["gear"]:
        if ob.name.startswith("FR wrap"):
            assert [x.name for x in ob.modifiers] == ["FR prop detail"]
            assert set(np.unique(web3d_drawn._lods(ob.data))) == {1, 2}


def test_what_is_not_drawn_is_said_by_name(lift):
    text = lift["out"]["text"]
    if lift["what"] == "two_cranes":
        assert "not on the page: the shackles of Beam on its set (its slings go along as plain lines)" in text
    else:
        assert "not on the page" not in text


def test_a_heavy_page_gets_the_light_slings(step, tmp_path, monkeypatch):
    from fresing_render.blender import web3d_drawn
    sc, _ld, _s = L.wraps(step)
    obs = [o for o in L.gear(sc) if o.name.startswith("FR wrap")]
    count = {k: sum(int((web3d_drawn._lods(o.data) == k).sum()) for o in obs) for k in (1, 2)}

    def page(name):
        m = export(sc, tmp_path, name, lead_motions=False)
        tris = 0
        for o in obs:
            mesh, _p = mesh_of(m, node_of(m, o))
            tris += sum(m["doc"]["accessors"][p["indices"]]["count"] // 3 for p in mesh["primitives"])
        return tris
    assert page("near.glb") == count[1] > 3 * count[2]
    monkeypatch.setattr(web3d_drawn, "NEAR_MOST", count[1] - 1)
    assert page("far.glb") == count[2]
    sc.fresing.props_detail = "DETAILED"                     # the scene's own choice wins
    assert page("near2.glb") == count[1]
    monkeypatch.undo()
    sc.fresing.props_detail = "LIGHT"
    assert page("far2.glb") == count[2]


def test_hidden_gear_and_a_set_down_load(tmp_path):
    _BL, RG, _RP = T._mods()
    from fresing_render.blender import web3d
    sc, ld, _s = L.points()
    names = lambda: {o.name for o in web3d.objects(sc)[0] if "fr_rigging" in o}   # noqa: E731
    everything = names()
    assert len(everything) == 9
    sl = next(o for o in L.gear(sc) if o.name.startswith("FR sling"))
    sl.hide_set(True)
    assert names() == everything - {sl.name}
    m = export(sc, tmp_path, lead_motions=False)
    assert node_of(m, sl) is None
    sl.hide_set(False)
    RG.set_down(sc, ld)                                       # the app hides the slings, the shackles stay on the skid
    assert names() == {n for n in everything if n.startswith("FR shackle")}
    RG.remove(sc, ld)
    assert names() == set()


def test_hiding_the_crane_or_the_load_shows_what_blender_shows(tmp_path):
    from fresing_render.blender import logic, web3d
    sc, ld, _s = L.points()
    root = sc.fresing.lifting.cranes[0].root
    for o in [root] + list(logic.descendants(root)):
        logic.set_visible_flags(o, True)
    L.T._update()
    on = {o for o in web3d.objects(sc)[0]}
    for o in L.gear(sc):
        assert (o in on) == bool(o.visible_get()), o.name
    assert not [o.name for o in on if o.name.startswith(("FR sling", "FR head sheaves"))]


# ---------------------------------------------------------------------------------------------------------------------
# the other things that move the page

def _film(sc, crane):
    """A 3 s animation: slew, luff and hoist, with an orbiting camera."""
    import math

    from fresing_render.blender import animation, cameras, joints, lifting as BL, tour
    sc.camera = cameras.add_camera(sc, "ISO")
    pre = BL.prefix(crane)
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = "Lift film", 0.0, "25"
    for j, t0, dur, by, slide in (("Slew", 0.0, 2.0, math.radians(60.0), False),
                                  ("Luff", 0.5, 2.0, math.radians(6.0), False), ("Hoist", 1.0, 2.0, 1.5, True)):
        it = joints.find(sc, pre + j)
        tour._joint_step(a, it.name, t0, dur, joints.get_value(it) + by, slide=slide)
    cam = a.blocks.add()
    cam.kind, cam.camera_mode, cam.start, cam.duration = "CAMERA", "ORBIT", 0.0, 3.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    animation.bake(sc, a)
    sc.frame_set(sc.frame_start)


@pytest.mark.parametrize("what", ["points", "wraps", "own"])
def test_the_film_carries_the_gear(what, step, tmp_path):
    sc, _ld, _s = L.MAKERS[what](step)
    _film(sc, sc.fresing.lifting.cranes[0])
    m = export(sc, tmp_path, animation=True)
    assert m["st"]["films"]
    gear = L.gear(sc)
    nodes = [node_of(m, o) for o in gear]
    main = next(i for i, x in enumerate(m["doc"]["animations"])
                if i not in {j["clip"] for j in m["st"]["lead"]["joints"]})
    still = lead.file_places(m["doc"], nodes)
    first = None
    for f in (0, 12, 40, 61, 74):
        sc.frame_set(sc.frame_start + f)
        want = [np.array(o.matrix_world) for o in gear]
        first = first or want
        at = lead.clip_places(m["doc"], m["binary"], main, nodes, f / 25.0)
        at = np.where(np.isnan(at), still, at)
        for o, n, M, W in zip(gear, nodes, at, want):
            pts = mesh_of(m, n)[1]
            assert np.linalg.norm(put(M, pts) - put(W, pts), axis=1).max() <= MM, (o.name, f)
    assert all(np.linalg.norm(a[:3, 3] - b[:3, 3]) > 0.3 for a, b in zip(first, want))


def test_two_lifts_in_one_project(tmp_path):
    """The skid on one crane and a second box on another: each crane's slider moves its own gear only."""
    _BL, RG, _RP = T._mods()
    from mathutils import Vector
    sc, _ld, one = L.points()
    c2 = T._crane(sc, at=(1.0, -40.0, 0.0))
    ld2 = T._box_load(sc, 4.0, (4.0, 1.0, 1.0))
    ld2.box.location = (1.0, -47.0, 0.0)
    T._update()
    for x in (-1.5, 1.5):
        RG.add_point(sc, ld2, ld2.box, np.array(ld2.box.matrix_world @ Vector((x, 0.0, 1.0))))
    ld2.leg_length = 3.0
    T._above(sc, c2, ld2)
    RG.hang(sc, c2, ld2)
    two = L.add_slider(sc, c2, "Second")
    for s in (one, two):
        L.set_slider(sc, s, 0.0)
    m = export(sc, tmp_path)
    gear = L.gear(sc)
    nodes = [node_of(m, o) for o in gear]
    assert None not in nodes
    ks = {s: [x["name"] for x in m["st"]["lead"]["motions"]].index(s) for s in (one, two)}
    at0 = [np.array(o.matrix_world) for o in gear]
    for s, other in ((one, two), (two, one)):
        L.set_slider(sc, other, 0.0)
        L.set_slider(sc, s, 75.0)
        want = [np.array(o.matrix_world) for o in gear]
        got = lead.page_places(m["doc"], m["binary"], m["st"]["lead"], nodes, [(ks[s], 75.0)])
        moved = 0
        for o, n, M, W, A in zip(gear, nodes, got, want, at0):
            pts = mesh_of(m, n)[1]
            assert np.linalg.norm(put(M, pts) - put(W, pts), axis=1).max() <= MM, (o.name, s)
            moved += bool(np.linalg.norm(W[:3, 3] - A[:3, 3]) > 0.1)
        assert 0 < moved < len(gear)


def test_an_exploded_view_takes_the_slings_with_their_part(step, tmp_path):
    from fresing_render.blender import xviews
    sc, _ld, _s = L.wraps(step)
    v = sc.fresing.exploded_views.add()
    v.name, v.kind, v.spread = "Apart", "RADIAL", 1.0
    sc.fresing.exploded_views_index = 0
    m = export(sc, tmp_path)
    names = [x["name"] for x in m["st"]["lead"]["motions"]]
    if "Apart" not in names:
        pytest.fail(f"no exploded view on the page: {names}")
    gear = [o for o in sc.objects if "fr_rigging" in o and o.type == "MESH"] + [
        o for o in sc.objects if o.get("fr_name") == "PIPE"]
    nodes = [node_of(m, o) for o in gear]
    for p in (0.0, 40.0, 100.0):
        xviews.show(sc, p / 100.0, v)
        bpy.context.view_layer.update()
        want = [np.array(o.matrix_world) for o in gear]
        got = lead.page_places(m["doc"], m["binary"], m["st"]["lead"], nodes, [(names.index("Apart"), p)])
        for o, n, M, W in zip(gear, nodes, got, want):
            pts = mesh_of(m, n)[1]
            assert np.linalg.norm(put(M, pts) - put(W, pts), axis=1).max() <= MM, (o.name, p)
    xviews.show(sc, 0.0, v)


def test_the_hook_finds_a_module_by_name_and_keeps_each_object_once(monkeypatch):
    """Task 0736 uses the same: a module declares ``WEB_PARTS = web_objects`` and nothing else is edited."""
    from fresing_render.blender import web3d
    mods = set(web3d._hook_modules("WEB_PARTS"))
    assert {"lifting", "lifting_rig", "lifting_rope", "lifting_multi_sets"} <= mods
    assert "lifting_multi_sets" in web3d._hook_modules("WEB_LEFT")
    sc = T._new(step=None)
    from fresing_render.blender import lifting as BL
    ld = BL.new_box(sc, (1.0, 1.0, 1.0), 1.0, name="Once")
    T._update()
    hooks = web3d.hooks
    monkeypatch.setattr(web3d, "hooks", lambda line: hooks(line) + [lambda s: [ld.box, ld.box, sc.camera or ld.box]])
    assert [o.name for o in web3d.objects(sc)[0]] == [ld.box.name]


def test_the_travel_check_greys_a_library_look_on_the_gear(tmp_path):
    """A look from a library whose licence forbids a public page, used only by the shackles: listed, and grey on the page
    when the user picks Grey box."""
    from fresing_render.blender import travel_check
    from fresing_render.core import libraries as LB
    sc, _ld, _s = L.points()
    ob = next(o for o in L.gear(sc) if o.name.startswith("FR shackle"))
    mat = ob.material_slots[0].material
    assert not travel_check.check(sc, "page").asks
    mat[LB.STAMP] = LB.stamp_value(LB.sidecar("Orange", "material", "address", licence="Editorial", pass_on=False))
    try:
        assert [r.item.name for r in travel_check.check(sc, "page").listed] == [mat.name]
        a = travel_check.apply(sc, "page", "grey")
        try:
            m = export(sc, tmp_path, lead_motions=False)
        finally:
            a.restore()
        rgb = _material(m, ob)["pbrMetallicRoughness"]["baseColorFactor"][:3]
        assert max(rgb) - min(rgb) < 0.02 and max(rgb) > 0.05
        assert ob.material_slots[0].material == mat
    finally:
        del mat[LB.STAMP]


# ---------------------------------------------------------------------------------------------------------------------
# what the independent tester found (task 0735): each of these failed before its fix

def _worst(m, sc, obs, slider, places=(40.0, 60.0, 100.0)) -> float:
    k = [x["name"] for x in m["st"]["lead"]["motions"]].index(slider)
    nodes, worst = [node_of(m, o) for o in obs], 0.0
    assert None not in nodes
    for p in places:
        L.set_slider(sc, slider, p)
        got = lead.page_places(m["doc"], m["binary"], m["st"]["lead"], nodes, [(k, p)])
        for o, n, M in zip(obs, nodes, got):
            pts = mesh_of(m, n)[1]
            worst = max(worst, float(np.linalg.norm(put(M, pts) - put(np.array(o.matrix_world), pts), axis=1).max()))
    return worst


def test_a_hidden_crane_still_carries_its_load(step, tmp_path):
    """The load hangs on the hook by a constraint: with the crane hidden the hook's swing was baked into the luff's clip
    and the load landed 0.42 m off."""
    from fresing_render.blender import logic
    sc, _ld, slider = L.wraps_spreader(step)
    root = sc.fresing.lifting.cranes[0].root
    for o in [root] + list(logic.descendants(root)):
        logic.set_visible_flags(o, True)
    T._update()
    L.set_slider(sc, slider, 0.0)
    m = export(sc, tmp_path)
    beam = next(o for o in sc.objects if o.get("fr_name") == "BOX BEAM")
    assert node_of(m, beam) is not None
    obs = [beam] + [o for o in L.gear(sc) if o.name.startswith("FR wrap")]
    assert _worst(m, sc, obs, slider) <= MM


@pytest.mark.parametrize("who", ["crane", "load"])
def test_gear_that_fades_in_is_in_the_film(who, step, tmp_path):
    """Hidden at the frame the page is made, shown from 1 s on: the gear, the sheaves and the hoist rope come along."""
    from fresing_render.blender import animation, web3d_rope
    sc, _ld, _s = L.wraps_spreader(step)
    target = sc.fresing.lifting.cranes[0].root if who == "crane" else next(
        o for o in sc.objects if o.get("fr_name") == "BOX BEAM")
    _film(sc, sc.fresing.lifting.cranes[0])
    a = sc.fresing.animations[sc.fresing.animations_index]
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.target_uid, b.target_name = "FADE_IN", 1.0, 0.5, target["fr_uid"], target.name
    animation.bake(sc, a)
    sc.frame_set(sc.frame_start)
    gear = L.gear(sc)
    hidden = [o for o in gear if not o.visible_get()]
    assert hidden
    m = export(sc, tmp_path, animation=True)
    assert [o.name for o in gear if node_of(m, o) is None] == []
    assert m["job"].result.get("ropes") == 1 and not m["job"].result.get("ropes_left")
    sc.frame_set(sc.frame_start + 50)
    assert all(o.visible_get() for o in hidden) and len(web3d_rope.ropes(sc)) == 1
    main = next(i for i, x in enumerate(m["doc"]["animations"])
                if i not in {j["clip"] for j in m["st"]["lead"]["joints"]})
    nodes = [node_of(m, o) for o in hidden]
    for n in nodes:                                   # (hidden now = scale 0 in the file; the clip's scale is 1 then)
        m["doc"]["nodes"][n]["scale"] = [1.0, 1.0, 1.0]
    for o, n, M in zip(hidden, nodes, lead.clip_places(m["doc"], m["binary"], main, nodes, 2.0)):
        pts = mesh_of(m, n)[1]
        assert np.linalg.norm(put(M, pts) - put(np.array(o.matrix_world), pts), axis=1).max() <= MM, o.name


def test_gear_with_a_modifier_of_the_users_own_still_rides(step, tmp_path):
    sc, _ld, slider = L.wraps(step)
    sh = next(o for o in sc.objects if o.name.startswith("FR head sheaves"))
    sl = next(o for o in L.gear(sc) if o.name.startswith("FR wrap"))
    part = next(o for o in sc.objects if o.get("fr_name") == "PIPE")
    for o, kind in ((sh, "BEVEL"), (sl, "SOLIDIFY"), (part, "BEVEL")):
        o.modifiers.new("Mine", kind)
    T._update()
    m = export(sc, tmp_path)
    assert _worst(m, sc, [sh, sl, part], slider) <= MM


def test_an_export_that_stops_leaves_no_copies(step, tmp_path, monkeypatch):
    from fresing_render.blender import web3d, web3d_drawn
    sc, _ld, _s = L.wraps(step)
    before = len(bpy.data.meshes)

    def stop(*_a, **_k):
        raise RuntimeError("stop")
    monkeypatch.setattr(web3d_drawn, "is_drawn", stop)
    with pytest.raises(RuntimeError):
        web3d.Job(sc, str(tmp_path / "x.glb"), size=128, animation=False, light="LIVE").run()
    assert len(bpy.data.meshes) == before


def test_a_renamed_load_still_has_its_line(step):
    from fresing_render.blender import lifting_multi_sets as MS
    sc, ld, _s = L.two_cranes(step)
    said = MS.web_left_out(sc)
    assert len(said) == 1
    ld.name = "Other load"
    assert MS.web_left_out(sc) == said
