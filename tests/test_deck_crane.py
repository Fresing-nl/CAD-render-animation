"""Task 0807e: the ship's deck crane (``demo_model/deck_crane.py``) – every part one sound solid, nothing inside anything
else with the boom parked, all the way down and all the way up, the luffing cylinders within their stroke, and the ship's
maker still running as a program of its own."""

from __future__ import annotations

import math
import os
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [p for p in (ROOT, os.path.join(ROOT, "tools")) if p not in sys.path]

pytest.importorskip("OCP")

from fresing_render.demo_model import deck_crane as dc  # noqa: E402
from fresing_render.demo_model import geom as g  # noqa: E402

# drawn so on purpose, as before 0807e: the rope wound round its drum is one solid with the drum inside it, the flanges
# stand 1 mm in the drum's ends, the wire leaves the wound rope
MEANT = {frozenset(p) for p in (("WINCH DRUM", "DRUM FLANGE"), ("WINCH DRUM", "WIRE ROPE"), ("WIRE ROPE", "HOIST WIRE"))}


@pytest.fixture(scope="module")
def crane():
    return dc.deck_crane()


def _turn_y(deg: float, at) -> np.ndarray:
    """Luffing up by ``deg`` about the line along y through ``at`` (x, z)."""
    return g.T(at[0], 0.0, at[1]) @ g.Rot((0, 1, 0), -deg) @ g.T(-at[0], 0.0, -at[1])


def _angle(a, b) -> float:
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def _posed(a, value: float) -> list:
    """(name, what it rides on, shape) of every part with the luff joint at ``value`` degrees, the cylinders following."""
    boom = _turn_y(value, (dc.PIN[0], dc.PIN[2]))
    (b, r0), (_b, r1) = dc.luff_pins(), dc.luff_pins(value)
    lean = _angle(b, r1) - _angle(b, r0)
    moves = {"boom": boom, "barrel": _turn_y(lean, b),
             "rod": g.T(r1[0] - r0[0], 0.0, r1[1] - r0[1]) @ _turn_y(lean, r0), "still": np.eye(4)}
    out = []
    for node, _uid, W, _label, path in g.walk(a):
        if not isinstance(node, g.Part):
            continue
        ups = [c.node.name for c in path[:-1]]
        on = "boom" if "CRANE BOOM" in ups else "still"
        if "LUFFING CYLINDER" in ups:
            on = "rod" if node.name == "LUFFING CYLINDER ROD" else "barrel"
        out.append((node.name, on, g.xform(node.shape, moves[on] @ W)))
    return out


def _overlaps(rows, moving_only: bool) -> list:
    import model_overlaps as mo
    boxes = [mo._box(s) for _n, _on, s in rows]
    bad = []
    for i, (a, on_a, sa) in enumerate(rows):
        for j in range(i + 1, len(rows)):
            b, on_b, sb = rows[j]
            if (moving_only and on_a == on_b) or frozenset((a, b)) in MEANT:
                continue
            if (boxes[i][0] > boxes[j][1] - 0.5).any() or (boxes[j][0] > boxes[i][1] - 0.5).any():
                continue
            com = g.common(sa, sb)
            if g.volume(com) > 1.0 and mo._depth(com) > 0.05:
                bad.append((a, b, round(mo._depth(com), 2)))
    return bad


def test_every_part_is_one_sound_solid(crane):
    from OCP.BRepCheck import BRepCheck_Analyzer
    parts = {id(n): n for n, *_ in g.walk(crane) if isinstance(n, g.Part)}
    assert len(parts) > 60
    bad = [n.name for n in parts.values() if g.solids(n.shape) != 1 or not BRepCheck_Analyzer(n.shape).IsValid()]
    assert not bad


@pytest.mark.parametrize("value", [0.0, dc.LUFF_LIMITS[0], -30.0, dc.LUFF_LIMITS[1]])
def test_nothing_inside_anything_else(crane, value):
    assert _overlaps(_posed(crane, value), moving_only=value != 0.0) == []


@pytest.mark.parametrize("turn", [45.0, 90.0, 180.0, 270.0])
def test_the_house_turns_clear_of_the_pedestal(crane, turn):
    rows = []
    for node, _uid, W, _label, path in g.walk(crane):
        if isinstance(node, g.Part):
            on = "slew" if "CRANE SLEWING HOUSE" in [c.node.name for c in path[:-1]] else "still"
            rows.append((node.name, on, g.xform(node.shape, (g.Rot((0, 0, 1), turn) if on == "slew" else np.eye(4)) @ W)))
    assert {on for _n, on, _s in rows} == {"slew", "still"}
    assert _overlaps(rows, moving_only=True) == []


def test_the_cylinders_keep_inside_their_stroke(crane):
    cyls = crane.info["cylinders"]
    assert [c["name"] for c in cyls] == ["LUFFING CYLINDER SB", "LUFFING CYLINDER PS"]
    b, r = dc.luff_pins()
    now = np.linalg.norm(r - b)
    lo, hi = cyls[0]["stroke"]
    for v in np.linspace(*dc.LUFF_LIMITS, 14):
        b1, r1 = dc.luff_pins(float(v))
        assert lo - 1e-6 <= np.linalg.norm(r1 - b1) - now <= hi + 1e-6


def test_the_maker_runs_as_a_program_of_its_own(tmp_path):
    """The app starts ``demo_model/make.py`` as a script; the deck crane takes its kit from ``lifting_model`` beside it."""
    make = os.path.join(ROOT, "fresing_render", "demo_model", "make.py")
    r = subprocess.run([sys.executable, make, str(tmp_path), "--only", "nosuch"], capture_output=True, text=True,
                       cwd=tmp_path)
    assert "unknown file keys: nosuch" in r.stderr, r.stderr        # said only after the makers were imported
