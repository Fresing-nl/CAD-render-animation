"""Task 0532c: a tensioner GRIPS the one cable – independent tests, written from the brief
(tasks/0532c-cable-grip.md: "Do" 5, "Done when", Design) and tasks/0532c_prep/DESIGN.md by an agent that did not write
the code.

Everything that can be is measured here, not read from the app's own numbers: the pads' faces from the track parts'
**evaluated meshes** (what Blender draws: the tracks move their parts by Geometry Nodes), the cable's middle line from
``paths.shape_now`` (the drawn shape), compared with the line half a diameter above the standing (bottom) track's pad
faces, through the whole length where both rows of pads stand on their straight runs.

Models: tests/data/test_lay.step (tools/make_test_lay.py; its tensioners drawn 100 mm open, task 0532c) and
tests/data/test_tracks.step (tools/make_test_tracks.py; a tensioner with a lift and a tilt joint).
"""

import json
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
pytest.importorskip("OCP")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import fresing_render  # noqa: E402
import make_test_lay as LAY  # noqa: E402
from fresing_render.blender import animation, build, flex, grips, joints, paths, paths_sea, tracks  # noqa: E402

LAY_STEP = os.path.join(HERE, "data", "test_lay.step")
TRACKS_STEP = os.path.join(HERE, "data", "test_tracks.step")
MM = 0.001
TOL = 0.1 * MM                      # brief: gap = Ø ± 0.1 mm, the cable on the grip line within 0.1 mm
PAD_T = 40.0 * 2 * MM               # a pad's thickness on the lay line (make_test_tracks 20..60, x 2)
LAY_PAIRS = (("Tensioner 1 bottom track", "Tensioner 1 top track"),
             ("Tensioner 2 bottom track", "Tensioner 2 top track"))


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def load(folder, step):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    update()
    return sc


def lay_line(folder):
    sc = load(folder, LAY_STEP)
    made = paths.set_up_lay_line(sc, sea=True, tracks=True)
    update()
    return sc, made


# ---------------------------------------------------------------------------------------------------------------------
# measuring what is drawn
# ---------------------------------------------------------------------------------------------------------------------

def _verts(ob, dg) -> np.ndarray:
    e = ob.evaluated_get(dg)
    me = e.to_mesh()
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    M = np.array(e.matrix_world)
    e.to_mesh_clear()
    return v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def _track(sc, name):
    t = tracks.find(sc, name)
    assert t is not None, f"no track '{name}' ({[x.name for x in sc.fresing.tracks]})"
    return t


def _gripping_pads(sc, track, R, up: bool, thick: float):
    """The vertices (in the frame turned back by ``R``) of the track's pads that stand level on the run whose faces
    point ``up`` (+z of that frame) or down, and the faces' level."""
    dg = bpy.context.evaluated_depsgraph_get()
    pads = [o for o in tracks.parts_of(sc, track) if o.get(build.PROP_NAME) == "TRACK PAD"]
    assert pads, f"track '{track.name}' moves no pads"
    level = []
    for o in pads:
        v = _verts(o, dg) @ R                    # (row vectors: v @ R = R^T v)
        if np.ptp(v[:, 2]) < thick + 0.5 * MM:   # a pad lying level (on a run, not turning round a wheel)
            level.append(v)
    assert level, f"track '{track.name}': no pad lies level"
    face = np.array([v[:, 2].max() if up else v[:, 2].min() for v in level])
    best = face.max() if up else face.min()
    on = [v for v, f in zip(level, face) if abs(f - best) < 5 * MM]
    faces = np.array([v[:, 2].max() if up else v[:, 2].min() for v in on])
    return on, faces


