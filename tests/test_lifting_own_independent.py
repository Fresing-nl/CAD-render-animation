"""Task 0605's independent test file: the core of "your own lifting gear" (``fresing_render/core/lifting_own.py`` and
its additions in ``core/lifting_library.py`` / ``core/lifting_gear.py``).

Written from the brief (``tasks/0605-own-gear-core.md``) and the hand-over (``tasks/0605/OWN-GEAR-API.md``) by an agent
that did not write the code. The tests try to break it: turned, mirrored, scaled and Y-up models, decoys the test models
do not have, numbers that must never be guessed, every check's level and words, positions and the top sling angle
limit, library format 1.0 <-> 1.1 both ways, the project copy, speed.

A test under a comment ``# FAULT n`` fails because the code is wrong (the report lists them by number); it is not
weakened and not skipped. Plain Python + NumPy + the STEP reader, no Blender.
"""

from __future__ import annotations

import copy
import json
import math
import os
import random
import sys
import time

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DATA = os.path.join(HERE, "data")
sys.path.insert(0, os.path.join(REPO, "tools"))

from fresing_render.core import lifting_gear as LG  # noqa: E402
from fresing_render.core import lifting_library as LL  # noqa: E402
from fresing_render.core import lifting_load as LD  # noqa: E402
from fresing_render.core import lifting_own as LO  # noqa: E402
from fresing_render.demo_model import geom as G  # noqa: E402
from fresing_render.importer import step_reader  # noqa: E402

import make_test_gear as maker  # noqa: E402
from machine_parts import part as one_solid_part  # noqa: E402

NAMES = ("hframe", "yoke", "beam", "welded", "adjust", "hollow", "oddhooks")
RED, AMBER, NOTE = "red", "amber", "note"
# what format 1.1 added, as the hand-over's table lists it (section 4)
ADDED_TOP = ("mass_from", "revision")
ADDED_RIGGING = ("tool", "top_spare", "top_names", "bottom_names", "top_wll", "bottom_wll", "top_spare_wll",
                 "top_bore", "bottom_bore", "top_spare_bore", "top_plate", "bottom_plate", "top_spare_plate",
                 "positions", "position", "top_sling_angle_max")
ADDED_ROW = ("name", "bottom", "wll", "top_sling_angle_max", "bottom_wll", "bottom_bore", "bottom_plate",
             "bottom_names")
SENTENCES: list = []                # every sentence the tests saw, for the last test ("never safe")


# ---------------------------------------------------------------------------------------------------------------------
# Models: each read once

@pytest.fixture(scope="module")
def caches(tmp_path_factory):
    out = {}
    for name in NAMES:
        folder = tmp_path_factory.mktemp("gear_" + name)
        step_reader.read_step(os.path.join(DATA, maker.file_name(name)), str(folder), "draft")
        out[name] = str(folder)
    return out


@pytest.fixture(scope="module")
def parts(caches):
    return {name: LO.parts_from_cache(folder) for name, folder in caches.items()}


def rz(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])


def shift(x=0.0, y=0.0, z=0.0) -> np.ndarray:
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


Y_UP = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])      # a Z-up model drawn Y up


def turned(parts_, M) -> list:
    """The same parts (the same arrays) placed by M."""
    return [LO.Part(p.name, M @ p.M, p.axes, points=p.points, triangles=p.triangles, axis_faces=p.axis_faces,
                    material=p.material, uid=p.uid) for p in parts_]


def world(p_mm, M=None) -> np.ndarray:
    v = np.r_[np.asarray(p_mm, float) / 1000.0, 1.0]
    return ((np.eye(4) if M is None else M) @ v)[:3]


def near(a, b, tol=0.001) -> bool:
    return math.dist(tuple(a), tuple(b)) <= tol


def wrong_ticks(name: str, found, M=None, tol=0.001) -> list:
    """Every ticked point of ``found`` (a Proposal or an OwnItem) that is not a real lift point of the model."""
    t = maker.truth(name)
    T, B = [world(p, M) for p in t["top"]], [world(p, M) for p in t["bottom"]]
    bad = [("top", q.part, q.p, q.why) for q in found.top if q.sure and not any(near(q.p, x, tol) for x in T)]
    bad += [("bottom", q.part, q.p, q.why) for q in found.bottom if q.sure and not any(near(q.p, x, tol) for x in B)]
    bad += [("grey row ticked", q.part, q.p, q.why) for q in found.left_out if q.sure]
    return bad


def missed(name: str, found, M=None, tol=0.001) -> list:
    t = maker.truth(name)
    out = [("top", p) for p in t["top"] if not any(q.sure and near(q.p, world(p, M), tol) for q in found.top)]
    out += [("bottom", p) for p in t["bottom"]
            if not any(q.sure and near(q.p, world(p, M), tol) for q in found.bottom)]
    return out


def rows(found) -> list:
    return [(tuple(round(x, 6) for x in q.p), q.where, q.sure, q.kind, q.name, q.part, q.why, q.spare)
            for q in list(found.top) + list(found.bottom) + list(found.left_out)]


def reds(checks) -> list:
    return [c for c in checks if c.level == RED]


def ids(checks) -> list:
    return [c.id for c in checks]


def say(checks) -> list:
    SENTENCES.extend(c.words for c in checks)
    return checks


def refusal(fn, *a, **kw) -> str:
    """The words of the OwnError ``fn`` must raise."""
    with pytest.raises(LO.OwnError) as e:
        fn(*a, **kw)
    words = str(e.value)
    assert words.strip() and "Traceback" not in words
    SENTENCES.append(words)
    return words


# ---------------------------------------------------------------------------------------------------------------------
# The finder on the seven test models

@pytest.mark.parametrize("name", NAMES)
def test_every_ticked_point_is_a_real_lift_point_and_none_is_missed(parts, name):
    item = LO.make(parts[name], name=name)
    assert wrong_ticks(name, item) == []
    assert missed(name, item) == []
    t = maker.truth(name)
    assert len(item.ticked("top")) == len(t["top"]) and len(item.ticked("bottom")) == len(t["bottom"])
    for q in item.left_out:
        assert not q.sure
    for q in item.top + item.bottom + item.left_out:
        assert isinstance(q.why, str) and q.why.strip()
        SENTENCES.append(q.why)


def test_the_yoke_ticks_the_hole_over_the_centre_of_gravity_and_keeps_the_others_as_spares(parts):
    item = LO.make(parts["yoke"], name="YK-3")
    t = maker.truth("yoke")
    spares = [q for q in item.top if q.spare]
    assert len(spares) == 2 and not any(q.sure for q in spares)
    for p in t["top_spare"]:
        assert any(near(q.p, world(p)) for q in spares)
    assert item.kind == "YOKE"
    # the centre of gravity handed over decides which hole: put it over the left hole
    pr = LO.propose(parts["yoke"], cog=(-0.36, 0.0, -0.2))
    ticked = [q for q in pr.top if q.sure]
    assert len(ticked) == 1 and near(ticked[0].p, (-0.36, 0.0, 0.15))


def test_decoys_of_the_test_models_are_grey_rows_and_a_bolt_pattern_is_never_offered(parts):
    assert maker.truth("hframe")["decoy_holes"] == 2            # the drain holes: not ticked, as the first test says
    for name in NAMES:
        assert not any(q.sure for q in LO.make(parts[name], name="x").left_out)
    ho = LO.make(parts["hollow"], name="x")
    bores = [q for q in ho.left_out if q.kind == "hole"]        # the tube's own bore in each flange: at mid height
    assert len(bores) == 2 and all(not q.sure and q.where == "" and "mid height" in q.why for q in bores)
    pats = [q for q in ho.left_out if q.kind == "pattern"]
    assert pats and sum(q.count for q in pats) == 16
    assert all(not q.sure and q.where == "" for q in pats)
    for q in ho.top + ho.bottom:                                # no bolt hole and no tube bore among the points
        assert q.bore is not None and abs(q.bore * 1000 - 22.0) > 1.0 and q.bore * 1000 < 100.0
    od = LO.make(parts["oddhooks"], name="x")
    assert not any(q.part == "GRIFF" for q in od.top + od.bottom)                       # the handle lying level


@pytest.mark.parametrize("name", NAMES)
def test_the_bore_is_the_real_hole_size(parts, name):
    item = LO.make(parts[name], name=name)
    t = maker.truth(name)
    for pts, real, bores in ((item.ticked("top"), t["top"], t["bore_top"]),
                             (item.ticked("bottom"), t["bottom"], t["bore_bottom"])):
        for p, bore in zip(real, bores):
            q = next(q for q in pts if near(q.p, world(p)))
            if bore is None:
                assert q.bore is None and q.plate is None                               # a hook, a bow
            else:
                assert q.bore == pytest.approx(bore / 1000.0, abs=0.0002)
                assert q.plate is not None and 0.005 < q.plate < 0.1
    for q in item.top:
        if q.spare:
            assert q.bore == pytest.approx(0.090, abs=0.0002)


@pytest.mark.parametrize("name", NAMES)
def test_kind_mass_and_positions_as_the_model_has_them(parts, name):
    item = LO.make(parts[name], name=name)
    t = maker.truth(name)
    assert item.kind == t["kind"]
    assert item.mass_model == pytest.approx(t["mass_kg"] / 1000.0, rel=0.015)           # t, from the model
    assert item.mass_from == "model" and item.mass_plate is None
    want = t.get("positions")
    if not want:
        assert item.positions == []
    else:
        got = [sorted(tuple(round(c, 3) for c in item.bottom[i].p) for i in p.bottom) for p in item.positions]
        exp = [sorted(tuple(round(c, 3) for c in world(t["bottom"][i])) for i in pair) for pair in want]
        assert got == exp                                                               # widest first
        assert [p.name for p in item.positions] == ["4 m", "3 m", "2 m"]


TURNS = {
    "rz 17": rz(17.0), "rz 133.7": rz(133.7), "rz 271.3": rz(271.3), "rz 45": rz(45.0), "rz 90": rz(90.0),
    "far": shift(5000.0, -7000.0, 300.0) @ rz(11.0),
    "mirror x": np.diag([-1.0, 1, 1, 1]), "mirror y": np.diag([1.0, -1, 1, 1]),
    "mirror + rz": rz(63.0) @ np.diag([-1.0, 1, 1, 1]),
    "scale 0.5": np.diag([0.5, 0.5, 0.5, 1]), "scale 3 + rz": np.diag([3.0, 3.0, 3.0, 1]) @ rz(33.0),
}


@pytest.mark.parametrize("name", NAMES)
def test_turned_shifted_mirrored_and_scaled_models_give_the_same_points(parts, name):
    plain = LO.make(parts[name], name=name)
    for label, M in TURNS.items():
        k = abs(float(np.linalg.det(M[:3, :3]))) ** (1 / 3)
        item = LO.make(turned(parts[name], M), name=name)
        assert wrong_ticks(name, item, M, tol=0.001 * k) == [], label
        assert missed(name, item, M, tol=0.001 * k) == [], label
        assert item.kind == plain.kind, label
        assert len(item.positions) == len(plain.positions), label
        assert item.mass_model == pytest.approx(plain.mass_model * k ** 3, rel=1e-6), label
        for q in item.ticked("top") + item.ticked("bottom"):
            same = [p for p in plain.top + plain.bottom if p.kind == q.kind and p.bore is not None]
            if q.bore is not None:
                assert any(q.bore == pytest.approx(p.bore * k, rel=1e-4) for p in same), label


@pytest.mark.parametrize("name", NAMES)
def test_the_parts_in_another_order_and_a_second_run_give_the_same_rows(parts, name):
    first = LO.make(parts[name], name=name)
    again = LO.make(parts[name], name=name)
    assert rows(first) == rows(again)
    assert first.top[0] is not again.top[0]                     # a new item every time: ticking one changes no other
    first.top[0].sure = not first.top[0].sure
    assert rows(LO.make(parts[name], name=name)) == rows(again)
    rnd = random.Random(605)
    for _ in range(3):
        mixed = list(parts[name])
        rnd.shuffle(mixed)
        item = LO.make(mixed, name=name)
        assert rows(item)[:len(item.top) + len(item.bottom)] == rows(again)[:len(again.top) + len(again.bottom)]
        assert [(p.name, p.bottom) for p in item.positions] == [(p.name, p.bottom) for p in again.positions]
        assert len(item.left_out) == len(again.left_out)


