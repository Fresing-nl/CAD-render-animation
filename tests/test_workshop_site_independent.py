"""Task 0630a – the independent tester's checks of buildings outdoors (``core/workshop_site.py`` and the levels in
``core/workshop.py``), written from ``tasks/0630_prep/DESIGN.md`` and ``tasks/0627/TERRAIN-API.md`` §3–4, not from the
code. Pure Python, no Blender. A test marked "FAULT:" shows a fault in the code (the design says otherwise, or a raw
exception where a sentence was due)."""
import json
import math

import numpy as np
import pytest

from fresing_render.core import terrain as T
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S
from workshop_0624_cases import shop

WORDS = (W.WorkshopError, S.SiteError, T.TerrainError)
BAD = [float("nan"), float("inf"), -float("inf"), "abc", "1.5", None, [1.0], True]


# ------------------------------------------------------------------------------------------------------------ helpers

def _two(level_office=0.0, store_turn=30.0):
    ws = W.rectangle(26.0, 20.0, 7.0, "pitched", 10.0, name="Hall")
    S.add_building(ws, "office", at=(50.0, 10.0), turn=0.0, level=level_office)
    S.add_building(ws, "store", at=(15.0, 50.0), turn=store_turn, level=0.0)
    return ws


def _terrain(w=140, d=140, step=0.5, centre=(25, 20), amp=4.0):
    t = T.Terrain.new(w, d, step, centre=centre)
    t.hills(amp=amp, scale=45.0, seed=4, keep_flat=0.0, centre=centre)
    return t


def _named(ws, name):
    return next(b for b in S.buildings(ws) if b.name == name)


def _part_tuple(p):
    return (list(p.N), list(p.K), list(p.M), [tuple(map(float, uv)) for uv in p.UV],
            [tuple(map(float, v)) for v in p.V])


def _same_parts(a, b):
    assert set(a) == set(b)
    for n in a:
        assert _part_tuple(a[n]) == _part_tuple(b[n]), n


def _everything(ws, dict_too=True):
    """Every way the workshop is read: buildings, aprons, stamps, parts, check, sync onto a terrain, the dict."""
    bs = S.buildings(ws)
    for b in bs:
        S.aprons(b)
    S.site_stamps(ws)
    W.parts(ws)
    W.parts(ws, "simple")
    W.check(ws)
    t = T.Terrain.new(80, 80, 1.0, centre=(10, 10))
    S.sync(t, ws)
    if dict_too:
        W.from_data(json.loads(json.dumps(W.to_data(ws))))
    return bs


def _curved_with_door():
    """A room with one curved wall carrying a door to the outside."""
    ws = W.Workshop(name="Round")
    a = ws.add_node(0.0, 0.0)
    b = ws.add_node(12.0, 0.0)
    c = ws.add_node(12.0, 8.0)
    d = ws.add_node(0.0, 8.0)
    w1 = ws.add_wall(a, b, 0.3, sync=False, bulge=-0.2)          # bulging outwards (to the right of a -> b)
    ws.add_wall(b, c, 0.3, sync=False)
    ws.add_wall(c, d, 0.3, sync=False)
    ws.add_wall(d, a, 0.3, sync=False)
    ws.sync_rooms()
    for r in ws.rooms:
        r.eaves = 4.0
    ws.openings.append(W.Opening("o1", w1.id, 6.0, 3.0, 3.2, 0.0, "roller"))
    ws.openings.append(W.Opening("o2", w1.id, 2.0, 0.9, 2.1, 0.0, "door"))
    return ws


# --------------------------------------------------------------------------------------------- awkward places on the map

def test_a_building_half_off_the_terrain_syncs_fits_and_never_raises():
    ws = W.rectangle(20.0, 10.0, 5.0, "pitched", 10.0)
    t = _terrain(30, 30, 0.5, centre=(0, 0), amp=2.0)          # the terrain reaches x <= 15; the hall to 20
    b = S.buildings(ws)[0]
    f = S.fit_level(t, b)
    assert math.isfinite(f.level) and isinstance(f.words, str)
    S.set_level(ws, b, f.level)
    done = S.sync(t, ws)
    assert done["added"] == [b.stamp_id]
    assert np.all(np.isfinite(t.h))
    S.sync(t, W.Workshop())
    assert np.all(np.isfinite(t.h))


def test_a_building_wholly_off_the_terrain_changes_nothing_on_it():
    ws = W.rectangle(10.0, 8.0, 4.0, "flat", 0.0)
    S.move_building(ws, S.buildings(ws)[0], 500.0, 500.0)
    t = _terrain(40, 40, 0.5, centre=(0, 0), amp=2.0)
    before = t.h.copy()
    S.sync(t, ws)
    assert np.array_equal(t.h, before)
    f = S.fit_level(t, S.buildings(ws)[0])                    # off the map: still a number and a sentence
    assert math.isfinite(f.level) and f.words


