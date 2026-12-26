"""Task 0378: the clash check's small points from 0204 and 0229.

A – a rod's end deep in a long, thin-walled bore (a pendant bar 30 m long whose wall is thinner than its facets' sag:
    the outer facets cut through the bore) was read as inside the bar. Made-up meshes, no file.
B – with coarse frames, parts that slide in each other while their carrier turns (nested telescope sections on a
    luffing boom, a cylinder's barrel and rod) were put millimetres into each other between frames: each body was
    interpolated as a screw of its own in the world. Now each body moves on its carrier (the joint empties above it).
    A small scene here (keyed empties, tubes) and the made crane at 0.25 s and 0.6 s per pose.
C – parts that stand still against each other are one body: a roller held still on the deck it is drawn into, or a
    block drawn into the deck, gave no row. Now they are listed once "in the model itself" (``Check.model_rows``):
    held parts always, the rest when "Overlaps in the model itself" is ticked; touching faces and fasteners never.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import clash  # noqa: E402
from fresing_render.core import clash as core  # noqa: E402

from test_clash_turning import _linear, box, part, prism, roller  # noqa: E402

MM = 1e-3


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _scene(frames: int):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, frames
    return sc


def _built(sc):
    sc.fresing.anim_baked = "Test"
    sc.frame_set(1)
    return sc


# ---------------------------------------------------------------------------
# A: a rod deep in a long, thin-walled, coarsely faceted bore
# ---------------------------------------------------------------------------

def ring_tube(x0: float, x1: float, outer: list, inner: list):
    """A tube along X between two closed rings of (y, z) with the same number of corners (outer, inner), open at both
    ends (the ends are rings)."""
    n = len(outer)
    v = [(x, y, z) for x in (x0, x1) for ring in (outer, inner) for y, z in ring]
    o0, i0, o1, i1 = 0, n, 2 * n, 3 * n
    t = []
    for k in range(n):
        j = (k + 1) % n
        t += [(o0 + k, o0 + j, o1 + j), (o0 + k, o1 + j, o1 + k)]            # outside, facing out
        t += [(i0 + k, i1 + j, i0 + j), (i0 + k, i1 + k, i1 + j)]            # bore, facing the axis
        t += [(o0 + k, i0 + k, o0 + j), (o0 + j, i0 + k, i0 + j)]            # end at x0
        t += [(o1 + k, o1 + j, i1 + k), (o1 + j, i1 + j, i1 + k)]            # end at x1
    return v, t


def thin_bar(length: float, r_out: float, n_out: int, r_in: float, n_in: int, end: float = 0.05):
    """A bar along X with a long closed cavity: the outside an n_out-gon prism, the cavity an n_in-gon prism ``end``
    short of both ends, its faces turned inwards (one mesh, two shells). With a coarse outside and a fine cavity and a
    wall thinner than the outside's sag, the outer facets (r_out·cos(π/n_out)) cut through the cavity – as the
    importer meshed a 1.5 mm pendant bar 89 m long (task 0204)."""
    v, t = prism(roller(r_out, n_out), 0.0, length)          # (``prism`` winds its faces inwards)
    vi, ti = prism(roller(r_in, n_in), end, length - end)
    k = len(v)
    v = list(v) + list(vi)
    t = [(a, c, b) for a, b, c in t] + [(a + k, b + k, c + k) for a, b, c in ti]
    return np.array(v, dtype=float), np.array(t)


def test_a_rod_deep_in_a_thin_coarse_bore_is_not_inside():
    r_rod, r_in, r_out = 88 * MM, 93.5 * MM, 95.0 * MM
    n_out, n_in = 12, 48
    sag = r_out * math.cos(math.pi / n_out)
    assert r_rod < sag < r_in * math.cos(math.pi / n_in)       # the outer facets lie nearer the rod than the bore's
    v, t = thin_bar(30.0, r_out, n_out, r_in, n_in)
    assert core.signed_volume(v, t) > 0                       # every face outwards (of the wall), as CAD meshes are
    bar = clash.Mesh(v, t, oriented=True)                     # (the rays that check it are what this crossing fools)
    rv, rt = prism(roller(r_rod, 32), 0.0, 10.0)
    rod = clash.Mesh(np.array(rv, dtype=float), np.array(rt))
    rel = np.eye(4)
    for x in (5.0, 12.0, 19.0):                          # the rod 5 … 29 m into the bar
        rel[:3, 3] = (x, 0.0, 0.0)
        d, _g = clash.narrow(bar, rod, rel)
        assert d == 0.0, (x, d)
    # a control: the rod pushed 20 mm sideways goes through the wall
    rel[:3, 3] = (12.0, 0.0, 20 * MM)
    d, _g = clash.narrow(bar, rod, rel)
    assert d > 5 * MM, d


# ---------------------------------------------------------------------------
# B: nested sections sliding out of each other while their boom luffs, coarse frames
# ---------------------------------------------------------------------------

def tube_box(x0, x1, half_out, half_in):
    """A square tube along X, open at both ends."""
    sq = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    return ring_tube(x0, x1, [(half_out * y, half_out * z) for y, z in sq], [(half_in * y, half_in * z) for y, z in sq])


def telescope(frames: int):
    """A boom (base section) luffing 0 → 70° on a pin while two nested sections slide 2 m out each, in ``frames``
    frames (keys at the first and last only, linear). Clearance between sections 3 mm a side."""
    sc = _scene(frames)
    luff = bpy.data.objects.new("Joint Luff (motion)", None)
    sc.collection.objects.link(luff)
    t2 = bpy.data.objects.new("Joint Telescope (motion)", None)
    sc.collection.objects.link(t2)
    t2.parent = luff
    t3 = bpy.data.objects.new("Joint Telescope 3 (motion)", None)
    sc.collection.objects.link(t3)
    t3.parent = t2
    part(sc, "BASE SECTION", tube_box(0.0, 8.0, 0.30, 0.25), parent=luff)
    part(sc, "SECTION 2", tube_box(0.2, 8.1, 0.247, 0.20), parent=t2)
    part(sc, "SECTION 3", box((0.4, -0.197, -0.197), (8.2, 0.197, 0.197)), parent=t3)
    for ob, path, a, b in ((luff, "rotation_euler", (0, 0, 0), (0, -math.radians(70), 0)),
                           (t2, "location", (0, 0, 0), (2.0, 0, 0)), (t3, "location", (0, 0, 0), (2.0, 0, 0))):
        setattr(ob, path, a)
        ob.keyframe_insert(path, frame=1)
        setattr(ob, path, b)
        ob.keyframe_insert(path, frame=frames)
        _linear(ob)
    return _built(sc)


@pytest.mark.parametrize("frames", [2, 3, 30])
def test_nested_sections_between_coarse_frames_stay_in_each_other(frames):
    run = clash.check(telescope(frames), store=False)
    assert run.rows == [], [core.row_text(r) for r in run.rows]
    assert run.stats["between"] > 0 or frames == 30


def test_nested_sections_a_real_clash_is_still_found():
    sc = telescope(3)
    t3 = sc.objects["Joint Telescope 3 (motion)"]
    t3.location = (2.0, 0.0, 0.006)                             # it also rises 6 mm: 3 mm into the section around it
    t3.keyframe_insert("location", frame=3)
    _linear(t3)
    sc.frame_set(1)
    run = clash.check(sc, store=False)
    assert any({r.a, r.b} == {"SECTION 2", "SECTION 3"} and r.depth > 2.0 * MM for r in run.rows), \
        [core.row_text(r) for r in run.rows]


def test_each_body_moves_on_the_joint_empties_above_it():
    sc = telescope(3)
    run = clash.check(sc, store=False)
    G = len(run.members)
    by = {run.labels[int(m[0])]: g for g, m in enumerate(run.members)}
    movers = run.movers
    # section 3 rides on its slide, which rides on the other slide, which rides on the luff, which rides on the world
    chain, x = [], by["SECTION 3"]
    while x >= 0:
        x = int(run.carrier[x])
        if x >= 0:
            chain.append(movers[x - G])
    assert chain == ["Joint Telescope 3 (motion)", "Joint Telescope (motion)", "Joint Luff (motion)"]
    # half way between frame 1 and 2 section 3 lies on the line of the base section, 1 m further out (exact)
    k = 0
    out: dict = {}
    m3 = run._place_between(k, by["SECTION 3"], 0.5, run.dmat, out) @ run.mats[0, by["SECTION 3"]]
    mb = run._place_between(k, by["BASE SECTION"], 0.5, run.dmat, out) @ run.mats[0, by["BASE SECTION"]]
    rel = np.linalg.inv(mb) @ m3
    assert np.allclose(rel[:3, :3], np.eye(3), atol=1e-6)
    assert np.allclose(rel[:3, 3], (1.0, 0.0, 0.0), atol=1e-6)
    # and the bound of the way between the frames holds that path (sampled)
    reach = run._path_between(k, set(range(G)), run.dmat)
    g = by["SECTION 3"]
    pts = core.corners(run.lo[[by["SECTION 3"]]], run.hi[[by["SECTION 3"]]])[0]
    places = [core.transform(run._place_between(k, g, f, run.dmat, {}) @ run.mats[0, g], pts)
              for f in np.linspace(0, 1, 65)]
    walked = sum(float(np.max(np.linalg.norm(b - a, axis=1))) for a, b in zip(places, places[1:]))
    assert walked <= reach[g] + 1e-9, (walked, reach[g])


@pytest.mark.parametrize("seconds", [0.25, 0.6])
def test_made_crane_coarse_and_fine_frames_give_no_rows(seconds, tmp_path):
    """The made crane (0204's maker, an AT with five sections) through its poses at 0.25 s and at 0.6 s a pose: no
    row, a cylinder's own barrel and rod included (before: 0.25 s gave 16 telescope rows of 2–6 mm and four barrel ×
    rod rows)."""
    pytest.importorskip("OCP")
    import lifting_rig as LR
    from fresing_render.blender import animation, logic
    from fresing_render.lifting_model import make as M
    from fresing_render.lifting_model import params as P
    values = P.of_class("AT-100")
    M.make_crane({"kind": "AT", "name": "RAT", "start": "AT-100", "values": values}, str(tmp_path / "RAT"),
                 picture=False)
    r = LR.Rigged("RAT", folder=str(tmp_path), out=str(tmp_path / "cache"), cls=P.to_class("AT", values, "RAT"))
    logic.exclude(r.m.by_name.get("HOIST ROPE", []))
    a = r.projects.make_animation(r.scene, r.m, LR.pose_tour(r, seconds=seconds))
    animation.bake(r.scene, a)
    run = clash.check(r.scene, store=False)
    assert [core.row_text(x) for x in run.rows] == []


# ---------------------------------------------------------------------------
# C: overlaps in the model itself
# ---------------------------------------------------------------------------

FR = 12


def model_scene():
    """A deck; a roller turning in place, drawn 5 mm into it; a post through a second turning roller; a block standing
    4 mm in the deck; a plate lying on the deck (touching); a bolt 3 mm in the deck; a slider moving clear of all."""
    sc = _scene(FR)
    part(sc, "DECK", box((-1.0, -1.0, -0.1), (2.0, 1.0, 0.0)))
    r = 50 * MM
    for name, x in (("ROLLER A", 0.0), ("ROLLER B", 1.0)):
        rol = part(sc, name, prism(roller(r, 48), -0.1, 0.1))
        rol.location = (x, 0.0, r - (5 * MM if name == "ROLLER A" else -1 * MM))
        rol.keyframe_insert("rotation_euler", frame=1)
        rol.rotation_euler = (4 * math.pi, 0, 0)
        rol.keyframe_insert("rotation_euler", frame=FR)
        _linear(rol)
    part(sc, "POST", box((0.98, -0.3, 0.0), (1.02, 0.3, 0.02)))            # through roller B (1 mm above the deck)
    part(sc, "BLOCK", box((0.5, 0.5, -0.004), (0.7, 0.7, 0.1)))
    part(sc, "PLATE", box((-0.5, 0.5, 0.0), (-0.3, 0.7, 0.01)))
    part(sc, "ISO 4017 M10x30", box((1.5, 0.5, -0.003), (1.51, 0.51, 0.03)))
    sl = part(sc, "SLIDER", box((-0.9, -0.9, 0.3), (-0.7, -0.7, 0.4)))
    sl.keyframe_insert("location", frame=1)
    sl.location = (0.0, 1.5, 0.0)
    sl.keyframe_insert("location", frame=FR)
    _linear(sl)
    return _built(sc)


def _pairs(rows):
    return {frozenset((r.a, r.b)): r.depth for r in rows}


def test_a_held_roller_in_the_deck_and_a_post_through_a_roller_are_listed():
    sc = model_scene()
    run = clash.check(sc, store=False)
    assert run.held >= 2
    assert run.rows == [], [core.row_text(r) for r in run.rows]            # no motion clash
    got = _pairs(run.model_rows)
    assert set(got) == {frozenset(("ROLLER A", "DECK")), frozenset(("ROLLER B", "POST"))}, got
    assert abs(got[frozenset(("ROLLER A", "DECK"))] - 5 * MM) < 0.6 * MM
    assert all(r.kind == "MODEL" and "in the model itself" in core.row_text(r) for r in run.model_rows)


def test_standing_parts_only_when_ticked_never_touching_faces_or_fasteners():
    sc = model_scene()
    sc.fresing.clash.model_overlaps = True
    run = clash.check(sc, store=False)
    got = _pairs(run.model_rows)
    assert frozenset(("BLOCK", "DECK")) in got and abs(got[frozenset(("BLOCK", "DECK"))] - 4 * MM) < 0.6 * MM
    assert frozenset(("PLATE", "DECK")) not in got                           # touching faces
    assert not any("ISO 4017" in r.a or "ISO 4017" in r.b for r in run.model_rows)      # a bolt in its hole
    assert len(got) == 3, got
    # kept with the project in their own count, not as clashes or near misses
    assert clash.save(sc, run)
    c = sc.fresing.clash
    assert (c.clashes, c.near_misses, c.in_model) == (0, 0, 3)
    assert sorted(r.kind for r in c.rows) == ["MODEL"] * 3
    assert clash.state(sc)["model"] == 3 and clash.state(sc)["text"] == "No clashes"
    sc.fresing.clash.model_overlaps = False
    run = clash.check(sc, store=False)
    assert len(run.model_rows) == 2


# ---------------------------------------------------------------------------
# D: model rows grouped by name pair (task 0425)
# ---------------------------------------------------------------------------

def _mrow(a, b, d):
    return core.Row("MODEL", a, b, 1, 1, 1.0, d, [])


def test_model_rows_group_by_name_pair_deepest_first():
    rows = [_mrow("HEB 300:1", "DECK PLATE", 0.008), _mrow("DECK PLATE:2", "HEB 300:4", 0.012),
            _mrow("LUG", "FRAME", 0.020), _mrow("HEB 300:3", "DECK PLATE:1", 0.002), _mrow("POST:1", "POST:2", 0.003)]
    groups = core.model_groups(rows)
    assert [(a, b, len(hs)) for a, b, hs in groups] == [("LUG", "FRAME", 1), ("DECK PLATE", "HEB 300", 3),
                                                       ("POST", "POST", 1)]
    assert [r.depth for r in groups[1][2]] == [0.012, 0.008, 0.002]
    listed = core.grouped_model_rows(rows)
    assert [(r.a, n) for r, n in listed] == [("LUG", 1), ("DECK PLATE:2", 3), ("HEB 300:1", 0), ("HEB 300:3", 0),
                                             ("POST:1", 1)]
    # a cap keeps every group's first row before any group's others
    assert [(r.a, n) for r, n in core.grouped_model_rows(rows, 4)] == [("LUG", 1), ("DECK PLATE:2", 3),
                                                                      ("HEB 300:1", 0), ("POST:1", 1)]
    assert core.group_name("BOLT M8x20:3") == "BOLT M8x20" and core.group_name("A:B") == "A:B"
    # a frame member's length and number, an item code at the end; short names stay as they are
    assert core.group_name("HEB 300 - 8072 (043)") == "HEB 300"
    assert core.group_name("DECK PLATE t8 10203") == "DECK PLATE t8"
    assert core.group_name("HANDRAIL SECTION HR-3000-002") == "HANDRAIL SECTION"
    assert [core.group_name(x) for x in ("HEB 1000", "CRANE HOUSE CH-40", "TRACK LINK L")] == \
        ["HEB 1000", "CRANE HOUSE CH-40", "TRACK LINK L"]


def test_model_rows_are_stored_grouped():
    sc = model_scene()
    for k in range(3):                                   # three more blocks of one name in the deck: one group
        ob = part(sc, "BLOCK", box((-0.9 + 0.3 * k, 0.8, -0.006 - 0.001 * k), (-0.8 + 0.3 * k, 0.9, 0.1)))
        ob[clash.build.PROP_INSTANCE] = f"BLOCK:{k + 2}"
    sc = _built(sc)
    sc.fresing.clash.model_overlaps = True
    run = clash.check(sc, store=False)
    assert clash.save(sc, run)
    c = sc.fresing.clash
    model = [r for r in c.rows if r.kind == "MODEL"]
    assert c.in_model == len(model) == 6
    heads = {frozenset((core.group_name(r.label_a), core.group_name(r.label_b))): r.pairs for r in model if r.pairs}
    assert heads == {frozenset(("BLOCK", "DECK")): 4, frozenset(("ROLLER A", "DECK")): 1,
                     frozenset(("ROLLER B", "POST")): 1}, heads
    i = next(k for k, r in enumerate(model) if r.pairs == 4)
    assert model[i].depth == max(r.depth for r in model if "BLOCK" in (core.group_name(r.label_a),
                                                                       core.group_name(r.label_b)))
    assert [r.pairs for r in model[i + 1:i + 4]] == [0, 0, 0]
    # the list shows one row per group (its deepest pair); "Every pair" shows them all
    from types import SimpleNamespace
    from fresing_render.blender import ui_clash
    stub = SimpleNamespace(model=True, bitflag_filter_item=1 << 30)
    shown = lambda: sum(1 for f in ui_clash._Rows.filter_items(stub, None, c, "rows")[0] if f)  # noqa: E731
    assert shown() == 3
    c.model_every = True
    assert shown() == 6
