"""Task 0866a: hoses and drag chains on the 3D page of a moving ship end in their fittings as in the app – drawn in the app or
read from CAD, before and after Build, between two parts of one ship, from a ship to a thing that stands still, and between
two vessels. Before, a drawn hose's ends lay 213 – 455 mm beside their fittings. The limit is 2 mm."""

import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

import ride_page as R  # noqa: E402
import test_flex_drawn as FD  # noqa: E402
import test_web3d_moving as MV  # noqa: E402

from fresing_render.blender import animation, build, drawn, flex, hover, joints, logic, vessel_motion as VM  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
MM = 2.0


@pytest.fixture(scope="module", autouse=True)
def registered():
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def check(kind, got, least=4):
    rows = {f"page {k[0]}, project {k[1]}": v for k, v in got.items() if k != "pages"}
    print("RIDE", kind, json.dumps(rows))
    assert len(rows) >= least and max(rows.values()) <= MM, (kind, rows)


def rough(sc, on=True, background="DECK"):
    s = sc.fresing
    s.background, s.env_detail, s.sea_state = background, "SIMPLE", "ROUGH"
    s.vessel.enabled = on
    VM.sync(sc)
    R.update()


def setter(sc, built, background="DECK"):
    def still(project):
        animation.clear_keys(sc)
        rough(sc, project, background)
        if built:
            animation.bake(sc, sc.fresing.animations[sc.fresing.animations_index])
    return still


def ends(item):
    return [R.end(item.a_part, 0), R.end(item.b_part, -1)]


def fitted(sc, item):
    """The app's own hose does end in its fittings now (else the page is compared with nothing)."""
    line = R.app_line(item.part)
    for ob, point, k in ((item.a_part, item.a_point, 0), (item.b_part, item.b_point, -1)):
        q = R.put(np.array(logic.world(ob), float), point)
        assert np.linalg.norm(line[k] - q) < 0.002, (item.name, k)


@pytest.mark.parametrize("built", [True, False])
def test_hoses(tmp_path, built):
    """One hose drawn in the app (it replaces a CAD one), three hoses and a cable from CAD."""
    sc = FD.load(str(tmp_path), FD.HOSES_A)
    MV._hoses(sc)
    a, b = FD.hose_ab(sc)
    flex.draw_hose(sc, [a, b], name="Drawn hose")

    def error(page, f, later, on):
        worst = 0.0
        for item in sc.fresing.flex:
            if item.part.hide_render or item.part.name not in page.nodes:
                continue
            worst = max(worst, R.seen(sc, page, item.part, ends(item), f, later, on, moving=built))
            fitted(sc, item)
        return worst
    got = R.table(sc, tmp_path, error, (1, 40, 101) if built else (77,), built, still=setter(sc, built))
    assert sum(o.name in got["pages"][0].nodes for o in (it.part for it in sc.fresing.flex)) >= 4
    check("hoses, built" if built else "hoses, not built", got)


@pytest.mark.parametrize("built", [True, False])
def test_a_drag_chain(tmp_path, built):
    """The CAD links of three chains; the first and last link of each sit in their brackets."""
    sc = FD.load(str(tmp_path), os.path.join(DATA, "test_flex_chains_a.step"))
    MV._chains(sc)

    def error(page, f, later, on):
        pairs = []
        for item in sc.fresing.flex:
            links = [r.obj for r in item.links if r.obj.name in page.nodes]
            assert len(links) > 5
            pairs += [(links[0], item.a_part), (links[-1], item.b_part)]
        return R.seen_rigid(sc, page, pairs, f, later, on, moving=built)
    got = R.table(sc, tmp_path, error, (1, 40, 76) if built else (77,), built, still=setter(sc, built))
    check("drag chains from CAD, built" if built else "drag chains from CAD, not built", got)


