"""Task 0861c: how the live ground looks (``core/soil_look.py``, ``core/soil_air.py``, ``blender/soil_look.py``, ``soil_bits.py``,
``soil_air.py``): crumbs, prints, wet and dry, dust and cloud – and all of it the same wherever and however it is shown."""

import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from fresing_render.core import soil as C  # noqa: E402
from fresing_render.core import soil_air as SA  # noqa: E402
from fresing_render.core import soil_look as CL  # noqa: E402

KINDS = ("Dry sand", "Wet sand", "Clay", "Gravel", "Mud")
BOX = np.array([[x, y, z] for x in (-.1, .1) for y in (-.25, .25) for z in (-.4, 1.0)], float)
TRIS = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])


def way(n, step=0.03):
    out = []
    for k in range(n):
        M = np.eye(4)
        M[0, 3] = step * k
        out.append([M])
    return out


def dug(kind, n=40, heard=None):
    f = C.Field(kind, None, 0.05)
    sim = C.Sim(f, [C.Tool(BOX, TRIS, cell=0.05)], crumbs=False)
    for k, p in enumerate(way(n)):
        before = dict(f.tiles)
        sim.step(p, 0.04 if k else 0.0)
        if heard is not None and k:
            heard[k] = SA.heard(before, f.tiles, lambda q: f.tile(*q), f.cell, k)
    return f, sim


# ---- crumbs ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", KINDS)
def test_crumbs_lie_on_loose_soil_only_and_the_same_every_time(kind):
    f, _sim = dug(kind)
    n = 0
    for q in f.tiles:
        a, b = CL.crumbs(f, q), CL.crumbs(f, q, None, {})
        assert all(np.array_equal(x, y) for x, y in zip(a, b))
        for lot, (_every, _lo, hi, _much) in zip(a, CL.CRUMBS[kind]):
            n += len(lot)
            if len(lot):
                assert lot[:, 3].max() <= hi + 1e-6 and lot[:, 3].min() > 0
                size = C.TILE * f.cell
                assert (lot[:, 0] >= q[0] * size - 1e-5).all() and (lot[:, 0] <= (q[0] + 1) * size + 1e-5).all()
                i, j = np.round(lot[:, 0] / f.cell).astype(int), np.round(lot[:, 1] / f.cell).astype(int)
                deep = np.array([f.read(a_ - 1, b_ - 1, 3, 3)[1].max() for a_, b_ in zip(i, j)])
                assert (deep > 0).all()                                      # never on ground nobody touched
    assert n > 10


def test_no_crumb_under_a_part():
    f, sim = dug("Clay")
    q = next(iter(f.tiles))
    assert sum(len(x) for x in CL.crumbs(f, q, lambda i, j, nx, ny: np.zeros((ny, nx)))) == 0


def test_a_film_beside_a_trench_is_no_untouched_ground():
    """The edge of a filled trench, a hair of loose soil on it, drew a straight light line through the heap."""
    L = np.zeros((15, 15), np.float32)
    L[:, 7:] = 0.8
    L[:, 6] = 0.004
    got = CL.beside(L, 0.025)
    assert got.shape == (11, 11) and (got[:, 4] > 0.5).all() and (got[:, :4] == 0).all()
    outer = np.zeros((15, 15), np.float32)                                    # the toe of a heap: it stays a thin edge
    outer[:, 6:] = np.minimum(np.arange(9) * 0.02 + 0.004, 0.3)
    assert np.array_equal(CL.beside(outer, 0.025), outer[2:-2, 2:-2])


def test_uneven_never_digs_into_firm_ground():
    L = np.zeros((40, 40), np.float32)
    L[10:20] = 0.3
    for kind in KINDS:
        d = CL.uneven(kind, L, 0, 0, 0.025)
        assert (d[:10] == 0).all() and np.abs(d).max() < 0.12


# ---- prints ----------------------------------------------------------------------------------------------------------

def test_what_a_name_prints():
    assert CL.tread_of("TRACK L", False) == CL.TRACK
    assert CL.tread_of("SKID R", False) == CL.SMEAR
    assert CL.tread_of("WHEEL 2", True) == CL.TYRE


# ---- dust and cloud ----------------------------------------------------------------------------------------------------

