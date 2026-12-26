"""Task 0859f, the independent tester's checks (written from the brief, not from the module's own tests): 300 random drives cut and
slip nowhere, V-belts, gears and racks, settings of any kind, and drives put together in the scene.

The geometry is judged from the meshes the kinds draw, never by the module's own helpers: a mesh is cut by a plane, a point's place in
the metal follows from the winding number of that section, its depth is the distance to the nearest edge."""

import json
import math
import os
import random

import numpy as np
import pytest

from fresing_render.core import parts as core
from fresing_render.core.parts import chains, rolling, shapes

HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


# ---- sections and depths ----------------------------------------------------------------------------------------------

def section(v, t, z):
    """Where a closed mesh meets the plane z: directed pieces (k, 2, 2), the metal on their left."""
    d = v[:, 2] - z
    up = d[t] > 0
    k = up.sum(1)
    out = [np.zeros((0, 2, 2))]
    for lone in (1, 2):
        tt, ss = t[k == lone], up[k == lone]
        if not len(tt):
            continue
        i, r = np.argmax(ss if lone == 1 else ~ss, 1), np.arange(len(tt))
        a, b, c = tt[r, i], tt[r, (i + 1) % 3], tt[r, (i + 2) % 3]
        p = v[a, :2] + (v[b, :2] - v[a, :2]) * (d[a] / (d[a] - d[b]))[:, None]
        q = v[a, :2] + (v[c, :2] - v[a, :2]) * (d[a] / (d[a] - d[c]))[:, None]
        out.append(np.stack((p, q) if lone == 1 else (q, p), 1))
    return np.concatenate(out)


def depth(pts, seg):
    """How deep each point lies in the metal of a section (mm); outside: minus its distance."""
    out, a, b = [np.zeros(0)], seg[:, 0], seg[:, 1]
    e = b - a
    ee = np.maximum((e * e).sum(1), 1e-30)
    for i in range(0, len(pts), 400):
        p = pts[i:i + 400, None] + (1.3e-7, 0.71e-7)                      # (never level with a corner)
        x, y = (a[None] - p).transpose(2, 0, 1)
        X, Y = x + e[:, 0], y + e[:, 1]
        cross = x * Y - y * X
        wind = ((y <= 0) & (Y > 0) & (cross > 0)).sum(1) - ((y > 0) & (Y <= 0) & (cross < 0)).sum(1)
        t = np.clip(-(x * e[:, 0] + y * e[:, 1]) / ee, 0, 1)
        far = np.sqrt(((x + t * e[:, 0]) ** 2 + (y + t * e[:, 1]) ** 2).min(1))
        out.append(np.where(wind != 0, far, -far))
    return np.concatenate(out)


def dense(seg, step):
    n = np.maximum(1, np.ceil(np.linalg.norm(seg[:, 1] - seg[:, 0], axis=1) / step)).astype(int)
    i = np.repeat(np.arange(len(seg)), n)
    k = np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)
    return seg[i, 0] + (seg[i, 1] - seg[i, 0]) * (k / n[i])[:, None]


def turned(p, a):
    c, s = math.cos(a), math.sin(a)
    return p @ np.array(((c, s), (-s, c)))


def heights(points):
    """One height between any two flat faces of these meshes."""
    z = np.unique(np.round(np.concatenate([v[:, 2] for v in points]), 3))
    z = z[np.concatenate(([True], np.diff(z) > 5e-3))]
    return [0.503 * a + 0.497 * b for a, b in zip(z, z[1:])]


# ---- 300 chains and toothed belts -------------------------------------------------------------------------------------

def frames(loop, c):
    """The link's frame as the scene's tracks have it, z along the wheels' axes."""
    m = loop.matrices(c)
    o = m.copy()
    o[:, :3, 1], o[:, :3, 2] = m[:, :3, 2], -m[:, :3, 1]
    return o