def grip_measure(sc, bottom, top, R=np.eye(3), thick=PAD_T) -> dict:
    """The two rows of pads facing each other: the bottom face's level ``lo``, the top face's ``hi``, the gap, the run
    ``x0 … x1`` where both rows stand on their straight runs, and the pads' middle ``y`` – in the frame turned back
    by ``R`` (world when R is the identity)."""
    b, bf = _gripping_pads(sc, _track(sc, bottom), R, True, thick)
    t, tf = _gripping_pads(sc, _track(sc, top), R, False, thick)
    assert np.ptp(bf) < 0.02 * MM and np.ptp(tf) < 0.02 * MM, ("pads of one run at different levels", bf, tf)
    bx = (min(v[:, 0].min() for v in b), max(v[:, 0].max() for v in b))
    tx = (min(v[:, 0].min() for v in t), max(v[:, 0].max() for v in t))
    x0, x1 = max(bx[0], tx[0]), min(bx[1], tx[1])
    assert x1 - x0 > 0.3, ("the rows of pads hardly overlap", bx, tx)
    y = float(np.mean([v[:, 1].mean() for v in b + t]))
    lo, hi = float(bf.mean()), float(tf.mean())
    return {"lo": lo, "hi": hi, "gap": hi - lo, "x0": x0, "x1": x1, "y": y}


def cable_off(sc, item, g: dict, diameter: float, R=np.eye(3)) -> float:
    """The largest distance (m) of the drawn cable's middle line from the grip line (half a Ø above the bottom pads,
    on the pads' middle) along the whole run x0 … x1 where both rows of pads grip."""
    pts = paths.shape_now(sc, item) @ R
    assert len(pts) > 1 and np.isfinite(pts).all()
    dense = []
    for a, b in zip(pts[:-1], pts[1:]):
        if max(a[0], b[0]) < g["x0"] - 0.01 or min(a[0], b[0]) > g["x1"] + 0.01:
            continue
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / (2 * MM))))
        dense.append(a + (b - a) * np.linspace(0.0, 1.0, n + 1)[:, None])
    assert dense, "the cable does not pass the grip at all"
    d = np.concatenate(dense)
    d = d[(d[:, 0] >= g["x0"]) & (d[:, 0] <= g["x1"])]
    assert len(d) and d[:, 0].min() <= g["x0"] + 3 * MM and d[:, 0].max() >= g["x1"] - 3 * MM, \
        ("the cable does not run the grip's whole length", g, d[:, 0].min(), d[:, 0].max())
    mid = g["lo"] + 0.5 * diameter
    return float(np.hypot(d[:, 1] - g["y"], d[:, 2] - mid).max())


def check_lay_grips(sc, item, diameter, tag=""):
    out = []
    for bottom, top in LAY_PAIRS:
        g = grip_measure(sc, bottom, top)
        off = cable_off(sc, item, g, diameter)
        assert g["gap"] == pytest.approx(diameter, abs=TOL), (tag, bottom, "pads' gap", g["gap"], "Ø", diameter)
        assert off <= TOL, (tag, bottom, "cable off the grip line by", off * 1000, "mm", g)
        out.append((g, off))
    return out


def grip_rows(item):
    return [c for c in item.contacts if c.kind == "GRIP"]


def set_diameter(sc, name, d):
    it = paths.find(sc, name)
    it.diameter = d
    update()
    return paths.find(sc, name)


# ---------------------------------------------------------------------------------------------------------------------
# the lay line with its four tracks (module-scoped: built once, Ø 120 → 100)
# ---------------------------------------------------------------------------------------------------------------------

def test_cad_pose_shows_the_pads_open_before_any_grip(tmp_path):
    """Without its tracks the line's top pads stand 100 mm open over the 120 cable: 220 mm gap (the CAD file).
    (Runs before the module's lay line is made: every load replaces the scene.)"""
    sc = load(tmp_path, LAY_STEP)
    dg = bpy.context.evaluated_depsgraph_get()
    lo = hi = None
    for o in sc.objects:
        if o.get(build.PROP_NAME) != "TRACK PAD":
            continue
        v = _verts(o, dg)
        if np.ptp(v[:, 2]) > PAD_T + 0.5 * MM or not 12.0 < v[:, 0].mean() < 13.6:
            continue
        if 4.3 < v[:, 2].max() < 4.5:
            lo = v[:, 2].max() if lo is None else max(lo, v[:, 2].max())
        if 4.5 < v[:, 2].min() < 4.8:
            hi = v[:, 2].min() if hi is None else min(hi, v[:, 2].min())
    assert lo == pytest.approx(4.44, abs=TOL) and hi == pytest.approx(4.66, abs=TOL), (lo, hi)


