"""Task 0889a, by the independent tester: the transporter's shapes measured against each other, junk choices, the app side.
Each "found by the tester" was a real fault (0889a); do not loosen them."""
from __future__ import annotations

import collections
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import manifold3d as m3                                                      # noqa: E402
import numpy as np                                                           # noqa: E402
from mathutils.kdtree import KDTree                                          # noqa: E402

import fresing_render                                                        # noqa: E402
from fresing_render.blender import vehicles as B                             # noqa: E402
from fresing_render.core import vehicles as V                                # noqa: E402
from fresing_render.core.vehicles import assembly, modular as M, spmt, spmt_frame as F      # noqa: E402

KINDS = list(F.USUAL)
MM = .003                                                                    # shared deeper than this = one stands in the other


# ---- solids of the real close-up meshes: a closed part as it is, a round open one as its hull
def _solid(v, t):
    _k, i, inv = np.unique(np.round(v * 1e5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    v, t = v[i], inv.reshape(-1)[t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]).astype(np.int64)
    a, b = np.sort(e[:, 0] * len(v) + e[:, 1]), np.sort(e[:, 1] * len(v) + e[:, 0])
    if len(np.unique(a)) == len(a) and np.array_equal(a, b):
        use = np.unique(t)
        at = np.zeros(len(v), int)
        at[use] = np.arange(len(use))
        for q in (t, t[:, ::-1]):
            s = m3.Manifold(m3.Mesh(np.array(v[use], "f4"), np.array(at[q], "u4", order="C")))
            if s.status() == m3.Error.NoError and s.volume() > 0:
                return s
    return None


def _hulls(v, t):
    up = {}

    def top(i):
        while up.setdefault(i, i) != i:
            i = up[i]
        return i
    key = [tuple(k) for k in np.round(v * 1e5).astype(np.int64).tolist()]
    for a, b, c in t.tolist():
        a, b, c = (top(key[i]) for i in (a, b, c))
        up[b] = up[c] = a
    sets = collections.defaultdict(list)
    for i in np.unique(t):
        sets[top(key[i])].append(v[i])
    return m3.Manifold.batch_boolean([m3.Manifold.hull_points(np.array(s, "f4")) for s in sets.values()], m3.OpType.Add)


HULLED = {"TYRE", "TYRE BLOCKS", "HINGE BARREL", "CYLINDER BARREL"}
_kept: dict = {}


def solids(p, split=False):
    """[(name, node, solid)] of a piece in its own coordinates (parts that are neither closed nor round are left out)."""
    k = (p.key, split)
    if k not in _kept:
        out = []
        for q in M.model_of(p, "close", split, F.BUDGET).parts:
            v, t = np.asarray(q.V, float), np.asarray(q.T)
            s = _solid(v, t) or (_hulls(v, t) if q.name in HULLED else None)
            if s is not None:
                out.append((q.name, q.node, s))
        _kept[k] = out
    return _kept[k]


def shared(a, b, names=None):
    """{(part, part): mm deep} of two lists of placed solids; deep = the thinnest side of what they share."""
    out = {}
    for n, _k, s in a:
        A = s.bounding_box()
        for n2, _k2, s2 in b:
            if names is not None and not names(n, n2):
                continue
            C = s2.bounding_box()
            if any(A[i] > C[i + 3] - MM or C[i] > A[i + 3] - MM for i in range(3)):
                continue
            for c in (s ^ s2).decompose():
                q = np.array(c.to_mesh().vert_properties)[:, :3]
                q = q - q.mean(0)
                d = np.ptp(q @ np.linalg.svd(q, full_matrices=False)[2].T, axis=0).min()
                if d > MM:
                    out[n, n2] = max(out.get((n, n2), 0), round(float(d) * 1000, 1))
    return out


def placed(p):
    W = np.asarray(p.matrix, float)
    return [(n, k, s.transform(W[:3, :4])) for n, k, s in solids(p)]


def piece(role, i, kind, at, turn=(1, 1), deg=0.0, **facts):
    m = F.SHELF.get(role, i)
    return M.Turned(m, M.values(m, {}, facts), tuple(float(c) for c in at), turn, "p", kind, spin=math.radians(deg))


def pair(kind, h, x, y, side, deg=0.0):
    return piece("pair", "pair", "pair", (x, y, h), (1, side), deg, type=kind, height=h, driven=True, arms="dark")


def bed(kind, h, n, x=0.0):
    return piece("bed", "module", f"bed{n}", (x, 0, h), type=kind, lines=n, wear="new")


def pack(kind, h, x=0.0, front=False):
    return piece("pack", "pack", "pack", (x, 0, h), (-1, -1) if front else (1, 1), type=kind, size="big", stands="end")


def low(p, *names):
    return min(s.bounding_box()[2] for n, _k, s in placed(p) if not names or n in names)


# ---- the choices
def test_random_sets_are_sound():
    for s in range(150):
        sp = V.random_spec(s, {"design": "spmt"})
        text = V.write(sp)
        assert V.problems(sp) == [] and V.read(text) == sp and V.write(V.random_spec(s, {"design": "spmt"})) == text, s


@pytest.mark.parametrize("junk", [{"modules": ["spacer"]}, {"modules": []}, {"modules": None}, {"modules": ["9"]}, {"lines": 1}, {"lines": 101}, {"lines": "4"},
                                  {"lines": float("nan")}, {"height": [1]}, {"trains": ["one"]}, {"type": None}, {"marks": 7}, {"modules": ["2", ["spacer", {"length": 99}], "2"]}])
def test_junk_in_a_saved_text_never_stops_the_layout(junk):
    """Found by the tester: a row of spacers only stops with 'slice step cannot be zero' (`_marks`, night lamps)."""
    sp = V.read(V.write({**V.new("spmt", marks=["numbers", "night"]), "lines": None, **junk}))
    V.problems(sp)
    F.FRAME.layout(sp).pieces()


@pytest.mark.parametrize("choices", [{"wheels": "straight", "crab": 30}, {"trains": "one", "beside": "apart"}, {"wheels": "straight", "radius": 30}])
def test_a_refusal_has_no_raw_name_of_a_choice(choices):
    """Found by the tester: 'Modular transporter has no choice 'crab'' says neither what crab is nor when it can be chosen."""
    with pytest.raises(ValueError) as e:
        V.new("spmt", **choices)
    assert "has no choice '" not in str(e.value)


# ---- too many lamps
@pytest.mark.parametrize("choices", [{"lines": 100, "trains": "three"}, {"lines": 50, "trains": "two", "pack_size": "small", "marks": ["night", "beacons"]}])
def test_what_fits_has_no_more_lamps_than_a_shape_takes(choices, tmp_path):
    """Found by the tester: more than 10 power packs give more than 72 lamps; `vehicles.add` stops with 'lamps in one mesh: at most 72'."""
    sp = V.new("spmt", **choices)
    lay = F.FRAME.layout(sp)
    got = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), F.BUDGET, F.FAR, str(tmp_path), False)
    assert V.problems(sp) or len(got.lamps["body"]) <= 72


