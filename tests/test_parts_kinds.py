"""Task 0859a: the parts library without Blender – every kind there is through ``core/parts/check.py`` (settings, typed
texts, arrows, joints, closed shapes, the STEP solid against the mesh), reading sizes, the tables against known rows, and
gears against each other. **A new kind needs no test of its own here**: it is found and checked by itself."""

import ast
import math
import os

import numpy as np
import pytest

from fresing_render.core import parts
from fresing_render.core.parts import check, fasteners, pipes, rolling, shapes, steel

KINDS = parts.kinds()


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_a_kind_is_right(kind):
    assert check.problems(KINDS[kind]) == []


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_its_solids_are_the_mesh(kind):
    pytest.importorskip("OCP")
    assert check.step_problems(KINDS[kind]) == []


def test_the_checker_finds_a_kind_that_is_wrong():
    class Wrong(parts.Kind):
        id, label, set, tries = "wrong", "Wrong", "Test", ("10",)
        start = {"d": 10}
        fields = (parts.Field("d", "Diameter", 1, 100),)
        gold = "gold"

        def parts(self, s):
            return {"": {"A": (self.gold, [shapes.Plate(shapes.circle(s["d"]), 0, 10)])}}

        def arrows(self, s):
            return [parts.Arrow("d", (0, 0, 0), (0, 0, 3), s["d"])]

        def joints(self, s):
            return [parts.Joint("spin", "Nothing", (0, 0, 0), (0, 0, 1))]
    k = Wrong()
    assert "no look 'gold'" in "\n".join(check.problems(k))
    k.gold = "steel"
    found = "\n".join(check.problems(k))
    assert "arrow d" in found and "no sub-assembly" in found


def test_every_kind_is_in_a_file_of_its_own_and_needs_no_blender():
    """The contract: one file per kind (or a few of a family), found by its line ``KINDS =``; the files import only the
    library itself, NumPy and Python."""
    here = os.path.dirname(parts.__file__)
    for f in parts.files():
        with open(os.path.join(here, f + ".py"), encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        for n in ast.walk(tree):
            names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""] if isinstance(n, ast.ImportFrom) else []
            assert not any(x.split(".")[0] in ("bpy", "mathutils", "bmesh") for x in names), f
    with pytest.raises(KeyError, match="no part of the kind"):
        parts.get("spaceship")
    with pytest.raises(ValueError):
        parts.add(type("Other", (parts.Kind,), {"id": "beam", "__module__": "elsewhere"})())


@pytest.mark.parametrize("text, want", [
    ("400 x 100", [400, 100]), ("2,5 m", [2500]), ("12.5x7,25", [12.5, 7.25]), ('1 1/2"', [38.1]), ("3 in", [76.2]),
    ("HEB 200 x 3000", [200, 3000]), ("DN-200", [200]), ("-5", [-5]), ("x -5", [-5]), ("", []), ("abc", []),
    ("1/0\"", [0]), ("5/8", [15.875]), ("1 1/2 x 4", [38.1, 4]), ("315/80 R22.5", [315, 80, 22.5]), ("6.000 x 6,000 x 6 000", [6000] * 3),
    ("6.000 m", [6000]), ("12.500", [12.5]), ("DIN 933 M16x60", [16, 60]), ("ISO 4017 - M16 x 60", [16, 60]), ("DN100 PN16", [100]),
    ("EN ISO 4014 M8", [8]), ("2' 6\"", [609.6, 152.4]), ("20 cm", [200])])
def test_reading_sizes(text, want):
    assert [n.mm for n in parts.numbers(text)] == pytest.approx(want)