@pytest.fixture(scope="module")
def lay(tmp_path_factory):
    return lay_line(tmp_path_factory.mktemp("grips_lay"))


def test_the_test_line_is_drawn_open_100_mm():
    assert LAY.NUMBERS["tensioner_open"] == pytest.approx(100.0)


def test_two_grip_rows_with_their_tracks_and_a_made_squeeze_joint(lay):
    sc, made = lay
    item = paths.find(sc, made["cable"])
    rows = grip_rows(item)
    assert len(rows) == 2, [(c.kind, c.name) for c in item.contacts]
    assert made["grips"] == [c.name for c in rows]
    keys = {tracks.key_of(t): t.name for t in sc.fresing.tracks}
    for c, (bottom, top) in zip(rows, LAY_PAIRS):
        assert c.grips
        named = {keys.get(k) for k in c.tracks.split("\n") if k}
        assert named == {bottom, top}, (c.name, c.tracks, keys)
        assert c.squeeze_made, c.name
        sq = c.squeeze.split("\n")[0].split("|")[0]
        assert joints.find(sc, sq) is not None, (c.name, c.squeeze)
        assert c.gap_cad == pytest.approx(0.22, abs=TOL)              # 120 + 100 mm open
    # in the order along the cable: tensioner 1 (nearer the carousel) before tensioner 2
    kinds = [c.kind for c in item.contacts]
    assert kinds.index("GRIP") < len(kinds) - 1
    # owner's answer 4: each grip has a roller of its own tensioner before and after it in the route
    for c in rows:
        i = list(item.contacts).index(c)
        assert item.contacts[i - 1].name == "CABLE ROLLER" and item.contacts[i + 1].name == "CABLE ROLLER", \
            [x.name for x in item.contacts]
    # the kind enum: GRIP is item number 4 (saved projects store the number)
    enum = rows[0].bl_rna.properties["kind"].enum_items
    assert enum["GRIP"].value == 4 and enum[len(enum) - 1].identifier == "GRIP"


def test_the_grips_length_is_the_whole_straight_run_of_pads(lay):
    """DESIGN.md 1 / 5: the grip runs "from the entry to the exit of the overlap of the two rows of pad faces". On the
    lay line both rows stand level from x 12.21 to 13.39 (tensioner 1) – six links of 200 mm between the sprockets'
    tops at 12.2 and 13.4 – so the grip is ~1.18 m long and the cable is held over all of it."""
    sc, made = lay
    item = paths.find(sc, made["cable"])
    for c, pair in zip(grip_rows(item), LAY_PAIRS):
        g = grip_measure(sc, *pair)
        assert c.length == pytest.approx(g["x1"] - g["x0"], abs=0.025), (c.name, c.length, g)


def test_study_numbers_at_120_and_the_tension_steps(lay):
    sc, made = lay
    item = paths.find(sc, made["cable"])
    assert item.diameter == pytest.approx(0.12, abs=1e-6)
    n = paths_sea.numbers(sc, item)
    assert n["layback"] == pytest.approx(30.0, abs=0.05), n
    assert n["top"] == pytest.approx(6.46, abs=0.005), n               # task 0693: the 2.99 m above the water dry
    assert n["bottom"] == pytest.approx(3.04, abs=0.005), n
    assert item.back_tension == pytest.approx(2.0)                   # the default (owner's answer 2)
    got = grips.tensions(sc, item)
    assert [g[0] for g in got] == [c.name for c in grip_rows(item)]
    # task 0532d: the pulls of the stations along the cable – with the height term (the grips stand 1.5 m over the
    # hang-off: the last grip's sea side is the pull at the chute's top, not the top tension at the hang-off)
    from fresing_render.blender import lay_stations
    v = lay_stations.values(sc, item)
    c0 = got[0][1]                      # the back tension + the cable's weight over the rise from the carousel
    assert 2.0 < c0 < 2.0 + 1.0, c0
    step = (v["chute"] - c0) / 2
    for i, (_name, carousel, sea, held) in enumerate(got):
        assert carousel == pytest.approx(c0 + i * step, abs=1e-3)
        assert sea == pytest.approx(c0 + (i + 1) * step, abs=1e-3)
        assert held == pytest.approx(step, abs=1e-3)
    assert got[-1][2] == pytest.approx(v["chute"], abs=1e-3) and got[-1][2] > n["top"]
    # a different back tension changes the steps, not the hang
    item.back_tension = 3.0
    got3 = grips.tensions(sc, item)
    rise = c0 - 2.0                     # the same rise from the carousel, read at once (no new solve)
    assert got3[0][1] == pytest.approx(3.0 + rise, abs=1e-3) and got3[-1][2] == pytest.approx(v["chute"], abs=1e-3)
    assert got3[0][3] == pytest.approx((v["chute"] - 3.0 - rise) / 2, abs=1e-3)
    item.back_tension = 2.0


