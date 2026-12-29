"""Task 0859c: screws, nuts, washers, studs and the bolts of a whole hole pattern (``core/parts/fasteners.py``), without Blender.
That every kind reads, settles and closes: ``test_parts_kinds.py``."""

import math

import numpy as np
import pytest

from fresing_render.core import fasteners as names
from fresing_render.core import rules
from fresing_render.core.parts import fasteners as F
from fresing_render.core.parts import pipes, shapes

K = {k.id: k for k in F.KINDS}


def made(kind, **s):
    k = K[kind]
    return k.parts(k.settle({**k.start, **s}).s)


def box(pieces):
    v = shapes.mesh_of(pieces).v
    return v.min(0), v.max(0)


def test_known_rows():
    """Rows both sources agree on, and the one 0859a's tester doubted: M14 is 21 mm across flats."""
    assert F.ISO_HEX[14] == (2, 21, 8.8, 12.8) and F.ISO_HEX[20] == F.HEX[20] == (2.5, 30, 12.5, 18)
    assert F.SOCKET[12][:4] == (18, 12, 10, 6) and F.SUNK[8][:4] == (16, 17.92, 5, 3) and F.PLAIN[16] == (17, 30, 3)
    pieces = made("bolt", d=14)[""]["Bolt"][1]
    assert pieces[0].geo().v[:, 1].max() == pytest.approx(21 / 2)


@pytest.mark.parametrize("table", ["HEX_LONG", "SOCKET", "SUNK", "LOCK", "PLAIN", "LARGE", "ISO_HEX", "HOLES"])
def test_every_table_grows(table):
    rows = getattr(F, table)
    keys = sorted(rows)
    row = lambda k: rows[k] if isinstance(rows[k], tuple) else (rows[k],)
    for a, b in zip(keys, keys[1:]):
        assert all(y >= x for x, y in zip(row(a), row(b))), (table, a, b)


@pytest.mark.parametrize("kind, s, group", [
    ("hex_screw", {}, "Fasteners zinc"), ("socket_screw", {}, "Fasteners black"), ("sunk_screw", {}, "Fasteners black"),
    ("nut", {}, "Fasteners zinc"), ("nut", {"type": "lock"}, "Fasteners zinc"), ("washer", {}, "Fasteners zinc"), ("stud", {}, "Fasteners zinc"),
    ("bolt_set", {}, "Fasteners zinc"), ("bolt_set", {"head": "socket"}, None), ("bolt_set", {"head": "stud"}, "Fasteners zinc"),
    ("eye_bolt", {}, "Fasteners zinc")])
def test_sorting_leaves_every_part_in_its_group(kind, s, group):
    for ps in made(kind, **s).values():
        for name, (look, _pieces) in ps.items():
            assert names.parse(name) is not None, name
            found = rules.classify([rules.facts_for(name)], rules.default_rules())[0][0]
            assert found == K[kind].look(look).group and group in (None, found), name


def test_what_it_is_is_read_from_the_name():
    want = {F.HEX_BOLT: "hex_bolt", F.HEX_NUT: "hex_nut", F.LOCK_NUT: "lock_nut", F.WASH: "washer", F.WASH_NUT: "washer", F.STUD: "stud",
            F.STUD_NUT: "hex_nut", F.STUD_WASH: "washer", F.SOCKET_SCREW: "socket_cap", F.SUNK_SCREW: "countersunk_socket", F.EYE_BOLT: "eye_bolt"}
    assert {n: names.parse(n).kind for n in want} == want


