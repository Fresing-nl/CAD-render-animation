"""Task 0376 (0243's open points): hoses, cables and drag chains.

A – the Client view: hoses play and render there, the render queue renders 0243's looks, the web export no longer
    draws a hose's print / braid / sleeve as a power cable's yellow stripes.
B – cables drawn inside open, half-open and steel chains the app draws (a tick, on for new chains).
C – a hydraulic hose's ID band near each end, a look on the same tube.
D – a CAD wire rope keeps its measured Ø; the bend warning names the Ø and the sheave's D/d, and is not given on the
    CAD model's own sheaves while the smallest bend is the kind's rule.
E – a chain of CAD links shows the pitch, width and height read from its links and the nearest standard size."""

import json
import math
import os
import sys
import time

import numpy as np
import pytest

from fresing_render.core import flex_chain as CH
from fresing_render.core import flex_kinds as K

HERE = os.path.dirname(__file__)
MM = 0.001


# ---------------------------------------------------------------------------
# core: no Blender
# ---------------------------------------------------------------------------

def test_band_formula_and_numbers():
    assert K.band_width(0.0226) == pytest.approx(0.02712) and K.band_width(0.01) == pytest.approx(0.02)
    s = np.array([0.0, 0.01, 0.02, 0.03, 0.039, 0.04, 0.5, 0.96, 0.97, 0.98, 1.0])
    got = K.in_band(s, 1.0, 0.02)
    assert list(got) == [0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 0]
    assert K.in_band(0.03, 0.0, 0.02) == 0.0 and K.in_band(0.03, 1.0, 0.0) == 0.0     # no length / no band
    assert K.band_look("NONE", 0.02) is None
    red = K.band_look("RED", 0.02)
    assert red[3] == pytest.approx(0.024) and red[0] > red[1] and red[0] > red[2]
    ids = [b[0] for b in K.band_items()]
    assert ids[0] == "NONE" and K.band_items()[0][4] == 0 and len(set(ids)) == len(ids)
    assert K.BAND_KINDS == ("HYDRAULIC",)


@pytest.mark.parametrize("kind", CH.LINK_TYPES)
def test_fill_lies_inside_every_standard_chain(kind):
    sizes = K.STEEL_CHAIN_SIZES if kind == "STEEL" else K.PLASTIC_CHAIN_SIZES
    for sz in sizes:
        f = CH.fill_layout(kind, sz.width, sz.height)
        if kind == "CLOSED":
            assert f.cols == 0
            continue
        assert 1 <= f.cols <= CH.FILL_MAX and f.rows in (1, 2) and f.size > 0.0, (kind, sz.id)
        c = CH.fill_centres(f)
        assert len(c) == f.cols * f.rows
        r = 0.5 * f.size
        assert np.abs(c[:, 0]).max() + r <= f.half_z + 1e-9, (kind, sz.id)       # between the side plates
        assert np.abs(c[:, 1]).max() + r <= f.half_y + 1e-9, (kind, sz.id)       # between the bars
        if len(c) > 1:                                                          # cables do not overlap
            d = np.linalg.norm(c[:, None] - c[None], axis=2) + np.eye(len(c))
            assert d.min() >= f.size - 1e-9
    # the opening is the link's own: the bars' inner faces (link_mesh) lie at |y| = half_y
    hz, hy = CH.opening("OPEN", 0.064, 0.035)
    pts, faces = CH.link_mesh("OPEN", 0.035, 0.064, 0.035)
    p = np.asarray(pts)
    bars = p[np.abs(np.abs(p[:, 2]) - (0.032 - 1.5 * 0.06 * 0.064)) < 1e-9]
    assert np.abs(bars[:, 1]).min() == pytest.approx(hy, abs=1e-9)
    assert np.abs(p[:, 2][np.abs(p[:, 2]) < 0.032 - 1e-9]).max() >= hz - 1e-9


def test_link_size_from_points():
    pts, _f = CH.link_mesh("OPEN", 0.035, 0.064, 0.035)
    assert CH.link_size(pts) == pytest.approx((0.064, 0.035))
    assert CH.link_size([]) == (0.0, 0.0)