def drive(kind, s, poses, most_levels=99):
    """A chain or toothed belt made to run as the scene does it: {"open": the worst gap between a link's end and the next link's pin, "cut": the deepest
    anything of it lies in a wheel or a wheel's edge in it, "held": how deep it would cut with a wheel a quarter of a tooth on}, mm."""
    chain = kind.id == "chain"
    s = kind.settle(dict(s, apart=True)).s
    what, piece, wheel = ("Chain", "Link", "Sprocket") if chain else ("Belt", "Tooth", "Pulley")
    drawn = kind.parts(s)
    n, p, z, cx = len(drawn[what]), kind.pitch(s), (s["z1"], s["z2"]), s["centre"]
    loop = kind.loop(s)
    assert abs(loop.length - n * p) < 1e-6 * p and (not chain or n % 2 == 0)
    c0 = chains.first_pin(loop) - (0 if chain else 0.5 * p)
    links = [shapes.mesh_of(drawn[what][f"{piece} {k + 1}"][1]) for k in (0, 1)]
    wheels = [shapes.mesh_of(drawn[f"{wheel} {i + 1}"][wheel][1]) for i in (0, 1)]
    at0 = [np.linalg.inv(f) for f in frames(loop, c0 + np.arange(2) * p)]
    own = [m.v @ M[:3, :3].T + M[:3, 3] for m, M in zip(links, at0)]
    levels = {}
    for h in heights([m.v for m in links + wheels]):
        a = [section(own[k], links[k].t, -h) for k in (0, 1)]             # (a link's own z looks the other way)
        b = [section(wheels[i].v - (cx * i, 0, 0), wheels[i].t, h) for i in (0, 1)]
        if any(map(len, a)) and any(map(len, b)):
            levels.setdefault(tuple((len(x), *np.round(np.ptp(x, (0, 1)), 1)) if len(x) else 0 for x in a + b), (a, b))
    assert at0[0][2, 2] < 0 or not levels
    out = {"open": 0.0, "cut": -9e9, "held": 9e9}
    for nr, d in enumerate(poses):
        c = c0 + (np.arange(n) + d) * p
        F = frames(loop, c)
        out["open"] = max(out["open"], np.linalg.norm(F[:, :2, 3] + F[:, :2, 0] * p - np.roll(F[:, :2, 3], -1, 0), axis=1).max())
        for i in (0, 1):
            start, long, tooth = loop.starts[2 * i], loop.lengths[2 * i], 2 * math.pi / z[i]
            pitch_r, slip = p / 2 / math.sin(math.pi / z[i]), -9e9
            off = lambda x: np.abs((c + 0.5 * p - x + loop.length / 2) % loop.length - loop.length / 2)
            near = {*np.argsort(off(start))[:5].tolist(), *np.argsort(off(start + long))[:5].tolist(), int(np.argmin(off(start + long / 2)))}
            for a, b in list(levels.values())[nr % 2::2] if len(levels) > most_levels else levels.values():
                rim = b[i]
                if not len(rim):
                    continue
                toothed = np.hypot(*rim.reshape(-1, 2).T).max() > 0.9 * pitch_r
                if toothed:                                              # every tooth is the same: only the few round angle 0
                    m = rim.mean(1)
                    rim = rim[(np.hypot(*m.T) > 0.8 * pitch_r) & (np.abs(np.arctan2(m[:, 1], m[:, 0])) < 3.2 * tooth + 0.05)]
                pts, edges = [], []
                for k in near:
                    if not len(a[k % 2]):
                        continue
                    q = turned(a[k % 2] @ F[k][:2, :2].T + F[k][:2, 3] - (cx * i, 0), -d * tooth)
                    if toothed:
                        m = q.mean((0, 1))
                        q = turned(q, -round(math.atan2(m[1], m[0]) / tooth) * tooth)
                    pts.append(dense(q, 0.15 * p))
                    edges.append(q)
                if not pts:
                    continue
                pts = np.concatenate(pts)
                out["cut"] = max(out["cut"], depth(pts, rim).max())
                ends = rim[:, 0]
                for q in edges[::4]:
                    inside = ends[((ends > q.min((0, 1))) & (ends < q.max((0, 1)))).all(1)]
                    if len(inside):
                        out["cut"] = max(out["cut"], depth(inside, q).max())
                if toothed and nr == 0:
                    slip = max(slip, depth(turned(pts, tooth / 4), rim).max())
            if nr == 0:
                out["held"] = min(out["held"], slip)
    return s, out


def some_drives(which, seed, count):
    table, rnd = chains.CHAINS if which == "chain" else chains.HTD, random.Random(seed)
    for _ in range(count):
        size = rnd.choice(list(table))
        s = dict(core.get(which).start, size=size, centre=table[size][0] * rnd.uniform(1, 90), bore1=rnd.choice((3, 30, 500)), bore2=rnd.uniform(3, 200))
        s["z1"], s["z2"] = (int(10 * math.exp(rnd.uniform(0, 2.7))) for _i in (1, 2))
        if which != "chain":
            s["w"] = rnd.choice(table[size][5])
        yield s, [rnd.random() + x for x in (0, 0.45)]