def air(heard, kind="Clay", **more):
    given = dict(wind=(3.0, 0.0), current=(0.3, 0.0), water=None, dust=50.0, sight=2.0, ground=lambda x, y: np.zeros(len(x)))
    return SA.Air(kind, 25.0, heard, **{**given, **more})


@pytest.fixture(scope="module")
def heard():
    h = {}
    dug("Clay", 60, h)
    return h


def test_dust_starts_where_soil_moves_and_only_there(heard):
    assert heard[1] is not None and sum(a is not None for a in heard.values()) > 40
    f = C.Field("Clay", None, 0.05)
    assert SA.heard({}, {(0, 0): f.tile(0, 0)}, lambda q: f.tile(*q), 0.05, 1) is None              # (nothing moved)
    for k, a in heard.items():
        if a is not None:
            assert np.abs(a[:, 0] - 0.03 * k).max() < 1.2 and np.abs(a[:, 1]).max() < 1.5 and (a[:, 3] > 0).all()


@pytest.mark.parametrize("water", [None, 4.0])
def test_a_jump_gives_what_playing_gives(heard, water):
    a, b = air(heard, water=water), air(heard, water=water)
    played = [a.at(k).copy() for k in range(60)]
    for k in (55, 12, 59, 0, 31):
        assert np.array_equal(b.at(k), played[k])


def test_the_wind_takes_the_dust_and_it_thins(heard):
    still, windy = air(heard, wind=(0.0, 0.0)).at(59), air(heard, wind=(6.0, 0.0)).at(59)
    assert windy[:, 0].mean() > still[:, 0].mean() + 2.0
    old = windy[windy[:, SA.AGE] > 1.0]
    new = windy[windy[:, SA.AGE] < 0.3]
    assert len(old) and len(new) and old[:, SA.WIDE].mean() > 3 * new[:, SA.WIDE].mean() and old[:, SA.M].mean() < 0.7 * new[:, SA.M].mean()


def test_under_water_a_cloud_that_stays_there(heard):
    P = air(heard, water=1.6).at(59)
    assert len(P) and (P[:, SA.WET] == 1).all() and P[:, 2].max() < 1.6
    none = air(heard, water=0.6, sight=0.0, dust=0.0)
    assert not none.on() and len(none.at(59)) == 0
    assert (air(heard).at(59)[:, SA.WET] == 0).all()                           # (no water: dust)
    assert len(air(heard, kind="Mud", water=None).at(59)) == 0                 # (mud gives no dust)


def test_the_cloud_goes_round_what_stands_in_its_way(heard):
    stand = np.eye(4)
    stand[:3, 3] = (3.0, 0.0, 0.0)
    pile = SA.Thing((-0.4, -0.4, -2.0), (0.4, 0.4, 3.0), [stand] * 60)
    P = air(heard, wind=(4.0, 0.0), things=[pile]).at(59)
    free = air(heard, wind=(4.0, 0.0)).at(59)

    def inside(p):
        return int(((np.abs(p[:, 0] - 3.0) < 0.36) & (np.abs(p[:, 1]) < 0.36)).sum())
    assert inside(free) > 3 and inside(P) <= inside(free) // 3
    assert (P[:, 0] > 3.6).sum() > 10                                           # (it goes on behind it)


def test_the_block_holds_the_puffs(heard):
    P = air(heard, water=4.0).at(59)
    B, o = SA.box(P, 0.14, 0.0, 1.5)
    assert B.max() <= SA.CAP * 1.5 + 1e-4 and B.min() == 0 and B.shape[1] == B.shape[2]
    mid = (B.sum((0, 1)) @ np.arange(B.shape[2])) / B.sum() * 0.14 + o[0]
    assert abs(mid - np.average(P[:, 0], weights=P[:, SA.M])) < 0.35
    assert np.allclose(o / 0.14, np.round(o / 0.14))                             # (whole cells: it does not swim)
    assert SA.box(P[:0], 0.14, 1.0, 1.0) is None