def test_cad_rope_rules():
    lo, hi = K.table_range("ROPE")
    assert (lo, hi) == (pytest.approx(0.006), pytest.approx(0.064))
    assert K.keeps_cad_diameter("ROPE", 0.0176) and not K.keeps_cad_diameter("ROPE", 0.09)
    assert not K.keeps_cad_diameter("ROPE", 0.0) and not K.keeps_cad_diameter("POWER", 0.02)
    assert K.cad_bend("ROPE", 0.0176) == pytest.approx(0.176)
    assert K.sheave_words(0.02, 0.17) == "Ø 20.0 mm rope, sheave D/d 17.0"


# ---------------------------------------------------------------------------
# Blender
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, cable_looks, drawn, flex, hover, joints, kinds,  # noqa: E402
                                    logic, paths, queue, states, web3d, web3d_drawn, workspaces)
from fresing_render.core import web3d as W  # noqa: E402
from mathutils import Vector  # noqa: E402

HOSES_A = os.path.join(HERE, "data", "test_flex_hoses_a.step")
CHAINS = os.path.join(HERE, "data", "test_flex_chains_a.step")
PATHS_A = os.path.join(HERE, "data", "test_paths_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    return str(tmp_path_factory.mktemp("f0376"))


def load(folder, path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = folder
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def named(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def click(sc, origin, direction):
    ob, index, loc, normal = hover.cast(sc, bpy.context.evaluated_depsgraph_get(), Vector(origin), Vector(direction))
    assert index >= 0
    return drawn.spot(ob, index, loc, normal)


def evaluated(ob):
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return ev.data


def world_points(ob, me):
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    mw = np.array(ob.matrix_world)
    return co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]


def hose_with_band(sc):
    flex.set_up_test_hoses(sc)
    a = next(it for it in sc.fresing.flex if it.kind == "HOSE")
    a.hose_kind = "HYDRAULIC"
    a.colour = "BLACK"
    a.id_band = "RED"
    return a


def band_points(a):
    """World points of the hose's tube on its ID band and away from it, and their normals."""
    me = evaluated(a.part)
    n = len(me.vertices)
    cab = np.empty(n * 3)
    me.attributes[cable_looks.ATTR].data.foreach_get("vector", cab)
    length = np.empty(n)
    me.attributes[cable_looks.LEN_ATTR].data.foreach_get("value", length)
    s = cab.reshape(-1, 3)[:, 2]
    w = list(a.part[cable_looks.BAND_PROP])[3]
    on = K.in_band(s, float(length[0]), w) > 0.5
    middle = np.abs(s - 0.5 * float(length[0])) < 0.1
    nor = np.empty(n * 3)
    me.vertex_normals.foreach_get("vector", nor)
    mw = np.array(a.part.matrix_world)
    return world_points(a.part, me), nor.reshape(-1, 3) @ mw[:3, :3].T, on, middle, s, float(length[0])


def look_camera(sc, target, eye, name="Look"):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    sc.collection.objects.link(cam)
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    return cam


def pixels_of(sc, cam, pts, w, h):
    from bpy_extras.object_utils import world_to_camera_view
    out = []
    for p in pts:
        v = world_to_camera_view(sc, cam, Vector(p))
        out.append((int((1.0 - v.y) * h), int(v.x * w), v.z))
    return np.array(out)


def redness(px, rows_cols):
    vals = []
    for r, c, _z in rows_cols:
        r, c = int(r), int(c)
        if 1 <= r < px.shape[0] - 1 and 1 <= c < px.shape[1] - 1:
            q = px[r - 1:r + 2, c - 1:c + 2].mean(axis=(0, 1))
            vals.append(q[0] - max(q[1], q[2]))
    return float(np.median(vals)) if vals else float("nan")


def facing(pts, nor, cam, mask):
    eye = np.array(cam.matrix_world.translation)
    to_eye = eye - pts
    return mask & (np.einsum("ij,ij->i", nor, to_eye) > 0.5 * np.linalg.norm(to_eye, axis=1) * np.linalg.norm(nor, axis=1))


# ---- C: the ID band --------------------------------------------------------------------------------------------

def test_id_band_numbers_attribute_and_nodes(folder):
    sc = load(folder, HOSES_A)
    a = hose_with_band(sc)
    band = list(a.part[cable_looks.BAND_PROP])
    assert band[3] == pytest.approx(K.band_width(a.diameter), abs=1e-6) and band[0] > band[1]
    mat = a.part.material_slots[0].material
    assert cable_looks.NODE_BAND in cable_looks.nodes_of(mat)
    pts, nor, on, middle, s, length = band_points(a)
    assert length == pytest.approx(a.length, rel=0.002)                     # the tube's own length
    assert on.any() and (s[on] < 0.5 * length).any() and (s[on] > 0.5 * length).any()      # near both ends
    # one look per kind and colour stays shared: another hydraulic hose without a band has the same material
    b = [it for it in sc.fresing.flex if it.kind == "HOSE"][1]
    b.hose_kind = "HYDRAULIC"
    b.colour = "BLACK"
    assert b.part.material_slots[0].material is mat and cable_looks.BAND_PROP not in b.part
    # no band: the numbers go; another kind: no band to pick and none drawn
    a.id_band = "NONE"
    assert cable_looks.BAND_PROP not in a.part
    a.id_band = "BLUE"
    a.hose_kind = "PNEUMATIC"
    assert not kinds.has_band(a) and cable_looks.BAND_PROP not in a.part


def test_an_older_hydraulic_look_gets_the_band_nodes_when_a_band_is_picked(folder):
    sc = load(folder, HOSES_A)
    flex.set_up_test_hoses(sc)
    a = next(it for it in sc.fresing.flex if it.kind == "HOSE")
    a.hose_kind = "HYDRAULIC"
    mat = a.part.material_slots[0].material
    nt = mat.node_tree                       # as built by 0.2.182 … 0.2.286: no band nodes
    for n in [n for n in nt.nodes if n.name in (cable_looks.NODE_BAND, "FR hose band colour", "FR hose length")]:
        nt.nodes.remove(n)
    assert cable_looks.NODE_BAND not in cable_looks.nodes_of(mat)
    a.id_band = "YELLOW"
    assert cable_looks.NODE_BAND in cable_looks.nodes_of(a.part.material_slots[0].material)


# ---- A: Client view, queue render, web export ------------------------------------------------------------------

def _build(sc, a):
    anim = sc.fresing.animations.add()
    anim.name = "Kinds"
    blk = anim.blocks.add()
    blk.kind, blk.joint, blk.start, blk.duration = "JOINT", "Luff", 0.0, 1.0
    blk.use_from, blk.to_angle = True, 0.2
    animation.bake(sc, anim)
    return anim


def test_hoses_play_in_the_client_view(folder):
    sc = load(folder, HOSES_A)
    a = hose_with_band(sc)
    _build(sc, a)
    workspaces.switch(sc, "Client view")
    try:
        assert workspaces.locked(sc)
        sc.frame_set(sc.frame_start)
        first = world_points(a.part, evaluated(a.part)).copy()
        sc.frame_set(sc.frame_end)
        last = world_points(a.part, evaluated(a.part))
        assert len(first) == len(last) and np.abs(first - last).max() > 0.01       # it follows the motion
        assert flex.status(sc, a)[1] == "OK"
        assert cable_looks.LEN_ATTR in evaluated(a.part).attributes                 # the look's numbers are there
    finally:
        workspaces.switch(sc, "All functions")


def test_queue_render_in_the_client_view_shows_the_band(folder, tmp_path):
    sc = load(folder, HOSES_A)
    a = hose_with_band(sc)
    pts, nor, on, middle, s, length = band_points(a)
    end = pts[on & (s < 0.5 * length)].mean(axis=0)
    cam = look_camera(sc, end, end + np.array([0.0, -0.35, 0.18]))
    cam.data.lens = 50
    sc.fresing.out_resolution = "preview"
    sc.fresing.quality = "draft"
    sc.fresing.use_gpu = False
    states.save_shot(sc, "Band")
    workspaces.switch(sc, "Client view")
    try:
        from fresing_render.blender import lock
        assert lock.allowed("fresing.queue_add") and lock.allowed("fresing.queue_start")
        queue.add_job(sc, "STILL", shot="Band")
        sc.fresing.queue[0].quality = "draft"
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "q.blend"))
        sc = bpy.context.scene
        qdir = queue.start(bpy.context)
        t0 = time.time()
        while queue.is_running(sc) and time.time() - t0 < 400:
            time.sleep(1.0)
        queue.sync(sc)
        job = sc.fresing.queue[0]
        assert job.status == "DONE", (job.message, queue.log_tail(qdir, 30))
        img = bpy.data.images.load(job.output)
        w, h = img.size
        px = np.array(img.pixels[:]).reshape(h, w, 4)[::-1, :, :3]
        a = next(it for it in sc.fresing.flex if it.kind == "HOSE")
        cam = sc.camera
        pts, nor, on, middle, s, length = band_points(a)
        near = s < 0.5 * length
        seen_band = facing(pts, nor, cam, on & near)
        seen_rubber = facing(pts, nor, cam, ~on & near & (s > 3.0 * list(a.part[cable_looks.BAND_PROP])[3]) &
                             (s < 6.0 * list(a.part[cable_looks.BAND_PROP])[3]))
        assert seen_band.sum() > 5 and seen_rubber.sum() > 5
        red_band = redness(px, pixels_of(sc, cam, pts[seen_band], w, h))
        red_rubber = redness(px, pixels_of(sc, cam, pts[seen_rubber], w, h))
        assert red_band > 0.08 and red_band > red_rubber + 0.06, (red_band, red_rubber)
    finally:
        workspaces.switch(bpy.context.scene, "All functions")


