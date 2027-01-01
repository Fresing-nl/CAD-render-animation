"""Task 0479 (Lifting G1): the gear's shapes from numbers – plain vertex / triangle lists, no Blender."""

import ast
import os

import numpy as np
import pytest

from fresing_render.core import lifting_shapes as SH

CORE = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "core")
NEW = ("lifting_set.py", "lifting_snap.py", "lifting_shapes.py", "lifting_hoist.py", "lifting_gear.py",
       "lifting_library.py", "lifting_hang.py")


@pytest.mark.parametrize("name", NEW)
def test_no_blender_in_the_gear_core(name):
    tree = ast.parse(open(os.path.join(CORE, name), encoding="utf-8").read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert not any(a.name.split(".")[0] in ("bpy", "mathutils", "bmesh") for a in node.names)
        if isinstance(node, ast.ImportFrom):
            assert (node.module or "").split(".")[0] not in ("bpy", "mathutils", "bmesh")
            assert "blender" not in (node.module or "")


@pytest.mark.parametrize("name", list(SH.items()))
def test_every_item_is_a_valid_closed_mesh(name):
    m = SH.items()[name]
    assert m.verts.ndim == 2 and m.verts.shape[1] == 3 and np.isfinite(m.verts).all()
    assert m.tris.ndim == 2 and m.tris.shape[1] == 3 and m.tris.dtype.kind == "i"
    assert m.tris.min() >= 0 and m.tris.max() < len(m.verts)
    assert all(len(set(t)) == 3 for t in m.tris.tolist())          # no degenerate index triples
    alone = {"beam clamp (150 mm flange)": 6000, "manual chain hoist CH-5": 12000, "lever hoist LH-3": 12000}      # (0825c)
    assert 100 <= m.triangles <= alone.get(name, 3000)              # light enough to instance by the hundred
    size = m.verts.max(0) - m.verts.min(0)
    assert size.max() < 1.5 and size.min() > 0.001                 # metres, a real item's size


def test_triangle_counts_are_stable():
    counts = {k: m.triangles for k, m in SH.items().items()}
    assert counts["chain link 10 mm"] == 352
    assert counts["bow shackle 4.75 t, safety pin"] == 1878
    assert counts["manual chain hoist CH-5"] == 10880


def test_chain_link_proportions():
    d = 0.010
    m = SH.chain_link(d)
    size = m.verts.max(0) - m.verts.min(0)
    assert size[2] == pytest.approx(3.0 * d + 2 * d, rel=0.02)     # inside 3 d + the bar both ends
    assert size[0] == pytest.approx(1.35 * d + 2 * d, rel=0.02)
    assert np.allclose(m.points["top"], [0, 0, 1.5 * d])


def test_chain_along_one_link_per_pitch_alternating():
    d = 0.010
    Ms = SH.chain_along([0, 0, 0], [0, 0, -1.0], d)
    assert len(Ms) == int(1.0 / (3 * d))
    for a, b in zip(Ms, Ms[1:]):
        assert np.linalg.norm(b[:3, 3] - a[:3, 3]) == pytest.approx(3 * d)
        assert abs(float(a[:3, 0] @ b[:3, 0])) < 1e-9                # every other turned 90°
    moved = SH.chain_along([0, 0, 0], [0, 0, -1.0], d, phase=0.01)
    assert moved[0][2, 3] == pytest.approx(Ms[0][2, 3] - 0.01)
    assert SH.chain_along([0, 0, 0], [0, 0, 0], d) == []


def test_chain_tube_carries_along():
    m = SH.chain_tube(1.0, 0.010)
    assert m.attrs["along"].shape == (len(m.verts),)
    assert m.attrs["along"].min() == 0.0 and m.attrs["along"].max() == pytest.approx(1.0)


def test_shackle_points_and_styles():
    bow = SH.shackle_of(4.75, "bow", "safety")
    d = SH.shackle_of(4.75, "d", "screw")
    assert bow.triangles != d.triangles
    assert bow.verts[:, 0].max() - bow.verts[:, 0].min() > 0.02     # the pin spans the jaw along x
    assert bow.verts[:, 2].max() > 0.05                              # the bow's crown towards +z
    M = np.eye(4)
    M[:3, 3] = [1.0, 2.0, 3.0]
    moved = bow.moved(M)
    assert np.allclose(moved.verts - bow.verts, [1.0, 2.0, 3.0])


def test_bigger_numbers_bigger_shapes():
    small, big = SH.shackle_of(2.0), SH.shackle_of(17.0)
    assert np.ptp(big.verts, 0).max() > np.ptp(small.verts, 0).max()
    assert np.ptp(SH.hoist(0.90, 20.0).verts, 0)[2] > np.ptp(SH.hoist(0.27, 0.5).verts, 0)[2]
    assert np.ptp(SH.beam_clamp(0.300, 0.02).verts, 0).max() > np.ptp(SH.beam_clamp(0.080, 0.01).verts, 0).max()


# ---------------------------------------------------------------------------------------------------------------------
# task 0544 (Lifting G2p): the shapes G1 had none for

def _odd_edges(m) -> int:
    """Edges not shared by an even number of triangles: 0 for a closed solid."""
    T = m.tris
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    _, c = np.unique(e, axis=0, return_counts=True)
    return int((c % 2).sum())


@pytest.mark.parametrize("name", list(SH.items_0544()))
def test_new_shapes_are_valid_closed_meshes(name):
    m = SH.items_0544()[name]
    assert np.isfinite(m.verts).all() and m.tris.min() >= 0 and m.tris.max() < len(m.verts)
    assert all(len(set(t)) == 3 for t in m.tris.tolist())
    a = np.linalg.norm(np.cross(m.verts[m.tris[:, 1]] - m.verts[m.tris[:, 0]],
                                m.verts[m.tris[:, 2]] - m.verts[m.tris[:, 0]]), axis=1)
    assert (a > 0).all()                                              # no normal of NaN
    if name.startswith("crane hook block"):                           # G1's eye hook has 16 open edges of its own
        assert _odd_edges(m) == _odd_edges(SH.hook(1.0, True, "eye_latch"))
    else:
        assert _odd_edges(m) == 0
    assert 200 <= m.triangles <= 20000


def test_new_shapes_triangle_counts_are_stable():
    counts = {k: m.triangles for k, m in SH.items_0544().items()}
    assert counts == {"crane hook block 20 t": 7340, "fixed point 5 t": 2188, "in-line swivel 5 t": 2544,
                      "wire rope leg 16 mm, 1 m": 3616, "round sling 2 t, 1 m": 2924,
                      "spreader beam, 2 bottom padeyes": 12900, "spreader frame, 4 bottom padeyes": 19760,
                      "welded padeye 5 t": 2280, "group: 4 legs 10 mm": 19416}


@pytest.mark.parametrize("make", [SH.crane_hook_block, SH.fixed_point, SH.swivel, SH.padeye])
def test_new_shapes_grow_with_their_wll(make):
    small, big = make(2.0), make(50.0)
    assert np.ptp(big.verts, 0).max() > np.ptp(small.verts, 0).max() * 1.2


def test_a_round_sling_grows_with_its_wll():
    small, big = (np.ptp(SH.round_sling(w, 1.0).verts, 0) for w in (1.0, 10.0))      # (its body; the length stays)
    assert (big[:2] > 1.7 * small[:2]).all()


def test_wire_leg_and_round_sling_lengths():
    w = SH.wire_leg(16.0, 1.0)
    assert w.points["top"][2] - w.points["bottom"][2] == pytest.approx(1.0, abs=1e-9)
    assert np.ptp(w.verts[:, 2]) > 1.0
    assert np.ptp(SH.wire_leg(32.0, 1.0).verts[:, 0]) > np.ptp(w.verts[:, 0])   # a thicker rope, bigger eyes
    s = SH.round_sling(2.0, 1.0)
    assert s.points["top"][2] - s.points["bottom"][2] == pytest.approx(1.0)
    assert np.ptp(s.verts[:, 1]) < np.ptp(s.verts[:, 0])              # pressed flat: thinner than wide


def test_spreader_beam_or_frame_by_its_padeyes():
    beam = SH.spreader([[-0.8, 0.0], [0.8, 0.0]], 10.0)
    frame = SH.spreader([[-1.0, -0.6], [1.0, -0.6], [1.0, 0.6], [-1.0, 0.6]], 10.0)
    assert np.ptp(frame.verts[:, 1]) > 1.2 > np.ptp(beam.verts[:, 1])
    assert np.ptp(beam.verts[:, 0]) > 1.6
    four = SH.spreader([[x, 0.0] for x in (-0.8, -0.3, 0.3, 0.8)], 10.0)
    assert four.triangles > beam.triangles                            # two more padeyes underneath
    big = SH.spreader([[-0.8, 0.0], [0.8, 0.0]], 10.0, padeye_t=40.0)
    assert np.ptp(big.verts[:, 2]) > np.ptp(beam.verts[:, 2])


def test_padeye_hole_and_hook_block_proportions():
    p = SH.padeye(5.0)
    assert p.points["eye"][2] > 0 and p.verts[:, 2].min() == pytest.approx(0.0, abs=1e-9)
    hb = SH.crane_hook_block(20.0)
    hook_h = SH.hook(0.028 * 20.0 ** 0.4).verts[:, 2].max() - SH.hook(0.028 * 20.0 ** 0.4).verts[:, 2].min()
    block_h = hb.verts[:, 2].max() - 3.25 * 0.028 * 20.0 ** 0.4
    assert 0.6 < hook_h / block_h < 1.6                               # study 0503: the hook no longer small beside it
    fx = SH.fixed_point(5.0)
    assert fx.points["eye"][2] < 0                                    # the padeye hangs under the beam


def test_group_set_legs():
    assert SH.group_set(4).triangles > SH.group_set(2).triangles > SH.group_set(1).triangles
    assert np.ptp(SH.group_set(4).verts[:, 0]) > np.ptp(SH.group_set(1).verts[:, 0]) * 2   # legs spread


def test_hand_chain_is_thick_enough_to_read():
    h = SH.hand_chain(0.30, 0.010, 0.11)
    assert np.ptp(h.verts[:, 0]) == pytest.approx(0.11 + 3.35 * 0.010, abs=0.01)
    assert np.ptp(h.verts[:, 2]) > 0.30


# ---------------------------------------------------------------------------------------------------------------------
# task 0603 (slings round a part, W2): slings that look like slings. The paths are written out by hand
# (tests/sling_paths.py, the dict form of tasks/0602/WRAP-PATH.md): nothing here needs core/lifting_wrap.

import math                                                       # noqa: E402

import sling_paths as SP                                          # noqa: E402

from fresing_render.core import lifting_gear                      # noqa: E402

R_PIPE = 0.305
BOX = (0.40, 0.30, 0.012)                 # a box beam's width, height and corner radius (m)
TOP = (0.0, 2.2)                          # the hook, in the section's plane
# The tolerances, named (m):
TOL_IN_NEAR = 0.0015      # how far a "near" sling may reach into the part: its vertices lie on it, a facet's chord
#                           between two of them (a bend of at most 9° a step) cuts at most this far in
TOL_IN_FAR = 0.008        # the same for "far" (22° a step): it is only drawn small
TOL_FLOAT = 0.0005        # how far the bearing face may stay off the part where it bears


def _path(kind, hitch, wll=2.0, length=3.0, sec=None, wraps=1, **kw):
    sec = SP.section_round(R_PIPE) if sec is None else sec
    return SP.wrap(sec, SP.sling(kind, wll, length), hitch, TOP, wraps=wraps, **kw)


CASES = {
    "round basket": lambda: _path("round_sling", "basket", 3.0),
    "round choke": lambda: _path("round_sling", "choke", 2.0),
    "round basket x2": lambda: _path("round_sling", "basket", 3.0, wraps=2),
    "round choke x2": lambda: _path("round_sling", "choke", 2.0, wraps=2),
    "round choke leaning": lambda: _path("round_sling", "choke", 2.0, hook_off=0.9),
    "web basket": lambda: _path("web_sling", "basket", 2.0),
    "web choke": lambda: _path("web_sling", "choke", 2.0),
    "web choke box": lambda: _path("web_sling", "choke", 2.0, sec=SP.section_box(*BOX)),
    "web basket box wide": lambda: _path("web_sling", "basket", 4.0, sec=SP.section_box(*BOX)),
    "chain choke": lambda: SP.wrap(SP.section_round(0.162), SP.sling("chain", 3.15, 2.0), "choke", (0.0, 1.6)),
    "chain basket": lambda: SP.wrap(SP.section_round(0.162), SP.sling("chain", 3.15, 2.0), "basket", (0.0, 1.6)),
}


def _closed(m) -> bool:
    """Every edge is used by exactly two triangles, once each way: a closed shell with its faces turned one way."""
    T = m.tris
    e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    one = e[:, 0] * (len(m.verts) + 1) + e[:, 1]
    back = e[:, 1] * (len(m.verts) + 1) + e[:, 0]
    return len(np.unique(one)) == len(one) and np.array_equal(np.sort(one), np.sort(back))


def _volume(m) -> float:
    a, b, c = (m.verts[m.tris[:, k]] for k in range(3))
    return float((a * np.cross(b, c)).sum() / 6.0)


def _piece(m, piece):
    return np.isclose(m.attrs[SH.SLING_WIDTH][:, 2], piece)


def _centreline(m, mask):
    """The middle line of the strand the masked vertices belong to: each ring's middle, in the order of the way
    along (``fr_sling``'s second number)."""
    s = np.round(m.attrs[SH.SLING_ATTR][mask, 1], 6)
    V = m.verts[mask]
    keys, inv = np.unique(s, return_inverse=True)
    out = np.zeros((len(keys), 3))
    np.add.at(out, inv, V)
    return out / np.bincount(inv)[:, None], keys


def _pierces(loop, line) -> int:
    """How often a polyline goes through the disc a closed loop spans (a fan from the loop's middle)."""
    c = loop.mean(axis=0)
    a, b = loop, np.roll(loop, -1, axis=0)
    n = 0
    for p, q in zip(line[:-1], line[1:]):
        d = q - p
        e1, e2 = a - c, b - c
        h = np.cross(d, e2)
        det = (e1 * h).sum(1)
        ok = np.abs(det) > 1e-14
        f = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s_ = p - c
        u = f * (s_ * h).sum(1)
        qv = np.cross(s_, e1)
        v = f * (qv @ d)
        t = f * (qv * e2).sum(1)
        n += int((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t < 1)).sum())
    return n


