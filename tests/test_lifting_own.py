"""Task 0605 (Lifting lane O1): your own lifting gear, the core – ``core/lifting_own.py``, the format 1.1 additions in
``core/lifting_library.py`` / ``core/lifting_gear.py`` and the test models of ``tools/make_test_gear.py``.

The finder on seven models (three tidy, four awkward: welded as one part and named "Part1", holes in plates, six hole
positions, a tube drawn solid, hooks named in none of the listed words): every real lift point found, **no wrong
ticked point**; every check's words and level; positions and the top sling angle limit; the library 1.0 <-> 1.1 both
ways; the project's copy. Plain Python: the importer reads the STEP files, no Blender.
"""

from __future__ import annotations

import copy
import json
import math
import os
import sys
import time

import numpy as np
import pytest

pytest.importorskip("OCP")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import make_test_gear as maker  # noqa: E402
from fresing_render.core import lifting_gear as LG  # noqa: E402
from fresing_render.core import lifting_library as LL  # noqa: E402
from fresing_render.core import lifting_own as LO  # noqa: E402
from fresing_render.importer import step_reader  # noqa: E402

NAMES = maker.NAMES
TOL = 0.0005                    # m: a found point lies within half a millimetre of the real one


@pytest.fixture(scope="module")
def caches(tmp_path_factory):
    """Every test model read once by the importer (draft facets, as "Pick a STEP file" does)."""
    out = {}
    for name in NAMES:
        folder = tmp_path_factory.mktemp(name)
        step_reader.read_step(os.path.join(HERE, "data", maker.file_name(name)), str(folder), "draft")
        out[name] = str(folder)
    return out


@pytest.fixture(scope="module")
def parts(caches):
    return {name: LO.parts_from_cache(folder) for name, folder in caches.items()}


@pytest.fixture(scope="module")
def items(parts, caches):
    return {name: LO.make(parts[name], name=LO.model_name(caches[name]), made_from=maker.file_name(name))
            for name in NAMES}


def m(points_mm) -> np.ndarray:
    return np.array(points_mm, float).reshape(-1, 3) / 1000.0


def near(p, points) -> bool:
    return len(points) > 0 and float(np.min(np.linalg.norm(points - np.array(p, float), axis=1))) <= TOL


def typed(item: LO.OwnItem, wll: float = 10.0) -> LO.OwnItem:
    """A copy of a made item with what the user types: its WLL (every position's)."""
    it = copy.deepcopy(item)
    if it.positions:
        for i, p in enumerate(it.positions):
            p.wll = wll - i
    else:
        it.wll = wll
    return it


# --- the test models ------------------------------------------------------------------------------------------------

def test_the_shipped_copies_are_the_test_data():
    total = 0
    for name in NAMES:
        fn = maker.file_name(name)
        with open(os.path.join(ROOT, "fresing_render", "data", fn), "rb") as a, \
                open(os.path.join(HERE, "data", fn), "rb") as b:
            assert a.read() == b.read(), f"copy tests/data/{fn} to fresing_render/data/"
        total += os.path.getsize(os.path.join(HERE, "data", fn))
    assert total < 1500 * 1024


def test_the_maker_checks_itself():
    maker.check(say=lambda *_: None)
    assert set(maker.TIDY) < set(NAMES) and len(NAMES) == 7


def test_the_awkward_models_are_awkward(parts):
    """What the owner asked for: CAD default names, eyes that are holes in a plate with no part of their own, six
    hole positions, a hollow section drawn solid, hooks named in none of the listed words."""
    assert sorted(p.name for p in parts["welded"]) == ["Body3", "Part1"]
    assert all(LO.is_default_name(p.name) for p in parts["welded"] + parts["adjust"])
    assert len(parts["adjust"]) == 1 and len(maker.truth("adjust")["bottom"]) == 6
    t = maker.truth("hollow")
    assert t["mass_true_kg"] < 0.3 * t["mass_kg"]
    odd = [p.name for p in parts["oddhooks"]]
    assert not any(LO.named(n, LO.HOOK_WORDS) or LO.named(n, LO.EYE_WORDS) for n in odd), odd


# --- the finder -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", NAMES)
def test_every_lift_point_is_found_and_no_ticked_point_is_wrong(name, items):
    it, t = items[name], maker.truth(name)
    top, bottom, spare = m(t["top"]), m(t["bottom"]), m(t["top_spare"])
    ticked_top, ticked_bottom = it.ticked("top"), it.ticked("bottom")
    for p in top:
        assert near(p, np.array([q.p for q in ticked_top]).reshape(-1, 3)), (name, "top point missed", p)
    for p in bottom:
        assert near(p, np.array([q.p for q in ticked_bottom]).reshape(-1, 3)), (name, "bottom point missed", p)
    for q in ticked_top:
        assert near(q.p, top), (name, "a wrong ticked top point", q.p, q.why)
    for q in ticked_bottom:
        assert near(q.p, bottom), (name, "a wrong ticked bottom point", q.p, q.why)
    assert len(ticked_top) == len(top) and len(ticked_bottom) == len(bottom)
    spares = [q for q in it.top if q.spare]
    assert len(spares) == len(spare) and all(near(q.p, spare) and not q.sure for q in spares)
    assert not any(q.sure for q in it.left_out)
    assert it.kind == t["kind"]


@pytest.mark.parametrize("name", NAMES)
def test_the_holes_real_size_is_measured(name, items):
    """The bore of every hole point is the hole's own Ø (not the largest round face on its line), the plate its
    thickness; hooks and bows have none."""
    it, t = items[name], maker.truth(name)
    for pts, truth, bores in ((it.ticked("top"), m(t["top"]), t["bore_top"]),
                              (it.ticked("bottom"), m(t["bottom"]), t["bore_bottom"])):
        for q in pts:
            k = int(np.argmin(np.linalg.norm(truth - np.array(q.p), axis=1)))
            if bores[k] is None:
                assert q.bore is None and q.kind in ("hook", "bow")
            else:
                assert q.kind == "hole" and abs(1000 * q.bore - bores[k]) < 0.5, (name, q.name, q.bore)
                assert q.plate and 0.01 <= q.plate <= 0.12


def test_decoys_are_grey_rows_or_left_alone(items):
    """Holes that are not lift points: a bolted flange's 16 holes are ONE grey row, a tube's bore and holes at mid
    height are never ticked."""
    rows = items["hollow"].left_out
    pattern = [q for q in rows if q.kind == "pattern"]
    assert len(pattern) == 1 and pattern[0].count == 16 and not pattern[0].sure
    assert "bolted joint" in pattern[0].why and abs(1000 * pattern[0].bore - 22.0) < 0.5
    for name in NAMES:
        it = items[name]
        H = it.hi[2] - it.lo[2]
        for q in it.ticked("top") + it.ticked("bottom"):
            assert q.p[2] >= it.hi[2] - LO.BAND * H - 1e-9 or q.p[2] <= it.lo[2] + LO.BAND * H + 1e-9