@pytest.mark.parametrize("moving", ["on the ship", "stands still"])
def test_a_drag_chain_drawn_in_the_app(tmp_path, moving):
    """Its links are one mesh of one moment (the frame shown): both ends lie in their brackets at any moment of the sea."""
    sc = FD.load(str(tmp_path), os.path.join(DATA, "test_flex_chains_a.step"))
    slide = FD.named(sc, "X.ASM")
    joints.create(sc, "SLIDE", [slide], slide.matrix_world.translation.copy(), Vector((1, 0, 0)), name="X")
    logic.exclude([o for o in build.iter_parts(sc) if build.logical_parent(o) == FD.named(sc, "CHAIN X.ASM")], True)
    R.update()
    a = FD.click(sc, (-0.07, -1, 0.661), (0, 1, 0), "CHAIN BRACKET X FIXED")
    b = FD.click(sc, (-0.01, -1, 0.83), (0, 1, 0), "CHAIN BRACKET X MOVING")
    name = flex.draw_chain(sc, a, b)[0].name
    if moving == "stands still":
        rough(sc)
        VM.add_marks(sc, [flex.find(sc, name).b_part], "STILL")

    def error(page, f, later, on):
        from mathutils.kdtree import KDTree
        R.frame(sc, f)
        it, ts, worst = flex.find(sc, name), page.start + later, 0.0
        have = page.shape(it.part, ts, on)
        kd = KDTree(len(have))
        for i, v in enumerate(have):
            kd.insert(v, i)
        kd.balance()
        app = R.put(np.array(it.part.matrix_world, float), MV.evaluated(it.part))
        for part, at in ((it.a_part, it.a_point), (it.b_part, it.b_point)):
            W = np.array(logic.world(part), float)
            near = app[np.linalg.norm(app - R.put(W, at), axis=1) < 0.03]
            assert len(near) > 20
            M = page.ship(part, ts, on) @ page.place(part, 0.0) @ np.linalg.inv(W)
            worst = max(worst, max(kd.find(v)[2] for v in R.put(M, near)))
        return worst
    got = R.table(sc, tmp_path, error, (77,), False, still=setter(sc, False))
    check("drag chain drawn in the app, its bracket " + moving, got)
    if moving != "stands still":
        assert not got["pages"][0].st.get("ride")
        return
    # and in the page itself, in a browser: the same points as the twin's
    from test_web_player import _browser_works, probe
    page = got["pages"][0]
    if MV.NODE is None or not _browser_works(tmp_path):
        return
    ob = flex.find(sc, name).part
    js = ("(() => { const o = frPage.nodes[%d], r = []; o.updateWorldMatrix(true, true); o.traverse(c => { if (!c.isMesh) return;"
          " const p = c.geometry.attributes.position, e = c.matrixWorld.elements; for (let i = 0; i < p.count; i += 7) {"
          " const x = p.getX(i), y = p.getY(i), z = p.getZ(i), w = [0,1,2].map(k => e[k]*x + e[4+k]*y + e[8+k]*z + e[12+k]);"
          " r.push([w[0], -w[2], w[1]]); } }); return r; })()" % page.nodes[ob.name])
    steps = [{"eval": "frPage.paused = true, frPage.setTime(7.3), 0"}, {"wait": 400}, {"eval": js},
             {"eval": "frPage.setItem('vessel', false), 0"}, {"wait": 400}, {"eval": js}]
    seen = probe(page.html, steps, query="soft=0")
    assert seen["ok"], seen
    for have, on in ((seen["out"][2], True), (seen["out"][5], False)):
        want = page.shape(ob, page.start + 7.3, on)[::7]
        assert len(have) > 50 and len(have) >= len(want) - 5
        d = np.linalg.norm(np.array(have)[:len(want)] - want[:len(have)], axis=1)
        assert d[:50].max() < 1e-3, (on, d[:50].max())


# ---- between two that move apart ------------------------------------------------------------------------------------

def click_down(sc, x, y, root):
    """The highest spot of a model under (x, y), clicked from above."""
    R.update()
    ob, i, loc, n = hover.cast(sc, bpy.context.evaluated_depsgraph_get(), Vector((x, y, 60.0)), Vector((0, 0, -1)))
    assert ob is not None and build.model_root_of(ob) == root, (x, y, ob)
    return drawn.spot(ob, i, loc, n)


def scene_of_two(tmp_path, second):
    """Two barges side by side, a hose from one deck to the other; the second one is a vessel of its own, floats (task 0840b) or
    stands still."""
    import sail_scenes as S
    from fresing_render.blender import vessel_sail as VS
    sc = S.empty()
    flex.forget()
    sc.fresing.out_folder = str(tmp_path)
    a, b = S.model(), S.model(x=-44.0, y=16.0)           # (a second model is put down 44 m on: back beside the first)
    p, q = click_down(sc, 12.0, 5.0, a), click_down(sc, 12.0, 11.0, b)
    item, _n = flex.draw_hose(sc, [p, q], name="Across", diameter=0.12)
    name = item.name
    S.sea(sc)
    sc.fresing.sea_state = "ROUGH"
    sc.fresing.vessel.enabled = True                     # ``a`` is the scene's own vessel: the one the page moves
    if second == "floats":
        from fresing_render.blender import floaters
        floaters.add(sc, [b], watertight=True, weight_mode="TYPED", weight=400000.0, start="RELEASE",
                     release=1.0)                        # (let go in the film: before it rides, then it swims)
    elif second == "a vessel of its own":
        VS.add(sc, [b], "Berta")
        assert VS.own(sc) is not None
    else:
        VM.add_marks(sc, [b], "STILL")
    S.film(sc, 4.0)
    S.no_camera(sc)
    VM.sync(sc)
    R.update()
    return sc, name, a, b


@pytest.mark.parametrize("second", ["stands still", "a vessel of its own", "floats"])
def test_a_hose_from_a_ship_to(tmp_path, second):
    sc, name, a, b = scene_of_two(tmp_path, second)

    def still(project):
        animation.clear_keys(sc)
        sc.fresing.vessel.enabled = project
        VM.sync(sc)
        R.update()
        animation.bake(sc, sc.fresing.animations[0])

    def error(page, f, later, on):
        it = flex.find(sc, name)
        e = R.seen(sc, page, it.part, ends(it), f, later, on)
        fitted(sc, it)
        return e
    got = R.table(sc, tmp_path, error, (1, 50, 101), still=still)
    page, it = got["pages"][0], flex.find(sc, name)
    went = {k: max(float(np.linalg.norm(page.ship(o, page.start + x, True)[:3, 3])) for x in R.LATER)
            for k, o in (("a", it.a_part), ("b", it.b_part))}
    if second == "floats":              # (until task 0844b the page shows it at its place on a still sea, with the ship)
        assert went["a"] > 0.05 and went["b"] > 0.05, went
    else:
        assert went["a"] > 0.05 and went["b"] == 0.0 and page.extras(it.part)["fr_tube"]["rg"] == ["STILL"], went
    check("hose from a ship to " + {"stands still": "a thing that stands still", "floats": "a thing that floats",
                                    "a vessel of its own": "another vessel"}[second], got, 3)