def _cut(m, origin, normal, keep=None):
    """The mesh cut by a plane: one array of points per closed outline (triangles that share an edge)."""
    origin, normal = np.asarray(origin, float), np.asarray(normal, float)
    h = (m.verts - origin) @ normal
    T = m.tris
    hs = h[T]
    cross = (hs.min(1) < 0) & (hs.max(1) >= 0)
    if keep is not None:
        cross &= keep(m.verts[T].mean(1))
    idx = np.flatnonzero(cross)
    parent = {int(i): int(i) for i in idx}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    edge = {}
    pts = {int(i): [] for i in idx}
    for i in idx:
        t = T[i]
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if (h[a] < 0) != (h[b] < 0):
                f = h[a] / (h[a] - h[b])
                pts[int(i)].append(m.verts[a] + (m.verts[b] - m.verts[a]) * f)
                k = (min(a, b), max(a, b))
                if k in edge:
                    parent[find(int(i))] = find(edge[k])
                else:
                    edge[k] = int(i)
    groups = {}
    for i in idx:
        groups.setdefault(find(int(i)), []).extend(pts[int(i)])
    return [np.array(g) for g in groups.values() if len(g) >= 3]


def _radial(V, axis=0):
    keep = [k for k in range(3) if k != axis]
    return np.linalg.norm(V[:, keep], axis=1)