def test_web_export_draws_no_power_stripes_on_hose_kinds(folder, tmp_path):
    sc = load(folder, HOSES_A)
    flex.set_up_test_hoses(sc)
    hoses = [it for it in sc.fresing.flex if it.kind == "HOSE"]
    for it, kid in zip(hoses, ("HYDRAULIC", "BRAIDED", "SLEEVE")):
        it.hose_kind = kid
    bpy.context.view_layer.update()
    for it in hoses[:3]:
        assert web3d_drawn.hose_pattern(it.part.material_slots[0].material, it.part)
        assert web3d_drawn.look_of(it.part) is None, it.hose_kind              # before 0376: a POWER look
    out = web3d.export(sc, str(tmp_path / "hoses.glb"), size=256, hide_names=False, page=False)
    doc, _bin = W.read_glb(open(out["path"], "rb").read())
    looks = [nd.get("extras", {}).get("fr_tube", {}).get("look") for nd in doc.get("nodes", [])]
    assert not [lk for lk in looks if lk], looks
    # a cable with a real cable look still gets it
    sc = load(folder, PATHS_A)
    paths.set_up_test_model(sc)
    cab = sc.fresing.cables[0]
    cab.cable_kind = "OFFSHORE"
    bpy.context.view_layer.update()
    got = web3d_drawn.look_of(cab.part)
    assert got is not None and got.get("kind") == "POWER"


