"""Task 0813 in the app: the slings, links and shackles hang IN the crane's hook. On the smallest and the largest crane of
each kind (and the double hooks) with 1–4 legs nothing the app draws stands more than 1 mm in another piece or in the hook
block, latch included; the drawn legs are as long as the sums say; the sums stay the sums."""

import itertools
import gc
import math
import os
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import mesh_depth as MD  # noqa: E402
import steady  # noqa: E402
import test_lifting_rigging as R  # noqa: E402

from fresing_render.core import lifting_shapes as SH  # noqa: E402

registered = R.registered
MM = 1.0                              # the task's limit
#          crane: (light t, heavy t, out m)
CRANES = {"AT-40": (4, 12, 6), "AT-250": (4, 30, 8), "AT-500": (4, 45, 10), "CC-100": (4, 20, 8), "CC-300": (4, 40, 10),
          "CC-750": (6, 60, 14), "CC-1600": (6, 60, 20), "KB-20": (1, 3, 5), "KB-200": (2, 20, 7)}
if os.environ.get("FRESING_ALL_HOOKS"):           # by hand: all 12 classes with every kind of sling (task 0848: all clear)
    CRANES.update({"AT-100": (4, 20, 6), "KB-50": (2, 8, 6), "KB-100": (2, 12, 6)})
SIZE = (3.0, 2.0, 1.2)


def spots(n):
    x, y = SIZE[0] / 2 - 0.2, SIZE[1] / 2 - 0.2
    return {1: [(0, 0)], 2: [(-x, 0), (x, 0)], 3: [(-x, -y), (x, -y), (0, y)],
            4: [(-x, -y), (x, -y), (x, y), (-x, y)]}[n]


def crane_scene(name):
    BL, _RG, _RP = R._mods()
    sc = R._new(None)
    c = BL.place(bpy.context, os.path.join(R.DATA, "lifting", name), (0.0, 0.0, 0.0), 0.0)
    BL.apply_pose(sc, c, "Set up")
    return sc, c


def sling(mass, n, material):
    from fresing_render.core import lifting_gear as G, lifting_library as LL
    legs = 4 if n >= 3 else n
    got = G.sling_for(mass * 1000.0 / min(n, 2) * 1.3, legs, material)
    if got is None:                   # heavier than the built-in ones: the biggest there is
        got = max((i for i in G.builtins() if i.kind == "sling" and i.data["rigging"]["legs"] == legs
                   and i.data["rigging"]["material"] == material), key=LL.wll_of, default=None)
    return got


def box_under(sc, c, n, material, mass, out, leg=3.0, up=7.0):
    BL, RG, _RP = R._mods()
    ld = BL.new_box(sc, SIZE, mass, location=(out, 0.0, 0.0))
    BL._update()
    for a, b in spots(n):
        RG.add_point(sc, ld, ld.box, (out + a, b, SIZE[2]))
    ld.leg_length = leg
    it = sling(mass, n, material)
    if it is None:
        pytest.skip(f"no built-in {material} sling with {n} legs")
    ld.sling = it.path
    p = BL.above_load(sc, ld)
    p[2] += up
    a = BL.hook_to(sc, c, p, ld)
    assert a.ok, a.reason
    BL._update()
    return ld


def near_mesh(ob):
    """What is drawn close to the camera, world (m)."""
    from fresing_render.blender import lifting_wrap, logic
    V, T = lifting_wrap.mesh_local(ob)
    T, lod = np.asarray(T), ob.data.attributes.get("fr_lod")
    if lod is not None:
        lv = np.zeros(len(ob.data.polygons), np.int32)
        lod.data.foreach_get("value", lv)
        T = T[lv == 1]
    M = np.array(logic.world(ob))
    return SH.Mesh(np.asarray(V, float) @ M[:3, :3].T + M[:3, 3], T)


def block_of(sc, c) -> list:
    from fresing_render.blender import sheet
    BL, _RG, _RP = R._mods()
    d = BL.item_at(BL.path_of(c)).data
    m = sheet.Model(sc, BL.sheet_of(d), root=c.root, prefix=BL.prefix(c))
    return [o for o in m.by_name[d["rig"]["hook"]["assembly"]][0].children_recursive if o.type == "MESH"]