@pytest.mark.parametrize("which", ["chain", "toothbelt"])
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_300_random_pairs_cut_and_slip_nowhere(which, seed):
    kind, worst = core.get(which), [0.0, -9.0, 9.0]
    for s, poses in some_drives(which, seed, 50):
        s, got = drive(kind, s, poses, 4)
        p = kind.pitch(s)
        assert got["open"] < 0.006 * p, (s, got)                          # neighbouring pins one pitch apart
        assert got["cut"] < 0.006 * p and got["cut"] < 0.06, (s, got)     # (what the facets of round faces do)
        assert got["held"] > 0.03 * p, (s, got)                           # a quarter of a tooth on it would cut: it cannot slip
        worst = [max(worst[0], got["open"]), max(worst[1], got["cut"]), min(worst[2], got["held"] / p)]
    print(which, seed, "open %.4f mm, cut %.4f mm, a quarter tooth on %.3f p" % tuple(worst))


def volume(meshes):
    return sum(np.einsum("ij,ij->", m.v[m.t[:, 0]], np.cross(m.v[m.t[:, 1]], m.v[m.t[:, 2]])) / 6 for m in meshes)


@pytest.mark.parametrize("which", ["chain", "toothbelt"])
def test_smallest_and_biggest_wheels_stay_clear_of_each_other(which):
    """As close as they go, the biggest bores: chain, hubs, flanges and the other wheel; drawn whole = drawn in pieces (chain)."""
    kind, table = core.get(which), chains.CHAINS if which == "chain" else chains.HTD
    for size in table:
        for z in ((1, 1), (1, 999)):
            s = dict(kind.start, size=size, z1=z[0], z2=z[1], centre=1, bore1=1e4, bore2=1e4)
            if which != "chain":
                s["w"] = table[size][5][-1]
            s, got = drive(kind, s, [0.0, 0.4], 4)
            assert got["cut"] < 0.06 and got["held"] > 0.03 * kind.pitch(s), (s, got)
            drawn, wheel = kind.parts(s), "Sprocket" if which == "chain" else "Pulley"
            a, b = (shapes.mesh_of(drawn[f"{wheel} {i}"][wheel][1]) for i in (1, 2))
            for h in heights([a.v, b.v]):
                p, q = section(a.v, a.t, h), section(b.v, b.t, h)
                if len(p) and len(q):
                    p = dense(p, 2.0)
                    assert depth(p[p[:, 0] > p[:, 0].max() - 20], q).max() < 0, s
    if which == "chain":
        whole = [shapes.mesh_of(x[1]) for x in kind.parts(kind.settle(dict(s, apart=False)).s)["Chain"].values()]
        assert volume(whole) == pytest.approx(volume([shapes.mesh_of(x[1]) for x in drawn["Chain"].values()]), rel=1e-9)


# ---- V-belts ----------------------------------------------------------------------------------------------------------

def beside(v, t, x, angle):
    """The section with the half plane at this angle about the axis through (x, 0): (z, r)."""
    c, s = math.cos(angle), math.sin(angle)
    w = v - (x, 0, 0)
    seg = section(np.stack((w[:, 2], w[:, 0] * c + w[:, 1] * s, w[:, 0] * s - w[:, 1] * c), 1), t, 1e-7)
    return seg[(seg[:, :, 1] > 0).all(1)]


def test_v_belts_lie_in_their_grooves():
    kind, rnd = core.get("vbelt"), random.Random(5)
    for size in chains.VEE:
        for same in (True, False):
            d = chains.DATUM[size]
            d1 = rnd.choice(d[:8])
            s = kind.settle(dict(size=size, d1=d1, d2=d1 if same else rnd.choice(d), centre=rnd.uniform(200, 1500), belts=rnd.randint(1, 5), bore1=20, bore2=500)).s
            drawn = {a: shapes.mesh_of(next(iter(ps.values()))[1]) for a, ps in kind.parts(s).items()}
            belt, pulleys = drawn["Belts"], (drawn["Pulley 1"], drawn["Pulley 2"])
            r, cx = (s["d1"] / 2, s["d2"] / 2), s["centre"]
            k = math.acos((r[0] - r[1]) / cx)
            length = 2 * math.sqrt(cx * cx - (r[0] - r[1]) ** 2) + 2 * (math.pi - k) * r[0] + 2 * k * r[1]
            assert length == pytest.approx(kind.links(s), abs=0.01) and f"{kind.links(s):g} mm" in kind.notes(s)
            for i in (0, 1):
                sag = r[i] * (1 - math.cos(math.pi / shapes.sides_for(r[i])))       # how far a facet lies inside its circle
                lo, hi = (k, 2 * math.pi - k) if i == 0 else (-k, k)
                for angle in (lo + 1e-3, rnd.uniform(lo, hi), hi - 1e-3):
                    a, b = beside(belt.v, belt.t, cx * i, angle), beside(pulleys[i].v, pulleys[i].t, cx * i, angle)
                    a = a[(np.abs(a[:, :, 1] - r[i]) < 40).all(1)]
                    b = b[(b[:, :, 1] > r[i] - 60).any(1)]
                    pts = dense(a, 0.5)
                    got = depth(pts, b)
                    assert got.max() < 0.8 * sag + 0.05, (s, i, angle, got.max(), sag)
                    each = np.abs(pts[:, None, 0] - np.array([a[..., 0].min() + (j + 0.5) * np.ptp(a[..., 0]) / s["belts"] for j in range(s["belts"])])).argmin(1)
                    for j in range(s["belts"]):                          # every belt touches its flanks (0.05 mm drawn)
                        assert got[each == j].max() > -0.12 - sag, (s, i, j)


