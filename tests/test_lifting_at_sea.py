"""Task 0817: a lift on a moving ship.

Crane, hook, slings, load, beam and mats move with the deck exactly once: at every moment each of them stands where it
stands in the same lift on a still sea, moved by the ship's motion – at most 1 mm apart (0735 measured up to 640 mm).
Every way to lift (``lifting_page_scenes``), the whole course from deck to deck and from deck to a quay, vessel motion off and
on, save and open, undo; and one spreader, not two, after a model update."""

from __future__ import annotations

import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lifting_page_scenes as L  # noqa: E402
import test_lifting_rigging as T  # noqa: E402

registered = T.registered
MM = 1e-3
FRAMES = (1, 37, 90, 151)


def mods():
    from fresing_render.blender import lifting as BL, lifting_rig as RG, vessel_motion as VM
    return BL, RG, VM


def update():
    bpy.context.view_layer.update()


def sea_on(sc, background="DECK"):
    _BL, _RG, VM = mods()
    addon_utils.enable("cycles", default_set=True)
    s = sc.fresing
    s.background = background
    s.vessel.heading = "BEAM"
    s.vessel.enabled = True
    VM.sync(sc)
    update()
    assert VM.effective(sc) and VM.rig("pivot") is not None


def ship(sc) -> np.ndarray:
    return np.array(mods()[2].rig("pivot").matrix_world, float)


def things(sc) -> list:
    """Every drawn piece of the cranes, the load, the gear and the mats."""
    from fresing_render.blender import build
    BL = mods()[0]
    return [o for o in sc.objects if o.type == "MESH" and len(o.data.polygons) and not o.hide_viewport
            and (o.get(build.PROP_KIND) == "part" or o in L.gear(sc) or o.get(BL.MAT_TAG))]


def places(obs) -> dict:
    return {o.name: np.array(o.matrix_world, float) for o in obs}


def off(obs, now: dict, want: dict, V) -> tuple:
    """(the largest distance of a corner from where it belongs, the object) – ``want`` moved by the ship ``V``."""
    worst = (0.0, "")
    for o in obs:
        B = np.c_[np.array([list(c) for c in o.bound_box]), np.ones(8)]
        d = float(np.linalg.norm((B @ now[o.name].T - B @ (V @ want[o.name]).T)[:, :3], axis=1).max())
        if d > worst[0]:
            worst = (d, o.name)
    return worst


def mats(sc, crane) -> None:
    from types import SimpleNamespace
    from fresing_render.blender import tour
    tour._crane_mats(SimpleNamespace(scene=sc), crane)
    update()


@pytest.fixture(scope="module")
def step(tmp_path_factory):
    return L.make_step(tmp_path_factory.mktemp("lifting_sea_step"))


# ---------------------------------------------------------------------------------------------------------------------
# every way to lift: the still lift, moved with the ship

@pytest.mark.parametrize("what", list(L.MAKERS))
def test_every_piece_moves_with_the_deck_once(what, step):
    """Red before 0817: the load on one crane got the motion twice, a two-crane beam and the mats none."""
    BL, _RG, VM = mods()
    sc, _ld, slider = L.MAKERS[what](step)
    mats(sc, BL.plan(sc).cranes[0])
    obs = things(sc)
    assert any(o.get(BL.MAT_TAG) for o in obs)
    still = {}
    for p in (0.0, 45.0, 100.0):
        L.set_slider(sc, slider, p)
        still[p] = places(obs)
    L.set_slider(sc, slider, 0.0)
    sea_on(sc)
    most = 0.0
    for p, want in still.items():
        L.set_slider(sc, slider, p)
        for f in FRAMES:
            sc.frame_set(f)
            update()
            V = ship(sc)
            most = max(most, float(np.linalg.norm(V[:3, 3])))
            d, name = off(obs, places(obs), want, V)
            assert d <= MM, f"{name} {d * 1000:.1f} mm off at {p:.0f} %, frame {f}"
    assert most > 0.05                                        # the ship really moves
    # off again: exactly the still sea, nothing left behind
    sc.fresing.vessel.enabled = False
    update()
    for p, want in still.items():
        L.set_slider(sc, slider, p)
        now = places(obs)
        assert all(np.array_equal(now[n], want[n]) for n in want), p
    assert not [c.name for o in sc.objects for c in o.constraints if c.name in VM.CONSTRAINTS]
    assert VM.rig("vessel") is None and VM.rig("still_pivot") is None