def _box_distance(V, box=BOX):
    """Signed distance of points to the box beam's surface (its axis along x): below 0 = inside."""
    w, h, r = box
    q = np.abs(V[:, 1:3]) - np.array([w / 2 - r, h / 2 - r])
    return np.linalg.norm(np.maximum(q, 0.0), axis=1) + np.minimum(q.max(axis=1), 0.0) - r


@pytest.mark.parametrize("detail", ["near", "far"])
@pytest.mark.parametrize("case", list(CASES))
def test_a_sling_round_a_part_is_closed_shells_with_the_looks_data(case, detail):
    out = SH.sling_round_part(CASES[case](), detail=detail)
    assert set(out) == {"textile", "steel", "fittings", "pads"}
    chain = case.startswith("chain")
    assert (out["textile"] is None) == chain and (out["steel"] is None) != chain
    assert (out["fittings"] is not None) == (case == "chain choke")        # the choke hook, a mesh of its own
    for key, m in out.items():
        if m is None:
            continue
        assert np.isfinite(m.verts).all() and m.tris.min() >= 0 and m.tris.max() < len(m.verts), key
        assert _closed(m) and _volume(m) > 0, (case, key)                   # closed, its faces turned outward
        if key in ("textile", "pads"):
            nrm, a, wd = m.attrs["normal"], m.attrs[SH.SLING_ATTR], m.attrs[SH.SLING_WIDTH]
            assert len(nrm) == len(a) == len(wd) == len(m.verts)
            assert np.allclose(np.linalg.norm(nrm, axis=1), 1.0, atol=1e-6)
            assert set(np.unique(a[:, 2])) <= {1.0, 2.0, 3.0, 4.0, 5.0}     # zone + 1: never 0 (0 = "no data")
            assert (wd[:, 0] > 0).all() and (np.abs(a[:, 0]) <= wd[:, 0] / 2 + 1e-9).all()   # u: within the width


def test_triangle_counts_per_detail_level():
    near = {k: SH.sling_round_part(CASES[k](), detail="near") for k in CASES}
    far = {k: SH.sling_round_part(CASES[k](), detail="far") for k in CASES}
    count = lambda o: sum(m.triangles for m in o.values() if m is not None)          # noqa: E731
    for k in CASES:
        n, f = count(near[k]), count(far[k])
        if k.startswith("chain"):
            assert n <= 36000 and f <= 1200, (k, n, f)      # every link drawn near; far: one thin tube (+ the hook)
        else:
            assert n <= 12000 and f <= 2000, (k, n, f)
        assert f * 3 <= n, (k, n, f)
    # a set of 40 textile slings stays light: under 80,000 triangles drawn far, under 400,000 with all of them near
    textile = [k for k in CASES if not k.startswith("chain")]
    per_far = max(count(far[k]) for k in textile)
    per_near = max(count(near[k]) for k in textile)
    assert 40 * per_far <= 80000 and 40 * per_near <= 400000


def test_colours_by_wll_follow_the_gear_table():
    names = [name for _, name in lifting_gear.ROUND_COLOURS]
    assert set(names) == set(SH.SLING_COLOURS)                   # one drawn colour per name of EN 1492's code
    cols = {n: np.array(SH.sling_colour({"colour": n})) for n in names}
    assert len({tuple(c) for c in cols.values()}) == len(names)
    r, g, b = (lambda n: cols[n][0]), (lambda n: cols[n][1]), (lambda n: cols[n][2])
    assert b("violet") > r("violet") > g("violet")
    assert g("green") > 3 * max(r("green"), b("green"))
    assert r("yellow") > g("yellow") > 10 * b("yellow") and g("yellow") > 0.5 * r("yellow")
    assert np.ptp(cols["grey"]) < 0.02
    assert r("red") > 10 * max(g("red"), b("red"))
    assert r("brown") > g("brown") > b("brown") and r("brown") < 0.3
    assert b("blue") > 3 * max(r("blue"), g("blue"))
    assert r("orange") > 3 * g("orange") > 10 * b("orange")
    for wll, name in lifting_gear.ROUND_COLOURS:                  # the path's colour name is the one for its WLL
        assert SP.sling("round_sling", wll, 2.0)["colour"] == name
    assert SH.sling_colour({"colour": "pink"}) == SH.sling_colour({})          # unknown: a plain light sling