def test_no_dust_is_lost_for_a_source_that_lies_deep():
    """0861c's review: a dry source at 0.2 m beside one 6 m deep in the sea – the render's finer block ended under the dry one."""
    born = {0: np.array([[0, 0, 0.2, 0.05, 1], [5, 0, -6, 0.05, 2]], np.float32)}
    a = SA.Air("Dry sand", 25.0, born, water=0.0, dust=50.0, sight=2.0)
    P = a.at(0)
    assert len(P) == 2
    for cell, most in ((0.14, 96), (0.28, 48)):
        c = SA.cell_of(P, cell)
        assert c == cell
        B, o = SA.box(P, c, SA.sees(50.0), 1.5, None, most, 0.0)
        z = o[2] + c * np.arange(len(B))
        assert B[z > 0.0].sum() > 0 and B[z < -5.0].sum() > 0
    # deeper than a block can be: larger cells, nothing lost
    P = P.copy()
    P[1, 2] = -30.0
    c = SA.cell_of(P, 0.14)
    B, o = SA.box(P, c, SA.sees(50.0), 1.5, None, 96, 0.0)
    z = o[2] + c * np.arange(len(B))
    assert c == 0.56 and B[z > 0.0].sum() > 0 and B[z < -29.0].sum() > 0


@pytest.mark.parametrize("cam", [(60.0, -60.0), (10.0, -4.0), (2.0, 12.0)])
def test_the_block_lies_where_the_dust_is_not_where_the_camera_is(cam):
    """Two sources farther apart than a block, the camera beside a corner with nothing in it: the picture was empty."""
    born = {0: np.array([[0, 0, 0.2, 0.05, 1], [16, 14, 0.2, 0.05, 2]], np.float32)}
    P = SA.Air("Dry sand", 25.0, born, water=None, dust=50.0, sight=2.0).at(0)
    for cell, most in ((0.14, 96), (0.28, 48)):
        c = SA.cell_of(P, cell, cam, most)
        got = SA.box(P, c, SA.sees(50.0), 1.5, cam, most)
        assert got is not None
        B, o = got
        x = o[0] + c * np.arange(B.shape[2])
        sums = B.sum((0, 1))
        if max(cam) > 50:                                                        # (far away: both, in larger cells)
            assert c > cell and sums[x < 4].sum() > 0 and sums[x > 12].sum() > 0
        else:                                                                    # (near by: as fine as before)
            assert c == cell


def test_a_block_in_storeys_is_the_block_worked_out_whole(heard):
    P = air(heard, water=4.0).at(59)
    whole, o = SA.box(P, 0.14, 0.0, 1.5)
    far = P.copy()
    far[:, 2] -= 7.0
    both, o2 = SA.box(np.concatenate([P, far]), 0.14, 0.0, 1.5)
    at = int(round((o[2] - o2[2]) / 0.14))
    top = both[at:at + len(whole)]
    assert np.abs(top[2:-2] - whole[2:len(top) - 2]).max() < 1e-3


@pytest.mark.parametrize("cell", [0.14, 0.28])
def test_the_cloud_never_comes_out_of_the_water(cell):
    """0861c's review: clay 5 cm under water – 25 of 32 middles over it at birth, a quarter of what was drawn over it later."""
    born = {0: np.array([[0, 0, -0.05, 0.001, i] for i in range(32)], np.float32)}
    a = SA.Air("Clay", 25.0, born, water=0.0, dust=0.0, sight=2.0, ground=lambda x, y: np.full(len(x), -1.5))
    seen = 0.0
    for k in range(0, 60):
        P = a.at(k)
        assert P[:, 2].max() < 0.0, k
        for surface in (0.0, lambda x, y: 0.25 * np.sin(1.3 * x + 0.1 * k)):
            got = SA.box(P, cell, 0.0, 1.5, None, 96, surface)
            if got is None:
                continue
            B, o = got
            z, y, x = np.meshgrid(*(o[i] + cell * np.arange(n) for i, n in ((2, len(B)), (1, B.shape[1]), (0, B.shape[2]))), indexing="ij")
            top = surface(x, y) if callable(surface) else surface
            seen += B.sum()
            assert B[z + cell > top + 0.02].sum() == 0.0, k                      # (it runs on to the next cell's middle)
    assert seen > 1.0


def test_dust_over_the_sea_stays_over_it():
    born = {0: np.array([[0, 0, 0.1, 0.01, i] for i in range(14)], np.float32)}
    a = SA.Air("Dry sand", 25.0, born, wind=(5.0, 0.0), water=0.0, dust=50.0, sight=0.0, ground=lambda x, y: np.where(x > 1, -3.0, 0.1))
    P = a.at(80)
    assert len(P) and P[:, 0].min() > 1 and P[:, 2].min() > 0.0