def test_a_building_standing_in_an_open_yard_room_is_one_building_and_its_doors_lead_out():
    """A walled yard (roof "open") with a hall standing in it: the yard + hall are one building (a room standing in
    another), and a door of the hall into the yard counts as outside (DESIGN 3.3 ``Building.doors``)."""
    ws = W.rectangle(40.0, 30.0, 2.5, "flat", 0.0, name="Yard", doors=False)
    ws.rooms[0].roof = "open"
    ids = [ws.add_node(x, y) for x, y in ((10, 10), (25, 10), (25, 20), (10, 20))]
    walls = [ws.add_wall(ids[i], ids[(i + 1) % 4], 0.3, sync=False) for i in range(4)]
    ws.sync_rooms()
    for r in ws.rooms:
        if r.name != "Yard":
            r.roof, r.eaves, r.name = "flat", 5.0, "Hall"
    ws.add_opening(walls[0].id, 7.5, "roller", width=3.0, height=3.5)
    bs = _everything(ws)
    assert len(bs) == 1
    assert len(bs[0].rooms) == 2
    assert [d.id for d in bs[0].doors] == [ws.openings[-1].id]
    d = bs[0].doors[0]
    assert d.out[1] == pytest.approx(-1.0)                  # the wall at y = 10 of the hall: out = -y (into the yard)
    assert f"apron {d.id}" in W.part_names(ws)


def test_a_door_in_a_curved_wall_crashes_nothing():
    ws = _curved_with_door()
    bs = _everything(ws)
    assert len(bs) == 1
    for p in W.parts(ws).values():
        V = np.array(p.V, float)
        assert np.all(np.isfinite(V))
    t = _terrain(60, 60, 0.5, centre=(6, 4), amp=2.0)
    f = S.fit_level(t, bs[0])
    S.set_level(ws, bs[0], f.level)
    S.sync(t, ws)
    assert np.all(np.isfinite(t.h))
    assert S.sync(t, ws) == {"added": [], "moved": [], "removed": []}


def test_two_buildings_touching_at_one_corner_are_two_buildings():
    ws = W.rectangle(10.0, 8.0, 4.0, "flat", 0.0, name="A")
    S.add_building(ws, "shed", at=(12.0, 9.5), turn=0.0)        # 4 x 3: its corner at (10, 8) – the hall's corner
    bs = _everything(ws)
    assert len(bs) == 2
    assert sorted(len(b.rooms) for b in bs) == [1, 1]
    t = _terrain(60, 60, 0.5, centre=(6, 6), amp=1.0)
    S.set_level(ws, _named(ws, "Shed"), 0.8)
    S.sync(t, ws)
    assert len([s for s in t.stamps if s.KIND == "building"]) == 2


def test_two_buildings_sharing_a_wall_are_one_building():
    ws = W.rectangle(10.0, 8.0, 4.0, "flat", 0.0, name="A")
    e = ws.add_node(16.0, 0.0)
    f = ws.add_node(16.0, 8.0)
    ws.add_wall("B", e, 0.3, sync=False)
    ws.add_wall(e, f, 0.3, sync=False)
    ws.add_wall(f, "C", 0.3, sync=False)
    ws.sync_rooms()
    bs = _everything(ws)
    assert len(bs) == 1 and len(bs[0].rooms) == 2
    # one level for both rooms: setting the building's level lifts both
    S.set_level(ws, bs[0], 1.25)
    assert {W.room_level(ws, r) for r in bs[0].rooms} == {1.25}
    assert not [p for p in W.check(ws) if p.code == "levels"]


# -------------------------------------------------------------------------------------------------- big cuts and fills

def test_a_60_m_cut_is_said_in_words_never_raised():
    ws = W.rectangle(20.0, 12.0, 5.0, "flat", 0.0)
    t = T.Terrain.new(80, 80, 0.5, centre=(10, 6))
    t.hills(amp=60.0, scale=20.0, seed=7, keep_flat=0.0, centre=(10, 6))
    t.add_stamp(T.Pad(rect=(-2.0, -2.0, 6.0, 6.0), z=-60.0, id="pit"))     # and a 60 m pit beside it
    b = S.buildings(ws)[0]
    f = S.fit_level(t, b)
    assert f.deepest > S.DEEP
    assert "retaining wall" in f.words
    S.set_level(ws, b, f.level)
    S.sync(t, ws)
    assert np.all(np.isfinite(t.h))


# --------------------------------------------------------------------------------------------------- a yard round a hall