def test_web_slings_carry_a_tracer_stripe_per_tonne_and_round_slings_none():
    assert [SH.sling_stripes({"kind": "web_sling", "wll": t * 1000.0}) for t in (0.5, 1, 2, 3, 8, 10, 12)] == \
        [1, 1, 2, 3, 8, 10, 0]
    assert SH.sling_stripes({"kind": "round_sling", "wll": 3000.0}) == 0
    web = SH.sling_round_part(CASES["web basket"]())["textile"]
    body = _piece(web, SH.PIECE_BODY) | _piece(web, SH.PIECE_EYE)
    assert set(np.unique(web.attrs[SH.SLING_WIDTH][body, 1])) == {2.0}         # 2 t: two stripes, eyes too
    rnd = SH.sling_round_part(CASES["round basket"]())["textile"]
    assert not rnd.attrs[SH.SLING_WIDTH][:, 1].any()


def test_sizes_grow_with_the_wll():
    last = None
    for t in (1, 2, 3, 4, 5, 6, 8, 10):
        z = SH.sling_sizes("round_sling", t)
        assert z["strands"] == 2 and math.isclose(z["lay_width"], 2 * z["strand_width"])
        assert 0.03 < z["strand_width"] < 0.13 and 0.004 < z["thickness"] < 0.02 and z["diameter"] < z["strand_width"]
        if last:
            assert z["strand_width"] > last["strand_width"] and z["thickness"] > last["thickness"]
        last = z
        wz = SH.sling_sizes("web_sling", t)
        assert math.isclose(wz["strand_width"], 0.030 * t) and wz["strands"] == 1        # 30 mm of width a tonne


def test_an_endless_round_sling_is_one_loop_seen_as_two_strands():
    d = CASES["round basket"]()
    m = SH.sling_round_part(d)["textile"]
    sw, th = d["strand_width"], d["thickness"]
    strand = ~_piece(m, SH.PIECE_LABEL)
    # under the pipe: two flattened strands side by side, each as wide and thick as the sling's sizes say
    under = _cut(m, (0, 0, 0), (0, 1, 0), keep=lambda c: c[:, 2] < 0)
    assert len(under) == 2
    xs = sorted(float(g[:, 0].mean()) for g in under)
    assert xs[0] < 0 < xs[1] and math.isclose(xs[1] - xs[0], 1.02 * sw, rel_tol=0.03)
    for g in under:
        assert math.isclose(np.ptp(g[:, 0]), sw, rel_tol=0.05)             # flat on the part: its loaded width
        assert math.isclose(np.ptp(g[:, 2]), th, rel_tol=0.08)             # … and thickness
    assert xs[1] - xs[0] >= sw                                             # side by side, not through each other
    # half-way up: four strands (two legs of two), each rounded up again – nearly as thick as wide
    up = _cut(m, (0, 0, 1.2), (0, 0, 1), keep=lambda c: np.ones(len(c), bool))
    up = [g for g in up if len(g) > 8]
    assert len(up) >= 4
    free = [g for g in up if np.ptp(g[:, 0]) < 0.9 * sw]
    assert len(free) == 4
    for g in free:
        ext = np.sort(np.linalg.eigvalsh(np.cov((g - g.mean(0)).T)))[1:]
        assert 0.5 < math.sqrt(ext[0] / ext[1]) <= 1.0                     # round-ish: not the flat it is on the part
    # one endless loop: its middle line is closed and about twice the path's length (round the loop once = down and up)
    line, _ = _centreline(m, strand)
    L = float(np.linalg.norm(np.diff(np.vstack([line, line[:1]]), axis=0), axis=1).sum())
    P = np.array(d["points"])
    path = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
    assert math.isclose(L, 2 * path, rel_tol=0.04)
    assert float(np.linalg.norm(line[0] - line[-1])) < 0.05                # the loop closes


def test_a_double_wrap_lays_its_turns_side_by_side():
    d = CASES["round basket x2"]()
    m = SH.sling_round_part(d)["textile"]
    sw = d["strand_width"]
    under = _cut(m, (0, 0, 0), (0, 1, 0), keep=lambda c: c[:, 2] < 0)
    xs = sorted(float(g[:, 0].mean()) for g in under)
    assert len(xs) == 4                                                    # two turns of two strands
    assert all(b - a >= sw * 0.98 for a, b in zip(xs, xs[1:]))             # none on top of another


def test_a_round_sling_choke_passes_through_its_own_eye():
    d = CASES["round choke"]()
    m = SH.sling_round_part(d)["textile"]
    eye, _ = _centreline(m, _piece(m, SH.PIECE_CHOKE_EYE))
    rest, _ = _centreline(m, _piece(m, SH.PIECE_BODY))
    assert len(eye) > 10
    C = np.array(d["choke"]["point"])
    assert np.linalg.norm(eye - C, axis=1).min() < 0.12                    # the eye is at the choke point
    assert _pierces(eye, rest) == 2                                        # both strands of the standing part: up, down
    # the bight closes round them as a rounded teardrop: never a sharp fold (the tightest bend ≥ the strand's size)
    keep = np.r_[True, np.linalg.norm(np.diff(eye, axis=0), axis=1) > 1e-4]
    e = eye[keep]
    a, b, c = e[:-2], e[1:-1], e[2:]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    radius = np.linalg.norm(b - a, axis=1) * np.linalg.norm(c - b, axis=1) * np.linalg.norm(c - a, axis=1) / \
        np.maximum(4 * area, 1e-12)
    assert radius.min() >= 0.5 * d["diameter"]
    # a basket has no such eye
    b = SH.sling_round_part(CASES["round basket"]())["textile"]
    assert not _piece(b, SH.PIECE_CHOKE_EYE).any()


