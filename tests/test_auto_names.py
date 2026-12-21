"""Task 0753: the names layer of the joint finder (``core/auto_names.py``) – what a name says a part is, the pairs that
move, the rail's direction, the near-part distances – and that names saying nothing add nothing.

The finder as a whole is scored on invented models in ``tests/test_auto_names_held_out.py`` (written before the tuning,
by an agent that did not write the code) and on 0751's models in ``tests/test_auto_joints_score.py``.
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pytest

from fresing_render.core import auto_names as AN

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


# ------------------------------------------------------------------------------------------------ what a name says

@pytest.mark.parametrize("name, want", [
    # English
    ("SLEWING RING SR-1200", "slew"), ("SLEWING BEARING SB-2000", "slew"), ("DOOR HINGE", "hinge"),
    ("HINGE H-120", "hinge"), ("ROTARY ACTUATOR DSM-32", "rotary"), ("ROTARY UNION 1/2", "swivel"),
    ("PNEUMATIC CYLINDER D32x100", "cylinder"), ("HYDRAULIC CYLINDER HC-80", "cylinder"),
    ("GUIDE RAIL 20 L600", "rail"), ("LINEAR RAIL X", "rail"), ("CARRIAGE", "carriage"), ("TROLLEY", "carriage"),
    ("PISTON ROD 20", "rod"), ("CYLINDER BARREL 40", "barrel"), ("SHAFT", "shaft"), ("DEEP GROOVE BALL BEARING 6204",
                                                                                     "bearing"),
    ("END MILL D10", "tool"), ("BALL MILL D6", "tool"),
    # Dutch
    ("DRAAIKRANS", "slew"), ("SCHARNIER", "hinge"), ("DEURSCHARNIER 3", "hinge"), ("DRAAICILINDER", "rotary"),
    ("ZUIGERSTANG", "rod"), ("GELEIDERAIL", "rail"), ("KOGELLAGER 6204", "bearing"), ("FREES D8", "tool"),
    # German, compounds included
    ("DREHKRANZ", "slew"), ("KUGELDREHVERBINDUNG", "slew"), ("TUERSCHARNIER", "hinge"), ("SCHWENKANTRIEB", "rotary"),
    ("KOLBENSTANGE", "rod"), ("ZYLINDERROHR", "barrel"), ("FUEHRUNGSSCHIENE", "rail"), ("FUEHRUNGSWAGEN", "carriage"),
    ("LAUFKATZE", "carriage"), ("WELLE", "shaft"), ("ANTRIEBSWELLE", "shaft"), ("RILLENKUGELLAGER 6204", "bearing"),
    ("SCHAFTFRAESER D12", "tool"),
    # supplier codes
    ("HGR20 L800", "rail"), ("HGH20CA", "carriage"), ("MGN12H", "carriage"),
])
def test_role_reads_the_three_languages_and_codes(name, want):
    assert AN.role(name) == want


@pytest.mark.parametrize("name", [
    # names that say nothing about moving
    "", "Part12", "Part1", "Teil 3", "Onderdeel18", "Assembly 4", "12345-001", "Body1", "Solid7", "BRACKET",
    "BASE PLATE", "MACHINE STAND",
    # fasteners are core/fasteners' (they glue what they hold)
    "ISO 4017 M16x130", "DIN 931 M16x130", "ISO 4762 M12 x 30 - 12.9",
    # words that keep a part out of a role (a cylinder's pin, a connecting rod, a caster, a gripper, a rod end)
    "LIFT.BASE.CYL.PIN", "CRANK.ROD", "CONNECTING ROD", "PISTON ROD END", "SWIVEL CASTER 100", "PNEUMATIC GRIPPER",
    "CYLINDER CLEVIS", "TIE ROD M12",
])
def test_role_of_names_that_say_nothing(name):
    assert AN.role(name) is None


def test_pairs_that_move():
    assert AN.pair_rule("carriage", "rail") == AN.pair_rule("rail", "carriage") == "slide"
    assert AN.pair_rule("rod", "barrel") == AN.pair_rule("rod", "cylinder") == "slide"
    assert AN.pair_rule("shaft", "bearing") == "turn"
    for a, b in (("carriage", None), (None, None), ("rail", "rail"), ("shaft", "rail"), ("hinge", "bearing")):
        assert AN.pair_rule(a, b) is None


# ------------------------------------------------------------------------------------------------ geometry helpers

def _box(x0, y0, z0, x1, y1, z1):
    P = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    return P


def test_rail_direction_is_square_to_its_narrowest_width():
    """A rail 300 x 120 with two blind holes off its middle (the sequence frame's rail block): its spread leans 7°,
    its narrowest width does not."""
    P = _box(-150, -60, 0, 150, 60, 40)
    holes = []
    for cx, cy in ((-100, 30), (60, -35)):
        t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        for z in (40, 25):
            holes.append(np.stack([cx + 4.2 * np.cos(t), cy + 4.2 * np.sin(t), np.full_like(t, z)], 1))
    P = np.concatenate([P] + holes)
    d = AN._long_axis(P, np.zeros((0, 3), int), [np.array([0.0, 0.0, 1.0])])
    assert abs(abs(d[0]) - 1.0) < 1e-6, d
    # turned 30° in its plane: still along it
    a = np.radians(30.0)
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    d = AN._long_axis(P @ R.T, np.zeros((0, 3), int), [np.array([0.0, 0.0, 1.0])])
    assert abs(abs(float(d @ R[:, 0])) - 1.0) < 1e-6, d
    # a carriage wrapping the rail (top and side contacts): along both faces
    d = AN._long_axis(P, np.zeros((0, 3), int), [np.array([0.0, 0.0, 1.0]), np.array([0.0, 1.0, 0.0])])
    assert abs(abs(d[0]) - 1.0) < 1e-9


def test_near_distances_match_the_plain_sum():
    """``_dist2`` measures only the point–triangle pairs whose boxes come ``within`` mm: within that distance it gives
    exactly the all-pairs answer; beyond it never less than that."""
    rng = np.random.default_rng(753)
    A = rng.uniform(0, 100, (300, 3))
    B = A + rng.uniform(-8, 8, (300, 3))
    C = A + rng.uniform(-8, 8, (300, 3))
    P = rng.uniform(0, 100, (2000, 3))
    got = AN._dist2(P, A, B, C, within=3.0)
    full = np.array([AN._pt_tri(np.repeat(p[None], len(A), 0), A, B, C).min() for p in P])
    near = full <= 9.0
    assert near.sum() > 50
    np.testing.assert_allclose(got[near], full[near], rtol=1e-9, atol=1e-9)
    assert np.all(got >= full - 1e-9)


# ------------------------------------------------------------------------------------------------ names adding nothing

def test_meaningless_names_change_nothing(tmp_path):
    """0751's sequence frame (a CARRIAGE on a RAIL BLOCK – found by its names) with every non-fastener part renamed
    "Part<n>": no name proposal, and exactly what the shapes alone gave before task 0753 (the carriage missed)."""
    pytest.importorskip("OCP")
    from fresing_render.core import auto_contacts, auto_joints, fasteners
    from test_auto_joints_score import DATA, _quiet_import, load_truth
    folder = str(tmp_path / "frame")
    _quiet_import(os.path.join(DATA, load_truth("sequence_frame")["step"]), folder, "draft")
    parts = auto_contacts.from_cache(folder)
    named = auto_joints.find(parts)
    assert [p.source for p in named.joints()] == ["name"], [(p.id, p.why) for p in named.joints()]
    blank = [auto_contacts.Part(p.key, p.name if fasteners.parse(p.name) else f"Part{k}", p.shape, p.matrix)
             for k, p in enumerate(parts)]
    plain = auto_joints.find(blank)
    assert not [p for p in plain.proposals if p.source == "name"]
    assert not plain.joints(), [(p.id, p.why) for p in plain.joints()]