# ---- on the ground
@pytest.mark.parametrize("kind", KINDS)
def test_tyres_stand_on_the_ground_and_nothing_goes_under_it(kind):
    """Found by the tester: at its lowest bed the power pack hangs 0.18 m under the ground."""
    t = spmt.TYPES[kind]
    for h in (t.low, t.mid, t.high):
        assert abs(low(pair(kind, h, 0, 0, 1, 30), "TYRE", "TYRE BLOCKS")) < .005
        assert low(pair(kind, h, 0, 0, 1)) > -.005 and low(bed(kind, h, 2)) > .2
        assert low(pack(kind, h)) > 0, h


# ---- one thing in another
@pytest.mark.parametrize("kind", KINDS)
def test_turning_wheels_do_not_meet_the_bed(kind):
    """Found by the tester: tyres and knees go into the middle girder and its flange, worst heavy with 35 mm."""
    t, bad = spmt.TYPES[kind], {}
    for h in (t.low, t.low + .085, t.mid):
        b = placed(bed(kind, h, 3, t.spacing * 1.5))
        for deg in (0, -45, 60, -60, 90, -90):
            got = shared(placed(pair(kind, h, 0, t.pair, 1, deg)), b, lambda n, _m: n not in ("TURNTABLE", "TURN MOTOR", "TURNTABLE HOSE"))      # (sit on the ring)
            for k, d in got.items():
                bad[k] = max(bad.get(k, (0,)), (d, round(h, 3), deg))
    assert bad == {}