# FAULT 23 (small) – the grey rows depend on the order of the parts: the hollow beam's bolt pattern is named after
# "Flansch 1" or "Flansch 2", whichever part comes first (its 8 + 8 holes of two flanges are one row of 16).
def test_fault_23_the_grey_rows_do_not_depend_on_the_order_of_the_parts(parts):
    again = LO.make(parts["hollow"], name="x")
    item = LO.make(list(reversed(parts["hollow"])), name="x")
    assert sorted(rows(item)) == sorted(rows(again))


def test_one_mesh_placed_several_times(parts):
    """Four hooks that are ONE mesh (the same arrays), one of them turned half round about its bowl."""
    hf = parts["hframe"]
    hook = next(p for p in hf if p.name == "HOOK A")
    others = [p for p in hf if "HOOK" not in p.name and "HAAK" not in p.name and "HAKEN" not in p.name]
    assert len(others) == 4
    about = shift(-1.5, -1.2) @ rz(180.0) @ shift(1.5, 1.2)     # half round about the bowl's own plumb line
    places = [np.eye(4), shift(0, 2.4), shift(3.0, 0) @ about, shift(3.0, 2.4)]
    hooks = [LO.Part(f"HOOK {i + 1}", M, hook.axes, points=hook.points, triangles=hook.triangles,
                     axis_faces=hook.axis_faces) for i, M in enumerate(places)]
    item = LO.make(others + hooks, name="x")
    assert wrong_ticks("hframe", item) == [] and missed("hframe", item) == []
    assert item.kind == "FRAME"
    assert item.mass_model == pytest.approx(maker.truth("hframe")["mass_kg"] / 1000.0, rel=0.015)


# FAULT 9 – "a mesh placed several times is then measured once" (hand-over, section 1): it is measured once per place.
def test_fault_9_a_mesh_placed_several_times_is_measured_once(parts, monkeypatch):
    hook = next(p for p in parts["hframe"] if p.name == "HOOK A")
    many = [LO.Part(f"HOOK {i}", shift(0.5 * i), hook.axes, points=hook.points, triangles=hook.triangles,
                    axis_faces=hook.axis_faces) for i in range(40)]
    calls = []
    real = LD.solid

    def counting(points, triangles):
        calls.append(1)
        return real(points, triangles)

    monkeypatch.setattr(LD, "solid", counting)
    LO.mass_cog(many)
    assert len(calls) == 1


# ---------------------------------------------------------------------------------------------------------------------
# Y up

@pytest.mark.parametrize("name", NAMES)
def test_a_model_drawn_y_up_gives_the_same_points_with_up_handed_over(parts, name):
    py = turned(parts[name], Y_UP)
    pr = LO.propose(py, up=(0, 1, 0))
    assert wrong_ticks(name, pr, Y_UP) == [] and missed(name, pr, Y_UP) == []
    item = LO.make(py, name=name, up=(0.0, 1.0, 0.0))
    assert wrong_ticks(name, item, Y_UP) == [] and missed(name, item, Y_UP) == []
    assert len(item.positions) == len(LO.make(parts[name], name=name).positions)


@pytest.mark.parametrize("name", NAMES)
def test_guess_up_says_z_for_a_model_drawn_z_up(parts, name):
    axis, pr = LO.guess_up(parts[name])
    assert axis == "Z"
    assert rows(pr) == rows(LO.propose(parts[name]))


@pytest.mark.parametrize("name", [n for n in NAMES if n != "welded"])
def test_guess_up_says_y_for_a_model_drawn_y_up(parts, name):
    axis, pr = LO.guess_up(turned(parts[name], Y_UP))
    assert axis == "Y"
    assert wrong_ticks(name, pr, Y_UP) == [] and missed(name, pr, Y_UP) == []


# FAULT 2 – the welded frame drawn Y up: guess_up says "Z" and its proposal ticks two bottom lugs as top points.
def test_fault_2_guess_up_on_the_welded_frame_drawn_y_up(parts):
    axis, pr = LO.guess_up(turned(parts["welded"], Y_UP))
    assert wrong_ticks("welded", pr, Y_UP) == []                # never a wrong ticked point, whatever it guesses
    assert axis == "Y"


# FAULT 1 – an item made with up=(0, 1, 0) keeps its points Y up, but its checks, its kind and its file read z as up:
# every bottom point is "not below the top point" (red, so it can never be saved), the tilt reads 90°, a frame is
# guessed a spreader, and the file's frame is not z up.
@pytest.mark.parametrize("name", ["hframe", "beam", "welded"])
def test_fault_1_an_item_from_a_y_up_model_checks_and_saves_like_the_same_model_z_up(parts, name):
    z = LO.make(parts[name], name=name)
    y = LO.make(turned(parts[name], Y_UP), name=name, up=(0, 1, 0))
    z.wll = y.wll = 12.0
    assert y.kind == z.kind
    assert ids(LO.checks(y)) == ids(LO.checks(z))
    assert reds(LO.checks(y)) == []
    dz, dy = LO.item_data(z), LO.item_data(y, refuse=False)
    rz_, ry_ = dz["rigging"], dy["rigging"]
    assert ry_["height"] == pytest.approx(rz_["height"], abs=0.002)
    assert sorted(p[2] for p in ry_["top"]) == pytest.approx(sorted(p[2] for p in rz_["top"]), abs=0.002)
    assert sorted(p[2] for p in ry_["bottom"]) == pytest.approx(sorted(p[2] for p in rz_["bottom"]), abs=0.002)
    assert min(p[2] for p in ry_["top"]) > max(p[2] for p in ry_["bottom"])             # the file is z up


# ---------------------------------------------------------------------------------------------------------------------
# Nothing, empty parts, parts without a mesh

def test_no_parts_and_empty_parts():
    assert "part" in refusal(LO.make, []).lower()
    pr = LO.propose([])
    assert (pr.top, pr.bottom, pr.left_out, pr.positions) == ([], [], [], [])
    assert LO.guess_up([])[0] == "Z"
    m, _cog, opened = LO.mass_cog([])
    assert m == 0.0 and opened == []
    mm = LO.merged_mesh([])
    assert mm["points"].shape == (0, 3) and mm["triangles"].shape == (0, 3) and mm["names"] == []
    empty = LO.Part("PADEYE", points=np.zeros((0, 3), np.float32), triangles=np.zeros((0, 3), np.int32))
    bare = LO.Part("Part1")
    for ps in ([empty], [bare], [empty, bare]):
        item = LO.make(ps, name="x")
        assert not item.ticked("top") and not item.ticked("bottom")
        assert item.mass_model is None and item.wll is None
        got = ids(say(LO.checks(item)))
        assert {"no_wll", "no_top", "no_bottom", "no_mass"} <= set(got)
        refusal(LO.item_data, item)
    assert LO.hang([], (0, 0, 0)) == (0.0, 0.0)


def test_empty_and_meshless_parts_beside_a_real_model_change_nothing(parts):
    extra = [LO.Part("PADEYE", points=np.zeros((0, 3)), triangles=np.zeros((0, 3), int)), LO.Part("Body9")]
    item = LO.make(parts["beam"] + extra, name="x")
    assert wrong_ticks("beam", item) == [] and missed("beam", item) == []
    assert {"PADEYE", "Body9"} <= set(item.open_parts)          # no mesh: the mass from the model is not sure
    assert "open_parts" in ids(LO.checks(item))


def wrong_or_spare(name: str, item) -> list:
    """Without a mesh there is no mass and no centre of gravity: the yoke's three top holes are then all ticked –
    real lift points, so not counted as wrong here."""
    spares = [world(p) for p in maker.truth(name).get("top_spare", [])]
    return [b for b in wrong_ticks(name, item, tol=0.002)
            if not (b[0] == "top" and any(near(b[2], s, 0.002) for s in spares))]


@pytest.mark.parametrize("name", NAMES)
def test_parts_without_a_mesh_but_with_their_box_never_tick_a_wrong_point(parts, name):
    bare = [LO.Part(p.name, p.M, p.axes, lo=p.lo, hi=p.hi) for p in parts[name]]
    item = LO.make(bare, name=name)
    assert wrong_or_spare(name, item) == []
    for q in item.top + item.bottom + item.left_out:
        assert q.bore is None                                   # read from the axes alone: the hole's Ø is not known
    assert item.mass_model is None and "no_mass" in ids(LO.checks(item))


# FAULT 8 – parts without a mesh and without a box (lo / hi left out, as the Part allows): the four named hooks of the
# H-frame are ticked 1.2 m beside and 0.76 m below where they are (the box is taken as the part's origin).
@pytest.mark.parametrize("name", NAMES)
def test_fault_8_parts_without_a_mesh_and_without_a_box_never_tick_a_wrong_point(parts, name):
    bare = [LO.Part(p.name, p.M, p.axes) for p in parts[name]]
    item = LO.make(bare, name=name)
    assert wrong_or_spare(name, item) == []


# ---------------------------------------------------------------------------------------------------------------------
# Hand-made parts: a plate with holes, pins, a clicked point

def wall(r, length, centre, n=64, hollow=True):
    """The round wall of a hole (``hollow``) or of a pin, along y: points, triangles."""
    a = np.linspace(0.0, 2 * np.pi, n, endpoint=False)
    ring = np.stack([r * np.cos(a), np.zeros(n), r * np.sin(a)], axis=1)
    pts = np.concatenate([ring + (0, -length / 2, 0), ring + (0, length / 2, 0)]) + np.asarray(centre, float)
    tri = []
    for i in range(n):
        j = (i + 1) % n
        tri += [(i, n + i, j), (j, n + i, n + j)]
    tri = np.array(tri)
    p0, p1, p2 = pts[tri[0]]
    out = (p0 + p1 + p2) / 3 - np.asarray(centre, float)
    out[1] = 0.0
    faces_out = float(np.cross(p1 - p0, p2 - p0) @ out) > 0
    if faces_out == hollow:
        tri = tri[:, ::-1]
    return pts, tri


