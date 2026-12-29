"""Task 0825b: the legs of a sling as they are made – a wire rope's strands, thimbles and ferrules, a chain's coupling
links, claws and tag, how the eyes lie on what they hang on, over every size of the app's own list."""

import math

import numpy as np
import pytest

pytest.importorskip("bpy")                # (its BVH tree)

import mesh_depth as MD  # noqa: E402

from fresing_render.core import gear_hardware as HW  # noqa: E402
from fresing_render.core import gear_slings as GS  # noqa: E402
from fresing_render.core import lifting_gear as GR  # noqa: E402
from fresing_render.core import lifting_hook as LH  # noqa: E402
from fresing_render.core import lifting_shapes as SH  # noqa: E402

Z = np.array([0.0, 0.0, 1.0])


def sizes(mat: str) -> list:
    """Every leg of the app's own list: [(WLL t, size)]."""
    if mat == "web":
        return [(w, dict(wll=1000 * w, strand=q["width"], thick=q["thickness"], d=q["width"], kind="web_sling", stripes=1))
                for w, *_ in GR.WEB_SLINGS for q in [GR.web_sling_sizes(w)]]
    if mat == "round":
        return [(w, dict(wll=1000 * w, strand=q["strand_width"], thick=q["thickness"], d=q["diameter"], kind="round_sling", stripes=1))
                for w, *_ in GR.ROUND_LAY for q in [GR.round_sling_lay(w)]]
    return [(i.data["wll"], dict(wll=1000 * i.data["wll"], d=i.data["rigging"]["diameter"] / 1000)) for i in GR.builtins()
            if i.kind == "sling" and i.data["rigging"]["legs"] == 1 and i.data["rigging"]["material"] == mat]


def closed(m) -> bool:
    """Every edge of the mesh has two faces, turned opposite ways (the points welded by place)."""
    _u, inv = np.unique(np.round(m.verts, 8), axis=0, return_inverse=True)
    t = inv.reshape(-1)[m.tris]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
    e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    a, na = np.unique(e, axis=0, return_counts=True)
    b, nb = np.unique(e[:, ::-1], axis=0, return_counts=True)
    return a.shape == b.shape and (a == b).all() and (na == nb).all()


def outwards(m) -> bool:
    p = m.verts[m.tris]
    return float(np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2])).sum()) > 0


@pytest.mark.parametrize("lv", [GS.NEAR, GS.FAR])
@pytest.mark.parametrize("d", [0.007, 0.012, 0.032, 0.052])
def test_every_piece_is_closed_and_looks_outwards(d, lv):
    Ri = GS.eye_radius(0.6 * d, d)
    pieces = [GS.thimble(d, Ri, lv), GS.ferrule(d, 4 * d, lv), GS.claw(d, lv),
              GS.rope([(0, 0, 0), (0, 0, -d * 20), (d * 5, 0, -d * 30)], d, lv),
              GS.coupling(6.8 * d, 1.5 * d, 1.2 * d, 1.6 * d, d)]
    for m in pieces:
        assert np.isfinite(m.verts).all() and outwards(m) and closed(m)


@pytest.mark.parametrize("d", [0.012, 0.028, 0.052])
def test_the_rope_carries_its_strands_look(d):
    m = GS.rope([(0, 0, 0), (0, 0, -1.0), (0.3, 0, -1.4)], d)
    q = m.attrs[GS.CABLE]
    assert GS.rope_size(m) == pytest.approx(d, rel=1e-6)
    assert q[:, 2].max() == pytest.approx(1.5)                    # metres along it
    on = np.abs(q[:, :2]).sum(1) > 0.5
    assert np.allclose(np.hypot(q[on, 0], q[on, 1]), 1.0)
    # moved or joined, a rope keeps it
    assert GS.CABLE in m.moved(SH.rot((1, 0, 0), 0.4)).attrs and GS.rope_size(SH.join(GS.ferrule(d, 4 * d), m)) == pytest.approx(d, rel=0.4)