def test_names_of_the_points(items):
    assert [q.name for q in items["hframe"].ticked("top")] == ["PADEYE TOP"]
    assert sorted(q.name for q in items["hframe"].ticked("bottom")) == ["HAKEN D", "HIJSHAAK C", "HOOK A", "HOOK B"]
    assert [q.name for q in items["welded"].top] == ["Top 1", "Top 2", "Top 3", "Top 4"]
    assert [q.name for q in items["welded"].bottom] == ["A", "B", "C", "D"]
    odd = [q.name for q in items["oddhooks"].bottom]
    assert "LASTAUFNAHME" in odd and "Component7" not in odd           # a CAD default name says nothing: "B"
    assert all("and its name" in q.why for q in items["hframe"].ticked("bottom"))
    assert not any("its name" in q.why for q in items["oddhooks"].ticked("bottom"))


def test_a_yokes_other_top_holes_are_spares(items):
    it = items["yoke"]
    assert [q.sure for q in it.top] == [False, True, False] and [q.spare for q in it.top] == [True, False, True]
    assert abs(it.ticked("top")[0].p[0]) < TOL and it.kind == "YOKE"
    assert all("centre of gravity" in q.why for q in it.top if q.spare)


def test_six_holes_in_a_row_are_three_positions(items):
    it = items["adjust"]
    assert [(p.name, p.bottom) for p in it.positions] == [("4 m", [0, 5]), ("3 m", [1, 4]), ("2 m", [2, 3])]
    assert [p.bottom for p in it.positions] == maker.truth("adjust")["positions"]
    assert all(p.wll is None and p.top_sling_angle_max is None for p in it.positions)
    assert [len(items[n].positions) for n in NAMES if n != "adjust"] == [0] * 6


def test_nothing_is_guessed(items):
    """WLLs and the sling angle limit are empty until typed; the item cannot be saved without them."""
    for name, it in items.items():
        assert it.wll is None and it.top_sling_angle_max is None and it.mass_plate is None
        assert all(q.wll is None for q in it.top + it.bottom + it.left_out)
        ids = [c.id for c in LO.checks(it)]
        assert ("no_position_wll" if it.positions else "no_wll") in ids
        with pytest.raises(LO.OwnError, match="never guesses"):
            LO.item_data(it)


def test_a_turned_and_moved_model_gives_the_same_points(parts):
    """The finder works in world coordinates: turned 37° about the plumb and moved 40 m away, the same points."""
    a = math.radians(37.0)
    Q = np.eye(4)
    Q[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    Q[:3, 3] = (40.0, -25.0, 3.0)
    for name in ("hframe", "welded", "adjust", "yoke"):
        base = LO.make(parts[name])
        moved = LO.make([LO.Part(p.name, Q @ p.M, p.axes, points=p.points, triangles=p.triangles,
                                 axis_faces=p.axis_faces, material=p.material) for p in parts[name]])
        assert len(moved.ticked("top")) == len(base.ticked("top"))
        assert len(moved.ticked("bottom")) == len(base.ticked("bottom"))
        want = np.array([(Q @ np.r_[q.p, 1.0])[:3] for q in base.ticked("top") + base.ticked("bottom")])
        for q in moved.ticked("top") + moved.ticked("bottom"):
            assert near(q.p, want), (name, q.p)
        assert moved.kind == base.kind and len(moved.positions) == len(base.positions)


def test_a_model_drawn_y_up(parts):
    """Many CAD models are drawn Y up: ``guess_up`` finds it, the points come back in the model's own coordinates."""
    T = np.eye(4)
    T[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]              # z up -> y up
    turned = [LO.Part(p.name, T @ p.M, p.axes, points=p.points, triangles=p.triangles, axis_faces=p.axis_faces)
              for p in parts["beam"]]
    axis, pr = LO.guess_up(turned)
    assert axis == "Y"
    truth = maker.truth("beam")
    want = m(truth["top"] + truth["bottom"]) @ T[:3, :3].T
    got = [q for q in pr.top + pr.bottom if q.sure]
    assert len(got) == 3 and all(near(q.p, want) for q in got)
    assert LO.guess_up(parts["beam"])[0] == "Z"


def test_parts_without_a_mesh_are_read_from_their_axes_only(parts):
    """The study's prototype way, for parts whose mesh is not at hand: only a part NAMED like a lift point is
    proposed, an unnamed one is never ticked; the hole's size is not known."""
    bare = [LO.Part(p.name, p.M, p.axes, lo=p.lo, hi=p.hi) for p in parts["beam"]]
    pr = LO.propose(bare)
    truth = maker.truth("beam")
    want = m(truth["top"] + truth["bottom"])
    ticked = [q for q in pr.top + pr.bottom if q.sure]
    assert len(ticked) == 3 and all(near(q.p, want) for q in ticked) and all(q.bore is None for q in ticked)
    bare = [LO.Part(p.name, p.M, p.axes, lo=p.lo, hi=p.hi) for p in parts["welded"]]
    pr = LO.propose(bare)
    assert not any(q.sure for q in pr.top + pr.bottom + pr.left_out)


def test_no_parts_and_empty_parts():
    assert LO.propose([]).top == [] and LO.propose([]).bottom == []
    with pytest.raises(LO.OwnError, match="No parts"):
        LO.make([])
    box = LO.Part("Part1", points=np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1.0]]),
                  triangles=np.array([[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]]))
    it = LO.make([box], name="Tetra")
    assert it.top == [] and it.bottom == [] and {"no_top", "no_bottom", "no_wll"} <= {c.id for c in LO.checks(it)}


def test_a_point_picked_by_hand():
    q = LO.picked((1.0, 2.0, 3.0), "bottom", part="Part1", bore=0.05, plate=0.03)
    assert q.sure and q.kind == "picked" and q.where == "bottom" and q.bore == 0.05
    with pytest.raises(LO.OwnError):
        LO.picked((0, 0, 0), "side")


def test_names_in_three_languages_and_broken_accents():
    assert LO.named("HIJSOOG PLAAT", LO.EYE_WORDS) and LO.named("Anschlagöse 2", LO.EYE_WORDS)
    assert LO.named("AnschlagÃ¶se 2", LO.EYE_WORDS)                    # read with the wrong code page
    assert LO.named("Lasthaken", LO.HOOK_WORDS) and LO.named("HIJSHAAK C", LO.HOOK_WORDS)
    assert not LO.named("HOOKE COUPLING", LO.HOOK_WORDS) and not LO.named("EYELET", LO.EYE_WORDS)
    assert not LO.named("LASTAUFNAHME", LO.HOOK_WORDS + LO.EYE_WORDS)
    for n in ("Part1", "Body3", "Component7", "Solid", "Bauteil 12", "Onderdeel_4", ""):
        assert LO.is_default_name(n), n
    for n in ("PADEYE 1", "Rohr", "Part holder", "HOOK A"):
        assert not LO.is_default_name(n), n


