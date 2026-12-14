"""Task 0621b: the workshop's wall looks (blender/maker_looks_walls.py) – every wall look builds with each brick tone,
a RAL colour and every weather, the real sizes reach the node trees (the trapezoid's pitch, the sandwich module, the
brick's course), inside and outside are materials of their own, a lining's white is held down, and the weathers give
trees that differ. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_looks_walls.py
"""

from __future__ import annotations

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_looks as WL  # noqa: E402
from fresing_render.blender import maker_looks as ML  # noqa: E402
from fresing_render.blender import maker_looks_walls as MW  # noqa: E402

WALL_LOOKS = ("sandwich", "trapezoid", "corrugated", "brick", "concrete_panel", "block", "timber", "liner")


@pytest.fixture(autouse=True)
def empty():
    bpy.ops.wm.read_homefile(use_empty=True)
    yield


def _nodes(mat, kind=None):
    return [n for n in mat.node_tree.nodes if kind is None or n.bl_idname == kind]


def test_the_family_owns_the_nine_wall_recipes():
    assert set(MW.RECIPES) == {"sandwich", "trapezoid", "corrugated", "brick", "block", "concrete_panel",
                               "concrete_plinth", "timber", "flashing"}
    assert all(ML.recipes()[rid] is fn for rid, fn in MW.RECIPES.items())


@pytest.mark.parametrize("lid", WALL_LOOKS)
def test_every_wall_look_builds_with_colours_and_weathers(lid):
    lk = WL.LOOK[lid]
    colours = [""] + (list(WL.BRICK_TONES) if lk.recipe == "brick" else ["RAL 3000", "#336699"])
    kinds = [k for k in ("wall_out", "wall_in", "plinth", "dado", "reveal", "wall_top")
             if WL.FIELD[k] in lk.fits]
    for col in colours:
        for kind in kinds:
            res = WL.resolve(kind, f"{lid} {col}".strip())
            assert not res.note, (kind, lid, col, res.note)
            for age in W.WEATHERS:
                m = ML.material(res, age)
                outs = _nodes(m, "ShaderNodeOutputMaterial")
                assert len(outs) == 1 and outs[0].inputs["Surface"].is_linked
                # every link is between nodes of this tree and no socket was left half-made
                assert all(link.is_valid for link in m.node_tree.links)


def test_the_trapezoid_pitch_is_read_from_the_look_table():
    m = ML.material(WL.resolve("wall_out", "trapezoid RAL 7016"))
    pitch = [n for n in _nodes(m, "ShaderNodeValue") if n.label == MW.PITCH_LABEL]
    assert len(pitch) == 1
    assert pitch[0].outputs[0].default_value == pytest.approx(WL.LOOK["trapezoid"].numbers["pitch"])
    assert WL.LOOK["trapezoid"].numbers["pitch"] == pytest.approx(0.207)


def test_the_sandwich_module_and_brick_course_are_in_metres():
    m = ML.material(WL.resolve("wall_out", "sandwich"))
    pp = [n.inputs[1].default_value for n in _nodes(m, "ShaderNodeMath") if n.operation == "PINGPONG"]
    assert pytest.approx(0.5) in pp                                 # half the 1 m module: a joint every metre
    assert pytest.approx(MW.PANEL_LENGTH / 2) in pp
    b = ML.material(WL.resolve("wall_out", "brick red"))
    tex = _nodes(b, "ShaderNodeTexBrick")[0]
    assert tex.inputs["Row Height"].default_value == pytest.approx(0.0625)
    assert tex.inputs["Brick Width"].default_value == pytest.approx(0.222)
    assert tex.inputs["Mortar Size"].default_value == pytest.approx(0.012)


def test_inside_and_outside_are_materials_of_their_own():
    # the standard hall: its concrete plinth outside and its dado inside; a brick wall with a brick lining
    a, b = WL.resolve("plinth", ""), WL.resolve("dado", "")
    assert a.recipe == b.recipe == "concrete_plinth" and a.key != b.key
    c, d = WL.resolve("wall_out", "brick red"), WL.resolve("wall_in", "brick red")
    assert c.key != d.key
    assert ML.material(c) is not ML.material(d)