def test_a_two_crane_lift_proposed_on_a_leaning_deck_hangs_in_the_same_shackles(step):
    """Task 0813: Propose while the ship leans: every sling and shackle stands on the deck as in the still lift, the pins
    through the spreader's eyes (red before: a shackle over an upright leg turned by the lean's rounding, 62 and 95
    degrees off)."""
    BL, _RG, _VM = mods()
    from fresing_render.blender import lifting_multi as ML, lifting_multi_gear as MG
    from fresing_render.core import lifting_multi as MM_
    sc, _ld, slider = L.two_cranes()
    it = BL.plan(sc).multi_lifts[0]

    def gear() -> dict:
        update()
        return {o.name: np.array(o.matrix_world) for o in MG.objects(it) if o[MG.KEY] in ("shackle", "link", "pin")}
    L.set_slider(sc, slider, 45.0)
    still = gear()
    assert len(still) > 8
    L.set_slider(sc, slider, 0.0)
    sea_on(sc)
    lean = {}
    for f in range(1, 121, 8):
        sc.frame_set(f)
        update()
        lean[f] = float(np.hypot(*ship(sc)[2, :2]))
    sc.frame_set(max(lean, key=lean.get))
    update()
    assert max(lean.values()) > 0.015
    lift = ML.core_lift(sc, it, with_motions=False)
    pr = ML.propose(sc, it, MM_.tandem_poses(lift, lift_by=1.0, travel=(0.0, 1.0), set_down=0.5))
    assert not pr.problems, pr.problems
    L.set_slider(sc, it.master, 45.0)
    now, V = gear(), ship(sc)
    assert set(now) == set(still)
    for n, W in still.items():
        D = np.linalg.inv(V) @ now[n]
        assert np.linalg.norm(D[:3, 3] - W[:3, 3]) < 1e-3, n
        assert np.abs(D[:3, :3] - W[:3, :3]).max() < 0.01, n


# ---------------------------------------------------------------------------------------------------------------------
# the whole course: on deck, hung, lifted, down again

def corners(ld) -> np.ndarray:
    return np.array([np.array(o.matrix_world @ c) for o in ld_parts(ld) for c in map(vec, o.bound_box)])


def vec(c):
    from mathutils import Vector
    return Vector(c)


def ld_parts(ld) -> list:
    from fresing_render.blender import logic
    RG = mods()[1]
    return [o for t in RG.top_objects(ld) for o in [t, *logic.descendants(t)] if o.type == "MESH"]


def on(V, P) -> np.ndarray:
    return P @ V[:3, :3].T + V[:3, 3]


def course(sea: bool, quay=False) -> dict:
    """{moment: (the load's corners, the ship)}: the skid hung from the deck, hoisted, set down – each step pressed at
    another frame. ``quay``: a slab that is no part of the ship comes under it before it goes down."""
    BL, RG, VM = mods()
    sc = T._new()
    c = T._crane(sc)
    ld = T._skid(sc)
    if sea:
        sea_on(sc)
    got = {}

    def note(what):
        for f in FRAMES if sea else (1,):
            sc.frame_set(f)
            update()
            got[what, f] = (corners(ld), ship(sc) if sea else np.eye(4))

    note("on deck")
    with BL.on_still_sea(sc):
        T._above(sc, c, ld)
    sc.frame_set(37)
    update()
    BL.hang(sc, c, ld)
    note("hung")
    from fresing_render.blender import joints
    it = joints.find(sc, BL.prefix(c) + "Hoist")
    joints.set_value(it, joints.get_value(it) + 1.0)
    update()
    note("lifted")
    if quay:
        slab(sc, ld)
    sc.frame_set(90)
    update()
    words = BL.set_down(sc, ld)
    note("down")
    got["words"], got["scene"], got["crane"], got["load"] = words, sc, c, ld
    return got