# --- mass and centre of gravity -------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", NAMES)
def test_mass_from_the_model(name, parts, items):
    kg, cog, opened = LO.mass_cog(parts[name])
    t = maker.truth(name)
    assert abs(kg - t["mass_kg"]) <= 0.015 * t["mass_kg"], (kg, t["mass_kg"])      # draft facets
    assert opened == []
    it = items[name]
    assert abs(it.mass_model - kg / 1000.0) < 1e-9 and it.mass_from == "model" and it.mass == it.mass_model
    assert all(it.lo[i] - 1e-6 <= cog[i] <= it.hi[i] + 1e-6 for i in range(3))
    assert "mass_model" in [c.id for c in LO.checks(it)]


def test_a_hollow_section_drawn_solid_takes_the_plates_mass(items):
    it = typed(items["hollow"])
    t = maker.truth("hollow")
    assert it.mass_model > 3.5 * t["mass_true_kg"] / 1000.0            # the model alone is far too heavy
    it.mass_plate = round(t["mass_true_kg"] / 1000.0, 3)
    assert it.mass == it.mass_plate and it.mass_from == "plate"
    note = [c for c in LO.checks(it) if c.id == "mass_plate"]
    assert len(note) == 1 and note[0].level == LO.NOTE and "hollow section drawn solid" in note[0].words
    d = LO.item_data(it)
    assert d["mass"] == it.mass_plate and d["mass_from"] == "plate"


def test_an_open_part_is_said_and_a_seam_is_not(parts):
    tri = np.array([[0, 1, 2], [0, 1, 3], [0, 2, 3]])                  # a tetrahedron without one side
    pts = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1.0]])
    kg, _cog, opened = LO.mass_cog([LO.Part("Shell", points=pts, triangles=tri)])
    assert opened == ["Shell"]
    it = LO.OwnItem(name="X", wll=1.0, mass_model=0.5, open_parts=opened,
                    top=[LO.picked((0, 0, 1), "top")], bottom=[LO.picked((0, 0, 0), "bottom")])
    c = [c for c in LO.checks(it) if c.id == "open_parts"]
    assert len(c) == 1 and c[0].level == LO.AMBER and "not a closed solid" in c[0].words
    assert LO.mass_cog(parts["oddhooks"])[2] == []                     # the bow's mesh has a seam: still a solid


# --- holes a shackle cannot use (found by the independent tester: each was a wrong ticked point) --------------------

def _wall(r, length, centre, hollow, n=48):
    """A round wall along y about ``centre``: a hole's (``hollow``) or a bar's. (points, triangles)"""
    a = np.linspace(0.0, 2 * np.pi, n, endpoint=False)
    ring = np.stack([r * np.cos(a), np.zeros(n), r * np.sin(a)], axis=1)
    pts = np.concatenate([ring + (0, -length / 2, 0), ring + (0, length / 2, 0)]) + np.asarray(centre, float)
    tri = np.array([t for i in range(n) for t in ((i, n + i, (i + 1) % n), ((i + 1) % n, n + i, n + (i + 1) % n))])
    p0, p1, p2 = pts[tri[0]]
    out = (p0 + p1 + p2) / 3 - np.asarray(centre, float)
    out[1] = 0.0
    if (float(np.cross(p1 - p0, p2 - p0) @ out) > 0) == hollow:
        tri = tri[:, ::-1]
    return pts, tri


def _round_part(name, walls, extra=None):
    """A part of round walls [(r, length, centre, hollow)] and, with ``extra``, more triangles (points, triangles)
    that belong to no round face."""
    P, T, axes, faces = np.zeros((0, 3)), np.zeros((0, 3), int), [], []
    for r, length, centre, hollow in walls:
        p, t = _wall(r, length, centre, hollow)
        faces.append((len(T), len(t), len(axes)))
        T = np.concatenate([T, t + len(P)])
        P = np.concatenate([P, p])
        axes.append((*centre, 0.0, 1.0, 0.0, r))
    if extra is not None:
        T = np.concatenate([T, np.asarray(extra[1]) + len(P)])
        P = np.concatenate([P, np.asarray(extra[0], float)])
    return LO.Part(name, None, np.array(axes), points=P.astype(np.float32), triangles=T.astype(np.int32),
                   axis_faces=np.array(faces))


def _beam_with_holes(**kw):
    """A top hole Ø60 and a bottom hole Ø50 in 30 mm plates, 0.5 m apart in height."""
    return _round_part("Part1", [(0.030, 0.03, (0.0, 0.0, 0.10), True), (0.025, 0.03, (0.4, 0.0, -0.40), True)], **kw)


def _disc(centre, r=0.05):
    """A flat plate square to y at ``centre`` (two triangles)."""
    c = np.asarray(centre, float)
    return c + np.array([(-r, 0, -r), (r, 0, -r), (r, 0, r), (-r, 0, r)]), np.array([(0, 1, 2), (0, 2, 3)])


def test_a_free_hole_is_ticked_and_a_closed_one_is_a_grey_row():
    pr = LO.propose([_beam_with_holes()])
    assert [q.sure for q in pr.top] == [True] and [q.sure for q in pr.bottom] == [True] and pr.left_out == []
    # the bottom hole is blind: its own part closes it right behind the plate
    pr = LO.propose([_beam_with_holes(extra=_disc((0.4, 0.015, -0.40)))])
    assert [q.sure for q in pr.top] == [True] and pr.bottom == []
    grey = pr.left_out[0]
    assert not grey.sure and grey.where == "bottom" and "blind hole" in grey.why and "Tick it" in grey.why
    # another part's plate lies against it
    cover = LO.Part("Deckel", points=_disc((0.4, 0.02, -0.40))[0], triangles=_disc((0.4, 0.02, -0.40))[1])
    pr = LO.propose([_beam_with_holes(), cover])
    assert pr.bottom == [] and "'Deckel' closes it" in pr.left_out[0].why
    # … but a plate well clear of the hole (two hole diameters behind) leaves it free
    far = LO.Part("Deckel", points=_disc((0.4, 0.12, -0.40))[0], triangles=_disc((0.4, 0.12, -0.40))[1])
    assert [q.sure for q in LO.propose([_beam_with_holes(), far]).bottom] == [True]