# ---- gears and racks --------------------------------------------------------------------------------------------------

def cut_open(a, b, step):
    """How deep two pieces of outline lie in each other: by the side of the nearest edge."""
    def one(p, seg):
        e = seg[:, 1] - seg[:, 0]
        w = p[:, None] - seg[None, :, 0]
        t = np.clip((w * e).sum(-1) / np.maximum((e * e).sum(-1), 1e-30), 0, 1)
        far = np.linalg.norm(w - e * t[..., None], axis=-1)
        j, r = far.argmin(1), np.arange(len(p))
        left = e[j, 0] * w[r, j, 1] - e[j, 1] * w[r, j, 0]
        return np.where((left > 0) & (t[r, j] > 1e-9) & (t[r, j] < 1 - 1e-9), far[r, j], -far[r, j]).max()
    return max(one(dense(a, step), b), one(dense(b, step), a))


def play(f, most, bite):
    """How far one of the two moves until it cuts."""
    lo, hi = 0.0, most
    for _ in range(8):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if f(mid) > bite else (mid, hi)
    return lo


def test_gears_and_racks_turn_without_cutting_and_with_little_play():
    rnd = random.Random(8)
    for nr in range(24):
        kind = core.get("rack" if nr % 2 else "gears")
        m = rnd.choice(rolling.MODULES)
        z = [int(8 * math.exp(rnd.uniform(0, 3))) for _ in (1, 2)]
        s = kind.settle(dict(kind.start, m=m, z=z[0], z1=z[0], z2=z[1], length=rnd.uniform(100, 5000)) if nr % 2 == 0
                        else dict(kind.start, m=m, z=z[0], length=rnd.uniform(100, 5000))).s
        drawn, (first, second) = kind.parts(s), kind.joints(s)
        a, b = (shapes.mesh_of(ps[n][1]) for ps, n in ((drawn[j.moves], next(iter(drawn[j.moves]))) for j in (first, second)))
        h, z1 = 0.013 * s["w"], z[0]
        a, b = section(a.v, a.t, h), section(b.v, b.t, h)
        at = np.array((0, -m * z1 / 2)) if nr % 2 else np.array((m * z1 / 2, 0))
        near = lambda q: q[(np.abs(q.mean(1) - at) < 5 * m).all(1)]
        if nr % 2:
            assert second.type == "SLIDE" and second.ratio == pytest.approx(math.pi * m * z1, rel=1e-6)      # mm per turn
            other = lambda phi, x: near(b + (second.ratio * phi / 2 / math.pi + x, 0))
        else:
            c = second.at[0]
            at = np.array((c * z[0] / (z[0] + z[1]), 0))                  # (few teeth: shifted, a little further apart)
            assert -1e-6 < c - m * (z[0] + z[1]) / 2 < 1.1 * m and second.ratio == pytest.approx(-z[0] / z[1])
            other = lambda phi, x: near(turned(b - (c, 0), second.ratio * phi + x / (m * z[1] / 2)) + (c, 0))
        for k in range(4):
            phi = 2 * math.pi * rnd.random() * (1 if nr % 2 == 0 else min(1.0, 0.9 * second.high / second.ratio))
            f = lambda x: cut_open(near(turned(a, phi)), other(phi, x), 0.06 * m)
            assert f(0.0) < -0.02 * m, (s, phi)
            if k == 0:
                assert all(0.02 * m < play(lambda x: f(w * x), 0.3 * m, 0.004 * m) < 0.08 * m for w in (1, -1)), s


# ---- settings of any kind ---------------------------------------------------------------------------------------------

