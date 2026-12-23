"""Task 0859f, no Blender: chains and belts (whole links, the centre distance, the app's own loop), the teeth of sprockets and
pulleys against what runs in them, the ends of motors, gearboxes and cylinders. The kinds themselves: ``test_parts_kinds.py``."""

import math

import numpy as np
import pytest

from fresing_render.core import parts, tracks
from fresing_render.core.parts import chains, drives, shapes

CHAIN, TOOTH, VEE = (parts.get(k) for k in ("chain", "toothbelt", "vbelt"))


def points(segs):
    return np.concatenate([shapes._pts(q)[0][:-1] for q in segs])


def wheel(segs, z):
    """The whole outline of a wheel out of one gap and tooth."""
    p = points(segs)
    a = np.arange(z) * 2 * math.pi / z
    return np.concatenate([p @ np.array(((math.cos(q), math.sin(q)), (-math.sin(q), math.cos(q)))) for q in a])


def inside(poly, pts):
    """Whether points lie in a closed outline (rays)."""
    a, b = poly, np.roll(poly, -1, 0)
    x, y = pts[:, None, 0], pts[:, None, 1]
    up = (a[None, :, 1] > y) != (b[None, :, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        cut = (b[None, :, 0] - a[None, :, 0]) * (y - a[None, :, 1]) / (b[None, :, 1] - a[None, :, 1]) + a[None, :, 0]
    return (up & (x < cut)).sum(1) % 2 == 1


def gap(poly, pts):
    """The least distance from points to a closed outline."""
    a, d = poly, np.roll(poly, -1, 0) - poly
    t = np.clip(((pts[:, None] - a[None]) * d[None]).sum(-1) / np.maximum((d * d).sum(-1), 1e-18), 0, 1)
    return float(np.linalg.norm(a[None] + t[..., None] * d[None] - pts[:, None], axis=-1).min())


# ---- the loop ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("z1, z2, p, n", [(17, 34, 12.7, 74), (19, 19, 25.4, 60), (50, 12, 8, 90), (11, 140, 9.525, 300)])
def test_the_loop_is_the_one_the_app_reads_from_the_pins(z1, z2, p, n):
    """Pins laid on it are read back by ``tracks.chain_of`` and ``tracks.fit`` as the same wheels, teeth and length."""
    c = chains.centre_for(z1, z2, p, n)
    loop = chains.loop_for(z1, z2, p, c)
    assert loop.length == pytest.approx(n * p, abs=1e-6)
    pins = np.array([loop.point2(k * p) for k in range(n)])
    step = np.linalg.norm(np.roll(pins, -1, 0) - pins, axis=1)
    assert abs(step - p).max() < 0.012 * p                               # (a run that ends between two teeth: a chord a little short)
    m = 0.001
    at = np.array([(*(loop.point2(k * p) * m), 0.0) for k in range(n)])
    nxt = np.array([(*(q * m), 0.0) for q in (loop.ahead(k * p) for k in range(n))]) if np.size(loop.ahead(0.0)) == 2 else np.roll(at, -1, 0)
    fit = tracks.fit(tracks.chain_of(list(zip(at, nxt))), [(0, 0, 0), (c * m, 0, 0)], [(0, 0, 1), (0, 0, 1)], ["1", "2"])
    got = {w.index: w for w in fit.wheels}
    assert 2 * math.pi / got[0].tooth == pytest.approx(z1, rel=0.01) and 2 * math.pi / got[1].tooth == pytest.approx(z2, rel=0.01)


@pytest.mark.parametrize("text, links, centre", [("08B 17:34 x 306", 74, 306.04), ("16B 17:51 x 900", 106, None), ("05B 15:15 x 10", None, None)])
def test_a_chain_has_whole_links_and_says_the_centres(text, links, centre):
    t = CHAIN.read(text, CHAIN.start)
    n = CHAIN.links(t.s)
    assert n % 2 == 0 and (links is None or n == links)
    p = CHAIN.pitch(t.s)
    r = [p / 2 / math.sin(math.pi / t.s[k]) for k in ("z1", "z2")]
    # the handbook's own formula for the length, a sum of a series: right to a tenth of a link
    c = t.s["centre"] / p
    assert 2 * c + (t.s["z1"] + t.s["z2"]) / 2 + ((t.s["z2"] - t.s["z1"]) / 2 / math.pi) ** 2 / c == pytest.approx(n, abs=0.25)
    assert t.s["centre"] > sum(r) and (centre is None or t.s["centre"] == pytest.approx(centre, abs=0.01))
    assert f"{n} links" in CHAIN.notes(t.s) and "centres" in CHAIN.notes(t.s)


def test_belts_are_ones_that_exist():
    t = TOOTH.read("8M 24:48 x 250 x 30", TOOTH.start)
    assert TOOTH.links(t.s) in chains.TEETH["8M"] and t.s["centre"] == pytest.approx(254.16, abs=0.01)
    v = VEE.read("SPB 180:355 x 900", VEE.start)
    ln = VEE.links(v.s)
    assert ln in chains.LONG
    a, b, c = v.s["d1"], v.s["d2"], v.s["centre"]                        # the usual formula for a belt's length
    assert 2 * c + math.pi / 2 * (a + b) + (a - b) ** 2 / 4 / c == pytest.approx(ln, rel=0.002)


# ---- teeth ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("size", list(chains.CHAINS))
@pytest.mark.parametrize("z", [11, 17, 38, 120])
def test_rollers_lie_in_their_gaps(size, z):
    """All the way round and through the turn: a roller touches the seat, it cuts nothing."""
    p, d1 = chains.CHAINS[size][:2]
    segs, ra = chains.sprocket(p, d1, z)
    out = wheel(segs, z)
    loop = chains.loop_for(z, z, p, chains.centre_for(z, z, p, z + 2 * math.ceil(ra * 2 / p + 3)))
    c0 = chains.first_pin(loop)
    least = 1e9
    for f in np.linspace(0, 1, 9):
        c = c0 + f * p + np.arange(-(z // 4) - 4, z // 4 + 5) * p
        q = np.array([loop.point2(float(np.mod(x, loop.length))) for x in c])
        a = -math.radians(chains.seat(loop, 0, c0)) - f * 2 * math.pi / z
        q = q @ np.array(((math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))))
        assert not inside(out, q).any()
        least = min(least, gap(out, q) - d1 / 2)
    assert -0.004 * d1 < least < 0.02 * d1


@pytest.mark.parametrize("size", list(chains.HTD))
@pytest.mark.parametrize("more", [0, 11, 90])
def test_belt_teeth_lie_in_their_gaps(size, more):
    x = chains.HTD[size]
    z = x[14] + more
    segs, _ro = TOOTH.gap(size, z)
    out = wheel(segs, z)
    rp = x[0] / 2 / math.sin(math.pi / z)
    t = points(TOOTH.tooth(size))
    t = np.concatenate([a + (b - a) * np.linspace(0, 1, 6, endpoint=False)[:, None] for a, b in zip(t, np.roll(t, -1, 0))])
    t = t[t[:, 1] < -x[13] - 1e-6]                                       # below the band
    at = np.column_stack((rp + t[:, 1], t[:, 0]))
    deep = inside(out, at)
    assert not deep.any() or gap(out, at[deep]) < 0.01 * x[0]


def test_v_belts_lie_between_the_flanks():
    s = VEE.read("4 x SPA 100:280 x 600", VEE.start).s
    x = chains.VEE["SPA"]
    v = shapes.mesh_of(VEE.parts(s)["Belts"]["Belts"][1][0].pieces).v
    for i, small in ((0, True), (1, False)):
        t, c, r = math.tan(math.radians(17 if small else 19)), i * s["centre"], s[f"d{i + 1}"] / 2
        q = np.hypot(v[:, 0] - c, v[:, 1]) - r                           # every corner on this pulley, from its datum line
        on = (abs(q) < x[1] + x[2]) & ((v[:, 0] < 0) if i == 0 else (v[:, 0] > c))
        assert on.sum() > 20 and (q[on] > -x[2]).all()
        assert (x[0] / 2 + q[on] * t - abs(v[on, 2]) > 0.02).all()
    assert len(VEE.parts(s)["Belts"]["Belts"][1][0].mats) == 4


# ---- drives -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", ["motor", "gearbox_worm", "gearbox_line", "coupling", "shaft", "rack", "bearing", "bearing_housed", "hydraulic_cylinder",
                                  "chain", "toothbelt", "vbelt"])
def test_light_enough_at_the_usual_size(kind):
    k = parts.get(kind)
    n = sum(len(shapes.mesh_of(pieces).t) for ps in k.parts(k.settle(k.start).s).values() for _look, pieces in ps.values())
    assert n < 20000


def test_what_a_motor_is_called():
    m = parts.get("motor")
    a = m.read("4 kW", m.start).s
    assert (a["h"], a["core"]) == (112, "M")
    p = m.ports(a)[0]
    assert (p.dia, p.length, p.gives) == (28, 60, True) and p.at[2] == 112


def test_a_worm_gearbox_turns_by_its_ratio():
    k = parts.get("gearbox_worm")
    s = k.read("125, 31.5:1", k.start).s
    a, b = k.joints(s)
    assert b.follows == a.name and b.ratio == pytest.approx(1 / 31.5)


def test_a_rack_moves_as_far_as_the_gear_rolls():
    k = parts.get("rack")
    s = k.settle(k.start).s
    slide = next(j for j in k.joints(s) if j.type == "SLIDE")
    assert abs(slide.ratio) == pytest.approx(math.pi * s["m"] * s["z"])


def test_a_cylinder_is_as_long_as_its_stroke_says():
    """The barrel holds the whole stroke; closed and open the pins are the stroke apart."""
    k = parts.get("hydraulic_cylinder")
    for ends in ("pins", "balls"):
        a, b = (k.settle(dict(k.start, stroke=st, out=0, ends=ends)).s for st in (200, 500))
        assert k.reach(b) - k.reach(a) == pytest.approx(300)
        assert k.reach(dict(b, out=500)) - k.reach(b) == pytest.approx(500)
        box = [shapes.mesh_of(k.parts(s)["Barrel"]["Tube"][1]).v for s in (a, b)]
        assert np.ptp(box[1][:, 2]) - np.ptp(box[0][:, 2]) == pytest.approx(300, abs=0.01)
        assert np.ptp(box[1][:, 2]) > 500
        (p, _u), (q, _v) = k.pins(b)
        assert math.dist(p, q) == pytest.approx(k.reach(b))


def test_a_shaft_end_and_its_bore_meet_in_one_frame():
    """Every kind with ends: unit directions, the key square to the shaft, and what turns it is one of its joints."""
    for name in ("motor", "gearbox_worm", "gearbox_line", "coupling", "shaft", "rack", "bearing", "bearing_housed", "chain", "toothbelt", "vbelt"):
        k = parts.get(name)
        s = k.settle(k.start).s
        names = {j.name for j in k.joints(s)}
        for p in k.ports(s):
            assert isinstance(p, drives.Port) and p.joint in names
            assert np.linalg.norm(p.along) == pytest.approx(1) and abs(np.dot(p.along, p.up)) < 1e-6 and p.dia > 0 and p.length > 0


def test_a_sprocket_gets_the_teeth_its_shaft_needs():
    t = CHAIN.bored(CHAIN.start, 0, 48)
    assert t.s["bore1"] == 48 and t.s["z1"] > 17 and t.s["z2"] / t.s["z1"] == pytest.approx(2, rel=0.03) and "no room" in t.note