def test_a_yard_drawn_round_a_building_has_no_slab_under_it():
    ws = W.rectangle(20.0, 12.0, 5.0, "flat", 0.0)
    poly = [(-10.0, -10.0), (30.0, -10.0), (30.0, 22.0), (-10.0, 22.0)]
    yid = S.add_yard(ws, poly, "concrete", (0.0, 0.0, 0.0))
    p = W.parts(ws)[f"yard {yid}"]
    V = np.array(p.V, float)
    k = 0
    for n, kind in zip(p.N, p.K):
        face = V[k:k + n]
        k += n
        if kind != "floor":
            continue
        cx, cy = face[:, 0].mean(), face[:, 1].mean()
        assert not (0.0 < cx < 20.0 and 0.0 < cy < 12.0), "a slab face's middle under the hall"
        # no face may reach over the hall's floor either: every corner outside or on the hall's grown outline
        for x, y, _z in face:
            assert not (0.2 < x < 19.8 and 0.2 < y < 11.8), (x, y)
    # the slab's area = the yard's minus the hall's outline (grown by half its wall)
    area = 0.0
    k = 0
    for n, kind in zip(p.N, p.K):
        face = V[k:k + n]
        k += n
        if kind == "floor":
            area += abs(S._area([(x, y) for x, y, _z in face]))
    hall = S.buildings(ws)[0]
    grown = (20.0 + 2 * hall.wall_half) * (12.0 + 2 * hall.wall_half)
    assert area == pytest.approx(40 * 32 - grown, abs=0.5)


def test_a_yard_round_a_building_lets_the_building_win_on_the_ground():
    ws = W.rectangle(20.0, 12.0, 5.0, "flat", 0.0)
    t = _terrain(80, 80, 0.5, centre=(10, 6), amp=2.0)
    b = S.buildings(ws)[0]
    S.set_level(ws, b, 1.0)
    poly = [(-10.0, -10.0), (30.0, -10.0), (30.0, 22.0), (-10.0, 22.0)]
    S.add_yard(ws, poly, "asphalt", (0.3, 0.0, 0.0))
    S.sync(t, ws)
    X, Y = np.meshgrid(np.linspace(1, 19, 10), np.linspace(3, 11, 5))     # away from the doors' aprons
    assert np.allclose(t.height(X.ravel(), Y.ravel()), 1.0 - S.STEP_DOWN, atol=1e-5)    # building (80) over yard (70)


def test_the_ground_under_a_building_near_a_door_stays_at_level_minus_step_down():
    """FAULT (DESIGN R1: "under and round every building the ground is within 2 cm of the level − 0.15 m"): an
    apron's skirt (``_under_apron``: s clamped to 0 behind the wall, weight over ``APRON_SKIRT`` + 0.3) reaches 1.8 m
    INTO the building and lifts the ground there towards the apron's top: 6–12 cm above level − 0.15 under the floor
    behind a roller door (the slab's bottom is level − ``W.SLAB``, so it is hidden – but it is not what R1 says)."""
    ws = W.rectangle(20.0, 12.0, 5.0, "flat", 0.0)
    t = _terrain(80, 80, 0.5, centre=(10, 6), amp=2.0)
    S.set_level(ws, S.buildings(ws)[0], 1.0)
    S.sync(t, ws)
    X, Y = np.meshgrid(np.linspace(0.5, 19.5, 39), np.linspace(0.5, 11.5, 23))
    H = t.height(X.ravel(), Y.ravel())
    assert float(np.max(np.abs(H - (1.0 - S.STEP_DOWN)))) <= 0.02


# --------------------------------------------------------------------------- numbers that are not numbers – in words only

@pytest.mark.parametrize("bad", BAD)
def test_set_level_refuses_in_words(bad):
    ws = _two()
    b = _named(ws, "Office")
    with pytest.raises(WORDS):
        S.set_level(ws, b, bad)


@pytest.mark.parametrize("bad", BAD)
def test_add_building_refuses_in_words(bad):
    for kw in ({"level": bad}, {"turn": bad}, {"at": (bad, 0.0)}, {"at": bad}):
        ws = W.rectangle(10, 8, 4, "flat", 0)
        if bad in ("1.5", True) and "level" not in kw:
            continue          # a text number for the place may be read as the number (float("1.5")): either is fine
        with pytest.raises(WORDS):
            S.add_building(ws, "store", **kw)


def test_add_building_refuses_an_unknown_kind_in_words():
    """FAULT: a list as the kind raises a raw TypeError ("unhashable type: 'list'") from ``kind not in RECIPES``."""
    ws = W.Workshop()
    for kind in ("castle", None, 3, ["hall"]):
        with pytest.raises(WORDS):
            S.add_building(ws, kind)