DRIVES = ("motor", "gearbox_worm", "gearbox_line", "coupling", "shaft", "rack", "bearing", "bearing_housed", "hydraulic_cylinder", "chain", "toothbelt",
          "vbelt")
NONSENSE = (None, "", "x", "12", float("nan"), float("inf"), -float("inf"), -1, 0, 1e-9, 1e300, 10 ** 400, True, [], {}, b"x", 3.7)
WORDS = ("", "x", "-", "8M", "08B", "SPA", "LM7", "ucp 206", "6205", "4 kW", "132S flange", "voet", "flens", "1:3", "0:0", "1:0", "17:34", "19,5:38", "mm", "cm", "inch", '"',
         '1/2"', "0/0", "5,5", "-5", "1e400", "nan", "inf", "١٢", "½", "Ø50", "50 x 600", "80/45 x 500, 120 out, balls", "kogel", "no keys", "2 m", "1" * 30, "%s", "\n", "3 x SPB 180:355 x 900")


def any_settings(kind, rnd):
    out = {}
    for f in kind.fields:
        r = rnd.random()
        if r < 0.2:
            out[f.key] = rnd.choice(NONSENSE)
        elif f.choices:
            out[f.key] = rnd.choice(f.choices)[0]
        elif f.lo is None:
            out[f.key] = rnd.random() < 0.5
        else:
            out[f.key] = f.lo if r < 0.35 else f.hi if r < 0.5 else math.exp(rnd.uniform(math.log(max(f.lo, 0.5)), math.log(f.hi)))
    return out


def wrong(kind, s):
    """What makes these settings no valid ones: "" when nothing does."""
    for f in kind.fields:
        v = s[f.key]
        if f.lo is not None and not (isinstance(v, (int, float)) and math.isfinite(v) and f.lo - 1e-9 <= v <= f.hi + 1e-9):
            return f"{f.key} {v} is not between {f.lo} and {f.hi}"
    again = kind.settle(s)
    json.dumps(s)
    return f"settled again: {again}" if again.s != s or again.note else ""


@pytest.mark.parametrize("which", DRIVES)
def test_any_settings_and_any_text_give_valid_settings(which):
    kind, rnd, faults = core.get(which), random.Random(which), {}
    for _ in range(120):
        raw = any_settings(kind, rnd)
        s = kind.settle(raw).s
        text = " ".join(rnd.choice(WORDS) for _i in range(rnd.randint(1, 4)))
        f = rnd.choice(kind.fields)
        v = rnd.choice((f.lo, f.hi, -5, 1e12, float("nan"), float("inf"), 33.3)) if f.lo is not None else None
        made = {"settle": s, "read": kind.read(text, s).s, "fit": kind.fit(s, rnd.choice((0, 1e-9, 28, 1e5, float("nan"), float("inf")))).s}
        if v is not None:
            made |= {"with_": kind.with_(s, **{f.key: v}).s, "pull": kind.pull(s, f.key, v).s}
        if hasattr(kind, "bored"):
            made["bored"] = kind.bored(s, rnd.randrange(2), rnd.choice((0, 28, 1e5, float("nan")))).s
        for how, x in made.items():
            if wrong(kind, x):
                faults.setdefault(how, (wrong(kind, x), s, text, f.key, v))
        kind.notes(s), kind.joints(s), kind.arrows(s)
    assert not faults


@pytest.mark.parametrize("which", DRIVES)
def test_a_typed_text_gives_the_same_settings_back(which):
    """Whatever stands in the line, typed again: whole numbers and the sizes of the tables."""
    kind, rnd, faults = core.get(which), random.Random(which), []
    for _ in range(150):
        s = {}
        for f in kind.fields:
            table = kind.table(f.key, {**kind.start, **s})
            s[f.key] = (rnd.choice(f.choices)[0] if f.choices else rnd.random() < 0.5 if f.lo is None else rnd.choice(table) if table
                        else round(math.exp(rnd.uniform(math.log(max(f.lo, 1)), math.log(f.hi)))))
        s = kind.settle(s).s
        got = kind.read(kind.text(s), s).s
        if got != s:
            faults.append((kind.text(s), {k: (s[k], got[k]) for k in s if s[k] != got[k]}))
    assert not faults


# ---- in the scene -----------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, joints, parts, tracks, workspaces  # noqa: E402
from fresing_render.blender import parts_drives as D  # noqa: E402


@pytest.fixture(scope="module")
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene(addon):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    workspaces.use_all(bpy.context.scene)
    return bpy.context.scene


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def new(scene, kind, x=0.0, s=None):
    return parts.make(scene, kind, s, at=Matrix.Translation((x, 0, 0)))