def test_at_120_the_pads_touch_and_the_cable_is_on_the_grip_line_live(lay):
    sc, made = lay
    item = paths.find(sc, made["cable"])
    got = check_lay_grips(sc, item, 0.12, "live Ø 120")
    for g, _off in got:
        assert g["lo"] == pytest.approx(4.44, abs=TOL)               # the standing (bottom) pads never move


def _build_and_check(sc, made, diameter, tag):
    r = animation.bake(sc, sc.fresing.animations[made["animation"]])
    assert r.get("frames", 0) > 200, r
    item = paths.find(sc, made["cable"])
    worst = 0.0
    frames = list(range(sc.frame_start, sc.frame_end + 1, 10))
    if frames[-1] != sc.frame_end:
        frames.append(sc.frame_end)
    for f in frames:
        sc.frame_set(f)
        for g, off in check_lay_grips(sc, item, diameter, f"{tag} frame {f}"):
            worst = max(worst, off)
    return r, worst


def test_build_at_120_keeps_the_cable_on_the_grip_line_at_every_10th_frame(lay):
    sc, made = lay
    _r, worst = _build_and_check(sc, made, 0.12, "Build Ø 120")
    assert worst <= TOL


def test_diameter_changed_after_a_build_closes_the_pads_on_the_new_one(lay):
    """Brief Do 5 / DESIGN risk 6: Build, change Ø, clear the keys, Build again → the pads touch the new Ø."""
    sc, made = lay
    sc.frame_set(sc.frame_start)
    set_diameter(sc, made["cable"], 0.10)
    animation.clear_keys(sc)
    update()
    sc.frame_set(sc.frame_start)
    item = paths.find(sc, made["cable"])
    got = check_lay_grips(sc, item, 0.10, "live Ø 100 (keys cleared)")
    for g, _off in got:
        assert g["lo"] == pytest.approx(4.44, abs=TOL) and g["hi"] == pytest.approx(4.54, abs=TOL)
    _r, worst = _build_and_check(sc, made, 0.10, "Build Ø 100")
    assert worst <= TOL
    # DESIGN.md's table: Ø 100 with grips – 29.96 m layback
    sc.frame_set(sc.frame_start)
    n = paths_sea.numbers(sc, paths.find(sc, made["cable"]))
    assert n["layback"] == pytest.approx(29.96, abs=0.03), n


def test_back_to_120_the_pads_open_again(lay):
    sc, made = lay
    animation.clear_keys(sc)
    update()
    sc.frame_set(sc.frame_start)
    item = set_diameter(sc, made["cable"], 0.12)
    check_lay_grips(sc, item, 0.12, "live Ø 120 again")
    n = paths_sea.numbers(sc, item)
    assert n["layback"] == pytest.approx(30.0, abs=0.05) and n["top"] == pytest.approx(6.46, abs=0.005), n