def box_mesh(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    t = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6],
                  [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    return c, t


def hand_part(name="Part1", hollow=True, M=None, top_r=0.030, bottom_r=0.025, plate=0.03):
    """A beam (a box) with a round face above it and one below it, level along y: holes (``hollow``) or pins."""
    P, T = box_mesh((-1.0, -0.1, -0.3), (1.0, 0.1, 0.0))
    axes, faces = [], []
    for r, c in ((top_r, (0.0, 0.0, 0.10)), (bottom_r, (0.4, 0.0, -0.40))):
        p, t = wall(r, plate, c, hollow=hollow)
        faces.append((len(T), len(t), len(axes)))
        T = np.concatenate([T, t + len(P)])
        P = np.concatenate([P, p])
        axes.append((*c, 0.0, 1.0, 0.0, r))
    return LO.Part(name, M, np.array(axes), points=P.astype(np.float32), triangles=T.astype(np.int32),
                   axis_faces=np.array(faces))


def test_a_hand_made_plate_with_holes_and_the_same_with_pins():
    pr = LO.propose([hand_part()])
    assert [q.sure for q in pr.top] == [True] and [q.sure for q in pr.bottom] == [True]
    top, bottom = pr.top[0], pr.bottom[0]
    assert near(top.p, (0.0, 0.0, 0.10)) and near(bottom.p, (0.4, 0.0, -0.40))
    assert top.bore == pytest.approx(0.060, abs=0.0002) and bottom.bore == pytest.approx(0.050, abs=0.0002)
    assert top.plate == pytest.approx(0.03, abs=0.0005)
    assert top.name and bottom.name and top.name != "Part1"     # a CAD default name says nothing
    assert LO.guess_kind(pr.top, pr.bottom) == "TOOL"           # one load point
    # round bars instead of holes (their faces look outward): nothing may be ticked
    for M in (None, np.diag([-1.0, 1, 1, 1]), rz(40.0), np.diag([0.5, 0.5, 0.5, 1])):
        pins = LO.propose([hand_part(hollow=False, M=M)])
        assert not any(q.sure for q in pins.top + pins.bottom + pins.left_out)
    # mirrored exactly: the holes are still holes
    mir = LO.propose([hand_part(M=np.diag([-1.0, 1, 1, 1]))])
    assert [q.sure for q in mir.top] == [True] and [q.sure for q in mir.bottom] == [True]
    assert near(mir.bottom[0].p, (-0.4, 0.0, -0.40))


# FAULT 7 – a part that is mirrored AND a little squeezed (not rigid: "measured where it stands") has its faces read
# inside out: a solid round pin is ticked as "a round hole" (and the real holes of such a part are not seen).
def test_fault_7_a_mirrored_and_squeezed_part_never_ticks_a_pin_as_a_hole():
    for M in (np.diag([-1.0, 1, 1.02, 1]), np.diag([1.0, -1.0, 1.0 + 1e-5, 1]), rz(25.0) @ np.diag([-1.0, 1, 1.02, 1])):
        pr = LO.propose([hand_part(hollow=False, M=M)])
        assert [q.why for q in pr.top + pr.bottom + pr.left_out if q.sure] == []


def test_a_clicked_point_and_a_grey_row_added_with_one_click(parts):
    item = LO.make(parts["hollow"], name="HO")
    item.wll = 12.0
    grey = next(q for q in item.left_out if q.kind == "hole")
    grey.where, grey.sure = "bottom", True                      # "one click to add"
    item.left_out.remove(grey)
    item.bottom.append(grey)
    LO.name_points(item.top, item.bottom, item.left_out)
    assert len(item.ticked("bottom")) == 3 and len({q.label for q in item.bottom}) == 3
    assert reds(LO.checks(item)) == []
    data = LO.item_data(item)
    assert len(data["rigging"]["bottom"]) == 3 and data["rigging"]["bottom_bore"][2] == pytest.approx(219.1, abs=0.5)
    item = LO.make(parts["hframe"], name="HF")
    item.wll = 12.0
    q = LO.picked((0.1, 0.0, 0.2), "top", part="PADEYE TOP", bore=0.05, plate=0.03, axis=(0, 1, 0))
    assert (q.kind, q.sure, q.where, q.bore, q.plate) == ("picked", True, "top", 0.05, 0.03)
    assert isinstance(q.p, tuple) and q.wll is None
    for where in ("", "side", "TOP", None):
        refusal(LO.picked, (0, 0, 0), where)
    refusal(LO.set_kind, item, "BANANA")
    for kind, (lib, tool, words) in LO.KINDS.items():
        LO.set_kind(item, kind)
        d = LO.item_data(item)
        assert d["kind"] == lib and d["rigging"].get("tool", "") == tool and words
    assert {k: v[:2] for k, v in LO.KINDS.items()} == {
        "SPREADER": ("spreader_beam", ""), "FRAME": ("lifting_frame", ""), "YOKE": ("lifting_tool", "yoke"),
        "TOOL": ("lifting_tool", "special")}


# ---------------------------------------------------------------------------------------------------------------------
# Decoys the test models do not have (made here with the shape library, read by the importer)

def _read_model(asm, folder) -> list:
    path = os.path.join(str(folder), "model.step")
    G.write_step(asm, path)
    step_reader.read_step(path, str(folder), "draft")
    return LO.parts_from_cache(str(folder))


@pytest.fixture(scope="module")
def bow_model(tmp_path_factory):
    """A beam that hangs from a bow of Ø44 bar, two lugs below, and an upright carrying handle of Ø20 bar on top."""
    a = G.Asm("DX-1")
    bh = 300.0
    a.add(one_solid_part("TRAEGER", G.box(-1500, -100, -bh, 3000, 200, bh), maker.YELLOW))
    sh, top = maker.bow(0, 0, 0.0, R=110, r=22, leg=90, along="y")
    a.add(one_solid_part("BEUGEL", sh, maker.RED))
    bottom = []
    for i, x in enumerate((-1300.0, 1300.0)):
        sh, p = maker.padeye(x, 0, -bh, width=200, height=230, t=40, hole=30, along="y", up=False)
        a.add(one_solid_part(f"Lasche {i + 1}", sh, maker.RED))
        bottom.append(p)
    sh, handle = maker.bow(1200.0, 0, 0.0, R=55, r=10, leg=40, along="y")
    a.add(one_solid_part("GRIFF", sh, maker.GREY))
    return _read_model(a, tmp_path_factory.mktemp("gear_bow")), {"top": [top], "bottom": bottom, "handle": handle}


@pytest.fixture(scope="module")
def holes_model(tmp_path_factory):
    """A beam with a top padeye and two bottom lugs (CAD default names) and, at the height of the lugs: a block with
    two blind tapped holes, a cover plate held by two M12 bolts (the bolts are in their holes), a short pipe sleeve."""
    a = G.Asm("DX-2")
    bh = 300.0
    a.add(one_solid_part("TRAEGER", G.box(-1500, -100, -bh, 3000, 200, bh), maker.YELLOW))
    sh, top = maker.padeye(0, 0, 0.0, width=240, height=260, t=50, hole=38, along="y")
    a.add(one_solid_part("Part7", sh, maker.RED))
    bottom = []
    for i, x in enumerate((-1300.0, 1300.0)):
        sh, p = maker.padeye(x, 0, -bh, width=200, height=230, t=40, hole=30, along="y", up=False)
        a.add(one_solid_part(f"Part{i + 8}", sh, maker.RED))
        bottom.append(p)
    zc = -bh - 150.0
    blind = [G.cyl(8.75, 40, (-500.0 + dx, -60, zc), (0, 1, 0)) for dx in (-60.0, 60.0)]          # M20 x 40 deep
    a.add(one_solid_part("Block", G.cut(G.box(-600, -60, -bh - 220, 200, 120, 220), *blind), maker.GREY))
    thru = [G.cyl(7, 14, (500.0 + dx, -72, zc), (0, 1, 0)) for dx in (-60.0, 60.0)]
    a.add(one_solid_part("Block2", G.box(400, -60, -bh - 220, 200, 120, 220), maker.GREY))
    a.add(one_solid_part("Deckel", G.cut(G.box(400, -70, -bh - 220, 200, 10, 180), *thru), maker.GREY))
    for k, dx in enumerate((-60.0, 60.0)):
        bolt = G.fuse(G.cyl(6.9, 10, (500.0 + dx, -70, zc), (0, 1, 0)), G.cyl(10, 8, (500.0 + dx, -78, zc), (0, 1, 0)))
        a.add(one_solid_part(f"ISO 4017 M12x30 {k + 1}", bolt, maker.GREY))
    a.add(one_solid_part("Huelse", G.tube(30.0, 20.0, 100.0, (0, -50, -bh - 200.0), (0, 1, 0)), maker.GREY))
    truth = {"top": [top], "bottom": bottom, "blind": [(-560.0, -40.0, zc), (-440.0, -40.0, zc)],
             "bolted": [(440.0, -65.0, zc), (560.0, -65.0, zc)], "sleeve": (0.0, 0.0, -bh - 200.0)}
    return _read_model(a, tmp_path_factory.mktemp("gear_holes")), truth


def _ticked_near(item, p_mm, tol=0.03) -> list:
    return [(q.where, q.part, q.why) for q in item.top + item.bottom + item.left_out
            if q.sure and near(q.p, world(p_mm), tol)]


def test_my_own_models_real_points_are_found(bow_model, holes_model):
    for ps, t in (bow_model, holes_model):
        item = LO.make(ps, name="DX")
        for p in t["top"]:
            assert any(q.sure and near(q.p, world(p)) for q in item.top)
        for p in t["bottom"]:
            assert any(q.sure and near(q.p, world(p)) for q in item.bottom)
        assert item.mass_model and item.wll is None


# FAULT 3 – an upright carrying handle of Ø20 bar on the beam is ticked as a second top point ("a bow of Ø20 mm bar
# over the top") beside the real bow of Ø44 bar.
def test_fault_3_a_carrying_handle_is_never_ticked(bow_model):
    ps, t = bow_model
    item = LO.make(ps, name="DX")
    assert _ticked_near(item, t["handle"]) == []
    assert len(item.ticked("top")) == 1


# FAULT 4 – the two bolt holes of a bolted cover plate, with the bolts modelled in them, are ticked as bottom points.
def test_fault_4_bolt_holes_with_their_bolts_in_them_are_never_ticked(holes_model):
    ps, t = holes_model
    item = LO.make(ps, name="DX")
    assert [_ticked_near(item, p) for p in t["bolted"]] == [[], []]


# FAULT 5 – blind tapped holes (M20, 40 deep, in a solid block) are ticked as bottom points "in a 40 mm plate".
def test_fault_5_blind_holes_are_never_ticked(holes_model):
    ps, t = holes_model
    item = LO.make(ps, name="DX")
    assert [_ticked_near(item, p) for p in t["blind"]] == [[], []]


# FAULT 6 – the bore of a short pipe sleeve (Ø60 x 10, 100 long) is ticked as "a round hole Ø40 mm … in a 100 mm
# plate": a tube's bore counts as a plate's hole up to 3 x its Ø long.
def test_fault_6_a_pipe_sleeves_bore_is_never_ticked(holes_model):
    ps, t = holes_model
    item = LO.make(ps, name="DX")
    assert _ticked_near(item, t["sleeve"]) == []


def test_my_own_models_tick_nothing_else(bow_model, holes_model):
    """Whatever the decoys do: the count of ticked rows says how many wrong ones there are (for the report)."""
    for ps, t in (bow_model, holes_model):
        item = LO.make(ps, name="DX")
        real = t["top"] + t["bottom"]
        decoys = [t[k] for k in ("handle", "sleeve") if k in t] + list(t.get("blind", [])) + list(t.get("bolted", []))
        for q in item.top + item.bottom:
            if q.sure:
                assert any(near(q.p, world(p), 0.03) for p in real + decoys), (q.part, q.p, q.why)


# ---------------------------------------------------------------------------------------------------------------------
# Never a guessed number

@pytest.mark.parametrize("name", NAMES)
def test_make_leaves_every_wll_and_the_angle_limit_empty_and_nothing_is_saved_without_a_wll(parts, name):
    item = LO.make(parts[name], name=name, made_from=maker.file_name(name))
    assert item.wll is None and item.top_sling_angle_max is None and item.mass_plate is None
    assert all(q.wll is None for q in item.top + item.bottom + item.left_out)
    assert all(p.wll is None and p.top_sling_angle_max is None for p in item.positions)
    assert item.lowest_wll() is None and item.position_wll() is None and item.angle_limit() is None
    assert LO.node_summary(item)["wll"] is None
    got = say(LO.checks(item))
    assert ("no_position_wll" if item.positions else "no_wll") in ids(got) and LO.refuses(got)
    words = refusal(LO.item_data, item)
    assert "WLL" in words and "plate" in words
    raw = LO.item_data(item, refuse=False)                      # even unrefused: no number that was not typed
    assert "wll" not in raw
    r = raw["rigging"]
    assert "top_sling_angle_max" not in r
    for key in ("top_wll", "bottom_wll", "top_spare_wll"):
        assert key not in r
    for row in r.get("positions", []):
        assert "wll" not in row and "top_sling_angle_max" not in row and "bottom_wll" not in row
    assert say(LO.use_checks(item, load=0.001))[0].id == "no_wll"
    # typed: saved
    if item.positions:
        for p in item.positions:
            p.wll = 5.0
    else:
        item.wll = 5.0
    assert not LO.refuses(LO.checks(item))
    assert LO.item_data(item)["wll"] == 5.0


# ---------------------------------------------------------------------------------------------------------------------
# Checks: every id of the hand-over's tables, its level, plain words

LEVELS = {
    "no_name": RED, "no_wll": RED, "no_position_wll": RED, "bad_wll": RED, "empty_position": RED, "no_position": RED,
    "no_top": RED, "no_bottom": RED, "bottom_above_top": RED, "bad_angle": RED, "bad_mass": RED, "no_mass": RED,
    "tilt": AMBER, "cog_off": AMBER, "point_wll": AMBER, "mass_half": AMBER, "open_parts": AMBER,
    "mass_model": NOTE, "mass_plate": NOTE, "no_angle": NOTE,
}


def good(parts, name="beam", wll=20.0):
    item = LO.make(parts[name], name="LB-6")
    if item.positions:
        for p in item.positions:
            p.wll = wll
    else:
        item.wll = wll
    return item


def _scenarios(parts) -> dict:
    """id -> [items in which that check must show]."""
    out: dict = {k: [] for k in LEVELS}

    def add(key, model="beam", **change):
        item = good(parts, model)
        for k, v in change.items():
            setattr(item, k, v)
        out[key].append(item)
        return item

    add("no_name", name="")
    add("no_name", name="   ")
    add("no_wll", wll=None)
    it = add("no_position_wll", "adjust")
    it.positions[1].wll = None
    add("bad_wll", wll=-1.0)
    add("bad_wll", wll=float("nan"))
    it = add("bad_wll", "adjust")
    it.positions[2].wll = -3.0
    it = add("bad_wll", "adjust")
    it.positions[0].wll = 0.0
    it.wll = 5.0
    it = add("bad_wll")
    it.bottom[0].wll = 0.0
    it = add("bad_wll")
    it.top[0].wll = -2.0
    it = add("empty_position", "adjust")
    for k in it.positions[0].bottom:
        it.bottom[k].sure = False
    add("no_position", "adjust", position=3)
    add("no_position", "adjust", position=-1)
    it = add("no_top")
    it.top[0].sure = False
    it = add("no_bottom")
    for q in it.bottom:
        q.sure = False
    it = add("bottom_above_top")
    it.bottom[0].p = (it.bottom[0].p[0], it.bottom[0].p[1], it.top[0].p[2] + 0.05)
    it = add("bottom_above_top")
    it.bottom[1].p = (it.bottom[1].p[0], it.bottom[1].p[1], it.top[0].p[2])              # level with it: not below
    for lim in (0.0, 90.0, 120.0, -5.0, float("nan")):
        add("bad_angle", top_sling_angle_max=lim)
    it = add("bad_angle", "adjust")
    it.positions[1].top_sling_angle_max = 95.0
    add("bad_mass", mass_plate=0.0)
    add("bad_mass", mass_plate=-1.0)
    add("no_mass", mass_model=None)
    it = add("tilt")
    it.cog = (it.cog[0] + 0.5, it.cog[1], it.cog[2])
    it = add("cog_off", "welded")
    it.cog = (it.cog[0] + 0.3, it.cog[1], it.cog[2])
    it = add("point_wll")
    it.bottom[0].wll = 1.0
    add("mass_half", wll=5.0)
    add("open_parts", open_parts=["Part1"])
    add("mass_model")
    add("mass_plate", "hollow", mass_plate=0.31)
    add("no_angle", "welded")
    add("no_angle", "adjust")
    return out


def test_every_check_of_the_table_shows_with_its_level_and_plain_words(parts):
    for key, items in _scenarios(parts).items():
        assert items, key
        for item in items:
            got = say(LO.checks(item))
            mine = [c for c in got if c.id == key]
            assert mine, (key, ids(got))
            for c in mine:
                assert c.level == LEVELS[key], key
            for c in got:
                assert isinstance(c, LO.Check) and c.level == LEVELS[c.id], c.id      # no id outside the table
                assert isinstance(c.words, str) and len(c.words) > 8
                assert c.words[0].isupper() or c.words[0].isdigit() or c.words[0] in "'\""
                assert c.words.rstrip()[-1] in ".!)" and "None" not in c.words and "nan" not in c.words.lower()
                assert c[0] == c.level and c[1] == c.words                              # a tuple, as documented
            assert LO.refuses(got) == any(c.level == RED for c in got)


def test_red_refuses_use_once_and_save_amber_and_note_do_not(parts, tmp_path):
    for key, items in _scenarios(parts).items():
        for item in items:
            got = LO.checks(item)
            if reds(got):
                words = refusal(LO.item_data, item)
                for c in reds(got):
                    assert c.words in words                     # the refusal says every red check
                assert isinstance(LO.item_data(item, refuse=False), dict)
            else:
                assert LEVELS[key] in (AMBER, NOTE)
                data = LO.item_data(item)                       # said, allowed
                assert LL.from_data(data).problems == []
                LL.write_item(data, str(tmp_path / key))
                assert LO.project_copy(data)["item"]["name"] == item.name


def test_a_good_item_has_only_notes(parts):
    for name in NAMES:
        item = good(parts, name, wll=40.0)
        got = say(LO.checks(item))
        assert not reds(got)
        assert {c.id for c in got} <= {"mass_model", "no_angle", "tilt", "cog_off"}, name
    yk = good(parts, "yoke", wll=40.0)
    assert "tilt" in ids(LO.checks(yk))                         # the ballast: empty, it hangs tilted – said, allowed
    tilt, off = LO.hang(yk.top, yk.cog)
    assert 2.0 < tilt < 30.0 and 0.03 < off < 0.2


# FAULT 11 – the table says a note tells where the mass comes from (``mass_model`` / ``mass_plate``); with a typed
# plate mass near the model's (or with no model mass at all) there is no note.
def test_fault_11_a_typed_plate_mass_is_said_as_coming_from_the_plate(parts):
    item = good(parts)
    item.mass_plate = round(item.mass_model * 1.02, 3)
    assert item.mass_from == "plate"
    assert "mass_plate" in ids(LO.checks(item))
    bare = good(parts)
    bare.mass_model, bare.mass_plate = None, 4.4
    assert "mass_plate" in ids(LO.checks(bare))


def test_the_plate_mass_wins_and_is_marked(parts):
    item = good(parts, "hollow")
    model = item.mass_model
    assert item.mass == model and item.mass_from == "model"
    item.mass_plate = 0.314
    assert item.mass == 0.314 and item.mass_from == "plate"
    words = next(c.words for c in say(LO.checks(item)) if c.id == "mass_plate")
    assert "0.314" in words and f"{model:.3g}" in words
    data = LO.item_data(item)
    assert data["mass"] == 0.314 and data["mass_from"] == "plate"
    assert LO.node_summary(item)["mass_from"] == "plate" and LO.node_summary(item)["mass"] == 0.314
    back = LO.read(data)
    assert back.mass == 0.314 and back.mass_from == "plate"
    item.mass_plate = None
    assert LO.item_data(item)["mass_from"] == "model"


# FAULT 10 – ``item_data`` (refusing on) hands out data the library refuses: a spare top hole with a WLL of 0 is not
# checked ("a WLL of 0 or less (item, position or point)" is red), and neither is a WLL of infinity.
def test_fault_10_what_item_data_hands_out_is_a_valid_library_item(parts, tmp_path):
    yk = good(parts, "yoke")
    for q in yk.top:
        if q.spare:
            q.wll = 0.0
    lb = good(parts)
    lb.wll = float("inf")
    for item in (yk, lb):
        try:
            data = LO.item_data(item)
        except LO.OwnError:
            continue                                            # refused in plain words: fine
        assert LL.from_data(data).problems == []
        LL.write_item(data, str(tmp_path))


# ---------------------------------------------------------------------------------------------------------------------
# Positions and the top sling angle limit (owner's note 1)

def lb6(parts):
    item = LO.make(parts["adjust"], name="LB-6")
    for p, w in zip(item.positions, (10.0, 8.0, 6.0)):          # "4 m", "3 m", "2 m"
        p.wll = w
    return item


def test_the_position_in_use_decides_the_wll(parts):
    item = lb6(parts)
    assert [item.position_wll(i) for i in range(3)] == [10.0, 8.0, 6.0]
    assert item.position_wll() == 10.0 and item.lowest_wll() == 6.0
    assert say(LO.use_checks(item, position=0, load=9.0)) == []
    assert say(LO.use_checks(item, position=0, load=10.0)) == []                        # exactly the WLL passes
    over = say(LO.use_checks(item, position=2, load=9.0))       # the same load, another position
    assert ids(over) == ["over_wll"] and over[0].level == RED
    assert over[0].words == "9 t hangs from 'LB-6': over its WLL in position '2 m' (6 t)."
    assert LO.use_checks(item, position=0, load=12.0)[0].words == \
        "12 t hangs from 'LB-6': over its WLL in position '4 m' (10 t)."
    item.position = 2                                           # no position handed over: the one in use
    assert ids(LO.use_checks(item, load=9.0)) == ["over_wll"]
    assert ids(LO.use_checks(item, load=6.0)) == []
    assert LO.node_summary(item)["wll"] == 6.0
    assert [b for b in LO.node_summary(item)["outs"]] == [item.bottom[i].label for i in item.positions[2].bottom]
    assert LO.node_summary(item)["positions"] == [("4 m", 10.0), ("3 m", 8.0), ("2 m", 6.0)]
    # a position that is not there
    for bad_at in (3, 7, -1):
        got = say(LO.use_checks(item, position=bad_at, load=1.0))
        assert ids(got) == ["no_position"] and got[0].level == RED
    assert LO.use_checks(item, position=3)[0].words == "'LB-6' has no position 4: pick one of its 3."
    # a position without a WLL (and the item has none)
    item.positions[1].wll = None
    got = say(LO.use_checks(item, position=1, load=1.0))
    assert ids(got) == ["no_wll"] and got[0].level == RED
    assert got[0].words == "'LB-6' has no WLL in position '3 m': type it from the item's plate."
    # … it takes the item's own when that is typed
    item.wll = 7.0
    assert item.position_wll(1) == 7.0 and item.lowest_wll() == 6.0
    assert ids(LO.use_checks(item, position=1, load=7.5)) == ["over_wll"]
    assert LO.use_checks(item, position=1, load=7.0) == []


def test_the_item_as_an_older_app_reads_it_has_the_lowest_wll_of_its_positions(parts):
    for wlls, at in (((10.0, 8.0, 6.0), 0), ((6.0, 10.0, 8.0), 1), ((8.0, 6.5, 10.0), 2)):
        item = LO.make(parts["adjust"], name="LB-6")
        for p, w in zip(item.positions, wlls):
            p.wll = w
        item.position = at
        data = LO.item_data(item)
        assert data["wll"] == min(wlls)
        r = data["rigging"]
        assert r["position"] == at and [row["wll"] for row in r["positions"]] == list(wlls)
        assert r["bottom"] == r["positions"][at]["bottom"]      # ``bottom`` repeats the position in use
        assert len(r["bottom"]) == 2 and len(r["top"]) == 2
        g = LG.gear_of(LL.from_data(data))
        assert g.problems == [] and g.wll == pytest.approx(min(wlls) * 1000.0)
        assert [LG.own_limits(g, i)[0] for i in range(3)] == pytest.approx([w * 1000.0 for w in wlls])
        assert LG.own_limits(g) == (pytest.approx(wlls[at] * 1000.0), None)
        assert g.position == at and [p.name for p in g.positions] == ["4 m", "3 m", "2 m"]


def test_the_top_sling_angle_limit(parts):
    item = lb6(parts)
    assert LO.from_level(60.0) == 30.0 and LO.from_level(LO.from_level(37.5)) == 37.5 and LO.from_level(45) == 45.0
    assert "30° from the plumb" in LO.angle_words(30.0) and "60° from the level" in LO.angle_words(30.0)
    # no limit typed: nothing is checked, and a note says so
    assert LO.use_checks(item, top_angles=[80.0, 80.0], load=1.0) == []
    assert "no_angle" in ids(LO.checks(item))
    item.top_sling_angle_max = 45.0                             # degrees to the plumb
    assert "no_angle" not in ids(LO.checks(item))
    assert LO.use_checks(item, top_angles=[45.0, 45.0], load=1.0) == []                 # exactly at the limit passes
    assert LO.use_checks(item, top_angles=[10.0, 44.9], load=1.0) == []
    assert LO.use_checks(item, top_angles=[], load=1.0) == [] and LO.use_checks(item, load=1.0) == []
    got = say(LO.use_checks(item, top_angles=[30.0, 52.0], load=1.0))                   # the flattest sling counts
    assert ids(got) == ["sling_angle"] and got[0].level == RED
    assert got[0].words == ("The top slings stand 52° from the plumb: 'LB-6' allows at most 45° from the plumb "
                            "(45° from the level) in position '4 m'. Use longer top slings.")
    assert ids(LO.use_checks(item, top_angles=(46.0,), load=1.0)) == ["sling_angle"]
    # a plate that gives it from the level: 60° from the level = 30° to the plumb
    item.top_sling_angle_max = LO.from_level(60.0)
    assert LO.use_checks(item, top_angles=[30.0], load=1.0) == []
    assert ids(LO.use_checks(item, top_angles=[35.0], load=1.0)) == ["sling_angle"]
    # a position's own limit beats the item's – a tighter one and a wider one
    item.top_sling_angle_max = 45.0
    item.positions[1].top_sling_angle_max = 30.0
    item.positions[2].top_sling_angle_max = 60.0
    assert [item.angle_limit(i) for i in range(3)] == [45.0, 30.0, 60.0]
    assert LO.use_checks(item, position=0, top_angles=[40.0], load=1.0) == []
    got = say(LO.use_checks(item, position=1, top_angles=[40.0], load=1.0))
    assert ids(got) == ["sling_angle"] and "at most 30° from the plumb (60° from the level)" in got[0].words
    assert "'3 m'" in got[0].words
    assert LO.use_checks(item, position=2, top_angles=[55.0], load=1.0) == []
    assert ids(LO.use_checks(item, position=0, top_angles=[55.0], load=1.0)) == ["sling_angle"]
    # both at once: over the WLL and too flat
    both = LO.use_checks(item, position=2, top_angles=[70.0], load=6.5)
    assert sorted(ids(both)) == ["over_wll", "sling_angle"]
    # through the file and the rigging's reader
    data = LO.item_data(item)
    r = data["rigging"]
    assert r["top_sling_angle_max"] == 45.0
    assert [row.get("top_sling_angle_max") for row in r["positions"]] == [None, 30.0, 60.0]
    g = LG.gear_of(LL.from_data(data))
    assert g.top_sling_angle_max == 45.0
    assert [LG.own_limits(g, i)[1] for i in range(3)] == [45.0, 30.0, 60.0]
    back = LO.read(data)
    assert [back.angle_limit(i) for i in range(3)] == [45.0, 30.0, 60.0]
    assert ids(LO.use_checks(back, position=1, top_angles=[40.0], load=1.0)) == ["sling_angle"]


def test_one_position_and_no_limit_is_a_simple_item(parts):
    simple = LO.make(parts["beam"], name="LB-6")
    simple.wll = 10.0
    one = LO.make(parts["beam"], name="LB-6")
    one.positions = [LO.Position("6 m", [0, 1], 10.0)]
    assert ids(LO.checks(one)) == ids(LO.checks(simple))
    for load in (0.0, 9.99, 10.0, 10.01, 25.0):
        for angles in (None, [5.0], [89.0, 89.0]):
            a = LO.use_checks(simple, top_angles=angles, load=load)
            b = LO.use_checks(one, top_angles=angles, load=load)
            assert [(c.level, c.id) for c in a] == [(c.level, c.id) for c in b]
            assert ids(a) == (["over_wll"] if load > 10.0 else [])
    d1, d2 = LO.item_data(simple), LO.item_data(one)
    for key in ("kind", "wll", "mass", "cog", "units"):
        assert d1[key] == d2[key]
    for key in ("top", "bottom", "height", "cog"):
        assert d1["rigging"][key] == d2["rigging"][key]
    assert "positions" not in d1["rigging"] and "top_sling_angle_max" not in d1["rigging"]
    g1, g2 = LG.gear_of(LL.from_data(d1)), LG.gear_of(LL.from_data(d2))
    assert LG.own_limits(g1) == LG.own_limits(g2) == (10000.0, None)
    assert (g1.top, g1.bottom, g1.wll, g1.mass) == (g2.top, g2.bottom, g2.wll, g2.mass)
    assert g1.positions == [] and len(g2.positions) == 1


# FAULT 12 – ``top_angles`` as a NumPy array (what a solver hands over): ValueError "The truth value of an array …".
def test_fault_12_top_angles_may_be_a_numpy_array(parts):
    item = lb6(parts)
    item.top_sling_angle_max = 45.0
    assert LO.use_checks(item, top_angles=np.array([30.0, 30.0]), load=1.0) == []
    assert ids(LO.use_checks(item, top_angles=np.array([30.0, 60.0]), load=1.0)) == ["sling_angle"]


# FAULT 13 – one angle that is not a number hides a sling that stands far too flat: [nan, 80°] against 45° passes.
def test_fault_13_an_angle_that_is_not_a_number_does_not_hide_a_flat_sling(parts):
    item = lb6(parts)
    item.top_sling_angle_max = 45.0
    assert ids(LO.use_checks(item, top_angles=[80.0, float("nan")], load=1.0)) == ["sling_angle"]
    assert reds(LO.use_checks(item, top_angles=[float("nan"), 80.0], load=1.0))


# FAULT 14 – the words of a red check round both numbers to whole ones and then say the same number twice:
# "The top slings stand 45° from the plumb: … allows at most 45° from the plumb" (45.4° against 45°) and
# "The Ø64 mm shackle pin does not fit the Ø64 mm hole" (a Ø64.4 pin).
def test_fault_14_a_red_sentence_does_not_say_the_same_number_for_both_sides(parts):
    item = lb6(parts)
    item.top_sling_angle_max = 45.0
    got = LO.use_checks(item, top_angles=[45.4], load=1.0)
    assert ids(got) == ["sling_angle"]
    assert "stand 45° from the plumb" not in got[0].words
    fit = LO.shackle_fit(0.064, 0.04, 0.0644, where="A")
    assert ids(fit) == ["pin_fit"]
    assert "Ø64 mm shackle pin" not in fit[0].words


# FAULT 15 – a position without its own WLL takes the item's (10 t) while it is made; saved and read back it has the
# lowest of the other positions (8 t): the file's one ``wll`` is that lowest and the position's row holds none.
def test_fault_15_a_position_that_takes_the_items_wll_keeps_it_through_the_file(parts):
    item = LO.make(parts["adjust"], name="LB-6")
    item.wll = 10.0
    item.positions[1].wll = 8.0
    assert [item.position_wll(i) for i in range(3)] == [10.0, 8.0, 10.0]
    data = LO.item_data(item)
    assert data["wll"] == 8.0                                   # an older app: the lowest
    back = LO.read(data)
    assert [back.position_wll(i) for i in range(3)] == [10.0, 8.0, 10.0]
    g = LG.gear_of(LL.from_data(data))
    assert [LG.own_limits(g, i)[0] for i in range(3)] == [10000.0, 8000.0, 10000.0]


# FAULT 16 – a ticked bottom point that is in no position (the user removed a position, its holes stay ticked) is
# dropped from the file without a word: no check says it.
def test_fault_16_a_ticked_bottom_point_in_no_position_is_said_or_kept(parts):
    item = lb6(parts)
    item.positions.pop()                                        # "2 m" goes, its two holes stay ticked
    assert len(item.ticked("bottom")) == 6
    got = LO.checks(item)
    data = LO.item_data(item, refuse=False)
    kept = {tuple(p) for row in data["rigging"]["positions"] for p in row["bottom"]}
    assert len(kept) == 6 or any(c.level in (RED, AMBER) for c in got)


# ---------------------------------------------------------------------------------------------------------------------
# The bore and the shackle (owner's note 2)

def test_the_shackle_fit_words_and_nothing_checked_without_a_bore():
    both = say(LO.shackle_fit(0.064, 0.040, 0.070, 0.038, where="A"))
    assert [(c.level, c.id) for c in both] == [(RED, "pin_fit"), (RED, "jaw_fit")]
    assert both[0].words == "The Ø70 mm shackle pin does not fit the Ø64 mm hole of 'A'."
    assert both[1].words == "The shackle's 38 mm opening does not go over the 40 mm plate of 'A'."
    assert say(LO.shackle_fit(0.064, None, 0.070))[0].words == "The Ø70 mm shackle pin does not fit the Ø64 mm hole."
    assert LO.shackle_fit(0.064, 0.040, 0.060, 0.050, where="A") == []                  # it fits
    assert LO.shackle_fit(0.064, 0.040, 0.060) == []                                    # no jaw given: not checked
    assert ids(LO.shackle_fit(0.064, 0.040, 0.064)) == ["pin_fit"]                      # no play at all: no fit
    assert ids(LO.shackle_fit(0.064, 0.040, 0.060, 0.040)) == ["jaw_fit"]
    # the bore / the plate not known (a hook, a bow, a part without a mesh): nothing is checked
    assert LO.shackle_fit(None, None, 0.070, 0.038, where="A") == []
    assert LO.shackle_fit(None, 0.040, 0.500) == []
    assert ids(LO.shackle_fit(None, 0.040, 0.070, 0.038)) == ["jaw_fit"]
    assert ids(LO.shackle_fit(0.064, None, 0.070, 0.001)) == ["pin_fit"]


def test_the_finders_bore_goes_into_the_check_and_through_the_file(parts):
    yk = good(parts, "yoke")
    b = yk.ticked("bottom")[0]
    fit = LO.shackle_fit(b.bore, b.plate, 0.070, 0.038, where=b.label)
    assert fit[0].words == f"The Ø70 mm shackle pin does not fit the Ø64 mm hole of '{b.label}'."
    assert fit[1].words == f"The shackle's 38 mm opening does not go over the 40 mm plate of '{b.label}'."
    assert LO.shackle_fit(b.bore, b.plate, 0.060, 0.045) == []
    data = LO.item_data(yk)
    r = data["rigging"]
    assert r["bottom_bore"] == [64.0, 64.0] and r["bottom_plate"] == [40.0, 40.0]       # mm in the file
    assert r["top_bore"] == [90.0] and r["top_spare_bore"] == [90.0, 90.0] and r["top_plate"] == [60.0]
    g = LG.gear_of(LL.from_data(data))
    assert g.bottom_bore == pytest.approx([0.064, 0.064]) and g.bottom_plate == pytest.approx([0.040, 0.040])
    assert g.top_bore == pytest.approx([0.090]) and g.top_plate == pytest.approx([0.060])
    back = LO.read(data)
    assert [q.bore for q in back.bottom] == pytest.approx([0.064, 0.064])
    assert [q.bore for q in back.top] == pytest.approx([0.090, 0.090, 0.090])
    # hooks: no bore in the file, nothing checked
    hf = LO.item_data(good(parts, "hframe"))
    assert "bottom_bore" not in hf["rigging"] and hf["rigging"]["top_bore"] == [80.0]
    assert LG.gear_of(LL.from_data(hf)).bottom_bore == []
    hook = LO.read(hf).bottom[0]
    assert hook.bore is None and LO.shackle_fit(hook.bore, hook.plate, 0.2, 0.001) == []
    # a typed bore on a clicked point
    q = LO.picked((0, 0, 0), "bottom", bore=0.022, plate=0.012)
    assert ids(LO.shackle_fit(q.bore, q.plate, 0.025, 0.030, where="P")) == ["pin_fit"]


# ---------------------------------------------------------------------------------------------------------------------
# The library: 1.0 <-> 1.1 both ways

def own_items(parts) -> dict:
    """Three 1.1 items as ``item_data`` gives them: positions + limits, a yoke with spares, a frame with hooks."""
    ad = lb6(parts)
    ad.top_sling_angle_max = 45.0
    ad.positions[1].top_sling_angle_max = 30.0
    ad.position = 1
    ad.made_from = "test_gear_adjust.step"
    ad.revision = 3
    yk = LO.make(parts["yoke"], name="YK-3")
    yk.wll, yk.mass_plate = 3.0, 2.0
    yk.bottom[0].wll = yk.bottom[1].wll = 1.5
    hf = LO.make(parts["hframe"], name="HF-12")
    hf.wll = 12.0
    return {"adjust": LO.item_data(ad), "yoke": LO.item_data(yk), "hframe": LO.item_data(hf)}


def old_spreader(units="t", name="Old spreader") -> dict:
    """A 1.0 spreader beam written by hand, as task 0232's files are."""
    f = 1000.0 if units == "kg" else 1.0
    return {"format": "fresing-lifting-equipment", "format_version": "1.0", "kind": "spreader_beam", "class": "X-8",
            "name": name, "units": {"mass": units, "length": "m"}, "wll": 8.0 * f, "mass": 0.42 * f,
            "sample": False, "source": "plate no. 123",
            "rigging": {"top": [[-0.5, 0.0, 0.25], [0.5, 0.0, 0.25]], "bottom": [[-2.0, 0.0, -0.2], [2.0, 0.0, -0.2]],
                        "height": 0.3, "cog": [0.0, 0.0, 0.01], "span": 4.0}}


def old_samples() -> list:
    return [copy.deepcopy(d) for d in LG.builtin_data() if d["kind"] in ("spreader_beam", "lifting_frame")]


def test_a_1_0_spreader_validates_unchanged_and_reads_with_the_same_numbers():
    samples = old_samples()
    assert len(samples) >= 4
    for d in samples + [old_spreader(), old_spreader("kg")]:
        before = copy.deepcopy(d)
        item = LL.from_data(d, builtin=bool(d.get("sample")))
        assert (item.problems, item.warnings, item.notes) == ([], [], [])
        assert d == before and item.data == before              # nothing added, nothing changed
        assert LL.own_1_1(d) is False and LL.version_for(d) == "1.0"
        g = LG.gear_of(item)
        f = 1000.0 if d["units"]["mass"] == "t" else 1.0
        r = d["rigging"]
        assert g.problems == []
        assert g.wll == pytest.approx(d["wll"] * f) and g.mass == pytest.approx(d["mass"] * f)
        assert g.top == [tuple(p) for p in r["top"]] and g.bottom == [tuple(p) for p in r["bottom"]]
        assert g.height == r["height"] and g.cog == tuple(r["cog"]) and g.kind == d["kind"]
        # 1.1's fields: all empty
        assert (g.tool, g.top_spare, g.top_wll, g.bottom_wll, g.top_bore, g.bottom_bore, g.top_plate,
                g.bottom_plate, g.positions, g.position, g.top_sling_angle_max) == \
            ("", [], [], [], [], [], [], [], [], 0, None)
        assert LG.own_limits(g) == (pytest.approx(d["wll"] * f), None)
        assert LG.is_rigging(item)
        own = LO.read(item)                                     # as one position and no limit
        assert own.positions == [] and own.top_sling_angle_max is None and own.angle_limit() is None
        assert own.wll == pytest.approx(d["wll"] * f / 1000.0) and own.mass == pytest.approx(d["mass"] * f / 1000.0)
        assert own.kind == {"spreader_beam": "SPREADER", "lifting_frame": "FRAME"}[d["kind"]]
        assert [q.p for q in own.ticked("top")] == [tuple(p) for p in r["top"]]
        assert [q.p for q in own.position_points()] == [tuple(p) for p in r["bottom"]]
        assert all(q.wll is None and q.bore is None for q in own.top + own.bottom)
        assert not reds(LO.checks(own)) and own.revision == 1
        assert LO.use_checks(own, top_angles=[85.0], load=own.wll) == []
        over = LO.use_checks(own, load=own.wll * 1.01)
        assert ids(over) == ["over_wll"] and "position" not in over[0].words
        assert LO.read(d).wll == own.wll                        # its data or its Item


def test_a_1_0_spreader_is_still_written_as_1_0(tmp_path):
    for d in (old_spreader(), old_spreader("kg", "Old kg"), {**old_samples()[0], "name": "My copy", "sample": False}):
        before = copy.deepcopy(d)
        written = LL.write_item(d, str(tmp_path))
        with open(written.path, encoding="utf-8") as fh:
            on_disk = json.load(fh)
        assert on_disk == before and on_disk["format_version"] == "1.0"
        assert written.notes == []
        again = LL.read_item(written.path)
        assert again.problems == [] and again.data == before
    # an Edit… of a 1.0 item gives a 1.1 one with the same numbers
    own = LO.read(old_spreader())
    data = LO.item_data(own)
    assert data["format_version"] == "1.1" and data["wll"] == 8.0 and data["mass"] == 0.42
    assert data["rigging"]["top"] == old_spreader()["rigging"]["top"]
    assert data["rigging"]["bottom"] == old_spreader()["rigging"]["bottom"]
    assert data["rigging"]["height"] == 0.3 and data["rigging"]["cog"] == [0.0, 0.0, 0.01]


def test_a_1_1_item_survives_write_read_and_read_again(parts, tmp_path):
    for key, data in own_items(parts).items():
        assert data["format_version"] == "1.1" and LL.own_1_1(data) and LL.version_for(data) == "1.1"
        assert data["format"] == "fresing-lifting-equipment" and "charts" not in data
        written = LL.write_item(data, str(tmp_path))
        with open(written.path, encoding="utf-8") as fh:
            assert json.load(fh) == data
        item = LL.read_item(written.path)
        assert (item.problems, item.warnings, item.notes) == ([], [], []) and item.data == data
        own = LO.read(item)
        r = data["rigging"]
        assert [list(q.p) for q in own.ticked("top")] == r["top"]
        assert [list(q.p) for q in own.position_points()] == r["bottom"]
        assert [list(q.p) for q in own.top if q.spare] == r.get("top_spare", [])
        assert own.lowest_wll() == data["wll"] and own.mass == data["mass"]
        assert own.mass_from == data["mass_from"] and own.revision == data["revision"]
        assert own.top_sling_angle_max == r.get("top_sling_angle_max")
        assert own.made_from == data.get("made_from", "") and own.name == data["name"]
        assert own.position == r.get("position", 0)
        assert [(p.name, p.wll, p.top_sling_angle_max) for p in own.positions] == \
            [(row["name"], row.get("wll"), row.get("top_sling_angle_max")) for row in r.get("positions", [])]
        for i, row in enumerate(r.get("positions", [])):
            assert [list(q.p) for q in own.position_points(i)] == row["bottom"]
        assert [q.label for q in own.ticked("top")] == r["top_names"]
        assert [q.label for q in own.position_points()] == r["bottom_names"]
        assert [q.wll for q in own.position_points()] == r.get("bottom_wll", [None] * len(r["bottom"]))
        assert not reds(LO.checks(own))
        second = LO.item_data(own)                              # saved again: the same file
        assert second == data, key
        assert LO.numbers_hash(second) == LO.numbers_hash(data)
    ad = own_items(parts)["adjust"]
    assert (ad["revision"], ad["mass_from"], ad["made_from"]) == (3, "model", "test_gear_adjust.step")
    assert own_items(parts)["yoke"]["mass_from"] == "plate"
    assert own_items(parts)["yoke"]["rigging"]["bottom_wll"] == [1.5, 1.5]
    assert own_items(parts)["yoke"]["rigging"]["tool"] == "yoke" and own_items(parts)["yoke"]["kind"] == "lifting_tool"


def strip_1_1(data: dict) -> dict:
    """What an app without format 1.1's additions sees of an own item."""
    d = copy.deepcopy(data)
    for k in ADDED_TOP:
        d.pop(k, None)
    for k in ADDED_RIGGING:
        d["rigging"].pop(k, None)
    d["format_version"] = "1.0"
    return d


def test_a_1_1_item_without_what_1_1_added_is_a_usable_1_0_item(parts):
    assert set(LL.OWN_RIGGING) == set(ADDED_RIGGING) and set(LL.OWN_FIELDS) == set(ADDED_TOP)
    assert set(LL.OWN_KINDS) == {"spreader_beam", "lifting_frame", "lifting_tool"}
    items = own_items(parts)
    for key, data in items.items():
        old = strip_1_1(data)
        item = LL.from_data(old)
        assert (item.problems, item.warnings, item.notes) == ([], [], []), key
        assert LL.own_1_1(old) is False and LL.version_for(old) == "1.0"
        assert old["wll"] == data["wll"] and old["mass"] == data["mass"]
        r = old["rigging"]
        assert r["top"] == data["rigging"]["top"] and r["bottom"] == data["rigging"]["bottom"]
        assert min(p[2] for p in r["top"]) > max(p[2] for p in r["bottom"])
        if data["kind"] == "lifting_tool":                      # listed, not offered as a spreader
            assert not LG.is_rigging(item) and LG.gear_of(item).problems
            continue
        g = LG.gear_of(item)
        assert g.problems == [] and g.wll == pytest.approx(data["wll"] * 1000.0)
        assert g.top == [tuple(p) for p in r["top"]] and g.bottom == [tuple(p) for p in r["bottom"]]
        assert g.mass == pytest.approx(data["mass"] * 1000.0) and g.height == r["height"]
    ad = items["adjust"]
    lowest = min(row["wll"] for row in ad["rigging"]["positions"])
    assert strip_1_1(ad)["wll"] == lowest == 6.0                # the one WLL an older app reads: the lowest
    assert ad["rigging"]["positions"][ad["rigging"]["position"]]["wll"] == 8.0          # … not the one in use


def test_a_lifting_tool_is_rigging_gear_only_when_it_says_what_tool_it_is(parts):
    assert LG.KINDS == ("sling", "shackle", "spreader_beam", "lifting_frame")           # today's lists: unchanged
    yk = own_items(parts)["yoke"]
    item = LL.from_data(yk)
    assert LG.is_own_tool(yk) and LG.is_rigging(item)                   # task 0607: offered as rigging
    g = LG.gear_of(item)
    assert g.problems == [] and g.tool == "yoke" and g.kind == "lifting_tool"
    assert g.wll == 3000.0 and g.mass == 2000.0 and len(g.top) == 1 and len(g.bottom) == 2
    assert len(g.top_spare) == 2 and g.bottom_wll == [1500.0, 1500.0] and g.top_wll == []
    assert LG.own_limits(g) == (3000.0, None)
    plain = {"format": "fresing-lifting-equipment", "format_version": "1.0", "kind": "lifting_tool", "name": "Clamp",
             "units": {"mass": "t", "length": "m"}, "wll": 2.0, "mass": 0.05}
    assert LL.from_data(plain).problems == [] and not LG.is_own_tool(plain) and LL.version_for(plain) == "1.0"
    assert not LG.is_rigging(LL.from_data(plain))                       # no tool: not rigging
    assert LG.gear_of(LL.from_data(plain)).problems                                     # as before: not rigging gear
    for bad_tool in ("", "   ", None, 5):
        assert not LG.is_own_tool({**plain, "rigging": {"tool": bad_tool}})
    assert not LG.is_own_tool(None) and not LG.is_own_tool({"kind": "lifting_tool", "rigging": [1]})
    own = LO.read(yk)
    assert own.kind == "YOKE" and len([q for q in own.top if q.spare]) == 2
    special = copy.deepcopy(yk)
    special["rigging"]["tool"] = "special"
    assert LO.read(special).kind == "TOOL"
    sling = next(d for d in LG.builtin_data() if d["kind"] == "sling")
    assert "not a spreader" in refusal(LO.read, sling)


def _set(path, value):
    def change(d):
        t = d
        for k in path[:-1]:
            t = t[k]
        t[path[-1]] = value
    return change


BROKEN = {
    "top_wll one too many": _set(("rigging", "top_wll"), [5.0, 5.0, 5.0]),
    "top_bore too few": _set(("rigging", "top_bore"), [70.0]),
    "bottom_plate too many": _set(("rigging", "bottom_plate"), [30.0, 30.0, 30.0]),
    "top_names too few": _set(("rigging", "top_names"), ["only one"]),
    "bottom_names not text": _set(("rigging", "bottom_names"), [1, 2]),
    "a point WLL of 0": _set(("rigging", "bottom_wll"), [0, 4.0]),
    "a point WLL below 0": _set(("rigging", "top_wll"), [-1.0, None]),
    "a bore of 0": _set(("rigging", "top_bore"), [0.0, 70.0]),
    "a position WLL of 0": _set(("rigging", "positions", 0, "wll"), 0),
    "a position WLL as text": _set(("rigging", "positions", 0, "wll"), "10"),
    "a position's list too long": _set(("rigging", "positions", 2, "bottom_bore"), [50.0, 50.0, 50.0]),
    "a position without points": _set(("rigging", "positions", 1, "bottom"), []),
    "a position's points broken": _set(("rigging", "positions", 1, "bottom"), [[1, 2]]),
    "a position's name a number": _set(("rigging", "positions", 0, "name"), 4),
    "angle 0": _set(("rigging", "top_sling_angle_max"), 0),
    "angle 90": _set(("rigging", "top_sling_angle_max"), 90),
    "angle 120": _set(("rigging", "top_sling_angle_max"), 120.0),
    "angle below 0": _set(("rigging", "top_sling_angle_max"), -30),
    "angle as text": _set(("rigging", "top_sling_angle_max"), "45"),
    "a position's angle 0": _set(("rigging", "positions", 1, "top_sling_angle_max"), 0.0),
    "a position's angle 90": _set(("rigging", "positions", 1, "top_sling_angle_max"), 90.0),
    "a position's angle 120": _set(("rigging", "positions", 1, "top_sling_angle_max"), 120),
    "positions a table": _set(("rigging", "positions"), {"name": "4 m"}),
    "positions text": _set(("rigging", "positions"), "4 m, 3 m"),
    "positions a number": _set(("rigging", "positions"), 3),
    "positions of numbers": _set(("rigging", "positions"), [1, 2, 3]),
    "position past the end": _set(("rigging", "position"), 3),
    "position below 0": _set(("rigging", "position"), -1),
    "position 1.0": _set(("rigging", "position"), 1.0),
    "position true": _set(("rigging", "position"), True),
    "position text": _set(("rigging", "position"), "1"),
    "mass_from guess": _set(("mass_from",), "guess"),
    "mass_from a number": _set(("mass_from",), 1),
    "mass_from a list": _set(("mass_from",), ["model"]),
    "revision 0": _set(("revision",), 0),
    "revision 1.5": _set(("revision",), 1.5),
    "revision true": _set(("revision",), True),
    "revision below 0": _set(("revision",), -2),
    "revision text": _set(("revision",), "2"),
    "top_spare broken": _set(("rigging", "top_spare"), [[0.0, 0.0]]),
    "top_spare text": _set(("rigging", "top_spare"), "left"),
    "tool a number": _set(("rigging", "tool"), 7),
}


@pytest.mark.parametrize("what", sorted(BROKEN))
def test_broken_1_1_data_gives_a_plain_problem_and_is_refused_everywhere(parts, tmp_path, what):
    data = copy.deepcopy(own_items(parts)["adjust"])
    data["rigging"]["top_wll"] = [None, None]
    data["rigging"]["bottom_wll"] = [4.0, 4.0]
    assert LL.from_data(data).problems == []                    # sound before it is broken
    BROKEN[what](data)
    item = LL.from_data(data)
    assert item.problems, what
    for p in item.problems:
        assert isinstance(p, str) and len(p) > 10 and "Traceback" not in p and "Error" not in p
    SENTENCES.extend(item.problems)
    with pytest.raises(LL.LibraryError) as e:
        LL.write_item(data, str(tmp_path))
    assert item.problems[0] in str(e.value) and os.listdir(str(tmp_path)) == []
    assert LG.gear_of(item).problems
    assert refusal(LO.read, data) == item.problems[0]
    assert item.problems[0] in refusal(LO.project_copy, data)
    refusal(LO.read_copy, {"format": "fresing-own-gear", "version": 1, "item": data})


NASTY = [None, "abc", "", 0, -1, 1.5, True, False, float("nan"), float("inf"), [], [[]], [None], [[1, 2]],
         [["a", "b", "c"]], {}, {"a": 1}, [1, 2, 3], [[1, 2, 3]], "0", [float("nan")], [[float("nan"), 0, 0]], [{}],
         [5], [[[0, 0, 0]]], [None, None], ["x", "y"], [[0, 0, 0], [1, 1, 1]], [1e308, 1e308]]


def _never_a_traceback(data) -> None:
    item = LL.from_data(data)                                   # never raises
    assert all(isinstance(p, str) and p for p in item.problems)
    SENTENCES.extend(item.problems)
    g = LG.gear_of(item)                                        # never raises: its problems say it
    if not g.problems:
        LG.own_limits(g)
    for fn in (LO.read, LO.project_copy):
        try:
            got = fn(data)
        except LO.OwnError as e:                                # a refusal in plain words is fine
            assert str(e).strip()
            assert item.problems or fn is LO.read, "refused though the library finds nothing wrong"
        else:
            if fn is LO.read:
                LO.checks(got)
                LO.use_checks(got, top_angles=[10.0], load=1.0)
                LO.node_summary(got)
                LO.item_data(got, refuse=False)
    LO.numbers_hash(data)
    try:
        LO.read_copy({"format": "fresing-own-gear", "version": 1, "item": data})
    except LO.OwnError:
        pass


def test_nasty_values_in_every_new_field_never_give_a_traceback(parts):
    n = 0
    for base in own_items(parts).values():
        for value in NASTY:
            for key in ADDED_TOP:
                d = copy.deepcopy(base)
                d[key] = value
                _never_a_traceback(d)
                n += 1
            for key in ADDED_RIGGING:
                d = copy.deepcopy(base)
                d["rigging"][key] = value
                _never_a_traceback(d)
                n += 1
            if "positions" in base["rigging"]:
                for key in ADDED_ROW:
                    for at in (0, 2):
                        d = copy.deepcopy(base)
                        d["rigging"]["positions"][at][key] = value
                        _never_a_traceback(d)
                        n += 1
            d = copy.deepcopy(base)
            d["rigging"] = value
            _never_a_traceback(d)
    assert n > 1500


# FAULT 17 – ``LO.read`` leaves a point's own WLL in the file's mass unit: from a file in kg, a point's 4,000 kg
# reads as 4,000 t (the item's own WLL and the positions' are converted; ``LG.gear_of`` converts all).
def test_fault_17_a_points_own_wll_is_read_in_the_files_mass_unit(parts):
    data = copy.deepcopy(own_items(parts)["yoke"])              # t: bottom points 1.5 t each
    assert [q.wll for q in LO.read(data).position_points()] == [1.5, 1.5]
    kg = copy.deepcopy(data)
    kg["units"] = {"mass": "kg", "length": "m"}
    kg["wll"], kg["mass"] = 3000.0, 2000.0
    kg["rigging"]["bottom_wll"] = [1500.0, 1500.0]
    assert LL.from_data(kg).problems == []
    assert LG.gear_of(LL.from_data(kg)).bottom_wll == [1500.0, 1500.0]                  # kg, SI
    own = LO.read(kg)
    assert own.wll == 3.0 and own.mass == 2.0
    assert [q.wll for q in own.position_points()] == [1.5, 1.5]
    assert "point_wll" not in ids(LO.checks(own))


# FAULT 18 – ``LO.read`` on a spreader whose ``top`` / ``bottom`` is not a list of [x, y, z]: a TypeError or a
# "could not convert string to float" instead of a refusal in plain words (``LG.gear_of`` says "padeyes must be a
# list of [x, y, z] in metres"; the library's own check does not look at these 1.0 fields).
@pytest.mark.parametrize("value", ["abc", 5, [[1, 2]], [None], [["a", "b", "c"]], [[0, 0, float("nan")]], {"x": 1}])
@pytest.mark.parametrize("key", ["top", "bottom"])
def test_fault_18_read_refuses_broken_points_in_plain_words(key, value):
    d = old_spreader()
    d["rigging"][key] = value
    assert LG.gear_of(LL.from_data(d)).problems                 # the rigging's reader says it
    try:
        own = LO.read(d)
    except LO.OwnError as e:
        assert "convert" not in str(e) and "iterable" not in str(e) and "inhomogeneous" not in str(e)
    else:
        assert all(len(q.p) == 3 and all(math.isfinite(x) for x in q.p) for q in own.top + own.bottom)
        LO.checks(own)


# FAULT 20 – a whole number too large for a float (JSON may hold one) in a new field: OverflowError out of
# ``LL.from_data`` / ``LO.read`` / ``LO.project_copy`` instead of a problem (the library's old ``_num`` has the same
# fault for ``wll`` and ``mass``; ``revision`` passes the library's check and then stops ``LO.read``).
@pytest.mark.parametrize("path", [("rigging", "top_sling_angle_max"), ("rigging", "positions", 0, "wll"),
                                  ("rigging", "positions", 0, "top_sling_angle_max"), ("revision",),
                                  ("rigging", "bottom_bore"), ("rigging", "position")])
def test_fault_20_a_huge_whole_number_in_a_new_field_is_a_problem_not_a_traceback(parts, path):
    data = json.loads(json.dumps(own_items(parts)["adjust"]))
    huge = json.loads("1" + "0" * 400)
    _set(path, [huge, huge] if path[-1] == "bottom_bore" else huge)(data)
    _never_a_traceback(data)


# FAULT 21 – ``LG.gear_of`` on a file's data (it takes an Item or its data) with ``positions`` that is no list of
# tables: AttributeError; ``LG.own_limits`` with a position that is not there: IndexError.
def test_fault_21_the_riggings_reader_never_raises(parts):
    base = own_items(parts)["adjust"]
    for value in ("abc", [None], [5], [[1]], 5, {}, [{}], None):
        d = copy.deepcopy(base)
        d["rigging"]["positions"] = value
        g = LG.gear_of(d)
        assert g.problems or value is None
    g = LG.gear_of(LL.from_data(base))
    for at in (3, 7, -4):
        try:
            got = LG.own_limits(g, at)
        except (ValueError, LL.LibraryError):                   # a refusal in plain words would do
            continue
        assert got == (None, None) or got[0] is None


# ---------------------------------------------------------------------------------------------------------------------
# "Use once": the copy a project keeps

def test_the_project_copy_goes_through_json_and_back(parts, tmp_path):
    for data in own_items(parts).values():
        before = copy.deepcopy(data)
        written = LL.write_item(data, str(tmp_path))
        kept = LO.project_copy(data, library_path=written.path)
        assert data == before                                   # the data handed over is not changed
        assert set(kept) == {"format", "version", "ref", "item", "hash", "revision", "from"}
        assert kept["format"] == "fresing-own-gear" and kept["version"] == 1
        assert kept["ref"] == "project:" + data["name"] == LO.project_ref(data["name"])
        assert LO.is_project_ref(kept["ref"]) and kept["item"] == data and kept["item"] is not data
        assert kept["hash"] == LO.numbers_hash(data) and kept["hash"].startswith("sha256:")
        assert kept["revision"] == data["revision"] and kept["from"] == written.path
        text = json.dumps(kept)                                 # what goes into the project
        assert LO.read_copy(text) == data and LO.read_copy(json.loads(text)) == data
        assert LO.read_copy(text.encode("utf-8")) == data
        assert LO.project_copy(LO.read_copy(text), written.path) == kept
        own = LO.read(LO.read_copy(text))                       # and it checks as the library's item does
        assert own.lowest_wll() == data["wll"] and not reds(LO.checks(own))
        # the library still holds the same: no sentence
        assert LO.newer_in_library(kept, LL.read_item(written.path).data) is None
        assert LO.project_copy(data)["from"] == ""              # made for this project only
    old = LO.project_copy(old_spreader())                       # a 1.0 item may be kept too
    assert old["revision"] == 1 and LO.read_copy(json.dumps(old)) == old_spreader()
    assert not LO.is_project_ref("project:") and not LO.is_project_ref("builtin:SB-10")
    assert not LO.is_project_ref(None) and not LO.is_project_ref(5) and LO.is_project_ref("project:x")


def test_the_numbers_hash_follows_every_number_that_counts_in_a_plan(parts):
    data = own_items(parts)["adjust"]
    h = LO.numbers_hash(data)
    assert h == LO.numbers_hash(copy.deepcopy(data)) == LO.numbers_hash(json.loads(json.dumps(data)))
    changes = {
        "a position's WLL": _set(("rigging", "positions", 2, "wll"), 5.5),
        "the item's WLL": _set(("wll",), 5.5),
        "a top point": _set(("rigging", "top", 0, 0), -0.61),
        "a position's point": _set(("rigging", "positions", 2, "bottom", 0, 0), -1.01),
        "a bottom point": _set(("rigging", "bottom", 1, 2), -0.25),
        "the limit": _set(("rigging", "top_sling_angle_max"), 40.0),
        "a position's limit": _set(("rigging", "positions", 1, "top_sling_angle_max"), 31.0),
        "a new limit on a position": _set(("rigging", "positions", 0, "top_sling_angle_max"), 50.0),
        "the position in use": _set(("rigging", "position"), 0),
        "a point's WLL": _set(("rigging", "bottom_wll"), [3.0, 3.0]),
        "a bore": _set(("rigging", "top_bore"), [71.0, 70.0]),
        "the mass": _set(("mass",), 0.8),
        "the height": _set(("rigging", "height"), 0.7),
        "the centre of gravity": _set(("rigging", "cog"), [0.1, 0.0, 0.0]),
    }
    seen = {h}
    for what, change in changes.items():
        d = copy.deepcopy(data)
        change(d)
        assert LO.numbers_hash(d) != h, what
        seen.add(LO.numbers_hash(d))
    assert len(seen) == len(changes) + 1
    one_less = copy.deepcopy(data)
    one_less["rigging"]["positions"].pop()
    assert LO.numbers_hash(one_less) != h
    # names are left out
    for change in (_set(("name",), "Another name"), _set(("class",), "zz"), _set(("source",), "someone else"),
                   _set(("made_from",), "other.step"), _set(("rigging", "top_names"), ["Left", "Right"]),
                   _set(("rigging", "bottom_names"), ["Left", "Right"]), _set(("revision",), 9)):
        d = copy.deepcopy(data)
        change(d)
        assert LO.numbers_hash(d) == h
    simple = own_items(parts)["hframe"]
    renamed = copy.deepcopy(simple)
    renamed["rigging"]["bottom_names"] = ["1", "2", "3", "4"]
    assert LO.numbers_hash(renamed) == LO.numbers_hash(simple)
    assert LO.numbers_hash(simple) != h != LO.numbers_hash(own_items(parts)["yoke"])


# FAULT 19 – "names left out": on an item with positions, renaming a bottom point or a position changes the hash
# (the positions' rows keep ``bottom_names`` and ``name`` in it): a mere rename in the library reads as "A newer …".
def test_fault_19_the_numbers_hash_leaves_the_names_in_the_positions_out(parts):
    item = lb6(parts)
    data = LO.item_data(item)
    item.bottom[0].name = "Left end"
    renamed_point = LO.item_data(item)
    assert renamed_point["rigging"]["positions"][0]["bottom_names"][0] == "Left end"
    assert LO.numbers_hash(renamed_point) == LO.numbers_hash(data)
    item.positions[0].name = "wide"
    assert LO.numbers_hash(LO.item_data(item)) == LO.numbers_hash(data)
    assert LO.newer_in_library(LO.project_copy(data), {**LO.item_data(item), "revision": 2}) is None


def test_newer_in_library_says_so_only_when_the_library_holds_a_changed_item(parts):
    data = own_items(parts)["adjust"]                           # revision 3
    kept = LO.project_copy(data)
    assert LO.newer_in_library(kept, copy.deepcopy(data)) is None
    assert LO.newer_in_library(kept, None) is None              # the library holds none
    assert LO.newer_in_library(kept, {**copy.deepcopy(data), "revision": 4}) is None    # saved again, same numbers
    assert LO.newer_in_library(kept, {**copy.deepcopy(data), "name": "LB-6 (2)"}) is None
    changed = copy.deepcopy(data)
    changed["rigging"]["positions"][0]["wll"] = 9.0
    changed["revision"] = 4
    words = LO.newer_in_library(kept, changed)
    assert words == "A newer LB-6 is in your library – Use the new one"
    SENTENCES.append(words)
    assert kept == LO.project_copy(data)                        # the copy itself is not changed: only a sentence
    assert LO.newer_in_library(kept, {**changed, "revision": 3}) == words               # changed, the same revision
    assert LO.newer_in_library(kept, {**changed, "revision": 2}) is None                # the library's is OLDER
    assert LO.newer_in_library(LO.project_copy(changed), data) is None                  # the project's is the newer
    assert LO.newer_in_library(LO.project_copy(changed), changed) is None
    for other in ("limit", "angle"):
        d = copy.deepcopy(data)
        d["rigging"]["top_sling_angle_max"] = 40.0 if other == "limit" else 20.0
        assert LO.newer_in_library(kept, d) == words
    assert LO.newer_in_library(None, changed) is None and LO.newer_in_library("x", changed) is None


DAMAGED = {
    "another format": lambda c: c.update(format="fresing-lifting-equipment"),
    "no format": lambda c: c.pop("format"),
    "no version": lambda c: c.pop("version"),
    "version as text": lambda c: c.update(version="1"),
    "version 0": lambda c: c.update(version=0),
    "version none": lambda c: c.update(version=None),
    "a newer version": lambda c: c.update(version=2),
    "a much newer version": lambda c: c.update(version=99),
    "no item": lambda c: c.pop("item"),
    "item none": lambda c: c.update(item=None),
    "item a list": lambda c: c.update(item=[1, 2]),
    "item text": lambda c: c.update(item="LB-6"),
    "item broken": lambda c: c["item"].update(wll=-1),
    "item of another format": lambda c: c["item"].update(format="x"),
    "item without a name": lambda c: c["item"].pop("name"),
    "item from a newer app": lambda c: c["item"].update(format_version="2.0"),
    "item with broken positions": lambda c: c["item"]["rigging"].update(positions="none"),
}


@pytest.mark.parametrize("what", sorted(DAMAGED))
def test_a_damaged_copy_is_refused_in_plain_words(parts, what):
    kept = LO.project_copy(own_items(parts)["adjust"])
    DAMAGED[what](kept)
    words = refusal(LO.read_copy, kept)
    assert words == refusal(LO.read_copy, json.dumps(kept))     # the same as text
    assert len(words) > 15 and "KeyError" not in words and "NoneType" not in words
    if "newer version" in what:
        assert "newer Fresing Render" in words and "update" in words
    if what in ("no version", "version as text", "version 0", "version none"):
        assert "version" in words


def test_text_that_is_not_a_copy_is_refused_in_plain_words(parts):
    good_text = json.dumps(LO.project_copy(own_items(parts)["yoke"]))
    for text in ("", "   ", "{not json", good_text[:-20], good_text + "}", "null", "[]", "5", '"text"', "{}",
                 b"\xff\xfe\x00", b"", good_text.replace('"version": 1', '"version": NaN')):
        refusal(LO.read_copy, text)
    for thing in (None, 5, [], ["a"], {}, {"format": "fresing-own-gear"}):
        refusal(LO.read_copy, thing)


# FAULT 22 – two tracebacks around the project copy: JSON text nested very deep stops ``read_copy`` with a
# RecursionError (not a ValueError, so it is not turned into a refusal), and ``newer_in_library`` with a copy whose
# ``revision`` is damaged (null, text) raises TypeError / ValueError.
def test_fault_22_a_damaged_copy_never_gives_a_traceback(parts):
    data = own_items(parts)["adjust"]
    changed = copy.deepcopy(data)
    changed["wll"] = 5.0
    for rev in (None, "three", [3], {}):
        kept = LO.project_copy(data)
        kept["revision"] = rev
        got = LO.newer_in_library(kept, changed)
        assert got is None or isinstance(got, str)
    refusal(LO.read_copy, "[" * 100000)
    refusal(LO.read_copy, '{"format": "fresing-own-gear", "version": 1, "item": ' + "[" * 100000)


# ---------------------------------------------------------------------------------------------------------------------
# The item's mesh for the project

def signed_volume(points, triangles) -> float:
    P = np.asarray(points, float)
    a, b, c = P[triangles[:, 0]], P[triangles[:, 1]], P[triangles[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum()) / 6.0


@pytest.mark.parametrize("name", NAMES)
def test_the_merged_mesh(parts, name):
    ps = parts[name]
    item = LO.make(ps, name=name)
    o = LO.origin(item)
    tt = item.ticked("top")
    assert o[:2] == pytest.approx(np.mean([q.p[:2] for q in tt], axis=0))               # under the top points' middle
    assert o[2] == pytest.approx((item.lo[2] + item.hi[2]) / 2)                         # halfway up
    mm = LO.merged_mesh(ps, origin_world=o)
    assert set(mm) == {"points", "triangles", "part", "names"}
    P, T = mm["points"], mm["triangles"]
    assert P.dtype == np.float32 and T.dtype == np.int32 and mm["part"].dtype == np.int32
    assert len(T) == sum(len(p.triangles) for p in ps) and len(P) == sum(len(p.points) for p in ps)
    assert len(mm["part"]) == len(T) and mm["names"] == [p.name for p in ps]
    assert T.min() == 0 and T.max() == len(P) - 1
    counts = np.bincount(mm["part"], minlength=len(ps))
    assert list(counts) == [len(p.triangles) for p in ps]
    # in the item's frame: its box is the model's box less the origin
    assert P.min(axis=0) == pytest.approx(np.asarray(item.lo) - o, abs=1e-4)
    assert P.max(axis=0) == pytest.approx(np.asarray(item.hi) - o, abs=1e-4)
    vol = signed_volume(P, T)
    assert vol == pytest.approx(maker.truth(name)["volume_mm3"] * 1e-9, rel=0.015)      # faces outward: positive
    # no origin handed over: the model's own coordinates
    assert LO.merged_mesh(ps)["points"].min(axis=0) == pytest.approx(np.asarray(item.lo), abs=1e-4)
    # mirrored, turned, scaled: still outward, the same count
    for M, k in ((np.diag([-1.0, 1, 1, 1]), 1.0), (rz(40.0) @ np.diag([1.0, -1, 1, 1]), 1.0),
                 (np.diag([2.0, 2, 2, 1]) @ rz(10.0), 8.0), (np.diag([-0.5, 0.5, 0.5, 1]), 0.125)):
        tp = turned(ps, M)
        m2 = LO.merged_mesh(tp, origin_world=LO.origin(LO.make(tp, name=name)))
        assert len(m2["triangles"]) == len(T)
        assert signed_volume(m2["points"], m2["triangles"]) == pytest.approx(vol * k, rel=1e-3)
        for i in range(len(ps)):                                # every part by itself faces outward too
            tri = m2["triangles"][m2["part"] == i]
            assert signed_volume(m2["points"], tri) > 0
    # a part without a mesh is left out
    more = ps + [LO.Part("no mesh"), LO.Part("empty", points=np.zeros((0, 3)), triangles=np.zeros((0, 3), int))]
    assert len(LO.merged_mesh(more)["triangles"]) == len(T) and LO.merged_mesh(more)["names"] == mm["names"]


# ---------------------------------------------------------------------------------------------------------------------
# Speed

def best_of(fn, n: int) -> float:
    best = 1e9
    for _ in range(n):
        t = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t)
    return best


@pytest.mark.parametrize("name", NAMES)
def test_finding_the_points_of_a_test_model_takes_milliseconds(parts, name):
    ps = parts[name]
    LO.propose(ps)
    ms = 1000.0 * best_of(lambda: LO.propose(ps), 25)
    print(f"propose {name}: {ms:.2f} ms")
    assert ms < 10.0                                            # the goal on a quiet 4-core machine is 2 ms


def test_two_hundred_frames_at_once_take_about_two_hundred_times_one(parts):
    one = parts["hframe"]
    big = []
    for i in range(200):
        M = shift(10.0 * (i % 20), 10.0 * (i // 20))
        big += [LO.Part(f"{p.name} #{i}", M @ p.M, p.axes, points=p.points, triangles=p.triangles,
                        axis_faces=p.axis_faces) for p in one]
    t1 = best_of(lambda: LO.propose(one), 25)
    t0 = time.perf_counter()
    pr = LO.propose(big)
    t200 = time.perf_counter() - t0
    print(f"propose 1 frame {1000 * t1:.2f} ms, 200 frames ({len(big)} parts) {1000 * t200:.0f} ms")
    assert sum(q.sure for q in pr.top) == 200 and sum(q.sure for q in pr.bottom) == 800
    assert not any(q.sure for q in pr.left_out)
    assert t200 < 5.0
    assert t200 < 200 * t1 * 5 + 0.2                            # roughly linear: no explosion


# ---------------------------------------------------------------------------------------------------------------------
# Never "safe" – keep this test last: it reads every sentence the tests above saw, and makes more

def test_no_sentence_says_safe(parts, bow_model, holes_model):
    for key, items in _scenarios(parts).items():
        for item in items:
            say(LO.checks(item))
            for at in (None, 0, 1, 5):
                say(LO.use_checks(item, position=at, top_angles=[80.0], load=1000.0))
            try:
                LO.item_data(item)
            except LO.OwnError as e:
                SENTENCES.append(str(e))
    item = lb6(parts)
    item.top_sling_angle_max = 30.0
    say(LO.use_checks(item, top_angles=[75.0], load=99.0))
    say(LO.shackle_fit(0.05, 0.03, 0.06, 0.02, where="A"))
    for ps in list(parts.values()) + [bow_model[0], holes_model[0]]:
        for variant in (ps, [LO.Part(p.name, p.M, p.axes, lo=p.lo, hi=p.hi) for p in ps], turned(ps, rz(90.0) @ Y_UP)):
            made = LO.make(variant, name="x")
            SENTENCES.extend(q.why for q in made.top + made.bottom + made.left_out)
            say(LO.checks(made))
            SENTENCES.extend(str(v) for v in LO.node_summary(made).values() if isinstance(v, str))
    SENTENCES.extend(v[2] for v in LO.KINDS.values())
    SENTENCES.append(LO.angle_words(45.0))
    for fn, args in ((LO.make, ([],)), (LO.picked, ((0, 0, 0), "x")), (LO.read, ({"format": "x"},)),
                     (LO.read, (None,)), (LO.project_copy, ({},)), (LO.read_copy, ("{",)), (LO.read_copy, ({},))):
        refusal(fn, *args)
    assert len(SENTENCES) > 300
    for s in SENTENCES:
        assert isinstance(s, str) and s.strip()
        assert "safe" not in s.lower(), s
        assert "Traceback" not in s