# ---- in Blender --------------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def sc(tmp_path_factory):
    import addon_utils
    import fresing_render
    from fresing_render.blender import animation, soil, soil_example
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    s = bpy.context.scene
    s.fresing.out_folder = str(tmp_path_factory.mktemp("look"))
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_soil.step"), quality="draft") == {"FINISHED"}
    soil_example.set_up_test(s, 3.0, drives=2.0)
    so = s.fresing.soil
    so.kind, so.water_on, so.water, so.dust = "CLAY", True, -0.3, 60.0
    animation.bake(s, s.fresing.animations[0])
    soil.prepare(s)
    yield s
    fresing_render.unregister()


def shown(sc):
    from fresing_render.blender import soil
    r, out = soil.run_of(sc), {}
    for name, im in (*((q, r.pool.pics[i]) for q, i in r.pool.of.items()), ("bits", r.bits.im), ("dust", r.dust.im)):
        p = np.empty(len(im.pixels), np.float32)
        im.pixels.foreach_get(p)
        out[name] = p
    return out


def test_the_film_shows_all_of_it_and_a_jump_the_same(sc):
    from fresing_render.blender import soil_example
    sc.frame_set(70)
    a, got = shown(sc), soil_example.look(sc)
    assert got["prints"] > 200 and got["wet"] > 20 and got["crumbs"] > 100 and got["puffs"] > 50 and got["thick"] > 0.05
    for f in (12, 75, 70):
        sc.frame_set(f)
    b = shown(sc)
    assert a.keys() == b.keys() and all(np.array_equal(a[k], b[k]) for k in a)


def test_crumbs_and_dust_are_drawn(sc):
    sc.frame_set(70)
    dg = bpy.context.evaluated_depsgraph_get()
    seen = [i.object for i in dg.object_instances]
    assert sum(1 for o in seen if o.name.startswith("FR soil lump")) > 100 or sum(
        1 for i in dg.object_instances if i.is_instance and i.parent and i.parent.name.startswith("FR live ground crumbs")) > 100
    assert any(o.type == "VOLUME" and o.name.startswith("FR live ground dust") for o in (i.object for i in dg.object_instances))


def test_light_while_it_plays_exact_when_it_stands(sc, monkeypatch):
    """While it plays prints, wetness, crumbs and dust are drawn in turns; the first picture that stands is exact again."""
    from fresing_render.blender import soil
    sc.frame_set(64)
    want = shown(sc)
    r = soil.run_of(sc)
    while r.marks.ahead(1.0):
        pass
    n, put = [], type(r.marks).picture
    monkeypatch.setattr(type(r.marks), "picture", lambda self, *a: n.append(1) or put(self, *a))
    monkeypatch.setattr(soil, "_light", lambda: True)
    sc.frame_set(40)
    n.clear()
    for f in range(41, 65):
        sc.frame_set(f)
    light = len(n)
    assert r.light and r.seconds
    monkeypatch.setattr(soil, "_light", lambda: False)
    r.draw(sc)
    got = shown(sc)
    assert got.keys() == want.keys() and all(np.array_equal(got[k], want[k]) for k in want)
    assert not r.seconds
    n.clear()
    sc.frame_set(40)
    n.clear()
    for f in range(41, 65):
        sc.frame_set(f)
    assert light < 0.5 * len(n)


def test_a_look_choice_works_nothing_out_again(sc):
    from fresing_render.blender import soil, soil_example
    sc.frame_set(70)
    r = soil.run_of(sc)
    sim, tiles, s = r.sim, dict(r.sim.f.tiles), sc.fresing.soil
    s.dust = 0.0
    soil.refresh(sc)
    assert soil.run_of(sc).sim is sim and all(sim.f.tiles[q] is t for q, t in tiles.items())
    assert soil_example.look(sc)["puffs"] == 0 and r.dust.ob.hide_render
    s.dust = 60.0
    s.crumbs = False
    soil.refresh(sc)
    got = soil_example.look(sc)
    assert got["puffs"] > 50 and got["crumbs"] == 0 and not r.dust.ob.hide_render
    s.crumbs = True
    s.water = -5.0
    soil.refresh(sc)
    assert soil_example.look(sc)["wet"] == 0 and soil_example.look(sc)["crumbs"] > 100
    s.water = -0.3
    soil.refresh(sc)
    assert soil_example.look(sc)["wet"] > 20


