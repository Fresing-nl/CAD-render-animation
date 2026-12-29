"""Pipes, fittings, flanges and valves of the parts library (task 0859e): the tables, the sums, and parts that keep off each other."""
import math

import numpy as np
import pytest

from fresing_render.core.parts import between, fittings as F, get, nearest, pipes as P, valves as V
from fresing_render.core.parts.shapes import T, mesh_of, volume, welded

FITTINGS = ("pipe_tee", "pipe_reducer", "pipe_cap", "flange", "flange_joint", "gasket", "pipe_clamp", "pipe_support")
VALVES = ("valve_gate", "valve_ball", "valve_butterfly")


def made(kind, text="", **s):
    k = get(kind)
    t = k.read(text, k.start) if text else k.settle({**k.start, **s})
    return k, t.s, t.note


def solid(pieces, m=np.eye(4)):
    from manifold3d import Manifold, Mesh, OpType
    from fresing_render.core.parts.shapes import flat
    out = []
    for q in flat(pieces):
        v, t = welded(mesh_of(q))
        v = v @ m[:3, :3].T + m[:3, 3]
        out.append(Manifold(Mesh(vert_properties=v.astype(np.float32), tri_verts=t.astype(np.uint32))))
        assert out[-1].volume() > 0, "a piece that is not closed, or inside out"
    return Manifold.batch_boolean(out, OpType.Add)


# ---------------------------------------------------------------------------------------------------- the tables

@pytest.mark.parametrize("table", [P.PN16, P.BEND, F.TEE, F.CAP, F.LOOSE, F.BLIND, F.REDUCER, F.BAND, F.UBOLT, V.GATE_LONG, V.BALL_LONG, V.WAFER_LONG,
                                   V.GATE_HIGH, V.WHEEL, V.LEVER, V.WAFER])
def test_the_tables_only_grow(table):
    rows = [np.atleast_1d(np.array(table[k], float)) for k in sorted(table)]
    skip = {8, 9} if table is P.PN16 else {1, 2, 3, 4} if table is F.BAND else set()       # (counts and widths go in steps)
    for a, b in zip(rows, rows[1:]):
        assert all(y >= x for i, (x, y) in enumerate(zip(a, b)) if i not in skip), (a, b)


def test_known_rows():
    """EN 1092-1 PN 16, EN 10253, EN 558, EN 1514: numbers anyone can look up."""
    p = P.Row(500)
    assert (p.flange, p.circle, p.hole, p.holes, p.thick, p.face, p.height) == (715, 650, 33, 20, 36, 610, 84)
    assert P.Row(80).holes == 8 and P.BEND[15] == (28,) and P.BEND[200] == (305,)
    assert F.TEE[200] == 178 and F.CAP[100] == 64 and F.REDUCER[200] == 152
    assert V.GATE_LONG[100] == 190 and V.BALL_LONG[200] == 400 and V.WAFER_LONG[150] == 56
    for dn, inside, outside in ((50, 61, 107), (100, 115, 162), (200, 220, 273), (300, 324, 384)):     # EN 1514-1 IBC
        v = mesh_of([F.gasket(dn)]).v
        r = np.hypot(v[:, 0], v[:, 1])
        assert abs(2 * r.min() - inside) <= 0.01 and abs(2 * r.max() - outside) <= 1.01


def test_every_smaller_size_named_has_its_length():
    for dn, small in F.SMALLER.items():
        assert dn in F.REDUCER and all(d < dn and d in P.PN16 for d in small)
    for dn, row in F.BRANCH.items():
        assert list(row.values()) == sorted(row.values()) and max(row.values()) <= F.TEE[dn]


# ---------------------------------------------------------------------------------------------------- a pipe along a line

def test_a_line_with_bends_is_as_long_as_its_cuts_and_arcs():
    k, s, _n = made("pipe_line")
    _P, ln, _u, turns = k.legs(s)
    row = P.Row(s["dn"])
    t = [row.bend * math.tan(math.radians(a) / 2) for a in turns]
    want = [ln[0] - row.height - t[0], ln[1] - t[0] - t[1], ln[2] - t[1] - row.height]
    assert np.allclose(k.cuts(s), want, atol=1e-6)
    assert "Pipe to cut: 796, 896, 596 mm" in k.notes(s)