def anywhere(rnd):
    return Matrix.Translation([rnd.uniform(-3, 3) for _ in range(3)]) @ Matrix.Rotation(rnd.uniform(0, 6), 4, Vector([rnd.random() + 0.1 for _ in range(3)]))


def named(scene, name):
    return next(o for o in scene.objects if o.get(build.PROP_NAME) == name)


def state(scene):
    """What a refused call has to leave as it was."""
    update()
    f = scene.fresing
    return {"objects": {o.name: [round(x, 5) for r in o.matrix_world for x in r] for o in scene.objects},
            "joints": {j.name: (j.follows, round(j.couple_ratio, 6), round(joints.get_value(j), 5)) for j in f.joints},
            "parts": {parts._name(r): (parts.settings(r), getattr(parts.host(r), "name", "")) for r in parts.roots(scene)},
            "tracks": len(f.tracks), "cylinders": len(f.cylinders)}


def port(root, name):
    """(its place, the way along it) in the world, the port itself."""
    update()
    p = next(q for q in D.ports(root) if q.name == name)
    return root.matrix_world @ (Vector(p.at) * 0.001), (root.matrix_world.to_3x3() @ Vector(p.along)).normalized(), p


def turning(root, name):
    """What really turns at a port: a drawn part of that sub-assembly."""
    kind, p = parts.kind_of(root), port(root, name)[2]
    moves = next(j.moves for j in kind.joints(parts.settings(root)) if j.name == p.joint)
    return next(o for k, o in parts.objects(root).items() if o.type == "MESH" and k.split("/")[0] == moves)


def lead_of(scene, root, name):
    j = D._joint_at(scene, root, port(root, name)[2].joint)
    while j.follows:
        j = joints.find(scene, j.follows)
    return j.name


def turn_of(scene, lead, obs, by=0.05):
    """How each of them turns in space (an axis times degrees) when this joint goes on ``by`` rad."""
    update()
    before, v = [o.matrix_world.to_3x3().normalized() for o in obs], joints.get_value(joints.find(scene, lead))
    joints.set_value(joints.find(scene, lead), v + by)
    update()
    out = []
    for o, R in zip(obs, before):
        axis, angle = (o.matrix_world.to_3x3().normalized() @ R.transposed()).to_quaternion().to_axis_angle()
        out.append(axis * math.degrees(angle if angle < math.pi else angle - 2 * math.pi))
    joints.set_value(joints.find(scene, lead), v)
    update()
    return out


def key(scene, root, name):
    """Where the key at this port points now, its shaft's turn included."""
    j, p = D._joint_at(scene, root, port(root, name)[2].joint), port(root, name)[2]
    R = j.motion.matrix_world.to_3x3().normalized() @ j.frame.matrix_world.to_3x3().normalized().transposed()
    return R @ (root.matrix_world.to_3x3() @ Vector(p.up)).normalized()


def fits(scene, a, pa, b, pb):
    """"" when the shaft and the bore are on one line and of one size, and turn alike, key in slot."""
    (A, za, p), (B, zb, q) = port(a, pa), port(b, pb)
    off = (B - A).cross(za).length * 1000
    if off > 0.02 or za.dot(zb) < 0.99999:
        return f"{off:.2f} mm off the shaft's line"
    if abs(p.dia - q.dia) > 0.01:
        return f"Ø {p.dia} in Ø {q.dia}"
    x, y = turn_of(scene, lead_of(scene, a, pa), [turning(a, pa), turning(b, pb)])
    if (x - y).length > 0.005 or x.length < 1e-3:
        return f"turns {tuple(x)}, the other {tuple(y)}"
    return "" if key(scene, a, pa).angle(key(scene, b, pb)) < 0.01 else "the key is beside its slot"


@pytest.mark.parametrize("on, on_port, kind, its", [
    ("motor", "shaft", "chain", "bore 1"), ("motor", "shaft", "chain", "bore 2 back"), ("motor", "shaft", "gearbox_worm", "output"),
    ("motor", "shaft", "gearbox_line", "input"), ("gearbox_worm", "output", "toothbelt", "bore 2"), ("gearbox_line", "output", "vbelt", "bore 1 back"),
    ("shaft", "end", "gears", "bore 2"), ("shaft", "start", "rack", "bore"), ("chain", "bore 2", "motor", "shaft"),
    ("vbelt", "bore 2 back", "gearbox_worm", "output"), ("motor", "shaft", "coupling", "bore 2")])