@pytest.mark.parametrize("kind, text, want, note", [
    ("hex_screw", "ISO 4014 M16 x 100", {"d": 16, "length": 100, "std": "part"}, ""), ("hex_screw", "DIN 933 M10x35", {"d": 10, "length": 35, "std": "full"}, ""),
    ("hex_screw", "M12 x 1.5 x 60", {"d": 12, "length": 60}, "pitch"), ("hex_screw", "M20", {"d": 20, "length": 40}, ""),
    ("hex_screw", "M36", {"d": 36, "length": 70}, "no length 40"), ("socket_screw", "M3 x 5", {"d": 3, "length": 5}, ""),
    ("sunk_screw", "DIN 7991 M10 x 30", {"d": 10, "length": 30}, ""), ("nut", "DIN 985 M16", {"d": 16, "type": "lock"}, ""),
    ("washer", "DIN 9021 M12", {"d": 12, "type": "large"}, ""), ("stud", "DIN 976 M12 x 1000", {"d": 12, "length": 1000, "ends": "rod"}, ""),
    ("stud", "threaded rod M12 x 1.75 x 333", {"length": 333, "ends": "rod"}, "pitch"),
    ("eye_bolt", "DIN 444 M16 x 100", {"d": 16, "length": 100}, ""), ("eye_bolt", "DIN 580 M20", {"d": 20}, "not a lifting eye"),
    ("levelling_foot", "M12 x 80 plate 50 machine at 45", {"d": 12, "length": 80, "plate": 50, "height": 45}, ""),
    ("levelling_foot", "M20 x 125", {"d": 20, "length": 125, "plate": 80}, "no plate 60: 80 mm"),
    ("levelling_foot", "machine at 900", {"height": 101}, "goes from 33 to 101"),
    ("bolt_set", "12 x M20 on 295, clamps 48", {"n": 12, "d": 20, "circle": 295, "clamp": 48}, ""),
    ("bolt_set", "8x M16 PCD 240 mm clamp 4 cm studs", {"n": 8, "d": 16, "circle": 240, "clamp": 40, "head": "stud"}, "")])
def test_what_people_type(kind, text, want, note):
    t = K[kind].read(text, dict(K[kind].start))
    assert {k: t.s[k] for k in want} == want and (note in t.note if note else not t.note), t


@pytest.mark.parametrize("head", ["hex", "socket", "stud"])
@pytest.mark.parametrize("nuts", ["washers", "nut", "tapped"])
def test_a_bolt_is_long_enough_and_no_longer(head, nuts):
    """Whatever it clamps: a length that is sold, the thread two turns past its nut, and the next shorter one would not do."""
    for d in (8, 16, 20, 36):
        for clamp in np.linspace(5, 100, 24):
            n, sold, out = F.length_for(d, clamp, head, nuts)
            has = F.lengths(head, d)
            if sold:
                assert n in has
                shorter = [x for x in has if x < n]
                least = d if nuts == "tapped" and head != "stud" else F.past(d)
                share = 2 if head == "stud" and nuts != "tapped" else 1
                assert out >= least - 1e-6 and (not shorter or out - (n - max(shorter)) / share < least)
            else:
                assert n > max(has) and "is sold that long" in K["bolt_set"].notes({**K["bolt_set"].start, "d": d, "clamp": clamp, "head": head, "nuts": nuts})


@pytest.mark.parametrize("head", ["hex", "socket", "stud"])
@pytest.mark.parametrize("nuts", ["washers", "nut", "tapped"])
def test_nothing_stands_in_what_it_clamps(head, nuts):
    """Between z = 0 and −40 there is the shank alone, and it goes through its hole; heads, nuts and washers touch the faces."""
    ps = made("bolt_set", head=head, nuts=nuts)["Bolt 1"]
    x, y = 145 / 2, 0
    faces = set()
    for name, (_look, pieces) in ps.items():
        lo, hi = box(pieces)
        if hi[2] <= 1e-6 or lo[2] >= -1e-6:
            assert lo[2] >= -1e-6 or hi[2] <= -40 + 1e-6, name
            faces |= {round(float(v), 3) + 0.0 for v in (lo[2], hi[2])}
        else:
            v = shapes.mesh_of(pieces).v
            inside = v[(v[:, 2] < -1e-6) & (v[:, 2] > -40)]
            assert not len(inside) or np.hypot(inside[:, 0] - x, inside[:, 1] - y).max() < F.HOLE[16] / 2
            faces |= {0.0} if head != "stud" and nuts == "nut" else set()
    assert 0.0 in faces and (nuts == "tapped" or -40.0 in faces)


def rings(n, r, hole, at=(0, 0, 0), normal=(0, 0, 1), start=7.0):
    m = shapes.along(at, normal)
    return [(*(m @ f)[:3, 3], hole) for f in shapes.ring(n, r, 0, start)]