def test_grips_the_cable_off_frees_the_cable_and_on_holds_it_again(lay):
    """"Grips the cable" off: the tracks only run with the cable, the cable is drawn as if the tensioner were not
    there. With the tensioner rollers still in the route the cable still passes at 4500 – so the pads must stay
    where they are, and turning it on again puts everything back."""
    sc, made = lay
    item = paths.find(sc, made["cable"])
    c = grip_rows(item)[0]
    c.grips = False
    update()
    item = paths.find(sc, made["cable"])
    assert not grip_rows(item)[0].grips
    assert len(grips.tensions(sc, item)) == 1                        # only the grip still on is counted
    pts = paths.shape_now(sc, item)
    assert len(pts) and np.isfinite(pts).all()
    grip_rows(item)[0].grips = True
    update()
    item = paths.find(sc, made["cable"])
    check_lay_grips(sc, item, 0.12, "grips on again")
    assert len(grips.tensions(sc, item)) == 2


def test_a_grip_row_removed_stays_off_and_its_made_squeeze_goes(lay):
    """The user takes the GRIP row off the list: its made squeeze joint goes, and a new reading of the cable (a Ø
    change) does not bring it back."""
    sc, made = lay
    item = paths.find(sc, made["cable"])
    i = next(k for k, c in enumerate(item.contacts) if c.kind == "GRIP" and c.name == "Tensioner 2")
    sq = item.contacts[i].squeeze.split("\n")[0].split("|")[0]
    assert joints.find(sc, sq) is not None
    paths.remove_contact(sc, item, i)
    update()
    item = paths.find(sc, made["cable"])
    assert [c.name for c in grip_rows(item)] == ["Tensioner 1"]
    assert joints.find(sc, sq) is None, sq
    item = set_diameter(sc, made["cable"], 0.11)
    assert [c.name for c in grip_rows(item)] == ["Tensioner 1"], [(c.kind, c.name) for c in item.contacts]
    g = grip_measure(sc, *LAY_PAIRS[0])
    assert g["gap"] == pytest.approx(0.11, abs=TOL)
    assert len(grips.tensions(sc, item)) == 1


def test_removing_the_cable_takes_the_made_squeeze_joints(lay):
    sc, made = lay
    item = paths.find(sc, made["cable"])
    made_sq = [c.squeeze.split("\n")[0].split("|")[0] for c in grip_rows(item) if c.squeeze_made]
    assert made_sq and all(joints.find(sc, n) is not None for n in made_sq)
    paths.remove(sc, next(k for k, it in enumerate(paths.items(sc)) if it.name == made["cable"]))
    update()
    assert paths.find(sc, made["cable"]) is None
    assert [n for n in made_sq if joints.find(sc, n) is not None] == []


# ---------------------------------------------------------------------------------------------------------------------
# the tensioner's own rollers taken out of the route
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def no_rollers(tmp_path_factory):
    sc, made = lay_line(tmp_path_factory.mktemp("grips_norollers"))
    item = paths.find(sc, made["cable"])
    item.diameter = 0.10
    update()
    while True:
        item = paths.find(sc, made["cable"])
        idx = [i for i, c in enumerate(item.contacts) if c.name == "CABLE ROLLER"]
        if not idx:
            break
        paths.remove_contact(sc, item, idx[0])
        update()
    return sc, made


def test_without_its_rollers_the_cable_still_lies_on_the_pads(no_rollers):
    sc, made = no_rollers
    item = paths.find(sc, made["cable"])
    names = [c.name for c in item.contacts]
    assert "CABLE ROLLER" not in names, names                      # a roller the user removed stays off
    assert len(grip_rows(item)) == 2, names
    check_lay_grips(sc, item, 0.10, "rollers removed")


def test_without_its_inlet_roller_the_kink_is_named(no_rollers):
    sc, made = no_rollers
    item = paths.find(sc, made["cable"])
    text = item.problem
    assert "bends" in text and "into 'Tensioner 1' at its first pads" in text \
        and "inlet roller is not in the route" in text, text
    deg = float(text.split("bends ")[1].split("°")[0])
    assert deg == pytest.approx(16.9, abs=1.5), text                 # DESIGN.md: 16.9° on the test line


