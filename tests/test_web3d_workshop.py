"""Task 0736: the workshop and its doors on the web 3D page.

The hall's parts go along with only the looks they use; hidden ones stay away; the roller curtain and the sectional
panels are bent by the page as Blender bends them (within 1 mm at 0 / 25 / 50 / 100 % of the slider, in the page's
Python twin and in a real browser); the animation and its Film carry them; the page opens where the app's view stood;
the hall's lamps light a baked page; a page without a workshop is what it was."""

from __future__ import annotations

import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import web3d as core  # noqa: E402
from fresing_render.core import web3d_doors as wd  # noqa: E402
from fresing_render.core import web3d_env as env  # noqa: E402
from fresing_render.core import web3d_lead as lead  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

registered = T.registered
PLACES = [0.0, 25.0, 50.0, 100.0]
MM = 1e-3


def hall(slider: bool = True, lamps: str | None = None):
    """A small hall (16 x 12 m) with a roller, a sectional and a double door, a swing door and a sliding gate."""
    from fresing_render.blender import maker_doors_motion, maker_workshop as MW
    sc = T._new()
    MW.forget()
    ws = W.rectangle(16.0, 12.0, eaves=6.0, doors=False)
    ws.add_opening("wAB", 4.0, "roller", width=3.5, height=3.6)
    ws.add_opening("wAB", 11.0, "sectional", width=3.5, height=3.6)
    ws.add_opening("wBC", 4.0, "double", width=1.8, height=2.2)
    ws.add_opening("wBC", 9.0, "door", width=1.0, height=2.1)
    ws.add_opening("wCD", 5.0, "gate", width=3.0, height=3.0)
    if lamps is not None:
        for r in ws.rooms:
            r.lamps = lamps
    MW.new_from(sc, ws)
    if slider:
        maker_doors_motion.open_doors(sc)
    bpy.context.view_layer.update()
    return sc


def set_doors(sc, pct: float) -> None:
    from fresing_render.blender import lead_motions, maker_doors_motion as DM
    lead_motions.find(sc, DM.NAME).position = pct
    bpy.context.view_layer.update()


def export(sc, folder, name="page.glb", **kw) -> dict:
    from fresing_render.blender import web3d
    kw = {"size": 128, "light": "LIVE", "hide_names": False, **kw}
    job = web3d.Job(sc, os.path.join(str(folder), name), **kw)
    out = job.run()
    data = open(out["path"], "rb").read()
    doc, binary = core.read_glb(data)
    text = open(out["html"], encoding="utf-8").read()
    return {"sc": sc, "job": job, "out": out, "doc": doc, "binary": binary, "st": env.page_settings(text), "text": text,
            "problems": core.problems(data)}


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    """The hall exported once with the doors at 40 % (the file then holds a curtain half on its roll)."""
    from fresing_render.blender import web3d_doors as WD
    sc = hall()
    set_doors(sc, 40.0)
    before = (set(bpy.data.objects.keys()), set(bpy.data.meshes.keys()), set(bpy.data.materials.keys()))
    m = export(sc, tmp_path_factory.mktemp("workshop_page"))
    m["left"] = [set(d.keys()) ^ b for d, b in zip((bpy.data.objects, bpy.data.meshes, bpy.data.materials), before)]
    m["worst"], m["drawn"] = {}, {}
    for p in PLACES:
        set_doors(sc, p)
        m["worst"][p] = WD.worst(m["job"], m["doc"], m["binary"], m["st"]["lead"], 0, p)
        m["drawn"][p] = {ob.name: WD.drawn_points(ob) for ob in WD.door_parts(sc)}
    set_doors(sc, 40.0)
    return m


def test_every_shown_piece_is_on_the_page_once(page):
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.blender import web3d_doors as WD
    on = [ob.name for ob, _n in page["job"]._nodes]
    assert len(set(on)) == len(on)
    want = {ob.name for ob in MW.objects(page["sc"]).values() if len(ob.data.polygons)}
    assert len(want) > 10 and want <= set(on)
    assert {ob.name for ob in WD.door_parts(page["sc"])} <= set(on)
    assert page["problems"] == []
    assert page["out"]["bent"] == 2 and page["st"]["bent"] == 2
    cards = [nd["extras"]["fr_card"] for nd in page["doc"]["nodes"] if "fr_card" in (nd.get("extras") or {})]
    assert not [c for c in cards if c.startswith("FR ")]


def test_only_the_looks_in_use_are_baked(page):
    """A part of the workshop holds a slot for every surface there is; the page got them all (45 pictures)."""
    used = {i for m in page["doc"]["meshes"] for i in [p.get("material") for p in m["primitives"]]}
    assert used >= set(range(len(page["doc"]["materials"])))


def test_the_export_leaves_the_project_as_it_was(page):
    assert page["left"] == [set(), set(), set()]