def test_a_lining_is_no_brighter_than_the_inside_white():
    assert max(MW._inside_colour((1.0, 1.0, 1.0), True)) == pytest.approx(MW.INSIDE_WHITE)
    liner = WL.resolve("wall_in", "")                              # the panel liner, RAL 9010
    assert max(ML.lin(liner.colour)) > MW.INSIDE_WHITE
    assert max(MW._inside_colour(liner.colour, True)) == pytest.approx(MW.INSIDE_WHITE)
    dark = (0.3, 0.3, 0.3)
    assert MW._inside_colour(dark, True) == pytest.approx(ML.lin(dark))
    assert MW._inside_colour((1.0, 1.0, 1.0), False) == pytest.approx((1.0, 1.0, 1.0))


def test_the_dado_has_its_kerb_and_the_weathers_differ():
    def count(m):
        return len(_nodes(m))
    dado = WL.resolve("dado", "")
    plinth = WL.resolve("plinth", "")
    # the kerb: a band of KERB metres at the foot reads v (0.10 / 0.085 are its edges)
    m = ML.material(dado)
    edges = {round(n.inputs["From Min"].default_value, 3) for n in _nodes(m, "ShaderNodeMapRange")}
    assert MW.KERB in edges
    out = ML.material(plinth)
    edges_out = {round(n.inputs["From Min"].default_value, 3) for n in _nodes(out, "ShaderNodeMapRange")}
    assert MW.KERB not in edges_out
    # new, used and old: different trees (an old corrugated wall has its rust, an old plinth its algae)
    for lid, kind in (("corrugated galvanised", "wall_out"), ("", "plinth")):
        r = WL.resolve(kind, lid)
        assert count(ML.material(r, "new")) < count(ML.material(r, "old"))


def test_the_spangle_fades_with_the_distance():
    m = ML.material(WL.resolve("wall_out", "corrugated galvanised"))
    att = [n for n in _nodes(m, "ShaderNodeAttribute") if n.attribute_type == "VIEW_LAYER"]
    assert att, "the galvanised spangle reads the pixel angle (far fade)"
    painted = ML.material(WL.resolve("wall_out", "corrugated RAL 6005"))
    assert not [n for n in _nodes(painted, "ShaderNodeAttribute") if n.attribute_type == "VIEW_LAYER"]


def test_brick_fades_its_tone_before_its_joints():
    assert MW.BRICK_FADE[0] < MW.BRICK_FADE[1]
    m = ML.material(WL.resolve("wall_out", "brick red"))
    assert len([n for n in _nodes(m, "ShaderNodeAttribute") if n.attribute_type == "VIEW_LAYER"]) == 1
    froms = {round(n.inputs["From Min"].default_value, 4) for n in _nodes(m, "ShaderNodeMapRange")}
    assert {MW.BRICK_FADE[0] / 4, MW.BRICK_FADE[1] / 4} <= froms


class _Num:
    """A numeric stand-in for ``maker_looks.T`` (task 0621f): the same calls on NumPy arrays, so the sandwich panels'
    streak layout can be checked point by point without a render."""

    OPS = {"ADD": np.add, "SUBTRACT": np.subtract, "MULTIPLY": np.multiply, "DIVIDE": np.divide,
           "FLOOR": lambda a, b=None: np.floor(a), "ABSOLUTE": lambda a, b=None: np.abs(a),
           "MINIMUM": np.minimum, "MAXIMUM": np.maximum}

    def m(self, op, a, b=None, c=None, clamp=False):
        f = self.OPS[op]
        return f(np.asarray(a, float)) if b is None else f(np.asarray(a, float), np.asarray(b, float))

    def rng(self, v, a, b, lo=0.0, hi=1.0, smooth=False):
        x = np.clip((np.asarray(v, float) - a) / (b - a), 0.0, 1.0)
        if smooth:
            x = x * x * (3 - 2 * x)
        return lo + (hi - lo) * x

    def white(self, w):
        return np.modf(np.abs(np.sin(np.asarray(w, float) * 12.9898 + 78.233) * 43758.5453))[0]

    def vec(self, x, y, z=0.0):
        return (np.asarray(x, float), np.asarray(y, float))

    def noise(self, vec, scale, detail=3.0, rough=0.55):
        x, y = vec
        return 0.5 + 0.25 * np.sin(x * scale * 1.7 + 0.3) * np.cos(y * scale * 2.3 + 1.1)