def test_a_bolt_in_a_hole_makes_it_a_grey_row_and_a_shackle_does_not():
    pin = [(0.023, 0.12, (0.4, 0.0, -0.40), False)]
    pr = LO.propose([_beam_with_holes(), _round_part("ISO 4017 M45", pin)])
    assert pr.bottom == [] and "'ISO 4017 M45' sits in it" in pr.left_out[0].why and not pr.left_out[0].sure
    for name in ("Shackle 12 t", "Harpsluiting", "SCHÄKEL 8,5t"):
        pr = LO.propose([_beam_with_holes(), _round_part(name, pin)])
        assert [q.sure for q in pr.bottom] == [True], name
    # a bar beside the hole, or one too thick to be in it, changes nothing
    for wall in ((0.023, 0.12, (0.4, 0.0, -0.30), False), (0.040, 0.12, (0.4, 0.2, -0.40), False)):
        assert [q.sure for q in LO.propose([_beam_with_holes(), _round_part("Pin", [wall])]).bottom] == [True]


def test_a_sleeves_bore_and_a_long_bore_are_grey_rows():
    sleeve = _round_part("Part1", [(0.030, 0.03, (0.0, 0.0, 0.10), True), (0.025, 0.03, (0.4, 0.0, -0.40), True),
                                   (0.035, 0.03, (0.4, 0.0, -0.40), False)])
    pr = LO.propose([sleeve])
    assert pr.bottom == [] and "sleeve or bush" in pr.left_out[0].why and "Ø70 mm outside" in pr.left_out[0].why
    boss = _round_part("Part1", [(0.030, 0.03, (0.0, 0.0, 0.10), True), (0.025, 0.03, (0.4, 0.0, -0.40), True),
                                 (0.060, 0.03, (0.4, 0.0, -0.40), False)])       # a boss 2.4 x the hole: a padeye
    assert [q.sure for q in LO.propose([boss]).bottom] == [True]
    long_ = _round_part("Part1", [(0.030, 0.03, (0.0, 0.0, 0.10), True), (0.025, 0.10, (0.4, 0.0, -0.40), True)])
    pr = LO.propose([long_])
    assert pr.bottom == [] and "100 mm long" in pr.left_out[0].why
    for q in LO.propose([sleeve]).left_out + pr.left_out:
        assert "safe" not in q.why.lower()


def test_an_item_from_a_model_drawn_y_up_is_checked_and_saved_z_up(parts):
    T = np.eye(4)
    T[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]              # z up -> y up
    turned = [LO.Part(p.name, T @ p.M, p.axes, points=p.points, triangles=p.triangles, axis_faces=p.axis_faces)
              for p in parts["welded"]]
    assert LO.guess_up(turned)[0] == "Y"
    z, y = LO.make(parts["welded"], name="W"), LO.make(turned, name="W", up=(0, 1, 0))
    assert y.up == pytest.approx((0.0, 1.0, 0.0)) and z.up == (0.0, 0.0, 1.0)
    z.wll = y.wll = 5.0
    assert y.kind == z.kind == "FRAME" and not LO.refuses(LO.checks(y))
    dz, dy = LO.item_data(z), LO.item_data(y)
    assert np.allclose(sorted(dz["rigging"]["bottom"]), sorted(dy["rigging"]["bottom"]), atol=1e-3)
    assert np.allclose(dz["rigging"]["cog"], dy["rigging"]["cog"], atol=1e-3)
    mz = LO.merged_mesh(parts["welded"], LO.origin(z))["points"]
    my = LO.merged_mesh(turned, LO.origin(y), up=y.up)["points"]
    assert np.allclose(mz, my, atol=1e-4)                       # the kept mesh stands z up too
    with pytest.raises(LO.OwnError, match="Up must be a direction"):
        LO.make(turned, up=(0, 0, 0))


# --- the checks' words ----------------------------------------------------------------------------------------------

def simple(**kw) -> LO.OwnItem:
    it = LO.OwnItem(name="LB-1", kind="SPREADER", wll=10.0, mass_model=0.8, cog=(0.0, 0.0, -0.1),
                    lo=(-2.0, -0.1, -0.5), hi=(2.0, 0.1, 0.3),
                    top=[LO.picked((0.0, 0.0, 0.2), "top", "PADEYE")],
                    bottom=[LO.picked((-2.0, 0.0, -0.4), "bottom", "LUG 1"),
                            LO.picked((2.0, 0.0, -0.4), "bottom", "LUG 2")])
    LO.name_points(it.top, it.bottom)
    for k, v in kw.items():
        setattr(it, k, v)
    return it


def ids(it) -> dict:
    return {c.id: c for c in LO.checks(it)}


def test_a_good_item_has_only_notes():
    cs = LO.checks(simple())
    assert [c.level for c in cs] == [LO.NOTE] and cs[0].id == "mass_model" and not LO.refuses(cs)
    assert "7,850 kg/m³" in cs[0].words


@pytest.mark.parametrize("change, cid, words", [
    (dict(name="  "), "no_name", "Give it a name."),
    (dict(wll=None), "no_wll", "Type the WLL from the item's plate or certificate – the app never guesses it."),
    (dict(wll=-2.0), "bad_wll", "The WLL must be above 0."),
    (dict(top=[]), "no_top", "Pick where it hangs: at least one top point (click in its hole)."),
    (dict(bottom=[]), "no_bottom", "Pick where loads hang from it: at least one bottom point."),
    (dict(top_sling_angle_max=95.0), "bad_angle", "must lie between 0° and 90° from the plumb"),
    (dict(mass_plate=-1.0), "bad_mass", "The plate's mass must be above 0"),
    (dict(mass_model=None), "no_mass", "type the mass from the plate"),
])
def test_red_checks_refuse(change, cid, words):
    it = simple(**change)
    got = ids(it)
    assert cid in got and got[cid].level == LO.RED and words in got[cid].words, got
    assert LO.refuses(LO.checks(it))
    with pytest.raises(LO.OwnError) as e:
        LO.item_data(it)
    assert words in str(e.value)
    assert isinstance(LO.item_data(it, refuse=False), dict)            # the window may still show a draft


def test_a_bottom_point_above_the_top_is_red():
    it = simple()
    it.bottom[1].p = (2.0, 0.0, 0.25)
    c = ids(it)["bottom_above_top"]
    assert c.level == LO.RED and "is not below the top point" in c.words and "'LUG 2'" in c.words


def test_amber_checks_say_and_allow():
    it = simple(cog=(0.30, 0.0, -0.1))                                 # one top point, the CoG beside it
    c = ids(it)["tilt"]
    tilt = math.degrees(math.atan2(0.30, 0.30))
    assert c.level == LO.AMBER and f"{tilt:.1f}° tilted" in c.words and "300 mm beside the top point" in c.words
    assert not LO.refuses(LO.checks(it)) and LO.item_data(it)["wll"] == 10.0
    two = simple(cog=(0.25, 0.0, -0.1))
    two.top = [LO.picked((-1.0, 0.0, 0.2), "top"), LO.picked((1.0, 0.0, 0.2), "top")]
    got = ids(two)
    assert got["cog_off"].level == LO.AMBER and "250 mm off the middle of its top points" in got["cog_off"].words
    assert "tilt" not in got and got["no_angle"].level == LO.NOTE
    weak = simple()
    weak.bottom[0].wll = 3.0                                           # its share of 10 t on two points is 5 t
    c = ids(weak)["point_wll"]
    assert c.level == LO.AMBER and "'LUG 1'" in c.words and "3 t" in c.words and "5 t" in c.words and "6 t" in c.words
    heavy = simple(mass_model=6.0)
    assert ids(heavy)["mass_half"].level == LO.AMBER and "more than half its WLL" in ids(heavy)["mass_half"].words
    weak.bottom[0].wll = 0.0
    assert ids(weak)["bad_wll"].level == LO.RED