@pytest.mark.parametrize("bad", BAD)
def test_move_building_refuses_in_words(bad):
    ws = _two()
    b = _named(ws, "Store")
    before = W.to_data(ws)
    for args in ((bad, 0.0), (0.0, bad), (0.0, 0.0, bad)):
        with pytest.raises(WORDS):
            S.move_building(ws, b, *args)
        assert W.to_data(ws) == before                       # nothing moved


@pytest.mark.parametrize("bad", BAD)
def test_add_yard_refuses_in_words(bad):
    ws = W.Workshop()
    ok = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0)]
    for pts, plane in (([(bad, 0.0)] + ok[1:], (0, 0, 0)), (ok, (bad, 0, 0)), (ok, (0, 0, bad)),
                       (ok, bad), (bad, (0, 0, 0))):
        if bad in ("1.5", True) and not isinstance(pts, str):
            continue          # float("1.5") may be read as the number
        with pytest.raises(WORDS):
            S.add_yard(ws, pts, "concrete", plane)
    assert ws.yards == []


def test_add_yard_refuses_odd_shapes_in_words():
    ws = W.Workshop()
    for pts in ([(0, 0, 0), (1, 1, 1), (2, 2, 2)], [(0, 0), (10, 0)], [], [(0, 0), (1, 0), (2, 0)],
                [0, 1, 2], "abc", [(0, 0), (10, 0), (10, 10, 3)]):
        with pytest.raises(WORDS):
            S.add_yard(ws, pts, "concrete", (0, 0, 0))
    for surface in ("grass", None, 4):
        with pytest.raises(WORDS):
            S.add_yard(ws, [(0, 0), (10, 0), (10, 10)], surface, (0, 0, 0))


@pytest.mark.parametrize("bad", BAD)
def test_fit_yard_refuses_in_words(bad):
    """FAULT (with "abc", None, [1.0], and an outline given as text): fit_yard turns every corner into float() before its own check, so a text or
    None corner raises a raw ValueError / TypeError instead of a SiteError."""
    t = _terrain(40, 40, 0.5, centre=(0, 0), amp=1.0)
    ok = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0)]
    if bad is True:
        bad = "x"             # Python's True reads as 1: lenient; test text instead
    with pytest.raises(WORDS):
        S.fit_yard(t, [(bad, 0.0)] + ok[1:]) if bad != "1.5" else S.fit_yard(t, "abc")
    with pytest.raises(WORDS):
        S.fit_yard(t, ok, grade=bad) if bad != "1.5" else S.fit_yard(t, ok, grade=-1)


def test_fit_yard_refuses_odd_shapes_and_at_in_words():
    """FAULT: a corner of three numbers, a bare number for the outline, and an ``at`` that is not three numbers raise
    raw ValueError / TypeError."""
    t = _terrain(40, 40, 0.5, centre=(0, 0), amp=1.0)
    ok = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0)]
    for poly in ([(0, 0, 0), (1, 1, 1), (2, 2, 2)], 5, None, [(0, 0), (1, 0)]):
        with pytest.raises(WORDS):
            S.fit_yard(t, poly)
    for at in ((1.0, 2.0), ("a", 1, 2), (float("nan"), 0, 0), 3):
        with pytest.raises(WORDS):
            S.fit_yard(t, ok, at=at)


def test_a_yard_of_zero_area_on_a_terrain_fits_without_raising_raw():
    t = _terrain(40, 40, 0.5, centre=(0, 0), amp=1.0)
    try:
        c, gx, gy = S.fit_yard(t, [(0.0, 0.0), (5.0, 0.0), (10.0, 0.0)])
        assert all(map(math.isfinite, (c, gx, gy)))
    except WORDS:
        pass


@pytest.mark.parametrize("bad", BAD)
def test_a_room_level_set_by_hand_never_crashes_the_reads(bad):
    """A room's level set straight on the Room (as an old or broken dict could leave it) is built at 0 and named by
    the check – never a raw exception from buildings / parts / check / sync / stamps (the dict read refuses it in
    words)."""
    ws = _two()
    ws.room(_named(ws, "Office").rooms[0]).level = bad
    bs = _everything(ws, dict_too=False)
    with pytest.raises(WORDS):
        W.from_data(W.to_data(ws))
    off = next(b for b in bs if b.name == "Office")
    assert off.level == 0.0
    assert W.room_level(ws, off.rooms[0]) == 0.0


@pytest.mark.parametrize("bad", BAD)
def test_a_room_level_in_a_dict_is_refused_in_words(bad):
    d = W.to_data(_two())
    d["rooms"][1]["level"] = bad
    try:
        ws = W.from_data(json.loads(json.dumps(d, allow_nan=True)))
    except WORDS:
        return
    # read: it must then be a number
    assert isinstance(ws.rooms[1].level, float) and math.isfinite(ws.rooms[1].level)