@pytest.mark.parametrize("normal", [(0, 0, 1), (1, 0, 0), (0.3, -0.5, 0.8), (0, 0, -1)])
def test_a_flange_with_twelve_holes_gets_twelve_bolts(normal):
    at = (100, 200, 300)
    holes = rings(12, 147.5, 22, at, normal)
    far = [(*(np.array(h[:3]) - 500 * np.array(normal) / np.linalg.norm(normal)), h[3]) for h in holes]      # (anywhere on their lines)
    for hs in (holes, far):
        t, m = F.for_holes(at, normal, hs, 48)
        assert (t.s["n"], t.s["d"], t.s["clamp"], t.s["points"], t.note) == (12, 20, 48, [], "") and t.s["circle"] == pytest.approx(295)
        assert np.linalg.det(m[:3, :3]) == pytest.approx(1)
        put = np.array([(m @ (x, y, 0, 1))[:3] for x, y in K["bolt_set"].at(t.s)])
        want = np.array([h[:3] for h in holes])
        assert np.linalg.norm(put[:, None] - want[None], axis=2).min(1).max() < 0.01
        assert m[:3, 2] == pytest.approx(np.array(normal) / np.linalg.norm(normal))
    assert len(K["bolt_set"].parts(t.s)) == 12
    assert K["bolt_set"].notes(t.s).startswith("12 x ISO 4014 M20 x 80")


def test_holes_that_lie_on_no_circle():
    at = [(0, 0, 0, 9), (200, 0, 0, 9), (200, 80, 0, 11), (0, 80, 0, 9), (100, 40, 0, 9)]
    t, m = F.for_holes((50, 50, 0), (0, 0, 1), at, 20, nuts="tapped")
    assert t.s["n"] == 5 and t.s["d"] == 8 and "9 to 11 mm" in t.note
    put = np.array([(m @ (x, y, 0, 1))[:3] for x, y in t.s["points"]])
    assert put == pytest.approx(np.array(at)[:, :3], abs=1e-3)
    again = K["bolt_set"].with_(t.s, n=9)
    assert again.s["n"] == 5 and "picked in the model" in again.note
    two, m = F.for_holes((0, 0, 0), (0, 0, 1), at[:2], 20)
    assert len(two.s["points"]) == 2


@pytest.mark.parametrize("holes, normal, say", [([], (0, 0, 1), "no hole"), ([(0, 0, 0, 9)], (0, 0, 1), "One hole"),
                                                ([(i, 0, 0, 9) for i in range(65)], (0, 0, 1), "at most 64"), ([(0, 0, math.nan, 9)] * 2, (0, 0, 1), "no hole"),
                                                ([(0, 0, 0, 9)] * 3, (0, 0, 0), "no hole")])
def test_holes_that_cannot_be(holes, normal, say):
    with pytest.raises(ValueError, match=say):
        F.for_holes((0, 0, 0), normal, holes, 20)


def test_a_hole_too_small_for_any_bolt_is_said():
    t, _m = F.for_holes((0, 0, 0), (0, 0, 1), rings(4, 50, 3), 10)
    assert t.s["d"] == 5 and "too small" in t.note


@pytest.mark.parametrize("dn", [50, 100, 200, 400])
def test_one_click_on_a_real_flange(dn):
    """The library's own pipe flange, as its mesh tells its round faces: click one hole, all of them come, and no other."""
    f = pipes.Row(dn)
    m = shapes.mesh_of(pipes.flange(f))
    i = int(np.nonzero(np.abs(m.axes[:, 6] - f.hole / 2) < 1e-6)[0][1])
    got = F.same_holes(m.axes, i)
    assert got[0] == i and len(got) == f.holes
    t, _m = F.for_holes((0, 0, f.thick), (0, 0, 1), [(*m.axes[j, :3], 2 * m.axes[j, 6]) for j in got], 2 * f.thick)
    assert t.s["circle"] == pytest.approx(f.circle, abs=0.01) and t.s["points"] == [] and F.HOLES[t.s["d"]] <= f.hole