def test_put_anywhere_at_any_angle_turns_alike(scene, on, on_port, kind, its):
    rnd = random.Random(on + kind + its)
    for angle in (0.0, 37.0):
        a, b = parts.make(scene, on, None, at=anywhere(rnd)), parts.make(scene, kind, None, at=anywhere(rnd))
        parts.turn(scene, a)
        joints.set_value(joints.find(scene, lead_of(scene, a, on_port)), rnd.uniform(-2, 2))
        D.put(scene, b, a, its, on_port, angle=angle)
        held = parts.host(b)
        assert fits(scene, held, on_port if held == a else "bore 2", b, its) == ""
        if held != a:
            assert fits(scene, a, on_port, held, "bore 1") == ""


def test_a_long_train_has_the_right_ratio(scene):
    m, g, c, sh, v = (new(scene, k, 2 * i) for i, k in enumerate(("motor", "gearbox_worm", "chain", "shaft", "vbelt")))
    D.put(scene, g, m), D.put(scene, c, g), D.put(scene, sh, c, "", "bore 2"), D.put(scene, v, sh, "bore 1", "end")
    x = [w.length for w in turn_of(scene, lead_of(scene, m, "shaft"), [turning(m, "shaft"), turning(g, "output"), turning(c, "bore 2"), turning(v, "bore 2")], 1.0)]
    sc, sv = parts.settings(c), parts.settings(v)
    want = [1.0, 1 / parts.settings(g)["i"], sc["z1"] / sc["z2"], sv["d1"] / sv["d2"]]
    assert x == pytest.approx([57.2958 * math.prod(want[:i + 1]) for i in range(4)], rel=2e-3)
    assert fits(scene, c, "bore 2", sh, "start") == "" == fits(scene, sh, "end", v, "bore 1")


def test_a_running_chain_stays_on_its_wheels(scene):
    """Turned and moved, put on by its second wheel at an angle, driven through a motor that stands at some value, then changed: no roller cuts."""
    m, c = new(scene, "motor", 4), parts.make(scene, "chain", dict(z1=13, z2=21, centre=150), at=anywhere(random.Random(2)))
    parts.turn(scene, m)
    lead = lead_of(scene, m, "shaft")
    joints.set_value(joints.find(scene, lead), 1.3)
    D.run(scene, c)
    D.put(scene, c, m, "bore 2", angle=37)

    def worst(extra=0.0):
        t, s, have, out = D.track_of(scene, c), parts.settings(c), parts.objects(c), -9.0
        to = lambda M, ob: (lambda v, M: (v @ M[:3, :3].T + M[:3, 3]) * 1000)(np.array([x.co for x in ob.data.vertices]), np.array(c.matrix_world.inverted()) @ np.array(M))
        tris = lambda ob: (ob.data.calc_loop_triangles(), np.array([x.vertices for x in ob.data.loop_triangles]))[1]
        for k in range(4):
            joints.set_value(joints.find(scene, lead), 1.3 + 0.21 * k * 2 * math.pi / s["z2"])
            update()
            wheels = [next(o for n, o in have.items() if n.startswith(f"Sprocket {i}/") and o.type == "MESH") for i in (1, 2)]
            for i, w in enumerate(wheels):
                v = to(w.matrix_world, w)
                v[:, :2] = turned(v[:, :2] - (s["centre"] * i, 0), extra * 2 * math.pi / s[f"z{i + 1}"]) + (s["centre"] * i, 0)
                rim = section(v, tris(w), 0.03)
                pts = np.concatenate([dense(section(to(tracks.matrix_now(scene, t, o), o), tris(o), 0.03), 1.0) for n, o in have.items() if n.startswith("Chain/")])
                out = max(out, depth(pts, rim).max())
        joints.set_value(joints.find(scene, lead), 1.3)
        return out
    assert worst() < 0.05 and worst(0.25) > 0.5
    D.change(scene, c, dict(z1=17, z2=17))
    assert len(scene.fresing.tracks) == 1 and worst() < 0.05 and worst(0.25) > 0.5
    D.stop(scene, c)
    assert not len(scene.fresing.tracks)


# ---- faults found ----------------------------------------------------------------------------------------------------

def test_a_shaft_that_grows_takes_what_sits_on_it_along(scene):
    """"put then change sizes": a motor of another size has its shaft elsewhere and thicker – the chain stays behind in the air."""
    m, c = new(scene, "motor"), new(scene, "chain", 2)
    D.put(scene, c, m)
    D.change(scene, m, dict(h=160))
    assert fits(scene, m, "shaft", c, "bore 1") == ""


def test_other_centres_take_the_shaft_in_the_second_wheel_along(scene):
    c, sh = new(scene, "chain"), new(scene, "shaft", 2)
    D.put(scene, sh, c, "start", "bore 2")
    D.change(scene, c, dict(centre=600))
    assert fits(scene, c, "bore 2", sh, "start") == ""