def inside_another(sc, c, gear) -> list:
    """[(mm, what, in what)] deeper than MM: every drawn piece against every other and the whole hook block."""
    block = [(o.name, near_mesh(o)) for o in block_of(sc, c)]
    drawn = [(o.name, near_mesh(o)) for o in gear]
    trees, bad = {}, []
    for (i, (na, a)), (j, (nb, b)) in itertools.permutations(enumerate(block + drawn), 2):
        if i < len(block) and j < len(block):
            continue
        d = MD.depth(a, b, trees)
        if d > MM:
            bad.append((round(d, 2), na, nb))
    return sorted(bad, reverse=True)


def cases():
    for name in CRANES:
        for n in (1, 2, 3, 4):
            for material in ("chain", "wire", "round"):
                if os.environ.get("FRESING_ALL_HOOKS") or material == "chain" or (n, material) in ((2, "round"), (4, "wire")):
                    yield name, n, material


@pytest.mark.parametrize("name,n,material", list(cases()))
def test_nothing_stands_in_another(name, n, material):
    _BL, RG, _RP = R._mods()
    light, heavy, out = CRANES[name]
    sc, c = crane_scene(name)
    ld = box_under(sc, c, n, material, heavy if n in (2, 4) else light, out)
    h = RG.hang(sc, c, ld)
    bpy.context.view_layer.update()
    gear = [r.obj for r in ld.rig_objects if r.obj is not None]
    assert len(gear) >= 2 * n                                          # a leg and a shackle at every point
    assert not inside_another(sc, c, gear)
    r = RG.result(ld)
    assert sum(lg["force"] > 0 for lg in r["legs"]) >= min(n, 2) and h.tilts[0] < 12.0
    assert RG.hook_words(r).startswith("In the hook: ")


def test_the_check_finds_a_link_pushed_into_the_hook():
    _BL, RG, _RP = R._mods()
    sc, c = crane_scene("KB-20")
    ld = box_under(sc, c, 2, "chain", 3, 5)
    RG.hang(sc, c, ld)
    bpy.context.view_layer.update()
    link = next(r.obj for r in ld.rig_objects if r.obj.name.startswith("FR master link"))
    link.location.z -= 0.005
    bpy.context.view_layer.update()
    assert max(b[0] for b in inside_another(sc, c, [link])) > 1.5


# ---------------------------------------------------------------------------------------------------------------------
# the sums

@pytest.mark.parametrize("name,n", [("AT-40", 1), ("AT-40", 2), ("AT-40", 4), ("KB-20", 2)])
def test_a_leg_is_as_long_as_it_says_from_what_it_hangs_in(name, n):
    """On a single hook the angle and the force are those of the legs alone (as before the task); the load hangs lower
    by what hangs between."""
    _BL, RG, _RP = R._mods()
    light, _heavy, out = CRANES[name]
    sc, c = crane_scene(name)
    ld = box_under(sc, c, n, "chain", light, out)
    h = RG.hang(sc, c, ld)
    bpy.context.view_layer.update()
    r = RG.result(ld)
    x, y = spots(n)[0]
    want = math.degrees(math.asin(math.hypot(x, y) / 3.0))
    for lg in h.legs:
        assert lg.length == pytest.approx(3.0, abs=2e-3)
        assert lg.angle == pytest.approx(want, abs=0.05)
        assert lg.force == pytest.approx(light * 1000.0 * 9.81 / n / math.cos(math.radians(want)), rel=2e-3)
    hook = np.asarray(_BL.hook_world(sc, c), float)
    pins = [np.asarray(p, float) for p in RG.points_world(ld)] if hasattr(RG, "points_world") else None
    top = float(hook[2]) - r["drop"]
    low = top - 3.0 * math.cos(math.radians(want))
    box = ld.box
    z = max((box.matrix_world @ v.co).z for v in box.data.vertices)
    from fresing_render.blender import gear_lug            # task 0825a: the leg ends in the hole of the lug on the box
    from fresing_render.core import gear_hardware as HW
    lug = HW.lug_height(gear_lug._shackle(ld)[0])
    assert 0.015 < lug < 0.04 and z == pytest.approx(low - lug, abs=0.01), pins
    assert (r["drop"] > 0.05) == (r["how"] != "eye")