# ---- B: cables inside open chains ------------------------------------------------------------------------------

def drawn_chain(folder):
    sc = load(folder, CHAINS)
    flex.set_up_test_chains(sc)
    cad = next(it for it in sc.fresing.flex if it.name == "CHAIN X.ASM")
    flex.remove(sc, flex.index_of(sc, cad))
    rows = [o for o in build.iter_parts(sc) if build.logical_parent(o) == named(sc, "CHAIN X.ASM")]
    logic.exclude(rows, True)
    a = click(sc, (-0.07, -1, 0.661), (0, 1, 0))
    b = click(sc, (-0.01, -1, 0.83), (0, 1, 0))
    logic.exclude(rows, False)
    ch, _notes = flex.draw_chain(sc, a, b, replace=rows[0])
    return sc, ch


def fill_faces(ch):
    me = evaluated(ch.part)
    mi = np.empty(len(me.polygons), int)
    me.polygons.foreach_get("material_index", mi)
    verts = sorted({v for p in me.polygons if p.material_index == 1 for v in p.vertices})
    return me, int((mi == 1).sum()), world_points(ch.part, me)[np.array(verts, int)] if verts else np.zeros((0, 3))


def test_cables_inside_open_chains(folder):
    sc, ch = drawn_chain(folder)
    assert ch.fill_cables                                                  # on for a new chain
    for kid in ("OPEN", "HALF", "STEEL", "CLOSED"):
        ch.chain_kind = kid
        f = flex.fill_of(ch)
        _me, faces, pts = fill_faces(ch)
        if kid == "CLOSED":
            assert faces == 0 and f.cols == 0
            continue
        assert faces > 0 and f.cols >= 1, kid
        assert ch.part.material_slots[1].material.name == "FR " + flex.FILL_GROUP
        for x in (-0.375, 0.375):                                           # they roll with the chain
            joints.set_value(joints.find(sc, "X"), x)
            bpy.context.view_layer.update()
            flex.refresh(sc)
            _me, faces, pts = fill_faces(ch)
            pins = flex.pins_now(sc, ch)
            # every cable point lies inside the chain: within the opening across it, and near the chain's line
            # every cable point lies inside the chain: within the opening across it (measured at the nearest
            # link: z = the link's pin axis, from the shapes mesh) and near the line of the links' middles
            k = np.argmin(np.linalg.norm(pts[:, None] - pins[None, :-1], axis=2), axis=1)
            co, fx, fz = flex._arrays(sc, *flex._layout_of(flex._shapes(sc))[:2])
            frame0 = int(sc.frame_current - flex._layout_of(flex._shapes(sc))[2]) if co.shape[0] > 1 else 0
            Z = fz[max(0, min(frame0, co.shape[0] - 1)), int(ch.offset):int(ch.offset) + int(ch.points)]
            across = np.einsum("ij,ij->i", pts - pins[k], Z[k])
            assert np.abs(across).max() <= f.half_z + 0.5 * f.size * 0.1 + 1e-4, (kid, x, np.abs(across).max())
            flat = pts - across[:, None] * Z[k]                              # onto the chain's middle plane
            a0, seg = pins[:-1], np.diff(pins, axis=0)
            tt = np.clip(np.einsum("pij,ij->pi", flat[:, None] - a0[None], seg) / (seg * seg).sum(axis=1), 0.0, 1.0)
            off = np.linalg.norm(flat[:, None] - (a0[None] + tt[..., None] * seg[None]), axis=2).min(axis=1)
            sag = 0.1 * float(ch.pitch)                                         # the smooth line beside the chords
            assert off.max() <= 0.5 * float(ch.height) + sag, (kid, x, off.max())
            ends = [np.linalg.norm(pts - pins[0], axis=1).min(), np.linalg.norm(pts - pins[-1], axis=1).min()]
            assert max(ends) <= 0.5 * float(ch.width), (kid, x, ends)    # from the fixed pin to the moving one
    ch.chain_kind = "OPEN"
    ch.fill_cables = False
    assert fill_faces(ch)[1] == 0 and ch.part.material_slots[1].material is None
    ch.fill_cables = True
    assert fill_faces(ch)[1] > 0