@pytest.mark.parametrize("choices", [{"type": "wide_single", "wheels": "cross"}, {"type": "wide_single", "wheels": "crab", "crab": 45}, {"type": "light", "lines": 6, "wheels": "spot"}])
def test_pairs_of_two_coupled_trains_do_not_touch(choices):
    """Found by the tester: neighbours of two coupled trains are not compared (164 mm crosswise on wide_single); light on the spot 21 mm, `touch` says no."""
    sp = V.new("spmt", **{"lines": 2, "trains": "two", "marks": [], **choices})
    lay, bad = F.FRAME.layout(sp), {}
    if lay.clashes:
        return
    ps = [(p.at, placed(p)) for p in lay.pieces() if p.kind == "pair"]
    for i, (a, pa) in enumerate(ps):
        for b, pb in ps[i + 1:]:
            if math.dist(a, b) < 2.0:
                for k, d in shared(pa, pb).items():
                    bad[k] = max(bad.get(k, 0), d)
    assert bad == {}


@pytest.mark.parametrize("kind", ["normal", "heavy", "wide"])
def test_two_coupled_beds_do_not_stand_in_each_other(kind):
    """Found by the tester: the coupling plates and the pin go through the other bed's end wedge, rib and girder (up to 51 mm)."""
    t = spmt.TYPES[kind]
    assert shared(placed(bed(kind, t.mid, 2)), placed(bed(kind, t.mid, 2, -2 * t.spacing))) == {}


def _marks_in(choices, a, b):
    lay = F.FRAME.layout(V.new("spmt", **choices))
    ps, bad = lay.pieces(), {}
    of = lambda p: p.module.id if p.kind == "mark" else p.kind                # noqa: E731
    B2 = [placed(p) for p in ps if of(p).startswith(b)]
    for p in ps:
        if of(p) == a:
            for q in B2:
                bad.update(shared(placed(p), q))
    return bad


@pytest.mark.parametrize("a, b, more", [("flags", "pack", {"pack_at": "bed"}), ("beacons", "pack", {"pack_at": "bed"}), ("boards", "bed", {}), ("bars", "bed", {"trains": "two"})])
def test_marks_do_not_stand_in_other_things(a, b, more):
    """Found by the tester: flags and beacons stand inside a power pack on the bed (93 mm); a board's post goes 22 mm into the deck, a side bar 27 mm into the side block."""
    assert _marks_in({"lines": 4, "marks": ["flags", "beacons", "boards"], **more}, a, b) == {}


@pytest.mark.parametrize("kind", KINDS)
def test_the_axle_leans_as_far_as_the_note_says(kind):
    """Found by the tester: at ±12° the tyres go into the cylinder barrel (heavy 58 mm from about 7°, normal 21, wide 20) or the arm (5 mm)."""
    p = pair(kind, spmt.TYPES[kind].mid, 0, 0, 1)
    parts = solids(p, True)
    d = M.model_of(p, "close", True, F.BUDGET).doors["axle"]
    on = [x for x in parts if x[1].startswith(("axle", "wheel")) and x[0].startswith("TYRE")]
    rest = [x for x in parts if not x[1].startswith(("axle", "wheel"))]
    at0, bad = shared(on, rest), {}
    for s in (1, -1):
        px, py, pz = d.pivot
        lean = [(n, k, m.translate((-px, -py, -pz)).rotate((s * d.far, 0, 0)).translate((px, py, pz))) for n, k, m in on]
        bad.update({k: v for k, v in shared(lean, rest).items() if v > at0.get(k, 0) + 3})
    assert bad == {}


# ---- the numbers other tasks read
def test_size_holds_the_flags():
    """Found by the tester: with a power pack at the end the flags are left out: 1.85 m said, 2.45 m drawn."""
    lay = F.FRAME.layout(V.new("spmt", lines=4, marks=["flags"]))
    top = max(s.bounding_box()[5] for p in lay.pieces() if p.kind == "mark" for _n, _k, s in placed(p))
    assert lay.size().height >= top - .02


def test_the_eyes_and_places_of_one_and_a_half_wide():
    """Found by the tester: the half module's own edge has no eyes, though the note sends 0889d to y = ± half."""
    lay = F.FRAME.layout(V.new("spmt", type="wide", trains="one_half", lines=4))
    half = lay.free()[2]
    assert {round(e[1], 3) for e in lay.eyes()} >= {round(half, 3), round(-half, 3)}