@pytest.mark.parametrize("bad", BAD + [{"x": 1}])
def test_a_yard_in_a_dict_with_bad_values_is_refused_in_words(bad):
    good = {"id": "y1", "points": [[0, 0], [10, 0], [10, 10]], "surface": "gravel", "plane": [0, 0, 0]}
    for key, val in (("points", [[bad, 0], [10, 0], [10, 10]]), ("plane", [bad, 0, 0]), ("points", bad),
                     ("plane", bad), ("surface", bad), ("id", bad)):
        d = W.to_data(W.rectangle(10, 8, 4, "flat", 0))
        y = dict(good)
        y[key] = val
        d["yards"] = [y]
        try:
            ws = W.from_data(json.loads(json.dumps(d, allow_nan=True)))
        except WORDS:
            continue
        _everything(ws)


@pytest.mark.parametrize("raw", [
    "not a list", [None], [{"id": "y1"}], [{"id": "y1", "points": None}],
    [{"id": "y1", "points": [[0, 0], [1, 0], [1, 1]], "plane": "x"}], 5,
    [{"id": "y1", "points": [[0, 0], [0, 0], [0, 0]]}],
    [{"id": "a", "points": [[0, 0], [10, 0], [10, 10]]}, {"id": "a", "points": [[0, 0], [10, 0], [10, 10]]}],
    [{"id": "", "points": [[0, 0], [10, 0], [10, 10]]}],
    [{"points": [[0, 0], [10, 0], [10, 10]]}],
    [{"id": "y1", "points": [[0, 0], [10, 0], [10, 10]], "surface": "asphalt", "plane": [float("nan"), 0, 0]}],
    [{"id": "y1", "points": [[0, 0], [10, 0], [10, float("inf")]]}],
    [{"id": 7, "points": [[0, 0], [10, 0], [10, 10]]}],
])
def test_check_and_every_read_never_raise_on_broken_yards_set_by_hand(raw):
    """FAULT ([5] / "not a list"): ``to_data`` iterates the yards and raises a raw TypeError, though ``check`` names
    them in words. FAULT (raw7, a yard dict without "surface"): ``yard_part`` reads ``y["surface"]`` while ``_yard_ok``
    / ``plan`` take a missing surface as concrete – ``parts`` raises a raw KeyError."""
    ws = _two()
    ws.yards = raw
    probs = W.check(ws)
    assert all(isinstance(p.sentence(), str) for p in probs)
    for f in (lambda: W.parts(ws), lambda: S.site_stamps(ws), lambda: S.yards(ws), lambda: S.sync(_terrain(60, 60, 1.0), ws),
              lambda: W.to_data(ws)):
        try:
            f()
        except WORDS:
            pass


@pytest.mark.parametrize("level", [float("nan"), float("inf"), 1e7, -1e7, "x", None])
def test_check_never_raises_on_broken_levels(level):
    ws = _two()
    for r in ws.rooms:
        r.level = level
    probs = W.check(ws)
    assert all(isinstance(p.sentence(), str) for p in probs)


# ------------------------------------------------------------------------------------------------------ the dict & JSON

def test_levels_yards_and_more_go_round_the_dict_and_json():
    ws = _two(level_office=1.37)
    S.set_level(ws, _named(ws, "Store"), -0.42)
    S.add_yard(ws, [(-2, -14), (28, -14), (28, -1), (-2, -1)], "asphalt", (0.1, 0.01, -0.02))
    S.add_yard(ws, [(30, -14), (40, -14), (40, -4)], "gravel", (0.0, 0.0, 0.0))
    ws.yards[0]["note"] = "kept"                              # a newer version's extra key on a yard
    d = W.to_data(ws)
    text = json.dumps(d)
    ws2 = W.from_data(json.loads(text))
    assert json.dumps(W.to_data(ws2)) == text
    assert [r.level for r in ws2.rooms] == [r.level for r in ws.rooms]
    assert ws2.yards[0]["note"] == "kept"
    _same_parts(W.parts(ws), W.parts(ws2))
    t1, t2 = _terrain(), _terrain()
    S.sync(t1, ws)
    S.sync(t2, ws2)
    assert np.array_equal(t1.h, t2.h) and np.array_equal(t1.paint, t2.paint)


def test_a_dict_without_yards_or_levels_reads_as_level_0_and_writes_no_yards():
    ws = W.rectangle(10, 8, 4, "flat", 0)
    d = W.to_data(ws)
    assert "yards" not in d
    for r in d["rooms"]:
        r.pop("level", None)
    ws2 = W.from_data(d)
    assert [r.level for r in ws2.rooms] == [0.0]
    assert ws2.yards == []