def test_the_same_holes_elsewhere_stay_out():
    """Four holes of a second ring, as wide and the same way, beside a bore of their own."""
    a = [(*h[:3], 0, 0, 1, h[3] / 2) for h in rings(8, 100, 18)] + [(0, 0, 5, 0, 0, -1, 60)]
    b = [(*h[:3], 0, 0, 1, h[3] / 2) for h in rings(4, 60, 18, (400, 0, 0))] + [(400, 0, 0, 0, 0, 1, 30)]
    side = [(0, 0, 0, 1, 0, 0, 9)]
    rows = a + b + side
    assert sorted(F.same_holes(rows, 3)) == list(range(8)) and sorted(F.same_holes(rows, 10)) == [9, 10, 11, 12]
    assert F.same_holes(rows, len(rows) - 1) == [len(rows) - 1]
    loose = [(x, y, 0, 0, 0, 1, 5) for x, y in ((0, 0), (90, 0), (90, 30), (0, 30))]
    assert F.same_holes(loose, 2) == [2, 0, 1, 3]


def test_bolts_never_touch_each_other():
    k = K["bolt_set"]
    t = k.read("24 x M30 on 100", dict(k.start))
    assert "closer they touch" in t.note
    p = np.array(k.at(t.s))
    assert np.linalg.norm(p[0] - p[1]) > F.PLAIN[30][1]


def test_twelve_bolts_stay_light():
    n = sum(len(shapes.mesh_of(p).t) for ps in made("bolt_set", n=12, d=20, circle=295).values() for _l, p in ps.values())
    assert n < 20000


@pytest.mark.parametrize("d", sorted(F.EYE))
def test_an_eye_bolt_as_drawn_in_the_standard(d):
    """The length runs from the middle of the eye; a pin goes through the eye; the shank stays inside its width."""
    hole, out, wide = F.EYE[d]
    n = K["eye_bolt"].table("length", {"d": d})[0]
    v = shapes.mesh_of(made("eye_bolt", d=d, length=n)[""][F.EYE_BOLT][1]).v
    assert (v[:, 2].min(), v[:, 2].max()) == pytest.approx((out / 2 - n, out), abs=0.005 * out)
    assert np.abs(v[:, 1]).max() == pytest.approx(max(wide, d) / 2, abs=0.02) and wide >= d
    assert np.hypot(v[:, 0], v[:, 2] - out / 2).min() == pytest.approx(hole / 2, rel=0.01)


@pytest.mark.parametrize("d", sorted(F.STEM))
def test_a_levelling_foot_holds_the_machine_where_it_is_asked(d):
    k = K["levelling_foot"]
    for plate in k.table("plate", {"d": d}):
        for n in F.STEM_LONG[d]:
            for want in (0, 60, 999):
                s = k.settle({"d": d, "length": n, "plate": plate, "height": want}).s
                ps = k.parts(s)[""]
                lo, hi = box(ps[F.HEX_NUT][1])
                stem, foot = box(ps[F.FOOT_STEM][1]), box(ps[F.FOOT_PLATE][1])
                assert hi[2] == pytest.approx(s["height"]) and lo[2] > k.up(s) and stem[1][2] - hi[2] >= d - 1e-6
                assert stem[1][2] == pytest.approx(k.up(s) + n) and foot[0][2] == 0 and foot[1][0] == pytest.approx(plate / 2)
                assert foot[1][2] >= stem[0][2] - 1e-6, "the stem stands on its plate"
    if d == 16:
        assert k.up({"d": 16, "plate": 80}) == 18 and k.up({"d": 16, "plate": 60}) == 17       # Elesa LMP.80-M16, LMP.60-M16


def test_a_stud_goes_as_deep_as_the_standard_says():
    assert [F.screwed_in(d) for d in (6, 16, 20, 36)] == [7.5, 20, 25, 45] and F.screwed_in(64) == 80


@pytest.mark.parametrize("d", [24, 27, 30])
def test_explicit_thread_checked_against_the_smallest_hole(d):
    holes = rings(4, 100, 33)
    holes[1] = (*holes[1][:3], 26)
    t, _ = F.for_holes((0, 0, 0), (0, 0, 1), holes, 60, d=d)
    assert t.s["d"] == d
    assert (f"{d} mm" in t.note and "26 mm" in t.note) == (d > 24)