def test_a_full_load_is_not_too_much():
    """Found by the tester: with exactly `most` on it the sentence reads 'About 60 t on each line; more than the 60 t of one line: 11 lines carry it'."""
    for k in KINDS:
        for n in (4, 10):
            lay = F.FRAME.layout(V.new("spmt", type=k, lines=n))
            assert "more than" not in lay.per_line(lay.most)[1], (k, n)


def test_no_place_on_the_grid_under_a_pack_on_the_bed():
    """Found by the tester: `grid` and `eyes` also give the places under a power pack that stands on the bed; `free` leaves them out."""
    lay = F.FRAME.layout(V.new("spmt", lines=6, pack_at="bed"))
    x0 = lay.free()[0]
    assert not [s for s in lay.grid() if s["x"] < x0]


def test_line_numbers_read_from_ahead():
    lay = F.FRAME.layout(V.new("spmt", lines=20, trains="two"))
    byx = sorted({(-q.x, q.number) for q in lay.lines})
    assert [n for _x, n in byx] == list(range(1, 21))
    for q in lay.lines:
        got = [p for p in lay.pieces() if p.kind == "mark" and p.node == q.node]
        assert "".join(str(p.v.n) for p in sorted(got, key=lambda p: p.v.off)) == str(q.number)
    seven = placed(piece("mark", "digit", "mark", (0, 0, 1.5), type="normal", n=7, off=0.0))
    if seven:                                                               # its foot stands at the reader's right: +y for who looks back
        s = min(seven, key=lambda x: x[2].bounding_box()[2])[2].bounding_box()
        assert s[1] + s[4] > 0


# ---- the app
@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield bpy.context.scene
    B.FOLDER[0] = None
    fresing_render.unregister()


def cloud(root):
    B.set_level(root, "NEAR")
    bpy.context.view_layer.update()
    dg, own, out = bpy.context.evaluated_depsgraph_get(), {o.name for o in B._own_objects(root)}, []
    for i in dg.object_instances:
        if i.object.type == "MESH" and (i.parent.name if i.is_instance else i.object.name) in own:
            v = np.empty(3 * len(i.object.data.vertices), "f4")
            i.object.data.vertices.foreach_get("co", v)
            W = np.array(i.matrix_world)
            out.append(v.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3])
    return np.concatenate(out)


def apart(a, b):
    k = KDTree(len(b))
    for i, p in enumerate(b.tolist()):
        k.insert(p, i)
    k.balance()
    return max(k.find(p)[2] for p in a[::7].tolist())


def test_in_parts_it_is_the_same_shape_and_survives_a_save(scene, tmp_path):
    a = B.add(scene, V.new("spmt", lines=4, wheels="left", radius=8), at=(3, 4, 0), heading=.7)
    b = B.add(scene, V.new("spmt", lines=4, wheels="left", radius=8), at=(3, 4, 0), heading=.7, parts=True)
    A, C = cloud(a), cloud(b)
    assert len(A) == len(C) and apart(A, C) < 1e-4 and apart(C, A) < 1e-4
    on = {o[B.PART]: o.parent.get(B.PART) for o in B._own_objects(b) if o[B.PART].startswith("pair_1_2L")}
    n = "pair_1_2L"
    assert on == {n: "body", n + ".arm": n, n + ".barrel": n, n + ".rod": n + ".arm", n + ".axle": n + ".arm", n + ".wheel_l": n + ".axle", n + ".wheel_r": n + ".axle"}
    B.change(scene, b, wheels="cross", lines=5)
    want, names, f = cloud(b), (a.name, b.name), str(tmp_path / "x.blend")
    bpy.ops.wm.save_as_mainfile(filepath=f)
    bpy.ops.wm.open_mainfile(filepath=f)
    sc = bpy.context.scene
    a, b = (bpy.data.objects[x] for x in names)
    assert B.spec(b)["lines"] == 5 and apart(cloud(b), want) < 1e-4 and apart(cloud(a), A) < 1e-4
    B.remove(sc, a), B.remove(sc, b)
    assert not B.vehicles(sc) and not B.shapes()


def test_a_long_one_can_be_put_down(scene):
    """Found by the tester: 100 lines, three trains: 'ValueError: 84 lamps in one mesh: at most 72'; its half-made shapes stay, and then every click on a
    vehicle fails too (KeyError in `of_hit`)."""
    r = B.add(bpy.context.scene, V.new("spmt", lines=100, trains="three"))
    assert len(cloud(r)) > 1e5