# ------------------------------------------------------------------------------------------------------ sync and stamps

def test_a_second_sync_changes_nothing():
    ws = _two(level_office=1.1)
    S.add_yard(ws, [(-2, -14), (28, -14), (28, -1), (-2, -1)], "concrete", (0.0, 0.0, 0.0))
    t = _terrain()
    first = S.sync(t, ws)
    assert len(first["added"]) == 4
    h, p = t.h.copy(), t.paint.copy()
    assert S.sync(t, ws) == {"added": [], "moved": [], "removed": []}
    assert np.array_equal(t.h, h) and np.array_equal(t.paint, p)


def test_sync_leaves_other_stamps_alone():
    ws = _two()
    t = _terrain()
    t.add_stamp(T.Pad(rect=(0.0, 0.0, 4.0, 4.0), z=0.0, id="pad"))
    t.add_stamp(T.Bump(a=(60.0, -20.0), b=(64.0, -20.0), id="bump 1"))
    S.sync(t, ws)
    S.sync(t, W.Workshop())
    assert sorted(s.id for s in t.stamps) == ["bump 1", "pad"]


def test_stamps_read_back_from_the_store_and_nothing_to_change():
    ws = _two(level_office=0.9)
    S.move_building(ws, _named(ws, "Store"), 3.0, -2.0, turn=12.5)
    S.add_yard(ws, [(-2, -14), (28, -14), (28, -1), (-2, -1)], "asphalt", (0.05, 0.012, -0.008))
    S.add_yard(ws, [(60, 40), (75, 40), (70, 55)], "gravel", (0.3, 0.0, 0.0))
    t = _terrain()
    S.sync(t, ws)
    text = T.store_text(t)
    t2 = T.from_store(text)
    assert np.array_equal(t2.h, t.h) and np.array_equal(t2.paint, t.paint)
    assert sorted(s.id for s in t2.stamps) == sorted(s.id for s in t.stamps)
    for a in t.stamps:
        b = t2.stamp(a.id)
        assert a.to_data() == b.to_data()
    assert S.sync(t2, ws) == {"added": [], "moved": [], "removed": []}
    assert T.store_text(t2) == text


def test_removing_every_building_and_yard_gives_the_ground_back_bit_for_bit():
    ws = _two(level_office=2.0)
    S.add_yard(ws, [(-2, -14), (28, -14), (28, -1), (-2, -1)], "asphalt", (0.05, 0.012, -0.008))
    t = _terrain()
    t.paint_dab(2, 10.0, 10.0, 6.0)                         # the user's own paint and a raise under the hall
    t.dab("raise", 12.0, 8.0, 5.0, 0.7)
    h, p = t.h.copy(), t.paint.copy()
    S.sync(t, ws)
    assert not np.array_equal(t.h, h)
    for b in S.buildings(ws):                                # one by one, as the Remove button does
        S.remove_building(ws, b)
        S.sync(t, ws)
    S.remove_yard(ws, "y1")
    S.sync(t, ws)
    assert ws.rooms == [] and ws.walls == [] and ws.nodes == {}
    assert np.array_equal(t.h, h) and np.array_equal(t.paint, p)
    assert [s for s in t.stamps if s.KIND in ("building", "yard")] == []


def test_remove_one_building_takes_its_stamp_only():
    ws = _two()
    t = _terrain()
    S.sync(t, ws)
    st = _named(ws, "Store")
    S.remove_building(ws, st)
    done = S.sync(t, ws)
    assert done == {"added": [], "moved": [], "removed": [st.stamp_id]}
    assert len(S.buildings(ws)) == 2


def test_the_same_calls_give_bit_identical_ground():
    def run():
        ws = _two(level_office=1.234)
        S.add_yard(ws, [(-2, -14), (28, -14), (28, -1), (-2, -1)], "asphalt", (0.05, 0.012, -0.008))
        t = _terrain()
        S.sync(t, ws)
        b = _named(ws, "Store")
        S.set_level(ws, b, S.fit_level(t, b, own=b.stamp_id).level)
        S.move_building(ws, _named(ws, "Store"), 2.0, 1.0, turn=7.0)
        S.sync(t, ws)
        return t.h.copy(), t.paint.copy(), T.store_text(t)
    a, b = run(), run()
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]) and a[2] == b[2]


def test_moving_there_and_back_leaves_no_mark():
    ws = _two()
    t = _terrain()
    S.sync(t, ws)
    h0, p0 = t.h.copy(), t.paint.copy()
    S.move_building(ws, _named(ws, "Office"), 7.5, -3.0)
    S.sync(t, ws)
    S.move_building(ws, _named(ws, "Office"), -7.5, 3.0)
    done = S.sync(t, ws)
    assert np.allclose(t.h, h0, atol=1e-9) and np.allclose(t.paint, p0, atol=1e-9)
    assert done["moved"] in ([], [_named(ws, "Office").stamp_id])