def positions_item() -> LO.OwnItem:
    it = LO.OwnItem(name="AB-6", kind="SPREADER", mass_plate=0.79, mass_model=0.79, cog=(0.0, 0.0, -0.15),
                    lo=(-2.1, -0.1, -0.45), hi=(2.1, 0.1, 0.2),
                    top=[LO.picked((-0.6, 0.0, 0.1), "top"), LO.picked((0.6, 0.0, 0.1), "top")],
                    bottom=[LO.picked((x, 0.0, -0.38), "bottom", bore=0.05, plate=0.03)
                            for x in (-2.0, -1.5, -1.0, 1.0, 1.5, 2.0)])
    LO.name_points(it.top, it.bottom)
    it.positions = [LO.Position("4 m", [0, 5], wll=6.0, top_sling_angle_max=30.0),
                    LO.Position("3 m", [1, 4], wll=8.0),
                    LO.Position("2 m", [2, 3], wll=10.0)]
    it.top_sling_angle_max = 45.0
    return it


def test_positions_each_have_their_own_wll():
    it = positions_item()
    assert not LO.refuses(LO.checks(it))
    assert [it.position_wll(i) for i in range(3)] == [6.0, 8.0, 10.0] and it.lowest_wll() == 6.0
    assert [q.name for q in it.position_points(1)] == ["B", "E"]
    it.positions[1].wll = None
    c = ids(it)["no_position_wll"]
    assert c.level == LO.RED and "position '3 m'" in c.words and "never guesses" in c.words
    it.wll = 7.0                                                       # the item's own WLL stands in
    assert "no_position_wll" not in ids(it) and it.position_wll(1) == 7.0 and it.lowest_wll() == 6.0
    it.positions[2].wll = -1.0
    assert ids(it)["bad_wll"].level == LO.RED
    it = positions_item()
    it.bottom[1].sure = it.bottom[4].sure = False
    assert ids(it)["empty_position"].level == LO.RED and "'3 m'" in ids(it)["empty_position"].words
    it = positions_item()
    it.position = 7
    assert ids(it)["no_position"].level == LO.RED
    it = positions_item()
    it.positions[0].top_sling_angle_max = 0.0
    it.positions[1].top_sling_angle_max = 90.0
    bad = [c for c in LO.checks(it) if c.id == "bad_angle"]
    assert len(bad) == 2 and "position '4 m'" in bad[0].words and "position '3 m'" in bad[1].words


def test_in_a_plan_the_position_in_use_decides():
    it = positions_item()
    assert LO.use_checks(it, position=0, load=6.0) == []
    over = LO.use_checks(it, position=0, load=7.0)
    assert [(c.level, c.id) for c in over] == [(LO.RED, "over_wll")]
    assert over[0].words == "7 t hangs from 'AB-6': over its WLL in position '4 m' (6 t)."
    assert LO.use_checks(it, position=2, load=7.0) == []               # the same load, another position
    it.position = 1
    assert LO.use_checks(it, load=8.5)[0].id == "over_wll" and "'3 m'" in LO.use_checks(it, load=8.5)[0].words
    c = LO.use_checks(it, position=5)
    assert len(c) == 1 and c[0].id == "no_position" and c[0].words == "'AB-6' has no position 6: pick one of its 3."
    it.positions[1].wll = None
    c = LO.use_checks(it, position=1, load=1.0)
    assert c[0].id == "no_wll" and c[0].words == "'AB-6' has no WLL in position '3 m': type it from the item's plate."


def test_a_points_own_wll_counts_in_a_plan():
    it = simple()
    it.bottom[0].wll = 4.0                                      # of the item's 10 t on two points
    assert "point_wll" in ids(it)
    assert LO.use_checks(it, load=8.0) == []                    # 4 t each: just its own WLL
    got = LO.use_checks(it, load=9.0)
    assert [c.id for c in got] == ["over_point_wll"] and got[0].level == LO.RED
    assert "4.5 t hangs from 'LUG 1' of 'LB-1': over that point's own WLL (4 t)." == got[0].words
    assert LO.use_checks(it, load=9.0, shares=[3.0, 6.0]) == []                 # the plan's own shares count
    assert [c.id for c in LO.use_checks(it, load=6.0, shares=np.array([5.0, 1.0]))] == ["over_point_wll"]


def test_a_ticked_bottom_point_in_no_position_is_said():
    it = positions_item()
    assert "not_in_position" not in ids(it)
    it.positions.pop()
    got = ids(it)["not_in_position"]
    assert got.level == LO.AMBER and "is ticked but in no position" in got.words
    assert len(LO.item_data(it)["rigging"]["positions"]) == 2


def test_the_top_sling_angle_limit():
    """Kept as the largest angle of a top sling to the plumb; a position's own limit goes before the item's."""
    it = positions_item()
    assert it.angle_limit(0) == 30.0 and it.angle_limit(1) == 45.0 and it.angle_limit() == 30.0
    assert LO.use_checks(it, position=1, top_angles=[45.0, 44.0]) == []          # at the limit: allowed
    c = LO.use_checks(it, position=1, top_angles=[52.0, 40.0])
    assert [(x.level, x.id) for x in c] == [(LO.RED, "sling_angle")]
    assert c[0].words == ("The top slings stand 52° from the plumb: 'AB-6' allows at most 45° from the plumb "
                          "(45° from the level) in position '3 m'. Use longer top slings.")
    c = LO.use_checks(it, position=0, top_angles=[40.0])
    assert c[0].id == "sling_angle" and "30° from the plumb (60° from the level)" in c[0].words
    it.top_sling_angle_max = None
    assert LO.use_checks(it, position=1, top_angles=[80.0]) == []      # no limit typed: nothing is checked
    assert LO.from_level(60.0) == 30.0 and LO.from_level(LO.from_level(37.5)) == 37.5
    one = simple()
    assert LO.use_checks(one, top_angles=[70.0], load=10.0) == []      # one position, no limit: the simple item
    assert LO.use_checks(one, load=10.5)[0].words == "10.5 t hangs from 'LB-1': over its WLL (10 t)."