def test_a_web_sling_choke_is_the_band_through_its_own_sewn_eye():
    for case in ("web choke", "web choke box"):
        d = CASES[case]()
        m = SH.sling_round_part(d)["textile"]
        eye, _ = _centreline(m, _piece(m, SH.PIECE_CHOKE_EYE))
        band, s = _centreline(m, _piece(m, SH.PIECE_BODY))
        band = band[s > s.min() + 0.08]                    # not the sewn overlap the eye itself starts from
        assert _pierces(eye, band) == 1, case              # the one band, once
        zones = set(np.unique(m.attrs[SH.SLING_ATTR][:, 2]) - 1)
        assert {SH.ZONE_BODY, SH.ZONE_SLEEVE, SH.ZONE_STITCH, SH.ZONE_LABEL} <= zones
        assert _piece(m, SH.PIECE_EYE).any()               # and the eye at the top, over the hook


def test_a_chain_choke_has_its_hook_back_on_the_chain():
    d = CASES["chain choke"]()
    out = SH.sling_round_part(d)
    hook, links = out["fittings"], out["steel"]
    C = np.array(d["choke"]["point"])
    dia = d["diameter"]
    lo, hi = hook.verts.min(0), hook.verts.max(0)
    assert np.linalg.norm((lo + hi) / 2 - C) < 12 * dia               # at the choke point
    inside = ((links.verts > lo) & (links.verts < hi)).all(axis=1)
    assert inside.sum() > 50                                          # the standing chain runs through its bowl
    assert SH.sling_round_part(CASES["chain basket"]())["fittings"] is None


@pytest.mark.parametrize("detail,tol", [("near", TOL_IN_NEAR), ("far", TOL_IN_FAR)])
@pytest.mark.parametrize("case", ["round basket", "round choke", "round basket x2", "web basket", "web choke"])
def test_a_sling_neither_cuts_into_a_pipe_nor_floats_off_it(case, detail, tol):
    d = CASES[case]()
    m = SH.sling_round_part(d, detail=detail)["textile"]
    rad = _radial(m.verts)
    assert rad.min() >= R_PIPE - TOL_FLOAT                            # no vertex inside the pipe
    # a facet between two vertices may cut in by its chord's sag: under the named tolerance
    a, b, c = (m.verts[m.tris[:, k]] for k in range(3))
    for mid in ((a + b) / 2, (b + c) / 2, (c + a) / 2, (a + b + c) / 3):
        assert _radial(mid).min() >= R_PIPE - tol, (case, detail)
    # where it bears (under the pipe) its inner face lies on the pipe: nothing floats
    body = _piece(m, SH.PIECE_BODY)
    s = np.round(m.attrs[SH.SLING_ATTR][:, 1], 6)
    rings = 0
    for key in np.unique(s[body]):
        ring = body & (s == key)
        if m.verts[ring][:, 2].mean() < -0.1:
            rings += 1
            assert rad[ring].min() <= R_PIPE + TOL_FLOAT, (case, detail)
    assert rings > 3


def test_a_band_bends_round_a_corner_at_the_corner_radius_plus_its_thickness():
    d = CASES["web basket box wide"]()
    T = d["thickness"]
    m = SH.sling_round_part(d)["textile"]
    dist = _box_distance(m.verts)
    assert dist.min() >= -TOL_FLOAT                                   # nothing inside the beam
    a, b, c = (m.verts[m.tris[:, k]] for k in range(3))
    assert _box_distance((a + b + c) / 3).min() >= -TOL_IN_NEAR
    body = _piece(m, SH.PIECE_BODY) & (m.verts[:, 2] < 0.0)
    assert dist[body].max() <= T + 0.5 * TOL_IN_NEAR + 1e-9           # its outer face: one thickness off the beam
    # round the two lower corners its middle line runs at the corner's radius + half its thickness
    line, _ = _centreline(m, body)
    w, h, r = BOX
    for sy in (-1.0, 1.0):
        c0 = np.array([sy * (w / 2 - r), -(h / 2 - r)])
        q = line[:, 1:3] - c0
        at = (q[:, 0] * sy > 1e-4) & (q[:, 1] < -1e-4)                # the quarter that is the corner
        assert at.sum() >= 3
        assert np.allclose(np.linalg.norm(q[at], axis=1), r + T / 2, atol=TOL_FLOAT)


def test_a_web_band_lies_flat_on_the_part_and_twists_only_in_the_free_run():
    d = CASES["web basket box wide"]()
    seat = SH.hook_seat(0.1)
    seat.update(up=(0.0, 0.0, 1.0), axis=(0.0, 1.0, 0.0))             # the hook's bar runs across the beam
    m = SH.sling_round_part(d, seats=[seat, seat])["textile"]
    body = _piece(m, SH.PIECE_BODY)
    s = np.round(m.attrs[SH.SLING_ATTR][:, 1], 6)
    P, N, on = np.array(d["points"]), np.array(d["normal"]), np.array(d["on_part"])
    flat = 0
    turned = []
    for key in np.unique(s[body]):
        ring = m.verts[body & (s == key)]
        if len(ring) < 6:
            continue
        mid = ring.mean(0)
        w_, v_ = np.linalg.eigh(np.cov((ring - mid).T))
        thin, wide = v_[:, 1], v_[:, 2]                               # the band's thickness and width directions
        #                                                               (a ring is flat: v_[:, 0] is along the band)
        i = int(np.argmin(np.linalg.norm(P - mid, axis=1)))
        if on[i] and np.linalg.norm(P[i] - mid) < 0.004:
            assert abs(float(thin @ N[i])) > 0.995                    # its flat faces the part: the part's normal
            assert abs(float(wide @ [1.0, 0.0, 0.0])) > 0.995         # across = along the beam: no twist on the part
            flat += 1
        elif mid[2] > 0.5:
            turned.append(abs(float(wide @ [1.0, 0.0, 0.0])))
    assert flat > 20
    # up the legs the band has turned to its eye, which lies flat on the hook's bar
    assert min(turned) < 0.2 and max(turned) > 0.9
    # with the bar along the beam there is nothing to turn: the band runs up as it lies
    m2 = SH.sling_round_part(d)["textile"]
    b2 = _piece(m2, SH.PIECE_BODY)
    s2 = np.round(m2.attrs[SH.SLING_ATTR][:, 1], 6)
    for key in np.unique(s2[b2]):
        ring = m2.verts[b2 & (s2 == key)]
        if len(ring) >= 6 and ring[:, 2].mean() > 0.5:
            v_ = np.linalg.eigh(np.cov((ring - ring.mean(0)).T))[1]
            assert abs(float(v_[:, 2] @ [1.0, 0.0, 0.0])) > 0.99