def test_stamp_shape_is_exact_at_any_points_the_same_as_the_grid():
    ws = _two(level_office=0.7)
    t = _terrain()
    S.sync(t, ws)
    x0, y0 = t.origin
    j, i = 37, 81                                            # a grid point
    x, y = x0 + i * t.step, y0 + j * t.step
    assert float(t.height_fine(np.array([x]), np.array([y]))[0]) == pytest.approx(float(t.h[j, i]), abs=1e-6)


# ----------------------------------------------------------------------------------------- the ground under a building

def test_the_ground_round_a_lifted_building_is_flat_step_down_under_its_floor():
    ws = _two(level_office=3.0)
    t = _terrain()
    S.sync(t, ws)
    b = _named(ws, "Office")
    X, Y = S._samples(b.polys, 0.25, b.wall_half + 0.5)
    H = t.height_fine(X, Y)                                  # exact (the grid's bilinear blurs the skirt's edge)
    away = np.array([all(not (a.local(np.array([x]), np.array([y]))[0][0] > -2.0
                               and abs(a.local(np.array([x]), np.array([y]))[1][0]) < a.half_w + 1.8)
                         for a in S.aprons(b)) for x, y in zip(X, Y)])
    assert np.allclose(H[away], 3.0 - S.STEP_DOWN, atol=1e-5)          # t.h is float32


def test_aprons_point_out_and_slope_down_two_percent():
    ws = _two(level_office=1.0)
    for b in S.buildings(ws):
        for a in S.aprons(b):
            assert a.z0 == pytest.approx(b.level - S.APRON_TOP)
            assert a.z0 - a.z1 == pytest.approx(min(S.APRON_FALL * a.depth, S.STEP_DOWN - S.APRON_TOP))
            mx, my = b.middle
            ox, oy = a.origin
            assert (ox - mx) * a.out[0] + (oy - my) * a.out[1] > 0     # away from the building


# ------------------------------------------------------------------------------------------------ levels in the core

def _faces(p):
    V = np.array(p.V, float).reshape(-1, 3)
    out, k = [], 0
    for n in p.N:
        out.append(V[k:k + n])
        k += n
    return out


def _lifted_building_case():
    """The 0624 shop (saw-tooth, steel, mezzanine, markings, single columns) plus a store across the yard; the shop
    building is lifted."""
    ws = shop()
    ws.columns.append(W.Column("c1", 30.0, 10.0))           # a single column in the shop
    ws.rooms[0].lamps = "highbay"
    S.add_building(ws, "store", at=(80.0, 60.0), turn=20.0)
    return ws


def test_every_part_of_a_lifted_building_is_its_level_0_part_lifted_vertex_for_vertex():
    L = 2.75
    ws0, ws1 = _lifted_building_case(), _lifted_building_case()
    main = next(b for b in S.buildings(ws1) if "hall" in b.rooms)
    S.set_level(ws1, main, L)
    p0, p1 = W.parts(ws0), W.parts(ws1)
    assert set(p0) == set(p1)
    store = next(b for b in S.buildings(ws0) if "hall" not in b.rooms)
    sx, sy = store.middle
    kinds = set()
    for name in p0:
        a, b = p0[name], p1[name]
        assert a.N == b.N and a.K == b.K and a.M == b.M, name
        if not name.startswith("apron "):          # aprons: see the next test
            assert [tuple(u) for u in a.UV] == [tuple(u) for u in b.UV], name
        for fa, fb in zip(_faces(a), _faces(b)):
            assert np.array_equal(fa[:, :2], fb[:, :2]), name
            far = math.hypot(fa[:, 0].mean() - sx, fa[:, 1].mean() - sy) < 20.0     # a face of the store
            dz = 0.0 if far else L
            assert np.allclose(fa[:, 2] + dz, fb[:, 2], atol=1e-9, rtol=0), name
        kinds.add(name.split(" ")[0])
    assert {"wall", "node", "floor", "roof", "opening", "columns", "lamps", "apron", "markings"} <= kinds
    assert any(n.startswith(("mezzanine", "mezz")) for n in p0), sorted(p0)
    assert any(n.startswith("steel") for n in p0) or any("steel" in n for n in p0), sorted(p0)