def test_a_shackle_that_does_not_fit_the_hole(items):
    """Owner's note b: the hole's Ø is kept per point; a pin that does not go in is said in plain words."""
    lug = items["yoke"].ticked("bottom")[0]
    assert abs(lug.bore - 0.064) < 0.0005 and abs(lug.plate - 0.040) < 0.0005
    assert LO.shackle_fit(lug.bore, lug.plate, pin=0.050, jaw=0.074, where=lug.label) == []
    c = LO.shackle_fit(lug.bore, lug.plate, pin=0.070, jaw=0.105, where=lug.label)
    assert [(x.level, x.id) for x in c] == [(LO.RED, "pin_fit")]
    assert c[0].words == "The Ø70 mm shackle pin does not fit the Ø64 mm hole of 'ANSCHLAGLASCHE 1'."
    c = LO.shackle_fit(0.064, 0.040, pin=0.030, jaw=0.038)
    assert c[0].id == "jaw_fit" and c[0].words == "The shackle's 38 mm opening does not go over the 40 mm plate."
    typed_bore = LO.picked((0, 0, 0), "bottom", "A", bore=0.045)       # a bore typed by the user
    assert LO.shackle_fit(typed_bore.bore, typed_bore.plate, pin=0.050)[0].words == \
        "The Ø50 mm shackle pin does not fit the Ø45 mm hole."
    assert LO.shackle_fit(None, None, pin=0.2, jaw=0.01) == []         # not known: nothing is checked


def test_no_sentence_says_safe(items):
    said = []
    for it in list(items.values()) + [simple(), positions_item(), simple(wll=None, name="", top=[], bottom=[])]:
        said += [c.words for c in LO.checks(it)] + [q.why for q in it.top + it.bottom + it.left_out]
        said += [c.words for c in LO.use_checks(it, top_angles=[89.0], load=1e6)]
    bad = simple(cog=(0.5, 0, 0), mass_model=9.0, top_sling_angle_max=120.0, mass_plate=-1.0)
    bad.bottom[0].p, bad.bottom[1].wll = (0, 0, 5.0), 0.5
    said += [c.words for c in LO.checks(bad)]
    said += [c.words for c in LO.shackle_fit(0.05, 0.03, 0.06, 0.02, "A")]
    assert len(said) > 60 and all(s.strip() for s in said)
    assert not [s for s in said if "safe" in s.lower()]
    assert not [w for w in ("safe", "unsafe") if w in open(LO.__file__, encoding="utf-8").read().lower()
                .replace("save", "")]


# --- the library file, 1.0 <-> 1.1 ----------------------------------------------------------------------------------

OLD_SPREADER = {
    "format": LL.FORMAT, "format_version": "1.0", "kind": "spreader_beam", "class": "SB-10", "name": "Old beam",
    "units": {"mass": "t", "length": "m"}, "sample": False, "source": "typed", "wll": 10.0, "mass": 0.45,
    "rigging": {"top": [[-1.0, 0.0, 0.2], [1.0, 0.0, 0.2]], "bottom": [[-2.0, 0.0, -0.2], [2.0, 0.0, -0.2]],
                "height": 0.4, "cog": [0.0, 0.0, 0.0]},
}


def old_reading(data: dict) -> dict:
    """What an app from before this task takes from a spreader's file (``gear_of`` of 0.2.449): nothing else."""
    r = data["rigging"]
    return {"kind": data["kind"], "wll": data.get("wll"), "mass": data.get("mass"), "top": r["top"],
            "bottom": r["bottom"], "height": r.get("height", 0.3), "cog": r.get("cog", (0.0, 0.0, 0.0))}


def test_a_1_0_item_reads_unchanged(tmp_path):
    item = LL.from_data(copy.deepcopy(OLD_SPREADER))
    assert item.problems == [] and item.warnings == [] and item.notes == []
    assert not LL.own_1_1(OLD_SPREADER) and LL.version_for(OLD_SPREADER) == "1.0"
    path = LL.write_item(copy.deepcopy(OLD_SPREADER), str(tmp_path)).path
    with open(path, encoding="utf-8") as fh:
        written = json.load(fh)
    assert written == OLD_SPREADER                                     # still a 1.0 file, nothing added
    g = LG.gear_of(item)
    assert g.problems == [] and g.wll == 10000.0 and g.mass == 450.0 and len(g.top) == 2 and len(g.bottom) == 2
    assert (g.tool, g.top_spare, g.positions, g.top_wll, g.bottom_bore, g.top_sling_angle_max) == \
        ("", [], [], [], [], None)
    assert LG.own_limits(g) == (10000.0, None)
    it = LO.read(item)                                                 # one position and no limit
    assert it.kind == "SPREADER" and it.wll == 10.0 and it.positions == [] and it.top_sling_angle_max is None
    assert it.revision == 1 and it.mass_from == "model" and abs(it.mass - 0.45) < 1e-12
    assert [q.name for q in it.top] == ["Top 1", "Top 2"] and [q.name for q in it.bottom] == ["A", "B"]
    assert LO.use_checks(it, top_angles=[75.0], load=10.0) == []
    for d in LG.builtin_data():                                        # every built-in stays what it was
        if d["kind"] in LL.OWN_KINDS:
            assert not LL.own_1_1(d) and LL.version_for(d) == "1.0" and LG.gear_of(LL.from_data(d)).positions == []


@pytest.mark.parametrize("name", NAMES)
def test_an_item_goes_to_the_library_and_back(name, items, tmp_path):
    it = typed(items[name])
    it.top_sling_angle_max = 45.0
    if it.positions:
        it.positions[0].top_sling_angle_max = 30.0
    it.bottom[0].wll = 4.0
    it.revision = 3
    data = LO.item_data(it)
    assert data["format_version"] == "1.1" and LL.own_1_1(data) and data["revision"] == 3
    assert data["kind"] == LO.KINDS[it.kind][0] and data["rigging"].get("tool", "") == LO.KINDS[it.kind][1]
    assert data["wll"] == it.lowest_wll() and data["made_from"] == maker.file_name(name)
    checked = LL.from_data(data)
    assert checked.problems == [] and checked.notes == [], (checked.problems, checked.notes)
    path = LL.write_item(data, str(tmp_path)).path
    back = LO.read(LL.read_item(path))
    o = LO.origin(it)
    assert back.kind == it.kind and back.name == it.name and back.revision == 3
    assert back.top_sling_angle_max == 45.0 and back.mass_from == it.mass_from and abs(back.mass - it.mass) < 1e-4
    for mine, theirs in ((it.ticked("top"), [q for q in back.top if not q.spare]),
                         ([b for b in it.bottom if b.sure], back.bottom)):
        if it.positions and mine and mine[0].where == "bottom":
            mine = [b for i in range(len(it.positions)) for b in it.position_points(i)]
        assert len(mine) == len(theirs)
        for a, b in zip(mine, theirs):
            assert np.allclose(np.array(a.p) - o, b.p, atol=1e-4) and a.label == b.label
            assert a.wll == b.wll and (a.bore is None) == (b.bore is None)
            assert a.bore is None or abs(a.bore - b.bore) < 1e-4
    assert len([q for q in back.top if q.spare]) == len([q for q in it.top if q.spare])
    assert [(p.name, p.wll, p.top_sling_angle_max) for p in back.positions] == \
        [(p.name, p.wll, p.top_sling_angle_max) for p in it.positions]
    assert back.position == it.position and back.lowest_wll() == it.lowest_wll()
    assert LO.item_data(back)["rigging"] == data["rigging"]            # and once more: the same file