def slab(sc, ld):
    """A block of the user's own, 0.4 m high, under the load: it does not ride with the ship."""
    P = corners(ld)
    lo, hi = P.min(axis=0) - 3.0, P.max(axis=0) + 3.0
    me = bpy.data.meshes.new("Quay block")
    me.from_pydata([(x, y, z) for z in (0.0, 0.4) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])], [],
                   [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
    sc.collection.objects.link(bpy.data.objects.new("Quay block", me))
    update()


def test_deck_to_deck_at_any_moment_is_the_still_lift():
    """Hung and set down while the ship moves (at frames 37 and 90): every step is the still sea's, moved with the
    ship – what the buttons store does not depend on the moment they are pressed."""
    want = course(False)
    got = course(True)
    for what in ("on deck", "hung", "lifted", "down"):
        for f in FRAMES:
            P, V = got[what, f]
            d = np.linalg.norm(P - on(V, want[what, 1][0]), axis=1).max()
            assert d <= MM, f"{what}, frame {f}: {d * 1000:.1f} mm"
    assert got["words"] == want["words"]
    assert mods()[2].ASHORE not in got["load"].hang


def test_down_on_a_quay_it_stays_on_the_quay():
    """What it stands on does not ride with the ship (a quay beside it): from Set down on the load does not move any more;
    hung again it rides with the crane."""
    BL, _RG, VM = mods()
    want = course(False, quay=True)
    got = course(True, quay=True)
    first = want["down", 1][0]
    for f in FRAMES:
        assert np.linalg.norm(got["down", f][0] - first, axis=1).max() <= MM, f
        P, V = got["hung", f]
        assert np.linalg.norm(P - on(V, want["hung", 1][0]), axis=1).max() <= MM, f
    sc, c, ld = got["scene"], got["crane"], got["load"]
    assert ld.hang[VM.ASHORE] == "STILL"
    BL.hang(sc, c, ld)
    assert VM.ASHORE not in ld.hang
    a = corners(ld)
    V0 = ship(sc)
    sc.frame_set(151)
    update()
    assert np.linalg.norm(corners(ld) - on(ship(sc) @ np.linalg.inv(V0), a), axis=1).max() <= MM


def test_how_the_thing_under_a_load_moves():
    """Bare ground and the ship's own things ride; a marked part stays, or only heaves."""
    from fresing_render.blender import build
    _BL, _RG, VM = mods()
    sc = T._new()
    root = build.model_roots(sc)[0]
    a, b, c = [o for o in root.children][:3]
    VM.add_marks(sc, [a], "STILL")
    VM.add_marks(sc, [b], "LEVEL")
    sea_on(sc)
    assert [VM.surface_mode(sc, o) for o in (None, a, b, c)] == ["", "STILL", "LEVEL", ""]


def test_a_crane_that_goes_and_rigging_taken_off_leave_the_load_on_deck(step):
    BL, RG, VM = mods()
    for how in ("remove", "crane"):
        sc = T._new()
        c = T._crane(sc)
        ld = T._skid(sc)
        rest = corners(ld)
        T._above(sc, c, ld)
        RG.hang(sc, c, ld)
        hung = corners(ld)
        sea_on(sc)
        sc.frame_set(90)
        update()
        if how == "remove":
            RG.remove(sc, ld)
            want = rest
        else:
            BL.remove(sc, c)
            want = hung
        for f in FRAMES:
            sc.frame_set(f)
            update()
            assert np.linalg.norm(corners(ld) - on(ship(sc), want), axis=1).max() <= MM, (how, f)


def test_the_workshop_crane_on_a_deck(tmp_path):
    """The workshop's bridge crane, its hall round it: its Lift and move at sea is the still one, moved."""
    from fresing_render.blender import lead_motions, maker_cranes as MC
    sc = T._new(step=None)
    out = MC.set_up_test(sc, str(tmp_path))
    name = getattr(out["lead_motion"], "name", out["lead_motion"])
    root = MC.roots(sc)[out["crane"]]
    obs = [o for o in root.children_recursive if o.type == "MESH" and len(o.data.polygons)]
    assert obs
    still = {}
    for p in (0.0, 60.0):
        lead_motions.find(sc, name).position = p
        update()
        still[p] = places(obs)
    sea_on(sc)
    for p, want in still.items():
        lead_motions.find(sc, name).position = p
        for f in FRAMES:
            sc.frame_set(f)
            update()
            d, n = off(obs, places(obs), want, ship(sc))
            assert d <= MM, (n, d, p, f)


# ---------------------------------------------------------------------------------------------------------------------
# off and on, Stop, save and open, Ctrl+Z

def _cons(sc) -> dict:
    return {o.name: [c.name for c in o.constraints] for o in sc.objects if len(o.constraints)}


@pytest.mark.parametrize("what", ["wraps_spreader", "two_cranes"])
def test_off_on_stop_save_and_undo_leave_nothing(what, step, tmp_path):
    from fresing_render.blender import animation
    BL, _RG, VM = mods()
    sc, _ld, slider = L.MAKERS[what](step)
    L.set_slider(sc, slider, 45.0)
    before = _cons(sc)
    sc.render.fps = 25                                    # (the film's own: the same moment at frame 37)
    sea_on(sc)
    sc.frame_set(37)
    update()
    obs = things(sc)
    names = [o.name for o in obs]
    at37, cons = places(obs), _cons(sc)
    # off, on
    sc.fresing.vessel.enabled = False
    update()
    assert _cons(sc) == before
    sc.fresing.vessel.enabled = True
    VM.sync(sc)
    update()
    assert _cons(sc) == cons
    assert off(obs, places(obs), at37, np.eye(4))[0] < 1e-5
    # built and stopped
    if what != "two_cranes":
        L_film(sc)
        animation.clear_keys(sc)
        L.set_slider(sc, slider, 45.0)
        sc.frame_set(37)
        update()
        assert _cons(sc) == cons
        assert off(obs, places(obs), at37, np.eye(4))[0] <= MM
    # saved and opened
    path = str(tmp_path / "sea.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    sc.frame_set(37)
    update()
    obs = [bpy.data.objects[n] for n in names]
    assert _cons(sc) == cons
    assert off(obs, places(obs), at37, np.eye(4))[0] <= MM
    # vessel motion switched off, then Ctrl+Z and redo
    bpy.ops.ed.undo_push(message="at sea")
    sc.fresing.vessel.enabled = False
    update()
    bpy.ops.ed.undo_push(message="off")
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    update()
    obs = [bpy.data.objects[n] for n in names]
    assert sc.fresing.vessel.enabled and _cons(sc) == cons
    assert off(obs, places(obs), at37, np.eye(4))[0] <= MM
    bpy.ops.ed.redo()
    sc = bpy.context.scene
    update()
    assert _cons(sc) == before


def L_film(sc):
    from test_web3d_lifting import _film
    _film(sc, mods()[0].plan(sc).cranes[0])


def test_ctrl_z_after_hang_and_set_down_at_sea():
    BL, RG, _VM = mods()
    sc = T._new()
    c = T._crane(sc)
    ld = T._skid(sc)
    T._above(sc, c, ld)
    sea_on(sc)
    sc.frame_set(37)
    update()
    states = [(corners(ld), _cons(sc))]
    bpy.ops.ed.undo_push(message="ready")
    for do in (lambda: BL.hang(sc, c, ld), lambda: BL.set_down(sc, ld)):
        do()
        update()
        states.append((corners(ld), _cons(sc)))
        bpy.ops.ed.undo_push(message="step")
    ed = bpy.ops.ed
    for step_, want in ((ed.undo, states[1]), (ed.undo, states[0]), (ed.redo, states[1]), (ed.redo, states[2])):
        step_()
        sc = bpy.context.scene
        update()
        ld = BL.plan(sc).loads[0]
        assert _cons(sc) == want[1]
        assert np.linalg.norm(corners(ld) - want[0], axis=1).max() <= MM


# ---------------------------------------------------------------------------------------------------------------------
# one spreader, not two, after a model update

def update_models(sc) -> list:
    """Every model of the project that is no crane, brought in again from its own file."""
    from fresing_render.blender import build, reimport
    BL = mods()[0]
    names = [r.name for r in build.model_roots(sc) if BL.crane_of_root(sc, r) is None]
    for n in names:
        root = bpy.data.objects[n]
        reimport.update_model(bpy.context, root, root["fr_cache"])
        update()
    return names


def drawn(sc) -> dict:
    """{kind: how many} and every piece's corners, without Blender's own numbering of the names."""
    from collections import Counter
    import re
    obs = L.gear(sc)
    kinds = Counter(re.sub(r"(\.\d+)$", "", o.name) for o in obs)
    P = np.array([np.array(o.matrix_world @ vec(c)) for o in obs for c in o.bound_box])
    return {"kinds": kinds, "points": P, "hidden": sorted(o.hide_viewport for o in obs), "n": len(obs)}


def same(a, b, tol=MM) -> None:
    assert a["kinds"] == b["kinds"], (a["kinds"], b["kinds"])
    assert a["hidden"] == b["hidden"]
    d = np.linalg.norm(a["points"][:, None] - b["points"][None], axis=2)
    assert max(d.min(axis=0).max(), d.min(axis=1).max()) <= tol


@pytest.mark.parametrize("sea", [False, True], ids=["still", "sea"])
@pytest.mark.parametrize("what", ["wraps", "wraps_spreader", "wraps_across", "own_wraps", "own", "two_loads"])
def test_a_model_update_draws_the_gear_once(what, sea, step):
    """Red before 0817: the spreader, its top legs and the link stood there twice after the update. Twice in a row, and
    once more with the load set down (its gear hidden)."""
    BL, RG, VM = mods()
    if what == "own_wraps":
        sc, ld = own_over_wraps(step)
    elif what == "two_loads":
        sc, ld = two_loads(step)
    else:
        sc, ld, _s = L.MAKERS[what](step)
    if sea:
        sea_on(sc)
        sc.frame_set(37)
        update()
    first = drawn(sc)
    parts = corners(ld)
    for k in range(2):
        assert update_models(sc) or what == "own"
        ld = BL.plan(sc).loads[0]
        assert ld.rig_state == "HUNG"
        same(drawn(sc), first)
        assert np.linalg.norm(corners(ld) - parts, axis=1).max() <= MM, k
    BL.set_down(sc, ld)
    down = drawn(sc)
    update_models(sc)
    same(drawn(sc), down)
    # Remove takes all of it off
    for x in list(BL.plan(sc).loads):
        RG.remove(sc, x)
        from fresing_render.blender import lifting_wrap as LW
        LW.take_off(x)
    assert not [o for o in L.gear(sc) if "fr_load_box" not in o]


def own_over_wraps(step):
    """The box beam in two web slings under the invented yoke of one's own (``Use once``)."""
    import test_lifting_wrap_rigging as W
    from fresing_render.blender import lifting_wrap as LW, own_gear as OG
    from fresing_render.core import lifting_own as LO, lifting_set as LS
    BL, RG, _VM = mods()
    sc, c, ld, _beam = W._beam_on_at40(step, W._beam_set(), hang=False)
    OG.reset()
    OG.S["scene"] = sc.name
    assert not OG.read_file_now(os.path.join(L.DATA, RG.EXAMPLE_GEAR))
    OG.F().wll = RG.EXAMPLE_WLL
    OG.sync_fields()
    OG.use_once(sc)
    ref = LO.project_ref(OG.S["item"].name)
    g = W._beam_set(spreader=ref)
    ld[RG.SET_KEY] = LS.as_graph(g).to_json()
    for nid, b in zip(LW.end_ids(g), RG.project_data(ref, sc)["rigging"]["bottom"]):
        LW.pick_ray(sc, ld, nid, (float(b[0]), 3.0, 1.3), (0.0, 0.0, -1.0))
    assert BL.hook_to(sc, c, BL.above_load(sc, ld, rigging=True, crane=c), ld).ok
    RG.hang(sc, c, ld)
    return sc, ld


def two_loads(step):
    """The box beam under a spreader on one crane, the pipe in two round slings on another."""
    import test_lifting_wrap_rigging as W
    from fresing_render.blender import lifting_wrap as LW
    from fresing_render.core import lifting_set as LS
    BL, RG, _VM = mods()
    sc, _c, ld, _beam = W._beam_on_at40(step, W._beam_set())
    pipe = W._part(sc, "PIPE")
    g = LS.round_part_set(2, "round_sling", wll=2.0, length=4.0)
    l2 = BL.new_load(sc, [pipe], "Pipe")
    l2.mass_mode, l2.mass_t, l2.source = "ENTERED", 1.15, "ESTIMATE"
    l2[RG.SET_KEY] = LS.as_graph(g).to_json()
    update()
    bb = np.array([pipe.matrix_world @ vec(c) for c in pipe.bound_box])
    for nid, x in zip(LW.end_ids(g), (-1.5, 1.5)):
        LW.pick_ray(sc, l2, nid, (x, float(bb[:, 1].mean()), float(bb[:, 2].max()) + 1.0), (0.0, 0.0, -1.0))
    c2 = T._crane(sc, at=(5.0, -7.6, 0.0))
    a = BL.hook_to(sc, c2, BL.above_load(sc, l2, rigging=True, crane=c2), l2)
    assert a.ok, a.reason
    RG.hang(sc, c2, l2)
    return sc, BL.plan(sc).loads[0]


# ---------------------------------------------------------------------------------------------------------------------
# the 3D page and the Film

@pytest.mark.parametrize("what", list(L.MAKERS))
def test_the_page_and_its_film_show_the_same_places_at_sea(what, step, tmp_path):
    """The page keeps the places of a still sea and moves everything with one ship motion (``ST.vessel``): its places,
    moved by the ship, are the app's."""
    import test_web3d_lifting as P
    from fresing_render.blender import vessel_motion as VM, web3d_env
    from fresing_render.core import web3d_lead as lead
    BL = mods()[0]
    sc, _ld, slider = L.MAKERS[what](step)
    L.set_slider(sc, slider, 0.0)
    sea_on(sc)
    film = what != "two_cranes"
    if film:
        L_film(sc)
    sc.fresing.web3d.env_mode = "PROJECT"
    ch = dict(web3d_env.choice(sc), vessel=True)
    m = P.export(sc, tmp_path, surroundings=ch, animation=film)
    assert m["st"].get("vessel")
    gear = L.gear(sc)
    nodes = [P.node_of(m, o) for o in gear]
    assert None not in nodes
    assert not [n for n in nodes if m["doc"]["nodes"][n].get("extras", {}).get("fr_vm")]
    still = lead.file_places(m["doc"], nodes)

    def compare(got, at):
        V = ship(sc)
        for o, n, M in zip(gear, nodes, got):
            pts = P.mesh_of(m, n)[1]
            d = np.linalg.norm(P.put(V @ M, pts) - P.put(np.array(o.matrix_world), pts), axis=1).max()
            assert d <= MM, (o.name, at, d)

    if film:
        main = next(i for i, x in enumerate(m["doc"]["animations"])
                    if i not in {j["clip"] for j in m["st"]["lead"]["joints"]})
        for f in (0, 12, 40, 74):
            sc.frame_set(sc.frame_start + f)
            update()
            at = lead.clip_places(m["doc"], m["binary"], main, nodes, f / 25.0)
            compare(np.where(np.isnan(at), still, at), f)
    else:
        k = [x["name"] for x in m["st"]["lead"]["motions"]].index(slider)
        for pct in (30.0, 75.0):
            L.set_slider(sc, slider, pct)
            for f in FRAMES[1:]:
                sc.frame_set(f)
                update()
                compare(lead.page_places(m["doc"], m["binary"], m["st"]["lead"], nodes, [(k, pct)]), (pct, f))
    assert VM.rig("pivot") is not None and BL.plan(sc).loads


@pytest.mark.parametrize("scene", ["wraps_spreader", "wraps"])
def test_slings_drawn_by_an_older_version_are_worked_out_again(step, scene):
    """A project from before keeps no section with its slings: they are drawn anew, the spreader above them is not. Task
    0813: their tops lie again in the spreader's shackles, or straight in the crane's hook."""
    import json
    from fresing_render.blender import lifting_wrap as LW
    sc, ld, _s = getattr(L, scene)(step)
    first = drawn(sc)
    for o in LW.drawn(ld):
        info = json.loads(o[LW.KEY])
        del info["reach"]
        o[LW.KEY] = json.dumps(info)
    update_models(sc)
    now = drawn(sc)
    same(now, first, tol=0.02)                                # (the solver's own spread between two runs)
    assert not LW.drawn_spreader(mods()[0].plan(sc).loads[0])