@pytest.mark.parametrize("n", [2, 4])
def test_a_double_hook_shares_the_legs_over_its_horns(n):
    _BL, RG, _RP = R._mods()
    sc, c = crane_scene("CC-300")
    ld = box_under(sc, c, n, "chain", 12, 10)
    h = RG.hang(sc, c, ld)
    r = RG.result(ld)
    assert r["how"] == "horns" and r["drop"] == 0.0
    tops = np.array([lg["top"] for lg in r["legs"]])
    side = np.sign(tops[:, np.argmax(np.ptp(tops, axis=0))])
    assert sorted(side) == [-1] * (n // 2) + [1] * (n // 2)
    f = [lg.force for lg in h.legs]
    assert max(f) - min(f) < 0.02 * max(f) and h.tilts[0] < 0.2


# ---------------------------------------------------------------------------------------------------------------------
# the other ways to hang (the scenes of the web page's tests)

@pytest.mark.parametrize("what", ["points", "wraps", "wraps_spreader", "wraps_across", "own"])
def test_the_other_ways_to_hang(what, tmp_path):
    import lifting_page_scenes as L
    from fresing_render.blender import lifting as BL, lifting_rig as RG
    sc, ld, _s = L.MAKERS[what](L.make_step(tmp_path))
    c = next(x for x in BL.plan(sc).cranes if x.name == ld.hung_on)
    bpy.context.view_layer.update()
    gear = [r.obj for r in ld.rig_objects if r.obj is not None]
    assert gear and not inside_another(sc, c, gear)
    assert RG.hook_words(RG.result(ld))


# ---------------------------------------------------------------------------------------------------------------------
# more than one crane

@pytest.fixture(scope="module")
def tandem(registered):
    import test_lifting_multi_app as A
    from fresing_render.blender import lead_motions, lifting_multi as ML
    from fresing_render.core import lifting_multi as MM
    sc, _c1, _c2, ld, it = A._two_cranes_and_a_beam()
    pr = ML.propose(sc, it, MM.tandem_poses(ML.core_lift(sc, it, with_motions=False), lift_by=1.5, travel=(0.0, 3.0),
                                            set_down=0.5))
    assert not pr.problems, pr.problems
    return sc, it, ld, lead_motions.find(sc, it.master)


@pytest.mark.parametrize("p", [0.0, 10.0, 50.0, 90.0, 100.0])
def test_two_cranes_every_leg_from_its_hook_to_its_shackle(tandem, p):
    from fresing_render.blender import lifting_multi_gear as MG
    sc, it, _ld, m = tandem
    m.position = p
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    kinds = {}
    for ob in MG.objects(it):
        kinds.setdefault(ob[MG.KEY], []).append(ob)
    assert len(kinds["leg"]) == 2 and len(kinds["shackle"]) == 2
    for ob in kinds["leg"]:
        M = np.array(ob.evaluated_get(dg).matrix_world)
        con = ob.constraints[0]
        end = M[:3, 3] + M[:3, 1] * con.rest_length
        pin = np.array(con.target.evaluated_get(dg).matrix_world)[:3, 3]
        assert np.linalg.norm(end - pin) < 1e-3
        assert np.linalg.norm(M[:3, 1]) == pytest.approx(1.0, abs=0.003)          # it is not stretched


def test_two_cranes_the_drop_is_in_the_sums_and_the_gear_goes_with_the_lift(tandem):
    from fresing_render.blender import lifting_multi as ML, lifting_multi_gear as MG
    sc, it, _ld, _m = tandem
    assert all(row.drop > 0.1 for row in it.cranes)
    assert [k.drop for k in ML.core_lift(sc, it, with_motions=False).cranes] == pytest.approx([r.drop for r in it.cranes])
    names = [o.name for o in MG.objects(it)]
    MG.remove(it)
    assert names and not [n for n in names if n in bpy.data.objects]


def test_two_cranes_changed_slings_are_said_and_removed_things_leave_none():
    """The independent tester's: a new leg length or sling stretched the drawn legs without a word; a crane or the load
    taken out left slings in the air."""
    import test_lifting_multi_app as A
    from fresing_render.blender import lifting as BL, lifting_multi as ML, lifting_multi_gear as MG
    from fresing_render.core import lifting_multi as MM

    def propose():
        got = A._two_cranes_and_a_beam()
        sc, it = got[0], got[4]
        ML.propose(sc, it, MM.tandem_poses(ML.core_lift(sc, it, with_motions=False), lift_by=1.5, travel=(0.0, 3.0),
                                           set_down=0.5))
        assert MG.objects(it) and ML.problems(sc, it) == []
        return got
    sc, c1, _c2, ld, it = propose()
    was = ld.points[0].length
    for change, back in ((lambda: setattr(ld.points[0], "length", 6.0), lambda: setattr(ld.points[0], "length", was)),
                         (lambda: ld.__setitem__("sling", "builtin:RS-1L-10"), lambda: ld.__setitem__("sling", kept))):
        kept = ld.sling
        change()
        assert any("Propose again" in w for w in ML.problems(sc, it))
        back()
        assert ML.problems(sc, it) == []
    BL.remove(sc, c1)
    assert not MG.objects(it) and ML.problems(sc, it)
    sc, _c1, _c2, ld, it = propose()
    BL.remove_load(sc, ld)
    assert not MG.objects(it) and ML.problems(sc, it)


def test_a_hook_beside_its_point_and_a_sling_too_thick_are_said():
    from fresing_render.blender import lifting_inhook as HK
    from fresing_render.core import lifting_hook as LH
    BL, RG, _RP = R._mods()
    sc, c = crane_scene("AT-40")
    ld = box_under(sc, c, 2, "chain", 4, 6)
    RG.hang(sc, c, ld)
    assert not [n for n in RG.result(ld)["notes"] if LH.OFF in n]
    for o in block_of(sc, c):                                  # its steel 30 mm to the side
        o.data = o.data.copy()
        co = np.empty(3 * len(o.data.vertices), np.float32)
        o.data.vertices.foreach_get("co", co)
        shift = np.linalg.inv(np.array(o.matrix_world)[:3, :3]) @ np.array([0.0, 0.03, 0.0])
        o.data.vertices.foreach_set("co", (co.reshape(-1, 3) + shift).astype(np.float32).ravel())
    HK.forget()
    RG.hang(sc, c, ld)
    assert [n for n in RG.result(ld)["notes"] if LH.OFF in n]


def test_a_thick_chain_gets_a_shackle_it_fits_in():
    from fresing_render.core import lifting_gear as G, lifting_library as LL
    _BL, RG, _RP = R._mods()
    sc, c = crane_scene("AT-40")
    ld = box_under(sc, c, 2, "chain", 0.5, 6)
    ld.sling = max((i for i in G.builtins() if i.kind == "sling" and i.data["rigging"]["legs"] == 2
                    and i.data["rigging"]["material"] == "chain"), key=LL.wll_of).path
    ld.shackle = ""
    RG.hang(sc, c, ld)
    assert RG.shackle_of(ld).inside_width >= 1.1 * RG.sling_of(ld).diameter
    assert not inside_another(sc, c, [r.obj for r in ld.rig_objects])


def test_a_lift_point_whose_part_is_gone_is_named(hung):
    sc, c, ld = hung
    from fresing_render.blender import lifting_rig as RG
    name = ld.points[1].name
    ld.points[1].obj = None
    with pytest.raises(ValueError, match=f"lift point {name} was on is gone"):
        RG.hang(sc, c, ld)


# ---------------------------------------------------------------------------------------------------------------------
# near and far, save and open, taking it off, a refused hang, the time

@pytest.fixture()
def hung():
    _BL, RG, _RP = R._mods()
    sc, c = crane_scene("AT-40")
    ld = box_under(sc, c, 4, "chain", 4, 6)
    RG.hang(sc, c, ld)
    bpy.context.view_layer.update()
    return sc, c, ld


def test_the_full_shape_only_near_the_camera(hung):
    _sc, _c, ld = hung
    from fresing_render.blender import props_scale as PS
    full = light = 0
    for r in ld.rig_objects:
        lod = np.zeros(len(r.obj.data.polygons), np.int32)
        r.obj.data.attributes["fr_lod"].data.foreach_get("value", lod)
        full, light = full + int((lod == 1).sum()), light + int((lod == 2).sum())
        assert r.obj.modifiers.get(PS.MODIFIER) is not None
    assert 0 < light < 0.06 * full


def test_saved_opened_and_taken_off(hung, tmp_path):
    from fresing_render.blender import lifting as BL, lifting_rig as RG
    _sc, _c, ld = hung
    want = {r.obj.name: np.array(r.obj.matrix_world) for r in ld.rig_objects}
    said = RG.hook_words(RG.result(ld))
    path = str(tmp_path / "hook.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    ld = BL.plan(sc).loads[0]
    bpy.context.view_layer.update()
    assert {r.obj.name for r in ld.rig_objects} == set(want)
    for r in ld.rig_objects:
        assert np.allclose(np.array(r.obj.matrix_world), want[r.obj.name], atol=1e-5)
    assert RG.hook_words(RG.result(ld)) == said and not RG.stale(sc, ld)
    RG.set_down(sc, ld)
    assert not [n for n in want if not n.startswith("FR shackle") and not bpy.data.objects[n].hide_viewport]
    RG.remove(sc, ld)
    assert not [n for n in want if n in bpy.data.objects]


def test_a_refused_hang_picks_no_gear():
    _BL, RG, _RP = R._mods()
    sc, c = crane_scene("AT-40")
    ld = box_under(sc, c, 2, "chain", 4, 6, up=-2.5)                # far too low: the box would hang in the ground
    ld.sling = ld.shackle = ""
    sc.fresing.lifting.message = ""
    with pytest.raises(ValueError, match="into"):
        RG.hang(sc, c, ld)
    assert ld.sling == "" and ld.shackle == "" and not len(ld.rig_objects)


def test_hanging_a_load_stays_quick(hung):
    """AT-40, 4 chains on the web machine: 70 ms before the task, ~136 ms with the gear drawn in the hook (at most 0.1 s
    more). Task 0848: the AT-40 made again brings 370 objects into the scene instead of about 80, and Blender goes over
    all of them at each of the four times a hang changes what hangs on what (~35 ms each): ~220 ms.
    This thread's processor time, best of 8, on the yardstick."""
    from fresing_render.blender import lifting_rig as RG
    sc, c, ld = hung
    took, yard = [], []
    gc.collect()
    gc.disable()                        # not the tidying up after the forty tests before it in this program (30 ms)
    try:
        for _ in range(8):
            yard.append(steady.yardstick())
            t0 = time.thread_time()
            RG.hang(sc, c, ld)
            took.append(time.thread_time() - t0)
    finally:
        gc.enable()
    t = min(took) * steady.Y_REF / min(yard)
    print(f"\nhang: {t * 1000:.0f} ms on the web machine")
    assert t < 0.30


def test_the_lugs_weld_shows_its_ripples_through_the_paint():
    """Task 0825a (the owner: the welds did not look good): the weld round a lug has a material of its own – the box's
    lug paint with the ripples of the app's welds – and says at every corner where on the weld it lies."""
    from fresing_render.blender import lifting_rig as RG, weld_looks
    sc, c = crane_scene("KB-20")
    ld = box_under(sc, c, 2, "chain", 1, 5)
    RG.hang(sc, c, ld)
    drawn = 0
    for r in ld.rig_objects:
        me = r.obj.data if r.obj is not None and r.obj.type == "MESH" else None
        k = [i for i, m in enumerate(me.materials) if weld_looks.is_weld_material(m)] if me is not None else []
        if not k:
            continue
        drawn += 1
        mat = me.materials[k[0]]
        assert mat[weld_looks.SRC] == weld_looks.source_signature(RG._mat("spreader"))
        which = np.zeros(len(me.polygons), int)
        me.polygons.foreach_get("material_index", which)
        uv = np.zeros(2 * len(me.loops))
        me.uv_layers[weld_looks.UV].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 3, 2)
        assert (which == k[0]).sum() > 100
        assert np.ptp(uv[which == k[0]][:, :, 0]) > 0.05 and not uv[which != k[0]].any()
    assert drawn == 2