def test_dug_by_hand_looks_the_same_way(sc):
    from fresing_render.blender import animation, joints, live_made, soil, soil_example
    animation.clear_keys(sc)
    sc.frame_set(sc.frame_start)
    for k in range(1, 26):
        joints.set_value(sc.fresing.joints["Share"], soil_example.DOWN * min(k, 8) / 8)
        joints.set_value(sc.fresing.joints["Trencher"], 0.1 * max(k - 8, 0))
        bpy.context.view_layer.update()
        with live_made.updating():
            soil.sync(sc, 0.05)
    got = soil_example.look(sc)
    assert soil.run_of(sc).film is None and got["crumbs"] > 100 and got["prints"] > 50 and got["wet"] > 20 and got["puffs"] == 0
    animation.bake(sc, sc.fresing.animations[0])
    soil.prepare(sc)


def test_each_kind_has_a_look_of_its_own(sc):
    from fresing_render.blender import soil, soil_look
    names = {k: soil_look.material(v) for k, v in soil.KINDS.items()}
    assert len({m.name for m in names.values()}) == len(soil.KINDS) == 5
    tone = [np.array(soil_look.swatch(v)) for v in soil.KINDS.values()]
    assert min(np.abs(a - b).sum() for i, a in enumerate(tone) for b in tone[:i]) > 0.015


def test_nothing_of_it_is_saved(sc, tmp_path):
    from fresing_render.blender import soil, soil_example
    sc.frame_set(70)
    path = str(tmp_path / "look.blend")
    want = shown(sc)
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    assert os.path.getsize(path) < 12e6
    assert all(np.array_equal(a, want[k]) for k, a in shown(sc).items())         # (and what is on screen is back after the save)
    bpy.ops.wm.open_mainfile(filepath=path)
    s = bpy.context.scene
    assert s.fresing.soil.dust == pytest.approx(60.0)
    soil.prepare(s)
    s.frame_set(70)
    got = shown(s)
    assert got.keys() == want.keys() and all(np.array_equal(got[k], want[k]) for k in want)
    assert soil_example.look(s)["crumbs"] > 100


def test_a_growing_cloud_never_softens_all_at_once():
    """Many puffs of about one width grow a little each picture: the block follows evenly (whole groups used to take the next
    blur in one picture – the cloud jumped in the film)."""
    from fresing_render.core import soil_air as A
    rng = np.random.default_rng(3)
    P = np.zeros((300, max(A.M, A.WIDE, A.WET) + 1))
    P[:, :3] = rng.uniform((-1.5, -1.5, 0.0), (1.5, 1.5, 0.8), (300, 3))
    P[:, A.M], P[:, A.WET] = 1e-3, 1.0
    cell, changes, before = 0.14, [], None
    for w in np.linspace(0.15, 0.60, 120):
        P[:, A.WIDE] = w * w * rng.uniform(0.98, 1.02, 300) if before is None else P[:, A.WIDE] * 0 + w * w
        B, o = A.box(P, cell, 0.0, 1.0)
        big = np.zeros((90, 90, 90), np.float32)
        i = np.round(o / cell).astype(int) + 45
        big[i[2]:i[2] + B.shape[0], i[1]:i[1] + B.shape[1], i[0]:i[0] + B.shape[2]] = B
        if before is not None:
            changes.append(float(np.abs(big - before).sum()))
        before = big
    c = np.array(changes[2:])
    assert c.sum() > 50 and c.max() < 0.05 * c.sum(), np.round(c, 2)            # (it was a third of it all in one picture)


def test_one_low_puff_does_not_cut_the_cloud_off():
    """Task 0925: beside a slot 4 m deep the block was too low for all of it and went up from the LOWEST puff: one that sank by a hair took the
    cloud over it away, for that picture. And a pit too deep for any block: the block lies where the soil is."""
    rng = np.random.default_rng(925)
    P = np.zeros((2000, 8), np.float32)
    P[:, :3] = rng.normal((0, 0, -0.5), (1.5, 1.5, 0.4), (2000, 3))
    P[:, SA.M], P[:, SA.WIDE], P[:, SA.WET] = 1e-4, 0.05, 1.0
    for low in (-4.2, -5.0, -9.0, -30.0):
        sums = []
        for z in np.linspace(low, low - 0.6, 7):
            P[0, :3] = 0.0, 0.0, z
            P[0, SA.M] = 1e-6
            c = SA.cell_of(P, 0.14)                                          # (as the app does: larger cells for a deep block)
            sums.append(float(SA.box(P, c, 0.3, 1.0)[0].sum()) * c ** 3)
        assert min(sums) > 0.98 * max(sums) and min(sums) > 0.1, (low, sums)