def test_an_older_chain_keeps_its_look(folder):
    sc, ch = drawn_chain(folder)
    ch.fill_cables = False                         # as an item of an older project (the setting's default)
    item = sc.fresing.flex.add()
    assert item.fill_cables is False and item.id_band == "NONE"
    sc.fresing.flex.remove(len(sc.fresing.flex) - 1)
    assert fill_faces(ch)[1] == 0


# ---- D: a CAD wire rope's Ø and the bend warning -----------------------------------------------------------------

def test_cad_rope_keeps_its_diameter_and_the_warning_says_which(folder):
    sc = load(folder, PATHS_A)
    paths.set_up_test_model(sc)
    cab = sc.fresing.cables[0]
    cad_d = float(cab.cad_diameter)
    assert K.keeps_cad_diameter("ROPE", cad_d), cad_d
    cab.cable_kind = "ROPE"
    assert cab.size_id == K.CAD_SIZE and cab.size == K.CAD_SIZE
    assert cab.diameter == pytest.approx(cad_d, abs=1e-6) and cab.mbr == pytest.approx(10.0 * cad_d, abs=1e-6)
    assert "as in the CAD file" in kinds.summary(cab)
    wheels = [c for c in cab.contacts if c.kind in ("SHEAVE", "ROLLER", "CHUTE")]
    own = [c for c in wheels if c.wrap_cad > 1e-6]
    assert own, "the test rope wraps sheaves in the CAD pose"
    # a standard size far too thick for these sheaves: the model's own sheaves are not judged by the table's rule
    cab.size = "R64"
    assert cab.size_id == "R64"
    assert all(not on for on, c in zip(kinds.mbr_checked(cab, wheels), wheels) if c.wrap_cad > 1e-6)
    assert "smallest bend" not in cab.problem, cab.problem
    # a smallest bend typed by hand is the user's own number: checked everywhere, and the warning says which
    cab.mbr = 0.5
    assert cab.size_id == ""
    paths.changed(sc, cab)
    assert "bends tighter than its smallest bend" in cab.problem and "D/d" in cab.problem, cab.problem
    assert "Ø 64.0 mm rope" in cab.problem
    # the size drop-down offers the measured size again
    cab.size = K.CAD_SIZE
    assert cab.diameter == pytest.approx(cad_d, abs=1e-6) and cab.size_id == K.CAD_SIZE
    # a number typed: Custom
    cab.diameter = cad_d + 0.001
    assert cab.size_id == ""