@pytest.mark.parametrize("p", PLACES)
def test_the_doors_are_where_blender_has_them(page, p):
    d, who = page["worst"][p]
    assert d <= MM, (who, p, round(d * 1000, 3))


def test_the_curtain_and_the_panels_really_move(page):
    for name in page["job"]._bends:
        a, b = page["drawn"][0.0][name], page["drawn"][100.0][name]
        assert np.linalg.norm(a - b, axis=1).max() > 2.0


DOORS_JS = """(() => { frPage.gltf.scene.updateMatrixWorld(true); const v = new FRTHREE.Vector3(), out = {};
  FRDoors.list.forEach(d => { const p = d.mesh.geometry.attributes.position, r = [], n = p.count;
    for (let i = 0; i < n; i += 7) { v.fromBufferAttribute(p, i).applyMatrix4(d.mesh.matrixWorld);
      r.push([+v.x.toFixed(4), +(-v.z).toFixed(4), +v.y.toFixed(4)]); }
    out[d.name] = r; }); return out; })()"""


def test_the_doors_in_a_browser(page):
    from mathutils.kdtree import KDTree
    from test_web3d_rope import _browser
    from test_web_player import probe
    html = page["out"]["html"]
    _browser(html)
    steps = [{"eval": "frPage.info.doors"}]
    for p in PLACES:
        steps += [{"eval": f"frPage.setMotion(0, {p}), 0"}, {"wait": 300}, {"eval": DOORS_JS}]
    o = probe(html, steps, query="soft=0")
    assert o["ok"] and o["out"][0] == 2, o
    names = {n: ob.name for ob, n in page["job"]._nodes if ob.name in page["job"]._bends}
    for i, p in enumerate(PLACES):
        got = o["out"][3 * i + 3]
        assert len(got) == 2
        want = np.concatenate([page["drawn"][p][n] for n in names.values()])
        kd = KDTree(len(want))
        for j, v in enumerate(want):
            kd.insert(v, j)
        kd.balance()
        d = max(kd.find(v)[2] for pts in got.values() for v in pts)
        assert d <= MM, (p, round(d * 1000, 3))


# ---------------------------------------------------------------------------------------------------------------------
# what is hidden, the view it opens with, the lamps

def test_hidden_walls_and_roof_stay_hidden(tmp_path):
    from fresing_render.blender import logic, maker_workshop as MW
    sc = hall(slider=False)
    obs = MW.objects(sc)
    gone = [ob for name, ob in obs.items() if name.startswith("roof") or name == "wall wCD"]
    assert len(gone) >= 2
    for ob in gone:
        logic.set_visible_flags(ob, True)
    bpy.context.view_layer.update()
    m = export(sc, tmp_path)
    on = {ob.name for ob, _n in m["job"]._nodes}
    assert not on & {ob.name for ob in gone}
    assert obs["wall wAB"].name in on


def test_the_page_opens_where_the_camera_stands(tmp_path):
    sc = hall(slider=False)
    sc.camera = None
    assert export(sc, tmp_path, "none.glb")["st"]["hall"]["start"] is None      # (from outside, all in view)
    cam = bpy.data.objects.new("Inside", bpy.data.cameras.new("Inside"))
    sc.collection.objects.link(cam)
    cam.location = (3.0, 3.0, 1.7)
    cam.rotation_euler = (1.4, 0.0, -0.8)
    sc.camera = cam
    bpy.context.view_layer.update()
    st = export(sc, tmp_path, "cam.glb")["st"]["hall"]["start"]
    assert np.allclose(st["eye"], (3.0, 3.0, 1.7), atol=1e-4)
    fwd = np.subtract(st["target"], st["eye"])
    want = np.array(cam.matrix_world.to_3x3())[:, 2] * -1
    assert np.dot(fwd / np.linalg.norm(fwd), want) > 0.99999