def test_without_rollers_a_build_keeps_the_cable_on_the_pads(no_rollers):
    sc, made = no_rollers
    r = animation.bake(sc, sc.fresing.animations[made["animation"]])
    item = paths.find(sc, made["cable"])
    for f in (sc.frame_start, (sc.frame_start + sc.frame_end) // 2, sc.frame_end):
        sc.frame_set(f)
        check_lay_grips(sc, item, 0.10, f"rollers removed, Build frame {f}")
    animation.clear_keys(sc)
    assert r.get("frames", 0) > 200


def test_without_rollers_grips_off_the_cable_is_no_longer_held(no_rollers):
    """"Grips the cable" off (both): the cable is drawn as if the tensioners were not there – with their rollers out
    of the route it runs well under the pads (DESIGN.md: 0.56–1.0 m); on again: back on the grip line."""
    sc, made = no_rollers
    item = paths.find(sc, made["cable"])
    for c in grip_rows(item):
        c.grips = False
    update()
    item = paths.find(sc, made["cable"])
    offs = [cable_off(sc, item, grip_measure(sc, *pair), 0.10) for pair in LAY_PAIRS]
    assert max(offs) > 0.1, ("with the grips off the cable still lies on the pads", offs)
    for c in grip_rows(paths.find(sc, made["cable"])):
        c.grips = True
    update()
    check_lay_grips(sc, paths.find(sc, made["cable"]), 0.10, "grips on again (no rollers)")


# ---------------------------------------------------------------------------------------------------------------------
# removing a track; a model update
# ---------------------------------------------------------------------------------------------------------------------

def test_removing_a_track_takes_its_grip_and_the_made_squeeze_joint(tmp_path):
    sc, made = lay_line(tmp_path)
    item = paths.find(sc, made["cable"])
    rows = grip_rows(item)
    sq = {c.name: c.squeeze.split("\n")[0].split("|")[0] for c in rows}
    assert all(c.squeeze_made for c in rows)
    gone = next(i for i, t in enumerate(sc.fresing.tracks) if t.name == "Tensioner 1 top track")
    tracks.remove(sc, gone)
    update()
    item = paths.find(sc, made["cable"])
    left = [c.name for c in grip_rows(item)]
    assert left == ["Tensioner 2"], left
    assert joints.find(sc, sq["Tensioner 1"]) is None, ("the made squeeze joint stayed", sq)
    assert joints.find(sc, sq["Tensioner 2"]) is not None
    # tensioner 2 still grips
    g = grip_measure(sc, *LAY_PAIRS[1])
    assert g["gap"] == pytest.approx(0.12, abs=TOL)
    assert cable_off(sc, item, g, 0.12) <= TOL
    # the cable still has a path through tensioner 1 (its rollers)
    assert np.isfinite(paths.shape_now(sc, item)).all()


def test_a_model_update_keeps_the_grips(tmp_path):
    sc, made = lay_line(tmp_path)
    item = set_diameter(sc, made["cable"], 0.10)
    before = [(c.name, c.squeeze) for c in grip_rows(item)]
    assert len(before) == 2
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=LAY_STEP, quality="draft", update_root=root.name) == {"FINISHED"}
    update()
    sc = bpy.context.scene
    item = paths.find(sc, made["cable"])
    assert item is not None
    after = [(c.name, c.squeeze) for c in grip_rows(item)]
    assert [a[0] for a in after] == [b[0] for b in before], (before, after, [c.name for c in item.contacts])
    assert all(c.grips for c in grip_rows(item))
    assert [t.name for t in sc.fresing.tracks] == [n for pair in LAY_PAIRS for n in pair]
    assert item.diameter == pytest.approx(0.10)
    check_lay_grips(sc, item, 0.10, "after a model update")
    # no squeeze joint twice
    names = [j.name for j in sc.fresing.joints]
    assert len(names) == len(set(names))
    assert sum(1 for n in names if "squeeze" in n.lower()) == 2, names


# ---------------------------------------------------------------------------------------------------------------------
# three ways, one result: tracks first, then the cable drawn (with its rollers, or clicked on the tracks' pads)
# ---------------------------------------------------------------------------------------------------------------------

def _tracks_first(folder):
    sc = load(folder, LAY_STEP)
    root = next(o for o in sc.objects if o.get(build.PROP_NAME) == "TEST.LAY")
    assert len(paths.lay_tracks(sc, root)) == 4
    update()
    start, wheels = paths.lay_clicks(sc, root)
    return sc, root, start, wheels