@pytest.mark.parametrize("kind, text, want, note", [
    ("bolt", "DIN 933 M16x60", {"d": 16, "length": 60}, ""), ("bolt", "M16 x 1.5", {"d": 16, "length": 50}, "pitch"),
    ("bolt", "M16x1.5x60", {"d": 16, "length": 60}, "pitch"), ("beam", "HEA 200 x 6 000 x 5", {"size": 200, "length": 6000}, "Not used: 5"),
    ("pipe", "DN100 PN16", {"dn": 100, "a": 800}, ""), ("pipe", "DN 100 PN40", {"dn": 100}, "no PN 40"),
    ("pipe", "114.3 x 3.6", {"dn": 100, "a": 800}, "wall is 3.6"), ("pipe", "1 1/2", {"dn": 40}, "DN 40"),
    ("wheel", "11R22.5", {"d": 400}, "with its height"), ("gears", "m4 17 51", {"z1": 17, "z2": 51}, ""),
    ("gears", "m4 17:50.6", {"z1": 17, "z2": 51}, "whole teeth")])
def test_what_people_type(kind, text, want, note):
    """What 0859a's independent tester typed and got something else for, without a word."""
    t = KINDS[kind].read(text, dict(KINDS[kind].start))
    assert {k: t.s[k] for k in want} == want and (note in t.note if note else not t.note), t


def test_the_start_of_a_kind_stays_as_it_is():
    class Line(parts.Kind):
        id, label, set = "line", "Line", "Test"
        start = {"points": [[0, 0, 0], [0, 0, 100]]}
        fields = (parts.Field("points", "Points"),)
    k = Line()
    k.settle({}).s["points"].append([1, 2, 3])
    mine = [[5, 5, 5]]
    k.settle({"points": mine}).s["points"].append([1, 2, 3])
    assert len(k.start["points"]) == 2 and mine == [[5, 5, 5]]


@pytest.mark.parametrize("s", [dict(dn=200, a=2000, b=1500, deg=65), dict(dn=200, a=2000, b=1500, deg=160),
                               dict(dn=50, a=1807.86, b=957, deg=113.67, ends="none")])
def test_nothing_of_a_bend_gets_lost_in_the_step_file(s):
    """OpenCascade left out half of these pipes, without a word."""
    pytest.importorskip("OCP")
    from fresing_render.core.parts import step
    from fresing_render.demo_model import geom as G
    k = KINDS["pipe"]
    pieces = k.parts(k.settle({"run": "bend", **s}).s)[""]["Pipe"][1]
    sh = step.solid(pieces)
    assert G.solids(sh) == 1 and G.volume(sh) == pytest.approx(step.union_volume(pieces, shapes.volume(shapes.mesh_of(pieces))), rel=0.03)


def test_sizes_at_the_edge_can_be_drawn():
    k = KINDS["gears"]
    for z in (271, 300):
        k_s = k.settle({"m": 1, "z1": 24, "z2": z, "bore2": 1e9}).s
        assert check.shape_problems(k, k_s) == []
    k = KINDS["wheel"]
    for s in ({"d": 1000, "w": 20, "style": "truck"}, {"d": 1000, "w": 300, "bore": 300, "style": "truck"}, {"d": 4500, "w": 8, "bore": 1500}):
        assert check.shape_problems(k, k.settle(s).s) == []


def test_an_outline_through_itself_is_seen():
    P = lambda *p: shapes.outline_points(shapes.poly(*p))
    assert shapes.crossed(P((0, 0), (10, 10), (10, 0), (0, 10)))
    assert not shapes.crossed(P((0, 0), (10, 0), (10, 10, 3), (5, 2), (0, 10)))
    assert not shapes.crossed(shapes.outline_points(shapes.circle(5)))


def test_a_size_that_does_not_exist_becomes_the_nearest_and_can_be_made_anyway():
    k = KINDS["pipe"]
    t = k.read("DN 210", dict(k.start))
    assert t.s["dn"] == 200 and "does not exist" in t.note and t.anyway["dn"] == 210
    k = KINDS["bolt"]
    t = k.read("M12 x 47", dict(k.start))
    assert t.s["length"] == 45 and t.anyway["length"] == 47


@pytest.mark.parametrize("name, size, kg", [("HEA", 200, 42.3), ("HEB", 200, 61.3), ("HEM", 200, 103), ("HEB", 300, 117), ("IPE", 300, 42.2),
                                            ("IPE", 600, 122), ("HEA", 1000, 272), ("UPE", 200, 22.8), ("UPE", 400, 72.2)])