def test_a_1_1_item_read_by_an_app_without_the_additions(items):
    """The other way: stripped of everything 1.1 added (what an older app does not look at), the item is a valid 1.0
    spreader with the same top points, the position in use and the LOWEST WLL of its positions."""
    it = typed(items["adjust"])                                        # positions 10, 9, 8 t
    it.position = 1
    data = LO.item_data(it)
    old = old_reading(data)
    assert old["wll"] == 8.0 and old["kind"] == "spreader_beam"
    assert len(old["top"]) == 2 and len(old["bottom"]) == 2
    assert sorted(round(p[0], 3) for p in old["bottom"]) == [-1.5, 1.5]          # the position in use
    stripped = {k: v for k, v in data.items() if k not in LL.OWN_FIELDS}
    stripped["rigging"] = {k: v for k, v in data["rigging"].items() if k not in LL.OWN_RIGGING}
    stripped["format_version"] = "1.0"
    item = LL.from_data(stripped)
    assert item.problems == [] and item.notes == [] and LL.version_for(stripped) == "1.0"
    g = LG.gear_of(item)
    assert g.problems == [] and g.wll == 8000.0 and g.top == LG.gear_of(LL.from_data(data)).top
    assert g.bottom == LG.gear_of(LL.from_data(data)).bottom and g.positions == []
    # today's reader takes the whole item
    g = LG.gear_of(LL.from_data(data))
    assert [p.name for p in g.positions] == ["4 m", "3 m", "2 m"] and g.position == 1
    assert [p.wll for p in g.positions] == [10000.0, 9000.0, 8000.0]
    assert LG.own_limits(g) == (9000.0, None) and LG.own_limits(g, 2) == (8000.0, None)
    assert g.bottom_bore == [0.05, 0.05] and g.top_bore == [0.07, 0.07] and g.bottom_plate == [0.03, 0.03]
    # an app that knows 1.1's kinds but not these fields only notes the two top-level ones
    unknown = [k for k in data if k not in tuple(f for f in LL.FIELDS if f not in LL.OWN_FIELDS)]
    assert sorted(unknown) == ["mass_from", "revision"]


def test_a_yoke_is_a_lifting_tool_with_its_kind(items):
    data = LO.item_data(typed(items["yoke"]))
    assert data["kind"] == "lifting_tool" and data["rigging"]["tool"] == "yoke"
    assert len(data["rigging"]["top"]) == 1 and len(data["rigging"]["top_spare"]) == 2
    assert data["rigging"]["top_spare_bore"] == [90.0, 90.0]
    g = LG.gear_of(LL.from_data(data))
    assert g.problems == [] and g.tool == "yoke" and len(g.top_spare) == 2 and LG.is_own_tool(data)
    back = LO.read(data)
    assert back.kind == "YOKE" and [q.spare for q in back.top] == [False, True, True]
    plain = {"format": LL.FORMAT, "format_version": "1.0", "kind": "lifting_tool", "class": "C-hook", "name": "C",
             "units": {"mass": "t", "length": "m"}, "wll": 5.0}
    assert LL.from_data(plain).problems == [] and LL.version_for(plain) == "1.0" and not LG.is_own_tool(plain)
    assert LG.gear_of(LL.from_data(plain)).problems == ["'C' is not rigging gear (kind 'lifting_tool')."]
    assert "lifting_tool" not in LG.KINDS                              # today's lists do not change
    special = typed(items["oddhooks"])
    LO.set_kind(special, "TOOL")
    assert LO.item_data(special)["rigging"]["tool"] == "special" and LO.read(LO.item_data(special)).kind == "TOOL"
    with pytest.raises(LO.OwnError, match="Unknown kind"):
        LO.set_kind(special, "CRANE")


@pytest.mark.parametrize("where, key, value, words", [
    ("top", "mass_from", "guess", "'mass_from' must be \"model\" or \"plate\"."),
    ("top", "revision", 0, "'revision' must be a whole number of 1 or more."),
    ("top", "revision", 1.5, "'revision' must be a whole number of 1 or more."),
    ("top", "revision", True, "'revision' must be a whole number of 1 or more."),
    ("rig", "tool", 3, "'tool' must be text"),
    ("rig", "top_spare", [[0, 0]], "'top_spare' must be a list of [x, y, z] in metres."),
    ("rig", "bottom_wll", [4.0], "'bottom_wll' must have one entry per point of 'bottom'"),
    ("rig", "bottom_wll", [4.0, 0.0], "a WLL above 0, or null"),
    ("rig", "top_bore", ["70", 70], "'top_bore' must have one entry per point of 'top'"),
    ("rig", "bottom_names", ["A"], "'bottom_names' must have one name per point of 'bottom'."),
    ("rig", "top_sling_angle_max", 0, "'top_sling_angle_max' must be above 0 and below 90"),
    ("rig", "top_sling_angle_max", 90, "'top_sling_angle_max' must be above 0 and below 90"),
    ("rig", "top_sling_angle_max", "45", "'top_sling_angle_max' must be above 0 and below 90"),
    ("rig", "positions", {}, "'positions' must be a list of positions"),
    ("rig", "positions", [], "'positions' must be a list of positions"),
    ("rig", "positions", [{"name": "a"}], "Position 1 needs its bottom points"),
    ("rig", "positions", [{"bottom": [[0, 0, 0]], "wll": -1}], "The WLL of position 1 must be a number above 0."),
    ("rig", "positions", [{"bottom": [[0, 0, 0]], "top_sling_angle_max": 120}],
     "The sling angle limit of position 1 must be above 0 and below 90"),
    ("rig", "positions", [{"bottom": [[0, 0, 0]], "bottom_bore": [1, 2]}], "'bottom_bore' of position 1"),
    ("rig", "position", 3, "'position' must be the number of one of the positions"),
    ("rig", "position", -1, "'position' must be the number of one of the positions"),
])
def test_broken_additions_are_refused_in_plain_words(where, key, value, words, tmp_path):
    data = LO.item_data(positions_item())
    (data if where == "top" else data["rigging"])[key] = value
    item = LL.from_data(data)
    assert any(words in p for p in item.problems), item.problems
    assert LG.gear_of(item).problems == item.problems
    with pytest.raises(LO.OwnError):
        LO.read(data)
    with pytest.raises(LL.LibraryError, match="Not saved"):
        LL.write_item(data, str(tmp_path))
    with pytest.raises(LO.OwnError, match="Not kept"):
        LO.project_copy(data)