EXPECTED_ROUTE = [("SHEAVE", "GUIDE SHEAVE"), ("SHEAVE", "CABLE ROLLER"), ("GRIP", "Tensioner 1"),
                  ("ROLLER", "CABLE ROLLER"), ("ROLLER", "CABLE ROLLER"), ("GRIP", "Tensioner 2"),
                  ("ROLLER", "CABLE ROLLER"), ("ROLLER", "DECK ROLLER"), ("ROLLER", "DECK ROLLER"),
                  ("CHUTE", "STERN CHUTE")]


def test_a_cable_drawn_after_its_tracks_gets_the_same_grips(tmp_path):
    sc, _root, start, wheels = _tracks_first(tmp_path)
    paths.draw_cable(sc, start, wheels, None, name="Lay cable", look="POWER", diameter=0.12, wind=True)
    update()
    item = paths.find(sc, "Lay cable")
    assert [(c.kind, c.name) for c in item.contacts] == EXPECTED_ROUTE
    check_lay_grips(sc, item, 0.12, "drawn after the tracks")


def test_a_click_on_a_tracks_pad_in_draw_cable_route_is_a_grip_station(tmp_path):
    """Brief Do 3 / DESIGN 2.3: a click on a track's part (a pad or a link) in Draw cable route is a station of the
    route – the cable is drawn through the grip, so a cable whose tensioner rollers were not clicked still goes
    through the pads (and owner's answer 4 adds the rollers)."""
    from fresing_render.blender import hover
    from mathutils import Vector
    sc, _root, start, wheels = _tracks_first(tmp_path)
    dg = bpy.context.evaluated_depsgraph_get()
    pads = []
    for x in (12.9, 9.1):                               # the middle of a bottom pad of each tensioner, from above
        ob, _i, loc, _n = hover.cast(sc, dg, Vector((x, 0.0, 4.47)), Vector((0.0, 0.0, -1.0)))
        assert ob is not None and ob.get(build.PROP_NAME) == "TRACK PAD", ob
        pads.append((ob, np.array(loc), False))
    clicks = [wheels[0]] + pads + wheels[5:]            # guide sheave, two pads, deck rollers, chute
    paths.draw_cable(sc, start, clicks, None, name="Lay cable", look="POWER", diameter=0.12, wind=True)
    update()
    item = paths.find(sc, "Lay cable")
    got = [(c.kind, c.name) for c in item.contacts]
    assert not any(n in ("TRACK PAD", "TRACK CHAIN LINK") for _k, n in got), got
    assert [n for k, n in got if k == "GRIP"] == ["Tensioner 1", "Tensioner 2"], got
    assert item.contacts[0].kind != "CHUTE", got                  # the carousel's coil stays the cable's start
    check_lay_grips(sc, item, 0.12, "clicked on the pads")


# ---------------------------------------------------------------------------------------------------------------------
# test_tracks.step: a tensioner with the user's own lift joint, tilting 6°
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def tens(tmp_path_factory):
    sc = load(tmp_path_factory.mktemp("grips_tracks"), TRACKS_STEP)
    out = tracks.set_up_test_model(sc)
    update()
    return sc, out


def _base_rot(sc):
    base = next(o for o in sc.objects if o.get(build.PROP_UID) == "TEST.TRACKS#1/BASE FRAME#1")
    M = np.array(base.matrix_world)[:3, :3]
    return M / np.linalg.norm(M, axis=0, keepdims=True)


def _tilt_R(sc, M0=None):
    """The tensioner's turn now against its level pose (its base frame rides on the tilt); the test model is drawn
    level, so at tilt 0 this is the identity."""
    M = _base_rot(sc)
    return M if M0 is None else M @ M0.T


def test_tracks_model_grip_and_its_user_lift_joint(tens):
    sc, out = tens
    item = paths.find(sc, out["cable"])
    rows = grip_rows(item)
    assert len(rows) == 1, [(c.kind, c.name) for c in item.contacts]
    c = rows[0]
    assert not c.squeeze_made, c.squeeze                           # the user's lift joint closes the pads
    assert c.squeeze.split("\n")[0].split("|")[0] == tracks.TEST_LIFT, c.squeeze
    assert joints.find(sc, tracks.TEST_LIFT) is not None
    keys = {tracks.key_of(t): t.name for t in sc.fresing.tracks}
    assert {keys.get(k) for k in c.tracks.split("\n") if k} == {"Bottom track", "Top track"}