def test_sewn_eyes_have_their_length_a_sleeve_and_a_fold_when_wide():
    for case, folded in (("web basket", False), ("web basket box wide", True)):
        d = CASES[case]()
        W = d["strand_width"]
        assert (W > 0.075) == folded
        m = SH.sling_round_part(d)["textile"]
        eye = _piece(m, SH.PIECE_EYE)
        top = np.array(d["tops"][0]["point"])
        reach = np.linalg.norm(m.verts[eye] - top, axis=1).max()
        assert 0.9 * SH.web_eye_length(W) < reach < 1.15 * SH.web_eye_length(W) + 0.04
        sleeve = eye & np.isclose(m.attrs[SH.SLING_ATTR][:, 2], SH.ZONE_SLEEVE + 1)
        assert sleeve.any()
        # at the bar the eye is the band's width, or half of it when the band is wider than 75 mm
        across = np.ptp(m.verts[sleeve][:, 1])                        # the bar runs across the beam (y)
        assert across < (0.62 * W if folded else 1.12 * W) * 2 + 0.03  # two eyes side by side on the bar
    assert SH.web_eye_length(0.05) == 0.25 and math.isclose(SH.web_eye_length(0.12), 0.36)
    assert math.isclose(SH.web_eye_length(0.24), 0.6)


def test_a_leaning_choke_lies_askew_towards_the_hook():
    straight, lean = CASES["round choke"](), CASES["round choke leaning"]()
    assert abs(lean["choke"]["lean"]) > 15 and abs(straight["choke"]["lean"]) < 0.1
    ms = SH.sling_round_part(straight)["textile"]
    ml = SH.sling_round_part(lean)["textile"]
    xs = float(ms.verts[_piece(ms, SH.PIECE_CHOKE_EYE)][:, 0].mean())
    xl = float(ml.verts[_piece(ml, SH.PIECE_CHOKE_EYE)][:, 0].mean())
    assert abs(xs) < 0.01
    tilt = min(SH.LEAN_MAX, SH.LEAN_SHARE * abs(lean["choke"]["lean"]))
    want = 2 * R_PIPE * math.tan(math.radians(tilt))                  # the far side keeps its place (friction)
    assert 0.6 * want < xl < 1.3 * want + 0.05
    low = ml.verts[ml.verts[:, 2] < -R_PIPE + 0.01]
    assert abs(float(low[:, 0].mean())) < 0.02
    assert _radial(ml.verts).min() >= R_PIPE - TOL_FLOAT              # still on the pipe, not in it


def test_edge_pads_lie_under_the_sling_at_padded_corners_only():
    w, h, r = BOX
    corners = [((sy * (w / 2 - r), -(h / 2 - r)), r) for sy in (-1.0, 1.0)]
    d = _path("web_sling", "basket", 3.0, sec=SP.section_box(*BOX), padded=corners)
    out = SH.sling_round_part(d)
    pads, band = out["pads"], out["textile"]
    assert pads is not None and _closed(pads) and (_piece(pads, SH.PIECE_PAD)).all()
    assert _box_distance(pads.verts).min() >= -TOL_FLOAT
    assert _box_distance(pads.verts).max() <= SH.PAD_THICK + 0.002
    body = _piece(band, SH.PIECE_BODY) & (band.verts[:, 2] < -h / 2 + 0.02)
    near_corner = body & (np.abs(band.verts[:, 1]) > w / 2 - r)
    assert _box_distance(band.verts[near_corner]).min() >= SH.PAD_THICK - TOL_FLOAT     # lifted onto its pad
    assert SH.sling_round_part(CASES["web basket box wide"]())["pads"] is None


def test_two_loops_in_one_hook_sit_side_by_side():
    d = CASES["round basket"]()
    seat = SH.hook_seat(0.085)
    seat.update(up=(0.0, 0.0, 1.0), axis=(0.0, 1.0, 0.0))             # the bowl's bar across the pipe
    m = SH.sling_round_part(d, seats=[seat, seat])["textile"]
    top = m.verts[m.verts[:, 2] > 2.2 - 0.01]
    assert len(top) > 20
    assert np.ptp(top[:, 1]) > 1.6 * d["strand_width"]                # two bights beside each other on the bar
    one = _cut(m, (0, 0, 2.2 - 0.03), (0, 0, 1), keep=lambda c: np.ones(len(c), bool))
    assert len([g for g in one if len(g) > 8]) == 4                   # four strand ends come up to the bar, apart


def test_the_shapes_do_not_depend_on_where_the_load_is():
    d = CASES["round choke"]()
    Rm = np.array(SH.rot((0.3, 1.0, 0.2), 0.7))[:3, :3]
    tv = np.array([12.0, -3.0, 5.0])
    e = dict(d)
    mv = lambda p: (np.asarray(p, float) @ Rm.T + tv).tolist()          # noqa: E731
    tn = lambda p: (np.asarray(p, float) @ Rm.T).tolist()               # noqa: E731
    e.update(points=mv(d["points"]), normal=tn(d["normal"]), side=tn(d["side"]),
             tops=[dict(t, point=mv(t["point"]), point_rest=mv(t["point_rest"])) for t in d["tops"]],
             choke=dict(d["choke"], point=mv(d["choke"]["point"])),
             plane={k: (mv(v) if k == "origin" else tn(v)) for k, v in d["plane"].items()})
    a = SH.sling_round_part(d)["textile"]
    b = SH.sling_round_part(e)["textile"]
    assert a.tris.shape == b.tris.shape
    assert np.allclose(a.verts @ Rm.T + tv, b.verts, atol=2e-6)


def test_a_path_that_never_touches_the_part_is_refused():
    d = CASES["round basket"]()
    d["on_part"] = [False] * len(d["on_part"])
    with pytest.raises(ValueError):
        SH.sling_round_part(d)


# ---- a part drawn in facets (a mesh is never round) ----------------------------------------------------------------

def _outer_face(m, th):
    """(positions in the section's plane, normal's angle there) of the textile's vertices on the bearing side's outer
    face, body only – the face a camera sees on the part."""
    A, Wd = m.attrs[SH.SLING_ATTR], m.attrs[SH.SLING_WIDTH]
    body = np.isclose(A[:, 2], SH.ZONE_BODY + 1) & np.isclose(Wd[:, 2], SH.PIECE_BODY)
    q = m.verts[:, 1:3]                                         # the section's plane: 2D x = +y, 2D y = +z
    n = m.attrs["normal"][:, 1:3]
    flat = np.abs(m.attrs["normal"][:, 0]) < 0.02                # a flat face of the stadium, not its round edge
    out = (n * q).sum(axis=1) > 0.5 * np.linalg.norm(q, axis=1)   # (a flat's normal is up to 30° off the radius)
    return q, np.degrees(np.arctan2(n[:, 1], n[:, 0])), body & flat & out