# --- "Use once": the project's copy ---------------------------------------------------------------------------------

def test_the_projects_copy(items):
    data = LO.item_data(typed(items["welded"]))
    cp = LO.project_copy(data, library_path="C:/Lib/Assembly1/Assembly1.json")
    assert cp["format"] == "fresing-own-gear" and cp["version"] == 1 and cp["revision"] == 1
    assert cp["ref"] == "project:Assembly1" and LO.is_project_ref(cp["ref"]) and cp["from"].endswith(".json")
    assert not LO.is_project_ref("project:") and not LO.is_project_ref("builtin:LF-20") and not LO.is_project_ref(None)
    assert cp["item"] == data and cp["item"] is not data and cp["hash"] == LO.numbers_hash(data)
    text = json.dumps(cp)                                              # what a project stores
    assert LO.read_copy(text) == data and LO.read_copy(cp) == data
    it = LO.read(LO.read_copy(text))
    assert len(it.ticked("top")) == 4 and len(it.ticked("bottom")) == 4 and it.wll == 10.0
    assert LO.project_copy(data)["from"] == ""


def test_the_copy_knows_when_the_library_has_a_newer_one(items):
    it = typed(items["beam"])
    data = LO.item_data(it)
    cp = LO.project_copy(data)
    assert LO.newer_in_library(cp, data) is None and LO.newer_in_library(cp, None) is None
    renamed = copy.deepcopy(data)
    renamed["rigging"]["bottom_names"] = ["Left", "Right"]             # names are no numbers
    assert LO.numbers_hash(renamed) == cp["hash"] and LO.newer_in_library(cp, renamed) is None
    it.wll, it.revision = 8.0, 2
    newer = LO.item_data(it)
    assert LO.numbers_hash(newer) != cp["hash"]
    assert LO.newer_in_library(cp, newer) == "A newer LB-6 lifting beam is in your library – Use the new one"
    assert LO.project_copy(data) == cp                                 # nothing changed in the copy by asking
    older = LO.project_copy(newer)
    assert LO.newer_in_library(older, data) is None                    # the library's is the older one
    for k, v in (("top_sling_angle_max", 40.0), ("bottom", [[-3.0, 0.0, -0.4], [3.0, 0.0, -0.33]])):
        changed = copy.deepcopy(data)
        changed["rigging"][k] = v
        assert LO.numbers_hash(changed) != cp["hash"]


@pytest.mark.parametrize("bad, words", [
    ("{not json", "cannot be read"),
    ({"format": "something else"}, "Not a project's copy of lifting gear."),
    ({"format": "fresing-own-gear"}, "has no version"),
    ({"format": "fresing-own-gear", "version": 2, "item": {}}, "Made with a newer Fresing Render"),
    ({"format": "fresing-own-gear", "version": 1, "item": {"format": "x"}}, "Not a Fresing Render lifting"),
    ({"format": "fresing-own-gear", "version": 1}, "Not a Fresing Render lifting"),
    (None, "Not a project's copy of lifting gear."),
])
def test_a_damaged_copy_is_refused_in_plain_words(bad, words):
    with pytest.raises(LO.OwnError) as e:
        LO.read_copy(bad)
    assert words in str(e.value)


def test_the_items_mesh_for_the_project(parts, items):
    it = items["welded"]
    o = LO.origin(it)
    mesh = LO.merged_mesh(parts["welded"], o)
    assert mesh["points"].dtype == np.float32 and mesh["triangles"].dtype == np.int32
    assert len(mesh["triangles"]) == sum(len(p.triangles) for p in parts["welded"]) == len(mesh["part"])
    assert mesh["names"] == [p.name for p in parts["welded"]] and int(mesh["triangles"].max()) < len(mesh["points"])
    lo, hi = mesh["points"].min(axis=0), mesh["points"].max(axis=0)
    assert np.allclose(lo, np.array(it.lo) - o, atol=1e-4) and np.allclose(hi, np.array(it.hi) - o, atol=1e-4)
    P, T = mesh["points"].astype(float), mesh["triangles"]
    vol = float(np.einsum("ij,ij->i", P[T[:, 0]], np.cross(P[T[:, 1]], P[T[:, 2]])).sum()) / 6.0
    assert abs(vol * 7850.0 - maker.truth("welded")["mass_kg"]) < 0.015 * maker.truth("welded")["mass_kg"]
    mirror = np.diag([-1.0, 1.0, 1.0, 1.0])
    flipped = LO.merged_mesh([LO.Part(p.name, mirror @ p.M, p.axes, points=p.points, triangles=p.triangles)
                              for p in parts["welded"]])
    P, T = flipped["points"].astype(float), flipped["triangles"]
    assert float(np.einsum("ij,ij->i", P[T[:, 0]], np.cross(P[T[:, 1]], P[T[:, 2]])).sum()) > 0   # still facing out
    assert LO.merged_mesh([])["names"] == [] and len(LO.merged_mesh([])["points"]) == 0


def test_what_the_node_shows(items):
    it = typed(items["adjust"])
    s = LO.node_summary(it)
    assert s["title"] == "Assembly2 – 10 t" and s["kind"] == "Spreader / lifting beam"
    assert s["ins"] == ["Top 1", "Top 2"] and s["outs"] == ["A", "F"] and s["mass_from"] == "model"
    assert s["positions"] == [("4 m", 10.0), ("3 m", 9.0), ("2 m", 8.0)]
    assert LO.node_summary(items["beam"])["title"] == "LB-6 lifting beam"           # no WLL typed yet


# --- speed ----------------------------------------------------------------------------------------------------------

def best(fn, n=7) -> float:
    out = 9.0
    for _ in range(n):
        t = time.perf_counter()
        fn()
        out = min(out, time.perf_counter() - t)
    return out


def test_finding_the_points_takes_milliseconds(parts):
    """Measured on a 4-core web machine: 1.4–3.6 ms per model (the report has the table); here with room for a busy
    test machine. Only the item's own parts are read."""
    for name in NAMES:
        cog = LO.mass_cog(parts[name])[1]
        assert best(lambda: LO.propose(parts[name], cog)) < 0.02, name


def test_a_stress_sized_item_stays_fast(parts):
    """200 H-frames side by side as ONE item (1,600 parts, 800 hooks): the equal meshes are measured once."""
    many = []
    for i in range(200):
        T = np.eye(4)
        T[:3, 3] = (4.0 * (i % 20), 3.0 * (i // 20), 0.0)
        many += [LO.Part(p.name, T @ p.M, p.axes, points=p.points, triangles=p.triangles, axis_faces=p.axis_faces)
                 for p in parts["hframe"]]
    t = best(lambda: LO.propose(many), n=3)
    pr = LO.propose(many)
    assert len([q for q in pr.bottom if q.sure]) == 800 and len(pr.top) == 200
    assert t < 1.5, t