def test_beams_weigh_what_the_makers_say(name, size, kg):
    """The section's area x steel, against the published kg per metre: a wrong number in the table shows here."""
    a = shapes.area(shapes.outline_points(steel.section(name, *steel.SECTIONS[name][size])))
    assert a * 7.85e-3 == pytest.approx(kg, rel=0.01)


def test_every_table_grows():
    """A typing slip in a table shows as a size that is out of line with its neighbours."""
    for t in (*steel.SECTIONS.values(), fasteners.HEX, fasteners.WASHER, pipes.PN16):
        rows = [t[k] for k in sorted(t)]
        for a, b in zip(rows, rows[1:]):
            assert b[0] >= a[0] and all(abs(y - x) <= 0.75 * max(abs(x), abs(y)) for x, y in zip(a, b) if x and y), (a, b)


def test_known_rows():
    assert fasteners.HEX[12][1:] == (18, 7.5, 10.8) and fasteners.HOLE[16] == 17.5
    assert pipes.PN16[200][0] == 219.1 and pipes.PN16[100][0] == 114.3


# ---- gears -------------------------------------------------------------------------------------------------------------

def outline(z, x, tip):
    one = np.concatenate([shapes._pts(s)[0][:-1] for s in rolling.tooth(1, z, x, tip)])
    out = []
    for k in range(z):
        q = 2 * math.pi * k / z
        out.append(one @ np.array(((math.cos(q), math.sin(q)), (-math.sin(q), math.cos(q)))))
    return np.concatenate(out)


def test_the_worked_example_of_the_handbook():
    """KHK "Calculation of Gear Dimensions", table 4.3: m 3, 12:24 teeth, shifts 0.6 and 0.36."""
    M = rolling.Mesh2(12, 24, (0.6, 0.36))
    assert 3 * M.centre == pytest.approx(56.4999, abs=1e-3)
    assert [3 * (M.z[i] + 2 * M.head[i]) for i in (0, 1)] == pytest.approx([44.840, 79.400], abs=1e-3)


@pytest.mark.parametrize("z1, z2", [(24, 48), (8, 8), (8, 24), (12, 36), (17, 17), (10, 300), (9, 20)])
def test_teeth_run_free_and_without_a_gap(z1, z2):
    """Over a whole tooth's turn: never into each other, and never further apart than a fifteenth of the module."""
    CrossSection = pytest.importorskip("manifold3d").CrossSection
    M = rolling.Mesh2(z1, z2)
    a, b = (CrossSection([outline(M.z[i], M.x[i], M.tip(i))]) for i in (0, 1))
    for i in range(12):
        q = 360 / z1 * i / 12
        A, B = a.rotate(q), b.rotate(180 + 180 / z2 - q * z1 / z2).translate((M.centre, 0))
        assert (A ^ B).area() < 1e-6
        assert (A.offset(1 / 15) ^ B).area() > 0


@pytest.mark.parametrize("z", [8, 9, 12, 16])
def test_a_small_gear_is_not_cut_away_at_its_foot(z):
    """Under 17 teeth a plain cut makes the foot thinner than the tooth above it: here it only gets thicker downwards."""
    M = rolling.Mesh2(z, 40)
    p = np.concatenate([shapes._pts(s)[0] for s in rolling.tooth(1, z, M.x[0], M.tip(0))])
    r, half = np.hypot(p[:, 0], p[:, 1]), np.abs(np.arctan2(p[:, 1], p[:, 0]))
    thick = r * np.sin(half)
    side = (p[:, 1] > 0) & (half < math.pi / z * 0.98)
    order = np.argsort(r[side])
    t = thick[side][order]
    assert max(t[i:].max() - t[i] for i in range(len(t))) < 0.03            # (of the module; a plain cut: 0.29 at 8 teeth)


def test_one_tooth_is_made_and_copied():
    k = KINDS["gears"]
    piece = k.parts(k.settle({"z1": 60}).s)["Gear 1"]["Gear"][1][0]
    assert piece.turns == 60