def test_a_piece_made_once_is_not_changed_by_its_user():
    """A coupling link stretched for one leg leaves the next one as it was."""
    a = GS.coupling(0.07, 0.015, 0.012, 0.016, 0.01)
    b = GS.coupling(0.07, 0.015, 0.012, 0.016, 0.01, longer=0.02)
    c = GS.coupling(0.07, 0.015, 0.012, 0.016, 0.01)
    assert np.ptp(b.verts[:, 2]) == pytest.approx(np.ptp(a.verts[:, 2]) + 0.02)
    assert np.array_equal(a.verts, c.verts)


def test_a_coupling_link_is_two_halves_on_a_pin():
    """As real ones are (a chain link with rings on it is not one): about 55 mm over its hubs for 10 mm chain, the pin's
    ends flush in them, and no face runs from the upper half into the lower one."""
    d = 0.01
    m = GS.coupling(6.1 * d, 2.1 * d, 1.2 * d, 0.012, d)
    assert 0.052 < np.ptp(m.verts[:, 0]) < 0.058
    looks = dict(HW.by_look(m))
    body, pin = looks[HW.BODY], looks[HW.FITTING]
    assert np.ptp(pin.verts[:, 0]) <= np.ptp(body.verts[:, 0]) + 0.0005
    zp = 6.1 * d / 2 - GS.coupling_pin(6.1 * d, 1.2 * d, 0.012, d)[0]
    z = body.verts[body.tris][:, :, 2] - zp
    R = GS.HUB_R * 1.2 * d
    assert (z.max(1) > 1.2 * R).any() and (z.min(1) < -1.2 * R).any()
    assert not ((z.max(1) > 1.2 * R) & (z.min(1) < -1.2 * R)).any()
    slim = GS.coupling(6.1 * d, 1.5 * d, 1.2 * d, 0.012, d, hub=GS.SLIM)
    assert np.ptp(slim.verts[:, 0]) < 0.045