def test_a_cloud_too_thin_to_see_costs_nothing(monkeypatch):
    """Task 0925: the block was worked out whole before it said "nothing to see"."""
    rng = np.random.default_rng(3)
    P = np.zeros((3000, 8), np.float32)
    P[:, :3] = rng.uniform((-5, -5, -3), (5, 5, -2), (3000, 3))
    P[:, SA.WIDE], P[:, SA.WET] = rng.uniform(0.02, 0.6, 3000), 1.0
    seen = 0
    for mass in np.geomspace(1e-9, 1e-3, 19):                                 # it never takes away what would be seen
        P[:, SA.M] = mass
        sure = SA.nothing(P, 0.14, 0.3, 1.0)
        with monkeypatch.context() as m:
            m.setattr(SA, "nothing", lambda *_a: False)
            got = SA.box(P, 0.14, 0.3, 1.0)
        assert not (sure and got is not None)
        seen += got is not None
    assert 0 < seen < 19
    P[:, SA.M] = 1e-9
    monkeypatch.setattr(SA, "_blur", lambda *_a: pytest.fail("the cloud was worked out"))
    assert SA.box(P, 0.14, 0.3, 1.0) is None
    P[:, SA.M] = 1.0
    assert SA.box(P, 0.14, 0.3, 0.0) is None                                 # (the cloud is switched off)


def test_the_cheap_cloud_is_the_same_cloud():
    """Task 0920: ``box`` blurs only the cells the puffs reach, with one matrix a side. Here the slow way: every puff's eight cells over the whole
    block, three boxes a side."""
    rng = np.random.default_rng(920)

    def boxes(a, w):
        for ax in range(3):
            for _ in range(3):
                a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, w), np.full(2 * w + 1, 1.0 / (2 * w + 1)), "valid"), ax, a)
        return a
    for trial in range(4):
        n = 25
        P = np.zeros((n, 8), np.float32)
        P[:, :2], P[:, 2] = rng.normal(0, 1.2, (n, 2)), rng.uniform(-3.0 * (trial % 2), 1.0, n)
        P[:, SA.M], P[:, SA.WIDE], P[:, SA.WET] = rng.uniform(1e-4, 3e-3, n), rng.uniform(0.005, 0.8, n), rng.random(n) < 0.5 * (trial > 1)
        cell = 0.2
        got, o = SA.box(P, cell, 0.9, 1.1)
        want = np.zeros(got.shape)
        have = [r * (r + 1.0) for r in SA.SOFT]
        for wet, thick in ((False, 0.9), (True, 1.1)):
            total = np.zeros(got.shape)
            for p in P[(P[:, SA.WET] > 0.5) == wet]:
                w2 = min(max(float(p[SA.WIDE]) / cell ** 2, have[0]), have[-1])
                k = max(i for i in range(len(have) - 1) if have[i] <= w2)
                up = (w2 - have[k]) / (have[k + 1] - have[k])
                g = (p[:3] - o) / cell
                b = np.floor(g).astype(int)
                one = np.zeros(got.shape)
                for c in np.ndindex(2, 2, 2):
                    i = b + c
                    if (i >= 0).all() and (i < got.shape[::-1]).all():
                        one[i[2], i[1], i[0]] += float(np.where(c, g - b, 1 - (g - b)).prod()) * float(p[SA.M]) / cell ** 3
                for level, share in ((k, 1 - up), (k + 1, up)):
                    if share > 0:
                        total += share * boxes(one, SA.SOFT[level])
            want += SA.CAP * thick * (1 - np.exp(-total * SA.THICK[wet] / SA.CAP))
        seen = want > 0.005
        seen[-1] = False
        assert seen.sum() > 100 and np.abs(got - want)[seen].max() < 1e-4