@pytest.mark.parametrize("kind", ["round_sling", "web_sling"])
def test_on_a_pipe_drawn_in_facets_the_sling_turns_smoothly(kind):
    """A Ø610 pipe as a mesh has it (48 flats, the normal jumps 7.5° at every edge): the sling lies on the flats, but
    its face turns round the pipe as the pipe's own shading does – within 0.2° of the true round direction at every
    vertex (the flats' own normals are 3.75° off at their ends)."""
    d = _path(kind, "basket", 2.0, sec=SP.section_facets(R_PIPE, 48))
    m = SH.sling_round_part(d)["textile"]
    assert _closed(m)
    q, ang, sel = _outer_face(m, d["thickness"])
    phi = np.degrees(np.arctan2(q[:, 1], q[:, 0]))
    under = sel & (q[:, 1] < -0.5 * R_PIPE) & (np.linalg.norm(q, axis=1) < R_PIPE + d["thickness"] + 0.002)
    assert under.sum() > 40
    off = np.abs((ang[under] - phi[under] + 180.0) % 360.0 - 180.0)
    assert off.max() < 0.2, off.max()
    # and it still lies on the flats: nothing inside the 48-flat outline
    inner = R_PIPE * math.cos(math.pi / 48)
    assert np.linalg.norm(m.verts[:, 1:3], axis=1).min() > inner - TOL_IN_NEAR


def test_a_hexagon_bar_keeps_its_flats():
    """A 60° edge is a real edge: the band's face keeps each flat's own normal up to the edge."""
    d = _path("web_sling", "basket", 2.0, sec=SP.section_facets(0.12, 6))
    m = SH.sling_round_part(d)["textile"]
    assert _closed(m)
    q, ang, sel = _outer_face(m, d["thickness"])
    under = sel & (q[:, 1] < 0.0) & (np.linalg.norm(q, axis=1) < 0.12 + d["thickness"] + 0.002)
    flats = np.arange(6) * 60.0 + 30.0
    off = np.abs((ang[under][:, None] - flats[None, :] + 180.0) % 360.0 - 180.0).min(axis=1)
    assert under.sum() > 12 and (off < 0.1).mean() > 0.5, (under.sum(), (off < 0.1).mean())
    assert ((off < 0.1) | (np.abs(off - 30.0) < 0.1)).all()      # a flat's own normal, or the one between at an edge


def _slab(w=0.40, h=0.30, r=0.03, steps=3):
    """A slab with its corners rounded in ``steps`` flats each (30° a step), as a mesh has it."""
    P, Nn = [], []
    for k, (cx, cy) in enumerate(((w / 2 - r, h / 2 - r), (-w / 2 + r, h / 2 - r), (-w / 2 + r, -h / 2 + r),
                                  (w / 2 - r, -h / 2 + r))):
        for j in range(steps + 1):
            a = k * math.pi / 2 + j * (math.pi / 2) / steps
            half = (math.pi / 2) / steps / 2
            lo = a - half if j > 0 else a                           # the flat before this vertex
            hi = a + half if j < steps else a                       # the flat after it
            for b in (lo, 0.5 * (lo + hi), hi):
                P.append((cx + r * math.cos(a), cy + r * math.sin(a)))
                Nn.append((math.cos(b), math.sin(b)))
    return np.array(P), np.array(Nn)


def test_a_flat_face_beside_a_rounding_drawn_in_facets_stays_flat():
    """The rounding's small flats turn smoothly, but the turn is spread over half the SHORTER flat only: the slab's
    wide flat face keeps its own normal from 8 mm off its ends."""
    d = _path("web_sling", "basket", 2.0, sec=_slab())
    m = SH.sling_round_part(d)["textile"]
    assert _closed(m)
    q, ang, sel = _outer_face(m, d["thickness"])
    bottom = sel & (q[:, 1] < -0.15) & (np.abs(q[:, 0]) < 0.17 - 0.005)
    assert bottom.sum() >= 4                                         # there are vertices on the flat, away from its ends
    assert np.abs((ang[bottom] + 90.0 + 180.0) % 360.0 - 180.0).max() < 0.05
    edge = sel & (q[:, 1] < -0.15) & (np.abs(q[:, 0]) > 0.17 + 0.002)    # on the rounding: turning
    assert edge.any() and np.abs((ang[edge] + 90.0 + 180.0) % 360.0 - 180.0).max() > 5.0


# ---------------------------------------------------------------------------------------------------------------------
# what the independent tester's findings added (its own 800 checks: test_lifting_shapes_independent_0603.py)

def _in_plane(d, X):
    pl = d["plane"]
    v = np.asarray(X, float) - np.array(pl["origin"])
    return np.stack([v @ np.array(pl["e1"]), v @ np.array(pl["e2"])], axis=-1)


def _depth_in(poly, q):
    """How far the 2D points lie inside a convex polygon (ccw; m, positive = inside)."""
    e = np.roll(poly, -1, axis=0) - poly
    n = np.stack([e[:, 1], -e[:, 0]], axis=1) / np.linalg.norm(e, axis=1)[:, None]
    return -((q[:, None, :] - poly[None]) * n[None]).sum(axis=2).max(axis=1)


@pytest.mark.parametrize("kind", ("web_sling", "round_sling"))
def test_with_the_parts_own_outline_nothing_is_drawn_in_its_hidden_side(kind):
    """A choke on a hexagon bar leaves it on two edges; the edges and flats between them the sling never touches.
    With the bar's own section handed over (``outline=``) no vertex, edge or face middle lies in the bar (1.2 mm:
    the tolerance of the tester's checks, a little over the near level's sag of 0.8 mm)."""
    r = 0.07
    d = _path(kind, "choke", 2.0, sec=SP.section_facets(r, 6))
    pl = d["plane"]
    ang = np.arange(6) * math.pi / 3
    hexa = np.stack([r * np.cos(ang), r * np.sin(ang)], axis=1)
    outline = np.array(pl["origin"]) + hexa[:, :1] * np.array(pl["e1"]) + hexa[:, 1:] * np.array(pl["e2"])
    m = SH.sling_round_part(d, outline=outline)["textile"]
    assert _closed(m)
    T = m.tris
    X = np.vstack([m.verts, m.verts[T].mean(axis=1), 0.5 * (m.verts[T[:, 0]] + m.verts[T[:, 1]]),
                   0.5 * (m.verts[T[:, 1]] + m.verts[T[:, 2]]), 0.5 * (m.verts[T[:, 2]] + m.verts[T[:, 0]])])
    assert _depth_in(hexa, _in_plane(d, X)).max() < 0.0012