class _View:
    """What ``view_from`` reads of a RegionView3D."""
    def __init__(self, eye, at, half_x, half_y, perspective=True):
        from mathutils import Matrix, Vector
        z = (Vector(eye) - Vector(at)).normalized()
        q = z.to_track_quat("Z", "Y").to_matrix().to_4x4()
        self.view_matrix = (Matrix.Translation(eye) @ q).inverted()
        self.view_location = Vector(at)
        self.is_perspective = perspective
        self.window_matrix = [[1 / half_x, 0, 0, 0], [0, 1 / half_y, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]


def test_the_view_of_the_app_is_read_right():
    from fresing_render.blender import maker_workshop as MW
    v = MW.view_from(_View((1.0, 2.0, 1.6), (5.0, 2.0, 1.0), 0.8, 0.45))
    assert np.allclose(v["eye"], (1, 2, 1.6), atol=1e-4) and np.allclose(v["target"], (5, 2, 1.0), atol=1e-4)
    assert abs(v["hfov"] - 2 * np.degrees(np.arctan(0.8))) < 0.01 and abs(v["vfov"] - 2 * np.degrees(np.arctan(0.45))) < 0.01
    o = MW.view_from(_View((5.0, 2.0, 30.0), (5.0, 2.0, 1.0), 8.0, 4.0, perspective=False))      # from the top, 16 m wide
    d = np.linalg.norm(np.subtract(o["target"], o["eye"]))
    assert abs(d * np.tan(np.radians(o["hfov"] / 2)) - 8.0) < 0.01 and np.allclose(o["target"], (5, 2, 1), atol=1e-3)


def test_the_page_starts_there_and_comes_back(tmp_path):
    from test_web3d_rope import _browser
    from test_web_player import probe
    sc = hall(slider=False)
    cam = bpy.data.objects.new("Inside", bpy.data.cameras.new("Inside"))
    sc.collection.objects.link(cam)
    cam.location = (3.0, 3.0, 1.7)
    cam.rotation_euler = (1.4, 0.0, -0.8)
    sc.camera = cam
    bpy.context.view_layer.update()
    m = export(sc, tmp_path)
    html = m["out"]["html"]
    _browser(html)
    o = probe(html, [{"eval": "frPage.cameraState().pos"}, {"eval": "frPage.setCamera([30, 20, 30], [0, 0, 0]), 0"},
                     {"wait": 200}, {"eval": "frPage.resetView(), 0"}, {"wait": 1600},
                     {"eval": "frPage.cameraState().pos"}], query="soft=0")
    assert o["ok"], o
    for got in (o["out"][0], o["out"][5]):
        assert np.allclose(got, (3.0, 1.7, -3.0), atol=0.02), got


def test_the_lamps_light_a_baked_page_and_are_named_on_a_live_one(tmp_path):
    """The hall's lamps are lights inside a Geometry Nodes instancer: the light bake never saw them."""
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.blender import logic
    sc = hall(slider=False)
    assert len(MW.lamp_lights(sc)) == len(MW.lamp_object(sc).data.vertices) > 0
    live = export(sc, tmp_path, "live.glb")
    assert any("lamps" in t for t in live["out"]["left_out"])
    floor = next(ob for n, ob in MW.objects(sc).items() if n.startswith("floor"))

    def seen():
        m = export(sc, tmp_path, "soft.glb", light="SOFT", light_texels=2.0, light_samples=8)
        assert not any("lamps" in t for t in m["out"].get("left_out", []))
        it = next(i for i in m["job"]._lit.items.values() if i.name == floor.name)
        res = m["job"]._lit
        if it.kind == "VERTEX":
            return float(np.mean(it.corners)), m
        a = np.asarray(res.atlases[it.atlas])
        uv = np.asarray(it.uv).reshape(-1, 2)
        me = floor.data                                   # the largest triangle's middle: well inside the hall
        me.calc_loop_triangles()
        t = max(me.loop_triangles, key=lambda t: t.area * (t.normal.z > 0.9))
        uv = uv[3 * t.index:3 * t.index + 3] if len(uv) == 3 * len(me.loop_triangles) else uv[list(t.loops)]
        uv = uv.mean(axis=0)[None]
        h, w = a.shape[:2]
        px = a[np.clip((uv[:, 1] * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1), :3]
        return float(px.mean()), m

    lit, m = seen()
    bent = {n for n in m["job"]._bends}
    assert bent and bent <= {i.name for i in m["job"]._lit.items.values()}      # curtain and panels are baked along
    logic.set_visible_flags(MW.lamp_object(sc), True)
    bpy.context.view_layer.update()
    assert MW.lamp_lights(sc) == []
    dark, _m = seen()
    assert lit > 1.5 * dark, (lit, dark)


# ---------------------------------------------------------------------------------------------------------------------
# the animation, buildings beside the hall, pages without a hall

def test_the_animation_carries_the_doors(tmp_path):
    from fresing_render.blender import animation, web3d_doors as WD
    sc = hall()
    a = sc.fresing
    from fresing_render.blender import lead_motions, maker_doors_motion as DM
    set_doors(sc, 0.0)
    lm = lead_motions.find(sc, DM.NAME)
    anim = a.animations.add() if not len(a.animations) else a.animations[0]
    lead_motions.add_step(sc, anim, lm, 0.0, 100.0, seconds=2.0)
    animation.bake(sc, anim)
    m = export(sc, tmp_path, animation=True)
    assert m["out"]["animated"]
    bends = m["job"]._bends
    node = {ob.name: n for ob, n in m["job"]._nodes}
    fps = sc.render.fps / sc.render.fps_base
    for f in (sc.frame_start, (sc.frame_start + sc.frame_end) // 2, sc.frame_end):
        sc.frame_set(f)
        ids = [node[n] for n in bends] + [node[b.motion.name] for b in bends.values()]
        still = lead.file_places(m["doc"], ids)               # (a clip has no track for a part that stands still)
        now = lead.clip_places(m["doc"], m["binary"], _main_clip(m["doc"]), ids, (f - sc.frame_start) / fps)
        at = dict(zip(ids, np.where(np.isnan(now), still, now)))
        for name in bends:
            got = wd.page_points(m["doc"], m["binary"], node[name], at)
            want = WD.drawn_points(bpy.data.objects[name])
            assert abs(got[:, 2].max() - want[:, 2].max()) <= MM and abs(got[:, 1].min() - want[:, 1].min()) <= MM
            assert np.abs(np.sort(got[:, 2]) - np.sort(want[:, 2])).max() <= MM, (name, f)


def _main_clip(doc) -> int:
    return next(i for i, a in enumerate(doc["animations"]) if "fr_lead_joint" not in (a.get("extras") or {}))


def test_a_page_without_a_workshop_is_what_it_was(tmp_path):
    """No line for halls, no fr_doors.js, no setting: the page's script is the one before task 0736."""
    script = env.page_script({})
    assert "[hall]" not in script and "[bent]" not in script and "FRDoors" not in script and "ST.hall" not in script
    with_hall = env.page_script({"hall": {"start": None}, "bent": 1})
    assert "window.FRDoors = DOORS" in with_hall and "ST.hall.start" in with_hall
    with open(os.path.join(core.WEB_DIR, env.PAGE_FILE), encoding="utf-8") as fh:
        raw = fh.read()
    kept = [ln for ln in raw.splitlines(keepends=True)
            if not any(mark in ln for mark in (env.HALL_LINE, env.BENT_LINE, env.SEA_LINE, env.RIDE_LINE,
                                               env.TWO_LINE, env.AROUND_LINE, env.WAKE_LINE, env.SAIL_LINE, env.TRUE_LINE))]      # (0407, 0866a, 0857b, 0852n, 0844a, 0844b)
    assert "".join(kept) == script
    sc = T._new(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_crane_a.step"))
    m = export(sc, tmp_path)
    assert "hall" not in m["st"] and "FRDoors" not in m["text"]


def test_a_door_with_a_modifier_of_the_users_own_stays_as_it_stands(tmp_path):
    sc = hall()
    from fresing_render.blender import maker_doors as MD
    cur = next(ob for ob in MD.collection(sc).objects if str(ob.get(MD.KEY_TAG, "")).endswith("/curtain"))
    cur.modifiers.new("Thick", "SOLIDIFY")
    bpy.context.view_layer.update()
    m = export(sc, tmp_path)
    assert cur.name not in m["job"]._bends and len(m["job"]._bends) == 1
    assert cur.name in {ob.name for ob, _n in m["job"]._nodes}


def test_an_overhead_crane_and_its_rope_go_along(tmp_path):
    """The hall's crane (task 0623) with *Lift and move*: every part, and the hoist rope that gets longer (a shape key
    in the app, bent by the page), within 1 mm of the app at four places of the slider."""
    from fresing_render.blender import maker_cranes as MC, web3d_doors as WD
    sc = T._new(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_mill.step"))
    lm = MC.set_up_test(sc, str(tmp_path))["lead_motion"]
    m = export(sc, tmp_path, "crane.glb")
    root = next(iter(MC.roots(sc).values()))
    parts = [o for o in root.children_recursive if o.type == "MESH" and len(o.data.polygons) and o.visible_get()]
    node = {ob: n for ob, n in m["job"]._nodes}
    assert len(parts) > 10 and not [o.name for o in parts if o not in node]
    assert [b.kind for b in m["job"]._bends.values()].count("fall") == 1
    k = [x["name"] for x in m["st"]["lead"]["motions"]].index(lm.name)
    for pct in (0.0, 25.0, 50.0, 100.0):
        lm.position = pct
        bpy.context.view_layer.update()
        d, name = WD.worst(m["job"], m["doc"], m["binary"], m["st"]["lead"], k, pct, parts=parts)
        assert d < 1e-3, (pct, name, d)


def test_buildings_on_a_terrain_go_along(tmp_path):
    """Task 0630b's hall, store, office and yard: every part of them stands on the page; the terrain is named."""
    from fresing_render.blender import maker_site
    sc = T._new()
    maker_site.set_up_test(sc)
    bpy.context.view_layer.update()
    m = export(sc, tmp_path, "site.glb")
    want = {ob.name for ob in sc.objects if ob.type == "MESH" and ob.get("fr_ws_part") and ob.visible_get()
            and len(ob.data.polygons)}
    assert len(want) > 8 and want <= {ob.name for ob, _n in m["job"]._nodes}
    assert any("terrain" in t for t in m["out"]["left_out"]), m["out"]["left_out"]