def test_an_aprons_uvs_stay_when_its_building_goes_up():
    """FAULT (minor; ``Part.lift``: "the UVs stay – a look stands on its floor"): an apron's (and a yard slab's) edge
    faces take the WORLD z as their v (``apron_part``: ``(0.0, z0 - APRON_THICK)``), so the same apron one level up
    gets other UVs – its edge's concrete texture slides with the level, unlike every other part."""
    ws0, ws1 = W.example(), W.example()
    for r in ws1.rooms:
        r.level = 1.5
    a0, a1 = W.parts(ws0)["apron o1"], W.parts(ws1)["apron o1"]
    assert [tuple(u) for u in a0.UV] == [tuple(u) for u in a1.UV]


def test_core_numbers_stand_on_the_level():
    ws0, ws1 = _lifted_building_case(), _lifted_building_case()
    main = next(b for b in S.buildings(ws1) if "hall" in b.rooms)
    S.set_level(ws1, main, 1.5)
    for rid in ("hall", "shop"):
        a, b = W.lamp_points(ws0, rid), W.lamp_points(ws1, rid)
        assert len(a) == len(b)
        assert all(p[2] + 1.5 == pytest.approx(q[2]) for p, q in zip(a, b))
        a, b = W.column_points(ws0, rid), W.column_points(ws1, rid)
        assert all(p[2] + 1.5 == pytest.approx(q[2]) for p, q in zip(a, b))
        assert W.room_level(ws1, rid) == 1.5
        assert W.room_frame(ws1, rid).level == 1.5 and W.room_frame(ws0, rid).level == 0.0
    for o in ws1.openings:
        if o.wall in main.walls and o.kind != "window":
            try:
                spec = W.opening_spec(ws1, o.id)
            except W.WorkshopError:
                continue
            assert spec["level"] == 1.5


def test_rebuild_in_place_after_a_level_change_equals_a_fresh_build():
    for case in (_lifted_building_case, lambda: _two()):
        ws = case()
        old = W.parts(ws)
        b = S.buildings(ws)[-1]
        S.set_level(ws, b, 1.9)
        named = W.changes(ws, level=b.rooms[0])
        assert {f"floor {r}" for r in b.rooms} <= named
        assert {f"apron {a.door}" for a in S.aprons(b)} <= named
        new = W.parts(ws, only=named)
        merged = {**old, **new}
        fresh = W.parts(ws)
        _same_parts(merged, fresh)


def test_changes_of_a_level_name_nothing_of_the_other_buildings():
    ws = _two()
    b = _named(ws, "Office")
    S.set_level(ws, b, 1.0)
    named = W.changes(ws, level=b.rooms[0])
    others = [x for x in S.buildings(ws) if x.id != b.id]
    for o in others:
        for r in o.rooms:
            assert f"floor {r}" not in named
        for w in o.walls:
            assert f"wall {w}" not in named


def test_a_level_change_of_the_yard_building_rebuilds_its_yard_in_place():
    ws = _two()
    yid = S.add_yard(ws, [(-2, -14), (28, -14), (28, -1), (-2, -1)], "asphalt", (0.0, 0.0, 0.0))
    old = W.parts(ws)
    S.set_yard(ws, yid, plane=(0.4, 0.01, 0.0))
    named = W.changes(ws, yard=yid)
    assert named == {f"yard {yid}"}
    _same_parts({**old, **W.parts(ws, only=named)}, W.parts(ws))


def test_a_curved_wall_building_lifted_is_its_level_0_build_lifted():
    ws0, ws1 = _curved_with_door(), _curved_with_door()
    for r in ws1.rooms:
        r.level = 0.8
    p0, p1 = W.parts(ws0), W.parts(ws1)
    assert set(p0) == set(p1)
    for n in p0:
        A = np.array(p0[n].V, float)
        B = np.array(p1[n].V, float)
        assert np.allclose(A[:, 2] + 0.8, B[:, 2], atol=1e-9), n


# ------------------------------------------------------------------------------------------------------ odd edits

def test_add_building_on_top_of_another_does_not_raise_raw():
    ws = W.rectangle(30.0, 20.0, 8.0, "pitched", 8.0)
    try:
        S.add_building(ws, "office", at=(15.0, 10.0))           # straight on top of the hall
    except WORDS:
        return
    _everything(ws)


def test_move_building_of_a_stale_building_does_not_raise_raw():
    ws = _two()
    b = _named(ws, "Store")
    S.remove_building(ws, b)
    try:
        S.move_building(ws, b, 1.0, 1.0)
        S.set_level(ws, b, 1.0)
    except WORDS:
        pass
    _everything(ws)


def test_fit_level_on_an_empty_building_refuses_in_words():
    b = S.Building("x", "x", [], [], [], 0.0, {0.0}, 0.15)
    with pytest.raises(WORDS):
        S.fit_level(_terrain(40, 40, 0.5, centre=(0, 0), amp=1.0), b)