def test_a_drawn_or_kindless_cable_still_checks_every_sheave():
    class C:
        def __init__(self, w):
            self.wrap_cad = w

    class Item:
        drawn, size_id, cable_kind = False, "R20", "ROPE"
        diameter, mbr = 0.02, 0.2
    wheels = [C(1.0), C(-1.0), C(0.0)]
    assert kinds.mbr_checked(Item, wheels) == [False, True, True]
    Item.drawn = True
    assert kinds.mbr_checked(Item, wheels) == [True, True, True]
    Item.drawn, Item.size_id = False, ""
    assert kinds.mbr_checked(Item, wheels) == [True, True, True]
    Item.size_id, Item.cable_kind = "R20", "NONE"
    assert kinds.mbr_checked(Item, wheels) == [True, True, True]
    Item.cable_kind = "ROPE"
    words = kinds.mbr_words(Item, "Sheave 1", 0.15, lambda m: f"{m * 1000.0:.0f} mm")
    assert words.startswith("bends tighter than its smallest bend (MBR 200 mm) at 'Sheave 1': 150 mm")
    assert "Ø 20.0 mm rope, sheave D/d 15.0" in words


# ---- E: a chain of CAD links -------------------------------------------------------------------------------------

def test_cad_links_show_what_they_are(folder):
    from fresing_render.blender import ui_flex
    sc = load(folder, CHAINS)
    flex.set_up_test_chains(sc)
    cad = next(it for it in sc.fresing.flex if it.name == "CHAIN X.ASM")
    assert not cad.made_links and not kinds.can_size(cad)
    got = flex.cad_link_size(cad)
    assert got is not None
    assert got["pitch"] == pytest.approx(cad.pitch) and got["radius"] == pytest.approx(cad.radius)
    # the test chain's links: 60 mm across, 20 mm high (tools/make_test_flex.py)
    assert got["width"] == pytest.approx(0.060, abs=0.0005) and got["height"] == pytest.approx(0.020, abs=0.0005)
    assert got["nearest"] == K.nearest_size("OPEN", width=got["width"]).label
    lines = ui_flex.cad_links_text(cad)
    assert lines[0] == "Read from its links: link 40 mm, 60 x 20 mm (width x height), bend 80 mm"
    assert lines[1].startswith("Nearest standard size: Chain ") and "keep their own shape" in lines[1]
    # the links keep their own shape: nothing of the chain's numbers changed
    assert not cad.made_links and cad.chain_kind == "NONE"


def test_a_hose_named_hydraulic_shows_a_hint_for_the_band(folder):
    """Hunt 10 F12 (task 0426): the ID band row needs Kind Hydraulic; a CAD hose named like one says so."""
    sc = load(folder, HOSES_A)
    flex.set_up_test_hoses(sc)
    a = next(it for it in sc.fresing.flex if it.kind == "HOSE" and "HYDRAULIC" in it.name.upper())
    a.hose_kind = "NONE"
    assert kinds.band_hint(a) and "Hydraulic" in kinds.band_hint(a)
    a.hose_kind = "HYDRAULIC"
    assert kinds.has_band(a) and kinds.band_hint(a) == ""
    a.hose_kind = "PNEUMATIC"
    assert kinds.band_hint(a) == ""

def test_the_nearest_chain_size_reads_width_by_height():
    sz = K.nearest_size("OPEN", width=0.066)
    assert sz.id == "C25x50" and sz.label == "Chain 50 x 25"