def _wall_streaks(t, u, v, up, pv, length=36.0, height=8.0, seed=0.37):
    gen = (np.asarray(u, float) / length, np.zeros_like(np.asarray(u, float)), np.asarray(v, float) / height)
    return MW._sandwich_streaks(t, u, v, up, pv, gen, seed, 1.0)


def test_sandwich_streaks_are_few_uneven_and_never_repeat():
    """Owner 14 Dec 2026: first "uneven lengths and spacing, no visible repeat", then (13:4x) "fainter and softer and far
    fewer: only under some seams, below fixings, the eaves and the flashings". A 36 m wall, 8 m high: under a seam few
    places streak, at uneven gaps, and no row repeats the one above; nothing is darker than ``STREAK_MAX``."""
    t = _Num()
    u = np.arange(0.0, 36.0, 0.005)
    rows = []
    for pv in range(5):                                 # rows well below the eaves' streaks
        v = np.full_like(u, pv + 0.97)
        s = _wall_streaks(t, u, v, np.full_like(u, 0.97), float(pv))
        on = s > 0.02
        assert on.mean() < 0.12, on.mean()              # most of a seam stays clean
        starts = u[1:][on[1:] & ~on[:-1]]
        assert 2 <= len(starts) <= 22, len(starts)      # some seams, not every one
        rows.append(on)
    allstarts = np.concatenate([u[1:][r[1:] & ~r[:-1]] + 100 * i for i, r in enumerate(rows)])
    gaps = np.diff(np.sort(allstarts % 100))
    assert gaps.std() / gaps.mean() > 0.5               # uneven spacing
    for a, b in zip(rows, rows[1:]):
        assert (a & b).sum() < 0.5 * min(a.sum(), b.sum()) + 1
    every = _wall_streaks(t, u, np.full_like(u, 7.9), np.full_like(u, 0.9), 7.0)
    assert every.max() <= MW.STREAK_MAX + 1e-9


def test_sandwich_streaks_keep_their_width_and_fade_gently():
    """No pointed ends (the retake read as icicles): a streak is as wide at its foot as at its top, and it fades to
    nothing without a step."""
    t = _Num()
    x = np.linspace(-0.2, 0.2, 401)
    top = MW._run(t, x, 0.06, np.full_like(x, 0.9), 1.0)
    low = MW._run(t, x, 0.06, np.full_like(x, 0.2), 1.0)
    w_top = (top > 0.5 * top.max()).sum()
    w_low = (low > 0.5 * low.max()).sum()
    assert abs(w_top - w_low) <= 1, (w_top, w_low)
    down = np.linspace(1.0, -0.1, 551)                  # top … foot, 2 mm steps on a 1 m streak
    along = MW._run(t, np.zeros_like(down), 0.06, down, 1.0)
    assert along[-1] == 0.0 and along.max() > 0.95
    assert np.abs(np.diff(along)).max() < 0.04          # no edge anywhere, also at its soft start
    foot = down < 0.8
    assert np.abs(np.diff(along[foot])).max() < 0.006   # a long gentle fade to the foot


def test_sandwich_streaks_come_from_fixings_eaves_and_corners():
    """Streaks start under some screws on the column lines, under the eaves – more often by the corner flashings."""
    t = _Num()
    cols = np.arange(0.0, 36.1, MW.COLUMNS)
    runs = 0
    for pv in range(5):
        up = np.full_like(cols, 1.0 - 0.10)             # 50 mm under the screw
        runs += int((_wall_streaks(t, cols, pv + up, up, float(pv)) > 0.01).sum())
    assert 3 <= runs <= 22, runs                         # some of the 35 screws, not all
    u = np.arange(0.0, 36.0, 0.005)
    ends, mid = (u < 0.7) | (u > 35.3), (u > 3.0) & (u < 33.0)
    at_ends, at_mid, firsts = [], [], []
    for seed in np.linspace(0.01, 0.99, 25):            # 25 walls
        top = _wall_streaks(t, u, np.full_like(u, 7.9), np.full_like(u, 0.9), 7.0, seed=seed) > 0.02
        at_ends.append(top[ends].mean())
        at_mid.append(top[mid].mean())
        firsts.append(top[:400].copy())
    assert 0.03 < np.mean(at_mid) < 0.3, np.mean(at_mid)
    assert np.mean(at_ends) > 1.5 * np.mean(at_mid), (np.mean(at_ends), np.mean(at_mid))
    assert len({f.tobytes() for f in firsts}) > 15    # no two walls alike