def test_a_path_with_a_non_number_is_refused_in_plain_words():
    d = _path("round_sling", "basket")
    d["points"][3][2] = float("nan")
    with pytest.raises(ValueError, match="not a number"):
        SH.sling_round_part(d)


def test_a_long_chain_stays_within_the_near_budget_and_ends_where_the_far_tube_ends():
    """A 10 mm chain with its hook 3 m up: ~200 links. Their triangles stay within the study's 25,000 a sling
    (lighter links on a long chain), and the far level's tube ends where the last whole link ends."""
    d = SP.wrap(SP.section_round(0.15), SP.sling("chain", 2.0, 6.0), "basket", (0.0, 3.0))
    near, far = SH.sling_round_part(d)["steel"], SH.sling_round_part(d, detail="far")["steel"]
    assert len(near.tris) <= 25000
    assert _closed(near) and _closed(far)
    top = np.array(d["tops"][0]["point"])
    reach = lambda m: np.linalg.norm(m.verts - top, axis=1).min()          # noqa: E731
    assert abs(reach(near) - reach(far)) < 1.5 * d["diameter"]


def test_a_chain_baskets_two_legs_hang_side_by_side_in_one_hook():
    """Both tops of a basket in one hook are one point: the legs' links still hang beside each other there."""
    d = SP.wrap(SP.section_round(0.15), SP.sling("chain", 2.0, 6.0), "basket", (0.0, 3.0))
    m = SH.sling_round_part(d)["steel"]
    top = np.array(d["tops"][0]["point"])
    high = m.verts[np.linalg.norm(m.verts - top, axis=1) < 0.25]
    e1 = np.array(d["plane"]["e1"])
    side = (high - top) @ e1
    wide = 3.35 * d["diameter"]
    assert (side > 0.05 * wide).any() and (side < -0.05 * wide).any()
    assert np.ptp(side) > 1.9 * wide                                   # two links' widths, not one


def _sharp_folds(m, cos_max=0.3) -> int:
    """Edges at which the mesh's two triangles fold by more than ~72 degrees."""
    V, T = m.verts, m.tris
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    area = np.linalg.norm(fn, axis=1)
    fn = fn / np.maximum(area, 1e-30)[:, None]
    edges = {}
    for f, t in enumerate(T):
        for j in range(3):
            edges.setdefault(tuple(sorted((int(t[j]), int(t[(j + 1) % 3])))), []).append(f)
    return sum(1 for fs in edges.values() if len(fs) == 2 and min(area[fs[0]], area[fs[1]]) > 1e-10
               and float(fn[fs[0]] @ fn[fs[1]]) < cos_max)


@pytest.mark.parametrize("kind", ("round_sling", "web_sling"))
def test_doubled_points_and_hair_steps_of_a_path_read_off_a_mesh_change_nothing(kind):
    """A path read off a part's mesh crosses the mesh's triangle edges: points twice, steps of 0.1 mm in the
    middle of a facet (scene f of the pictures: the sling on the pipe spool came out crumpled). The sling is the
    one of the clean path."""
    d = _path(kind, "choke", 2.0, sec=SP.section_facets(0.2, 40))
    clean = SH.sling_round_part(d)["textile"]
    P, N = np.array(d["points"]), np.array(d["normal"])
    on = np.array(d["on_part"])
    dirty = {k: (list(v) if k in ("points", "normal", "side", "on_part") else v) for k, v in d.items()}
    dirty["choke"] = dict(d["choke"])
    added = 0
    for i in range(len(P) - 2, 0, -1):                                 # from the end: the indexes before stay
        step = np.linalg.norm(P[i + 1] - P[i])
        if not (on[i] and on[i + 1]) or step < 0.01 or float(N[i] @ N[i + 1]) < 1 - 1e-9 or i % 9 != 1:
            continue
        hair = (P[i] + (P[i + 1] - P[i]) / step * 1e-4).tolist()
        for k, extra in (("points", [d["points"][i], hair]), ("normal", [d["normal"][i]] * 2),
                         ("side", [d["side"][i]] * 2), ("on_part", [True, True])):
            dirty[k][i + 1:i + 1] = extra
        if dirty["choke"]["index_through"] > i:
            dirty["choke"]["index_through"] += 2
        added += 2
    assert added >= 8
    m = SH.sling_round_part(dirty)["textile"]
    assert m.verts.shape == clean.verts.shape and np.abs(m.verts - clean.verts).max() < 1e-6
    assert _sharp_folds(m) == _sharp_folds(clean)


def test_a_path_that_leaves_a_faceted_pipe_at_a_facet_edge_is_not_folded():
    """The path's last points on the part are a facet edge's tiny rounding (0.4 mm steps, 4.5° each): the strand
    leaves the pipe smoothly there, as at every other facet edge."""
    sec = SP.section_facets(0.2, 40)
    d = _path("round_sling", "choke", 2.0, sec=sec)
    base = _sharp_folds(SH.sling_round_part(d)["textile"])
    P, N = np.array(d["points"]), np.array(d["normal"])
    on = np.flatnonzero(d["on_part"])
    b = int(on[-1])
    turns = np.degrees(np.arccos(np.clip((N[on[:-1]] * N[on[1:]]).sum(1), -1, 1)))
    k = int(np.flatnonzero(turns > 1.0)[-1])                           # the last facet edge on the part
    cut = int(on[k + 1])                                               # the path leaves the part right after it
    short = dict(d)
    for key in ("points", "normal", "side", "on_part"):
        short[key] = list(d[key][:cut + 1]) + list(d[key][b + 1:])
    short["choke"] = dict(d["choke"], index_through=d["choke"]["index_through"] - (b - cut))
    m = SH.sling_round_part(short)["textile"]
    assert _closed(m)
    assert _sharp_folds(m) <= base + 4, (_sharp_folds(m), base)


def test_a_sling_takes_a_companys_own_colour_as_three_numbers():
    """Owner, 11 Dec 2026: a company may have its own colour standard – the path may carry the colour itself."""
    assert SH.sling_colour({"colour": [0.9, 0.3, 0.5]}) == (0.9, 0.3, 0.5)
    assert SH.sling_colour({"colour": (2.0, -1.0, 0.5)}) == (1.0, 0.0, 0.5)             # kept within 0 … 1
    assert SH.sling_colour({"colour": [0.1, "x", 0.2]}) == SH.sling_colour({})            # not numbers: the plain sling
    assert SH.sling_colour({"colour": [0.1, float("nan"), 0.2]}) == SH.sling_colour({})
    d = _path("web_sling", "basket", 2.0)
    d["colour"] = [0.9, 0.3, 0.5]
    assert _closed(SH.sling_round_part(d)["textile"])