def test_a_cloud_over_a_deep_slot_does_not_jump():
    """Task 0920: a chain moves soil anywhere between the top and the bottom of a slot 13 m deep. What one puff does in its first picture
    must not change the size of the cells nor where the block starts: the cloud became twice as coarse in single pictures."""
    rng = np.random.default_rng(3)
    born = {k: np.column_stack([rng.normal(0, 0.4, (14, 2)), rng.uniform(-13.0 if k % 3 else -9.0, -0.5, 14), np.full(14, 0.002),
                                14 * k + np.arange(14)]).astype(np.float32) for k in range(80)}
    a = SA.Air("Dry sand", 25.0, born, water=3.0, dust=0.0, sight=2.0, ground=lambda x, y: np.zeros(len(x)))
    seen = []
    for k in range(50, 80):
        P = a.at(k)
        c = SA.cell_of(P, 0.14)
        B, o = SA.box(P, c, 0.0, 1.5, None, SA.MOST, 3.0)
        seen.append((c, o[2], float(B.sum() * c ** 3)))
        assert P[:, 2].min() >= 0.03 - 1e-5, k                                           # (it hangs over the slot, not 13 m down in it)
    cells, starts, soil = zip(*seen)
    assert set(cells) == {0.14}
    assert max(abs(p - q) for p, q in zip(starts, starts[1:])) < 0.15
    assert max(abs(p / q - 1) for p, q in zip(soil, soil[1:])) < 0.05


@pytest.mark.parametrize("deep", (1.0, 7.0))
def test_no_cloud_stands_over_the_water(deep):
    """Task 0920: the cloud ends at the sea's surface, however wide it spread; below it stays, a little thinner just under the surface. Dust in the air stays."""
    rng = np.random.default_rng(4)
    P = np.zeros((400, 8), np.float32)
    P[:, :2], P[:, 2] = rng.normal(0, 0.8, (400, 2)), rng.uniform(-2.1 - deep, -2.18, 400)
    P[:, SA.M], P[:, SA.WIDE], P[:, SA.WET] = 4e-3, 0.6, 1.0
    free, a = SA.box(P, 0.14, 0.0, 1.5)
    assert free[a[2] + 0.14 * np.arange(len(free)) > -2.1].sum() > 0.01 * free.sum()       # (what it was)
    got, o = SA.box(P, 0.14, 0.0, 1.5, None, SA.MOST, -2.1)
    z, za = o[2] + 0.14 * np.arange(len(got)), a[2] + 0.14 * np.arange(len(free))
    assert got[z > -2.1].max(initial=0.0) == 0.0 and got[(z > -2.4) & (z < -2.2)].max() > 0.05
    same = [(k, int(np.argmin(np.abs(za - h)))) for k, h in enumerate(z) if h < -2.3 and k >= 8 and np.abs(za - h).min() < 1e-6]
    same = [(k, q) for k, q in same if z[k] > -2.9]                                        # (a block lacks what spreads in from below it)
    assert len(same) > 1
    for k, q in same:
        assert np.abs(got[k] - free[q]).max() < 0.1 * free.max()
    dry = P.copy()
    dry[:, SA.WET] = 0.0
    assert np.array_equal(SA.box(dry, 0.14, 1.0, 1.5)[0], SA.box(dry, 0.14, 1.0, 1.5, None, SA.MOST, -2.1)[0])


def test_slot_colour_and_wetness_follow_the_cut_even_where_it_has_closed():
    from fresing_render.blender import soil_look
    from tests.test_soil_slot import digger, go
    sim = digger("Wet sand", C.Slot(shuts=1, within=3), depth=1.6, width=0.8, lean=0.6)
    go(sim, 12)
    p = sim.f.profile(np.array([2., 11.]), np.array([0., 0.]))
    assert p.slot.all() and not p.open[0] and p.open[1]
    from fresing_render.blender import soil_draw
    tile = soil_draw.numbers(sim.f, (0, 0))
    assert (tile[2 * soil_draw.N:, :, 2] < 0).any(), "the filled strip was lost"
    ng = soil_look._group("Wet sand")
    inputs = {n.attribute_name for n in ng.nodes if n.type == "ATTRIBUTE" and n.outputs["Fac"].is_linked}
    assert {"fr_trench", "fr_slot", "fr_soil"} <= inputs