def test_a_bend_that_does_not_fit_is_said_with_the_millimetres():
    k, s, _n = made("pipe_line")
    b = P.Row(200).bend
    t = k.with_points({**s, "dn": 200, "ends": "none"}, [(0, 0, 0), (0, 0, 1500), (500, 0, 1500), (500, 1500, 1500)])
    short = k.short(t.s)
    assert [i for i, _mm in short] == [1] and abs(short[0][1] - (2 * b - (500 - P.GAP))) < 0.6
    assert f"{math.ceil(short[0][1])} mm too short" in k.notes(t.s)
    ok = k.with_points(t.s, [(0, 0, 0), (0, 0, 1500), (2 * b + 10, 0, 1500), (2 * b + 10, 1500, 1500)]).s
    assert not k.short(ok) and "too short" not in k.notes(ok)
    k.parts(t.s)                                                         # still drawn


def test_points_from_anywhere_stand_where_they_were_drawn():
    k, s, _n = made("pipe_line")
    line = [(3000, 200, 50), (3000, 2200, 50), (4500, 2200, 50), (4500, 2200, 1900)]
    t, m = k.drawn(s, line)
    got = np.array(t.s["points"]) @ np.asarray(m)[:3, :3].T + np.asarray(m)[:3, 3]
    assert np.abs(got - np.array(line)).max() < 0.01