def _check_tracks(sc, out, tag, R=np.eye(3), inner=None):
    """``inner``: look only at x within ±inner of the pads' middle (the tilt test; the whole run has a test of its
    own)."""
    item = paths.find(sc, out["cable"])
    thick = 40.0 * MM
    g = grip_measure(sc, "Bottom track", "Top track", R=R, thick=thick)
    d = float(item.diameter)
    assert g["gap"] == pytest.approx(d, abs=TOL), (tag, g, d)
    if inner is not None:
        m = 0.5 * (g["x0"] + g["x1"])
        g = dict(g, x0=m - inner, x1=m + inner)
    off = cable_off(sc, item, g, d, R=R)
    assert off <= TOL, (tag, "cable off the grip line by", off * 1000, "mm")
    return g


def test_tracks_model_tilted_6_degrees_the_grip_moves_with_it(tens):
    sc, out = tens
    M0 = _base_rot(sc)
    g0 = _check_tracks(sc, out, "level", R=_tilt_R(sc, M0))
    tilt = joints.find(sc, tracks.TEST_TILT)
    joints.set_value(tilt, math.radians(tracks.TEST_TILT_DEG))
    update()
    try:
        R = _tilt_R(sc, M0)
        ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2))))
        assert ang == pytest.approx(6.0, abs=0.01), ang             # (the test's own frame: really tilted)
        g6 = _check_tracks(sc, out, "tilted 6°", R=R)
        assert g6["gap"] == pytest.approx(g0["gap"], abs=TOL)
        # a cable 10 mm thinner than drawn: the pads close on it and the cable lies on the tilted grip line (the
        # middle 0.3 m of the run – the whole run has its own test below)
        d0 = float(paths.find(sc, out["cable"]).diameter)
        set_diameter(sc, out["cable"], d0 - 0.01)
        try:
            _check_tracks(sc, out, "tilted 6°, Ø - 10 mm", R=_tilt_R(sc, M0), inner=0.15)
        finally:
            set_diameter(sc, out["cable"], d0)
    finally:
        joints.set_value(joints.find(sc, tracks.TEST_TILT), 0.0)
        update()


def test_tracks_model_a_smaller_cable_the_users_lift_closes_and_the_whole_run_holds_it(tens):
    sc, out = tens
    item = paths.find(sc, out["cable"])
    d0 = float(item.diameter)
    lift0 = joints.get_value(joints.find(sc, tracks.TEST_LIFT))
    item = set_diameter(sc, out["cable"], d0 - 0.01)
    try:
        lift1 = joints.get_value(joints.find(sc, tracks.TEST_LIFT))
        assert lift1 - lift0 == pytest.approx(-0.01, abs=TOL), (lift0, lift1)   # the top track came down 10 mm
        _check_tracks(sc, out, "Ø - 10 mm")
    finally:
        set_diameter(sc, out["cable"], d0)
    _check_tracks(sc, out, "Ø back")


def test_tracks_model_from_cad_cable_again_keeps_the_grip(tens):
    sc, out = tens
    item = paths.find(sc, out["cable"])
    part = item.part
    before = [(c.name, c.tracks, c.squeeze) for c in grip_rows(item)]
    paths.read_cad(sc, item, part)
    update()
    item = paths.find(sc, out["cable"])
    after = [(c.name, c.tracks, c.squeeze) for c in grip_rows(item)]
    assert after == before, (before, after)
    _check_tracks(sc, out, "read from CAD again")


def test_saved_fields_of_a_grip_are_in_the_fields_list():
    """Brief: the new fields under new names, recorded in tests/data/compat/fields.json."""
    path = os.path.join(HERE, "data", "compat", "fields.json")
    with open(path, encoding="utf-8") as f:
        text = json.dumps(json.load(f))
    for name in ("back_tension", "squeeze_made", "gap_cad"):
        assert name in text, name