def test_moved_to_another_motor_it_turns_with_that_one(scene):
    a, b, c = new(scene, "motor"), new(scene, "motor", 2), new(scene, "chain", 4)
    D.put(scene, c, a)
    D.put(scene, c, b)
    assert parts.host(c) == b and fits(scene, b, "shaft", c, "bore 1") == ""


def test_a_refused_circle_leaves_everything_as_it_was(scene):
    a, b = new(scene, "chain"), new(scene, "chain", 4)
    s1, s2 = new(scene, "shaft", 2), new(scene, "shaft", 6)
    D.put(scene, s1, a, "start", "bore 2"), D.put(scene, b, s1, "bore 1", "end"), D.put(scene, s2, b, "start", "bore 2")
    before = state(scene)
    with pytest.raises(parts.PartError):
        D.put(scene, a, s2, "bore 1", "end")
    after = state(scene)
    assert after["parts"] == before["parts"] and after["objects"] == before["objects"] and after["joints"] == before["joints"]


def test_a_belt_that_cannot_run_is_refused_whole(scene):
    """``run`` raises and has made the joints: the caller, told "refused", has no undo step for them."""
    b = new(scene, "toothbelt", 0, dict(size="3M", z1=20, z2=60, centre=150))
    before = state(scene)
    with pytest.raises(parts.PartError):
        D.run(scene, b)
    assert state(scene)["joints"] == before["joints"]


def test_a_running_chain_taken_away_leaves_no_track(scene):
    c = new(scene, "chain")
    D.run(scene, c)
    D.remove(scene, c)
    assert not len(scene.fresing.tracks) and not len(scene.objects)


@pytest.mark.parametrize("kind", ["bearing_housed", "coupling"])
def test_a_bore_that_exists_takes_the_shaft(scene, kind):
    """UCP 210 is Ø 50, and there are couplings for Ø 50: they are not taken."""
    sh, x = new(scene, "shaft"), new(scene, kind, 2)                      # Ø 50
    D.put(scene, x, sh, "" if kind == "bearing_housed" else "bore 1", "start")
    assert fits(scene, sh, "start", x, D.ports(x)[0].name) == ""


def test_a_note_says_a_word_once(scene):
    g, c = new(scene, "gearbox_worm"), new(scene, "chain", 2)
    assert "Teeth Teeth" not in D.put(scene, c, g)


@pytest.mark.parametrize("how", ["made at rest", "made with the boom up", "changed with the boom up"])
def test_a_cylinder_keeps_its_eyes_on_the_pins(scene, how):
    """Between the crane's pedestal and its boom: wherever the boom goes, each eye stays where its pin is."""
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    scene, y = bpy.context.scene, Vector((0, 1, 0))
    asm, foot_on, rod_on = named(scene, "BOOM.ASM"), named(scene, "PEDESTAL"), named(scene, "BOOM")
    joints.create(scene, "ROTATE", [asm], asm.matrix_world.translation.copy(), y, name="Boom")
    update()
    kind, foot, pin = core.get("hydraulic_cylinder"), Vector((0.3, 0, 0.2)), rod_on.matrix_world.inverted() @ Vector((0.9, 0, 1.0))
    up = lambda v: (joints.set_value(joints.find(scene, "Boom"), v), update())
    up(0.2 if how == "made with the boom up" else 0.0)
    z = rod_on.matrix_world @ pin - foot
    s = kind.drawn(kind.settle(kind.start).s, [tuple(foot * 1000), tuple((foot + z) * 1000)])[0].s
    z.normalize()
    h = parts.make(scene, "hydraulic_cylinder", s, at=Matrix.LocRotScale(foot, Matrix((y, z.cross(y), z)).transposed(), None))
    D.cylinder(scene, h, foot_on, rod_on)
    if how == "changed with the boom up":
        up(0.2)
        D.change(scene, h, dict(bore=80, rod=45))
    for v in (0.0, 0.1, 0.2, -0.1):
        up(v)
        (a, _x), (b, _y) = kind.pins(parts.settings(h))
        have = parts.objects(h)
        off = ((have["Barrel"].matrix_world @ (Vector(a) * 0.001) - foot).length, (have["Rod"].matrix_world @ (Vector(b) * 0.001) - rod_on.matrix_world @ pin).length)
        assert max(off) < 1e-4, f"boom at {v}: eyes {off[0] * 1000:.1f} and {off[1] * 1000:.1f} mm off their pins"