def test_any_number_of_bends_and_a_light_mesh():
    k, s, _n = made("pipe_line")
    pts = [(700 * ((i + 1) // 2), 0, 700 * (i // 2)) for i in range(26)]
    s = k.with_points({**s, "dn": 80}, pts).s
    assert len(k.bends(s)) == 24
    assert sum(len(mesh_of(p).t) for ps in k.parts(s).values() for _l, p in ps.values()) < 60000


# ---------------------------------------------------------------------------------------------------- end to end

@pytest.mark.parametrize("kind, end", [(k, e) for k in ("pipe_tee", "pipe_reducer", "pipe_cap", "flange", "flange_joint", "pipe_line", *VALVES) for e in (0, -1)])
def test_a_fitting_put_on_an_end_meets_it(kind, end):
    k = get(kind)
    a = P.End("pipe", (100, -40, 900), (0, 1, 0), k.start["dn"], False)
    b = k.ends(k.start)[end]
    m = np.asarray(P.meet(a, b, 30))
    at, along = m[:3, :3] @ b.at + m[:3, 3], m[:3, :3] @ b.along
    assert np.allclose(at, a.at, atol=1e-6) and np.allclose(along, (0, -1, 0), atol=1e-9)
    assert abs(np.linalg.det(m[:3, :3]) - 1) < 1e-9


@pytest.mark.parametrize("text", ["DN 25 x 15", "DN 200 x 100", "DN 100 x 100", "DN 600 x 400"])
def test_a_tee_is_open_into_its_branch(text):
    """A round bar as big as the bore goes in at the branch and nothing is in its way; so does one along the pipe."""
    from manifold3d import Manifold
    k, s, _n = made("pipe_tee", text)
    c, m = k.sizes(s)
    tee = solid(k.parts(s)[""]["Tee"][1])
    p, q = P.Row(s["dn"]), P.Row(s["dn2"])
    bar = Manifold.cylinder(m, 0.93 * q.ri - 0.2, -1.0, 48).rotate((0, 90, 0)).translate((0, 0, c))
    run = Manifold.cylinder(2 * c + 20, 0.985 * p.ri - 0.1, -1.0, 72).translate((0, 0, -10))
    for b in (bar, run):
        assert (tee ^ b).volume() < 1e-4 * b.volume()
    lo, hi = np.array(tee.bounding_box()).reshape(2, 3)
    assert abs(hi[0] - m) < 0.01 and abs(lo[2]) < 0.01 and abs(hi[2] - 2 * c) < 0.01


@pytest.mark.parametrize("text", ["DN 15 x 15", "DN 200 x 100", "DN 150 x 150", "DN 600 x 600", "DN 600 x 15", "DN 25 x 20"])
def test_the_smooth_tee_is_closed_and_is_the_one_in_the_step_file(text):
    from fresing_render.core.parts.step import union_volume
    k, s, _n = made("pipe_tee", text)
    b = k.parts(s)[""]["Tee"][1][0].pieces[0]
    g = mesh_of([b])
    v, t = welded(g)
    e = np.sort(np.concatenate((t[:, :2], t[:, 1:], t[:, ::2])), 1)
    assert (np.unique(e, axis=0, return_counts=True)[1] == 2).all()
    assert abs(union_volume(b.pieces, sum(volume(mesh_of([q])) for q in b.pieces)) / volume(g) - 1) < 0.025
    f = np.cross(g.v[g.t[:, 1]] - g.v[g.t[:, 0]], g.v[g.t[:, 2]] - g.v[g.t[:, 0]])
    big = np.linalg.norm(f, axis=1) > 1e-3
    f = f[big] / np.linalg.norm(f[big], axis=1)[:, None]
    assert np.einsum("ij,ikj->ik", f, g.n[g.t][big]).min() > 0.9          # no face folded over


def test_a_flat_reducer_is_flat_and_closed():
    k, s, _n = made("pipe_reducer", "DN 200 x 100 flat")
    ps = k.parts(s)[""]["Reducer"][1]
    slant = next(p for p in ps if isinstance(p, F.Slant))
    v, t = welded(mesh_of([slant]))
    e = np.sort(np.concatenate((t[:, :2], t[:, 1:], t[:, ::2])), 1)
    assert (np.unique(e, axis=0, return_counts=True)[1] == 2).all()      # every edge has two faces: closed
    (_x0, z0, ri0, ro0), (_x1, z1, ri1, ro1) = slant.a, slant.b
    cone = lambda a, b: math.pi * (z1 - z0) * (a * a + a * b + b * b) / 3
    assert abs(volume(mesh_of([slant])) / (cone(ro0, ro1) - cone(ri0, ri1)) - 1) < 0.01
    m = mesh_of(ps).v
    for z in (0, k.long(s)):
        assert abs(m[abs(m[:, 2] - z) < 0.01][:, 0].min() + P.Row(200).ro) < 0.01         # the flat side
    assert abs(sum(volume(mesh_of([p])) for p in slant.pieces) / volume(mesh_of([slant])) - 1) < 0.01


# ---------------------------------------------------------------------------------------------------- flanges and bolts

@pytest.mark.parametrize("dn", sorted(P.PN16))
@pytest.mark.parametrize("first, second", [("neck", "neck"), ("loose", "blind"), ("there", "loose")])
def test_bolts_are_long_enough_and_no_part_runs_into_another(dn, first, second):
    k, s, _n = made("flange_joint", dn=dn, first=first, second=second)
    n, d, ln = k.bolts(s)
    a, b = k.grip(s)
    pitch, _af, _head, nut = between(F.HEX, d)
    past = ln - (b - a) - 2 * between(F.WASHER, d)[2] - nut
    assert 2 * pitch - 1e-6 <= past <= 2 * pitch + 20 and n % 4 == 0
    ps = {k_: solid(p) for k_, (_l, p) in k.parts(s)[""].items()}
    names = sorted(ps)
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            assert (ps[x] ^ ps[y]).volume() < 1.0, (x, y)


# ---------------------------------------------------------------------------------------------------- valves: they move and touch nothing

def turned(j, deg):
    along = np.array(j.along, float)
    c, s, (x, y, z) = math.cos(math.radians(deg)), math.sin(math.radians(deg)), along
    m = np.eye(4)
    m[:3, :3] = c * np.eye(3) + (1 - c) * np.outer(along, along) + s * np.array(((0, -z, y), (z, 0, -x), (-y, x, 0)))
    return np.asarray(T(*j.at)) @ m @ np.asarray(T(*(-v for v in j.at)))


@pytest.mark.parametrize("kind, drive, form", [("valve_gate", "", ""), ("valve_ball", "", ""), ("valve_butterfly", "lever", "wafer"), ("valve_butterfly", "gear", "lug")])
def test_a_valve_opens_and_shuts_without_touching_itself(kind, drive, form):
    k = get(kind)
    for dn in k.fields[0].table:
        s = k.settle({**k.start, "dn": dn, **({"drive": drive, "form": form} if drive else {})}).s
        parts = {asm: {n: p for n, (_l, p) in ps.items()} for asm, ps in k.parts(s).items()}
        still = {n: solid(p) for n, p in parts[""].items()}
        joints = {j.name: j for j in k.joints(s)}
        assert {j.moves for j in joints.values()} == set(parts) - {""}
        for share in (0, 0.33, 1):
            moved = {}
            for j in joints.values():
                top = joints[j.follows] if j.follows else j
                value = share * (top.high if top.high is not None else 100.0) * (j.ratio if j.follows else 1)
                assert not j.follows or value <= j.high + 1e-6
                m = turned(j, value)
                moved[j.moves] = {n: solid(p, m) for n, p in parts[j.moves].items()}
            every = [("", n, x) for n, x in still.items()] + [(a, n, x) for a, ps in moved.items() for n, x in ps.items()]
            for i, (a, n, x) in enumerate(every):
                for a2, n2, y in every[i + 1:]:
                    if a != a2 or not a:
                        assert (x ^ y).volume() < 1.0, (dn, share, n, n2, (x ^ y).volume())


def test_an_open_valve_is_open_and_a_shut_one_shut():
    """Looked at along the pipe: how much of the bore is closed."""
    def shut(kind, share, **set_):
        k = get(kind)
        s = k.settle({**k.start, **set_}).s
        joints = {j.moves: j for j in k.joints(s)}
        m = {"": np.eye(4), **{a: turned(j, share * 90) for a, j in joints.items() if a in ("Ball", "Disc")}}
        ri = 0.9 * (P.Row(s["dn"]).ri if kind != "valve_butterfly" else k.sizes(s)[1])
        x = np.random.default_rng(1).uniform(-1, 1, (300, 2))
        x = x[np.hypot(*x.T) < 1] * ri
        hit = np.zeros(len(x), bool)
        for a, f in m.items():
            for _n, (_l, p) in k.parts(s)[a].items():
                g = mesh_of(p)
                v = (g.v @ f[:3, :3].T + f[:3, 3])[:, :2][g.t]
                e = [np.cross(np.append(v[:, (i + 1) % 3] - v[:, i], np.zeros((len(v), 1)), 1)[None], np.append(x[:, None] - v[None, :, i], np.zeros((len(x), len(v), 1)), 2))[..., 2]
                     for i in range(3)]
                hit |= (np.all([q > 0 for q in e], 0) | np.all([q < 0 for q in e], 0)).any(1)
        return hit.mean()
    assert shut("valve_ball", 0) == 0 and shut("valve_ball", 1) > 0.98
    assert shut("valve_butterfly", 0) > 0.98 and shut("valve_butterfly", 1) < 0.45
    assert shut("valve_gate", 0) == 0


# ---------------------------------------------------------------------------------------------------- clamps and supports

@pytest.mark.parametrize("dn", sorted(P.PN16))
def test_a_clamp_and_a_support_go_round_the_pipe_and_keep_off_it(dn):
    from manifold3d import Manifold
    ro = P.Row(dn).ro
    pipe = Manifold.cylinder(4000, 0.985 * ro, -1.0, 96, True)
    for form in ("band", "u"):
        k, s, _n = made("pipe_clamp", dn=dn, form=form)
        for n, (_l, p) in k.parts(s)[""].items():
            x = solid(p)
            assert (x ^ pipe).volume() < 1.0, (dn, form, n)
    for height in (0, 700, 2500):
        k, s, note = made("pipe_support", dn=dn, height=height)
        lying = pipe.rotate((0, 90, 0)).translate((0, 0, s["height"]))
        assert (height == s["height"]) or "held at" in note
        ps = {n: solid(p) for n, (_l, p) in k.parts(s)[""].items()}
        for n, x in ps.items():
            assert (x ^ lying).volume() < 1.0, (dn, height, n)
            assert x.bounding_box()[2] > -0.01, (dn, height, n)
        assert (ps["Support"] ^ ps["Bolts"]).volume() < 1.0 and (ps["Support"] ^ ps["Clamp"]).volume() > 1.0   # welded on, bolts free
        assert sum(x.volume() > 0 for x in ps["Support"].decompose()) == 1      # one piece, nothing hangs in the air (< 0: the hollow post)


# ---------------------------------------------------------------------------------------------------- typed

@pytest.mark.parametrize("kind, text, want", [
    ("pipe_tee", "8 in x 4 in", {"dn": 200, "dn2": 100}), ("pipe_reducer", "DN 150 x 125 eccentric", {"dn": 150, "dn2": 125, "form": "flat"}),
    ("pipe_reducer", "168.3 x 88.9 concentric", {"dn": 150, "dn2": 80, "form": "even"}), ("pipe_cap", '4"', {"dn": 100}),
    ("flange", "DN 100 blind", {"dn": 100, "form": "blind"}), ("flange", "loose DN 150", {"dn": 150, "form": "loose"}),
    ("flange_joint", "DN 80 there blind", {"dn": 80, "first": "there", "second": "blind"}),
    ("pipe_clamp", "DN 200 U-bolt", {"dn": 200, "form": "u"}), ("pipe_support", "DN 100 x 1.2 m", {"dn": 100, "height": 1200}),
    ("valve_butterfly", "DN 200 gearbox lug", {"dn": 200, "drive": "gear", "form": "lug"}), ("valve_gate", '2"', {"dn": 50})])
def test_what_is_typed(kind, text, want):
    _k, s, _n = made(kind, text)
    assert {k: s[k] for k in want} == want


@pytest.mark.parametrize("kind", FITTINGS + VALVES + ("pipe_line",))
def test_light_enough(kind):
    k = get(kind)
    assert sum(len(mesh_of(p).t) for ps in k.parts(k.start).values() for _l, p in ps.values()) < 20000


def test_a_fitting_put_on_a_pipe_takes_its_size():
    for kind in FITTINGS + VALVES:
        k = get(kind)
        assert k.fit(k.start, 114.3).s["dn"] == 100, kind
        assert k.fit(k.start, 114.3 - 2 * P.Row(100).wall).s["dn"] == 100, kind
        assert nearest(100, k.field("dn").table) == 100