def test_two_legs_close_on_one_link_get_narrower_coupling_links():
    """5.3 t, two legs at 58°: with full hubs they stood 1.3 mm in each other."""
    d = 0.013
    ax = np.array([0.0, 1.0, 0.0])
    bars, lows = [], []
    for x in (-1.0, 1.0):
        bars.append(LH.Bar(np.array([0.009 * x, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), ax, r=0.0104, R=0.058))
        lows.append(LH.Bar(np.array([2.5 * x, 0.0, -1.6]), np.array([0.0, 0.0, 1.0]), ax, r=0.01, R=0.03))
    assert all(q.get("slim") for q in LH.claws(dict(d=d), bars, lows))
    wide = [LH.Bar(b.top + [0.3 * x, 0, 0], b.out, ax, r=b.r, R=b.R) for b, x in zip(bars, (-1, 1))]
    assert not any(q.get("slim") for q in LH.claws(dict(d=d), wide, lows))


def test_sizes_of_the_pieces():
    """tasks/0825/SIZES.md: DIN 6899 B (16 mm rope: 40 inside, 24 wide), EN 13411-3 no. 16 (Ø 32 pressed), a 10 mm
    coupling link (62 … 77 long inside), a shortening claw (72 … 88)."""
    t, f = GS.thimble(0.016, GS.THIMBLE * 0.016), GS.ferrule(0.016, GS.FERRULE * 0.016)
    assert 2 * GS.THIMBLE * 16 == pytest.approx(40.0)
    assert 1000 * np.ptp(t.verts[:, 1]) == pytest.approx(24.0, abs=1.5)
    assert 1000 * np.ptp(f.verts[:, 0]) == pytest.approx(32.0, abs=2.0)
    assert 56 <= 1000 * np.ptp(f.verts[:, 2]) <= 70                # (longer once pressed)
    assert 72 <= 1000 * GS.CLAW * 0.010 <= 92


def _leg(mat, s, r_top=None, r_low=None, L=2.5, a=0.3):
    d = s["d"] if "kind" not in s else 0.0
    r0 = r_top or max(0.5 * s["d"] if "kind" in s else 0.8 * d, 0.006)
    r1 = r_low or r0
    u = np.array([math.sin(a), 0, math.cos(a)])
    top, low = LH.Bar(0 * Z, u, np.array([0, 1.0, 0]), r0), LH.Bar(-u * L, -u, np.array([0, 1.0, 0]), r1)
    return top, low, LH.leg(mat, top, low, s, LH.NEAR), LH.leg(mat, top, low, s, LH.FAR)


def _steel(bar, half=0.5):
    """The round steel a bar stands for."""
    c = bar.top - bar.out * bar.r
    return SH.cyl(c - bar.ax * half, c + bar.ax * half, bar.r, n=96)


@pytest.mark.parametrize("mat", ["wire", "round", "web", "chain"])
def test_no_eye_stands_in_what_it_hangs_on(mat):
    """The smallest, a middle and the largest size, thin and thick bars, straight and aslant: ≤ 1 mm."""
    all_ = sizes(mat)
    for _w, s in (all_[0], all_[len(all_) // 2], all_[-1]):
        base = min(0.4 * s["d"], 0.075) if "kind" in s else 0.7 * s["d"]      # (steel up to 240 mm thick)
        for r, a in ((base, 0.05), (1.6 * base, 0.7)):
            top, low, parts, _far = _leg(mat, s, r, r, a=a)
            for bar in (top, low):
                rod = _steel(bar)
                for slot, m in parts:
                    assert MD.depth(SH.Mesh(m.verts, m.tris), rod) <= 1.0, (mat, s, r, a, slot)


@pytest.mark.parametrize("mat", ["wire", "round", "web", "chain"])
def test_the_far_shape_is_light_and_as_big(mat):
    for _w, s in sizes(mat):
        _t, _l, near, far = _leg(mat, s)
        n, f = (SH.join(*[SH.Mesh(m.verts, m.tris) for _s, m in x]) for x in (near, far))
        assert f.triangles <= 650 and f.triangles < 0.4 * n.triangles
        assert np.abs(np.ptp(n.verts, 0) - np.ptp(f.verts, 0)).max() < 1.1 * max(s["d"], 0.02)


def test_a_thick_bar_gets_a_soft_eye():
    """A rope over a big hook has no thimble that wide: its eye is the bare rope."""
    d = 0.016
    assert GS.eye_radius(0.5 * d, d) and GS.eye_radius(4 * d, d) is None
    s = dict(d=d, wll=2700.0)
    slots = [x for x, _m in _leg("wire", s, 0.5 * d, 4 * d)[2]]
    assert slots.count("fittings") == 1 and slots.count("pads") == 2


def test_a_rope_leg_too_short_still_holds_together():
    parts, L = GS.wire_leg(0.02, 0.05)
    assert L > 0.25                                                # two eyes and two short ferrules
    m = SH.wire_leg(20.0, 0.05)
    assert m.points["bottom"][2] == pytest.approx(-L) and closed(m)


def _hang(mat, w, n, box, turn, H, off=(0.0, 0.0)):
    """A set of ``n`` legs on a round hook: the box's corners ``box`` (half sizes), turned (degrees), ``H`` under the legs."""
    from test_lifting_hook_0813 import ring_hook
    s = dict(sizes(mat))[w]
    a1 = max(0.05, 0.045 * math.sqrt(2 * w))
    m = ring_hook(a1, 0.8 * a1)
    hook = LH.measure(m.verts, m.tris)
    p = LH.arrange(hook, n, mat, s["d"], s.get("strand", 0.0), s["wll"], thick=s.get("thick", 0.0))
    c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    at = {2: [(-1, 0), (1, 0)], 3: [(-1, -1), (1, -1), (0, 1)], 4: [(-1, -1), (1, -1), (1, 1), (-1, 1)]}[n]
    pins = [np.array([c * x - q * y, q * x + c * y, -p.drop - H]) for x, y in
            ((x * box[0] + off[0], y * box[1] + off[1]) for x, y in at)]
    pin = 0.0098 * math.sqrt(w) + 0.004
    return LH.hang_on(hook, p, pins, s, [(pin, 1.6 * pin, 3.9 * pin, 0.85 * pin)] * n)


def _legs_apart(legs) -> float:
    near = [SH.join(*[SH.Mesh(m.verts, m.tris) for lv, _s, m in x if lv == LH.NEAR]) for x in legs]
    return max(MD.depth(a, b) for i, a in enumerate(near) for j, b in enumerate(near) if i != j)


@pytest.mark.parametrize("w", [3.15, 8.0, 31.5])
@pytest.mark.parametrize("turn", [0, 15, 30, 60, 120, 165])
def test_no_claw_stands_in_its_neighbour(w, turn):
    """Found by the independent tester: a 4 x 1 m box turned under the hook, claws up to 19.5 mm in each other."""
    _links, legs, _sh = _hang("chain", w, 4, (2.0, 0.5), turn, 4.0)
    assert _legs_apart(legs) <= 1.0


def test_the_claws_of_a_set_stand_outwards_where_there_is_room():
    s = dict(d=0.010, wll=3150.0)
    ax = np.array([0, 1.0, 0])
    bars = [LH.Bar(np.array([x, 0, 0]), Z, ax, 0.008) for x in (-0.15, 0.15)]
    lows = [LH.Bar(np.array([x, 0, -3.0]), -Z, ax, 0.01) for x in (-1.0, 1.0)]
    got = LH.claws(s, bars, lows)
    assert got[0]["out"][0] < 0 < got[1]["out"][0]
    assert LH.claws(s, bars[:1], lows[:1]) == [s]                    # one leg: none
    # too close side by side: the set goes without
    tight = [LH.Bar(b.top * [0.02, 0, 0], Z, ax, 0.008) for b in bars]
    low = [LH.Bar(b.top * [0.003, 0, 1], -Z, ax, 0.01) for b in lows]
    assert all("out" not in q for q in LH.claws(s, tight, low))


@pytest.mark.parametrize("d", [0.010, 0.032])
def test_a_claw_hangs_on_its_coupling_link(d):
    """Its eye round the link's bent end, the chain's first link on its pin."""
    size = dict(d=d, wll=1000.0, out=np.array([1.0, 0, 0]))
    ax = np.array([0, 1.0, 0])
    parts = [m for _s, m in LH.leg("chain", LH.Bar(0 * Z, Z, ax, 0.7 * d), LH.Bar(-3 * Z, -Z, ax, 0.7 * d), size, LH.NEAR)]
    upper, _lower, claw, links = (SH.Mesh(m.verts, m.tris) for m in parts)
    assert MD.depth(claw, upper) <= 1.0 and MD.depth(upper, claw) <= 1.0
    assert MD.depth(claw, links) <= 1.0 and MD.depth(links, claw) <= 1.0


@pytest.mark.parametrize("d", [0.026, 0.040, 0.052])
def test_a_thimble_on_a_steep_or_uneven_leg(d):
    """In a small link's bow, pulled far aside and out of its plane: it rests beside the bow's middle, not in it."""
    s = dict(d=d, wll=8000.0)
    ring = LH.Ring(0 * Z, -Z, np.array([1.0, 0, 0]), 1.6 * d, 9 * d, 5 * d)
    steel = SH.Mesh(ring.mesh(LH.NEAR).verts, ring.mesh(LH.NEAR).tris)
    for th in (0.0, 0.5, 0.9):
        for a, b in ((0.1, 0.0), (0.6, 0.5), (1.0, 0.3)):
            seat = ring.seat(th)
            low = seat.top + 3.0 * np.array([math.sin(a), math.sin(b), -math.cos(a)])
            u = (seat.top - low) / np.linalg.norm(seat.top - low)
            if abs(a - th) > 0.55:                                   # (a loop slides most of the way to where it is pulled)
                continue
            for _s, m in LH.leg("wire", seat, LH.Bar(low, -u, np.cross(u, [0, 1.0, 0]), 0.6 * d), s, LH.NEAR)[:3]:
                assert MD.depth(SH.Mesh(m.verts, m.tris), steel) <= 1.0, (th, a, b)


def test_legs_far_too_short_have_no_broken_points():
    ax = np.array([0, 1.0, 0])
    for mat in ("wire", "chain", "round", "web"):
        for _w, s in (sizes(mat)[0], sizes(mat)[-1]):
            for L in (0.1, 0.3, 0.5):
                for lv in (LH.NEAR, LH.FAR):
                    for _slot, m in LH.leg(mat, LH.Bar(0 * Z, Z, ax, 0.05), LH.Bar(-L * Z, -Z, ax, 0.05), s, lv):
                        assert np.isfinite(m.verts).all(), (mat, L)


def test_wide_bands_lie_beside_each_other_not_in_each_other():
    """Two 8 t web slings nearly straight down: one lies before the other; far apart nothing is moved."""
    w, s = next(x for x in sizes("web") if x[0] == 8.0)
    bar = LH.Bar(0 * Z, Z, np.array([0, 1.0, 0]), 0.03)
    for wide, moved in ((0.10, True), (1.5, False)):
        got = LH.bands_aside(s, [bar, bar], [np.array([-wide, 0, -3.0]), np.array([wide, 0, -3.0])])
        assert ("aside" in got[0]) is moved
        if moved:
            assert np.linalg.norm(got[0]["aside"] - got[1]["aside"]) >= 1.9 * s["thick"]
    assert "aside" not in s                                        # the caller's size is its own


def test_tag_words():
    from fresing_render.blender import lifting_inhook as HK
    assert HK.set_tag({"wll": 3150.0}, 4) == "4 x 3.15 t"
    assert HK.set_tag({"wll": 8000.0}, 1) == "8 t"
    assert HK.set_tag({"wll": 8000.0, "kind": "web_sling"}, 2) == ""
    assert HK.set_tag({}, 2) == ""


@pytest.mark.parametrize("bar", [0.010, 0.022, 0.060])
def test_the_tag_hangs_on_its_link(bar):
    """Round the link's bar, not in it; as tall as a hand can read and no taller."""
    parts = GS.tag("4 x 3.15 t", bar)
    m = SH.join(*[SH.Mesh(x.verts, x.tris) for _s, x in parts])
    rod = SH.cyl((0, 0, -0.5), (0, 0, 0.5), bar / 2, n=64)
    assert MD.depth(m, rod) <= 1.0
    assert 0.048 <= GS.tag_size(bar) <= 0.11
    assert {"pads", "welds", "fittings"} <= {s for s, _x in parts}


def test_a_chain_leg_has_a_coupling_and_its_hook_on_the_pin():
    """The last link lies round the hook's clevis pin, square to it – 0825a left it up to 11 mm in the fork."""
    for d in (10.0, 20.0, 32.0):
        links, pin = SH._links_to_pin((0, 0, 0), (0, 0, -40 * d / 1000), d / 1000, True)
        h = HW.hook_for(d / 1000)
        hook = SH.hook(h, True, "clevis_self_locking").moved(SH._at(0, 0, pin[2] - 3.25 * h))
        last = links[-1].moved(SH.rot((0, 0, 1), math.pi / 2))
        assert len(links) % 2 == 0
        assert MD.depth(SH.Mesh(last.verts, last.tris), SH.Mesh(hook.verts, hook.tris)) <= 1.0, d


@pytest.mark.parametrize("kind", ("chain", "wire"))
@pytest.mark.parametrize("lv", (LH.NEAR, LH.FAR))
def test_a_slack_leg_can_hang_through(kind, lv):
    """Task 0852m moves a leg's points by shape keys: a rope with points at its ends only stays straight. No stretch of the
    leg is without points."""
    from fresing_render.blender import lifting_inhook as HK
    x, z = np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])
    a, b = LH.Bar(np.array([0.0, 0.0, 4.0]), z, x, r=0.012), LH.Bar(np.zeros(3), -z, x, r=0.012)
    parts = LH.leg(kind, a, b, HK.size_of(kind, 2000.0, 0.013), lv)
    h = np.sort(np.concatenate([m.verts[:, 2] for _s, m in parts]))
    assert np.diff(h).max() < 0.4, (kind, lv, float(np.diff(h).max()))
