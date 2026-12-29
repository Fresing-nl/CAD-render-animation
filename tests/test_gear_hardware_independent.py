"""Task 0825a, written from the brief by a tester who did not write the code: the lifting gear drawn as it is built
(``core/gear_hardware.py``) and the lug under a shackle on the app's box (``blender/gear_lug.py``). Smallest, largest and
odd sizes of every kind at both levels: closed shells, normals, table sizes, what goes through what, the kit pieces with
extreme input, and box loads hung in the app."""

import math
import os
import string

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import mesh_depth as MD  # noqa: E402
import test_lifting_in_hook_app as A  # noqa: E402
import test_lifting_rigging as R  # noqa: E402

from fresing_render.core import gear_hardware as HW, lifting_gear as LG, lifting_shapes as SH  # noqa: E402

registered = R.registered
LEVELS = (HW.NEAR, HW.FAR)
MM = 1.0                                       # the 0813 rule


# ---------------------------------------------------------------------------------------------------------------------
# helpers

def shackle_size(wll, style="bow"):
    n = LG.shackle_numbers(wll, style)
    return tuple(n[k] / 1000.0 for k in ("pin", "inside_width", "inside_length", "bow"))


def faces(m):
    P = np.asarray(m.verts, float)[np.asarray(m.tris)]
    X = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    return P, X, np.linalg.norm(X, axis=1)


def shells(m):
    """The closed pieces as meshes of their own."""
    lab = MD.pieces(m)[np.asarray(m.tris)[:, 0]]
    out = []
    for q in np.unique(lab):
        u, i = np.unique(np.asarray(m.tris)[lab == q], return_inverse=True)
        out.append(SH.Mesh(np.asarray(m.verts)[u], i.reshape(-1, 3)))
    return out


def volume(m):
    P, _X, _L = faces(m)
    P = P - np.asarray(m.verts).mean(0)
    return float(np.einsum("ij,ij->", P[:, 0], np.cross(P[:, 1], P[:, 2])) / 6)


def faults(m) -> list:
    """What is wrong with a mesh as a solid, in words."""
    V, T = np.asarray(m.verts, float), np.asarray(m.tris)
    if not np.isfinite(V).all():
        return ["points that are no numbers"]
    P, X, L = faces(m)
    longest = np.linalg.norm(P[:, [1, 2, 0]] - P, axis=2).max(1)
    bad = []
    n = int((L <= 1e-6 * np.maximum(longest, 1e-12) ** 2).sum())
    if n:
        bad.append(f"{n} of {len(T)} triangles without area")
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    key, back = E[:, 0] * len(V) + E[:, 1], E[:, 1] * len(V) + E[:, 0]
    if len(np.unique(key)) != len(key) or not np.isin(back, key).all():
        bad.append("not closed (an edge without its one neighbour)")
    inside_out = sum(volume(s) <= 0 for s in shells(m))
    if inside_out:
        bad.append(f"{inside_out} shells inside out or flat")
    C = m.attrs.get("corner") if m.attrs else None
    if C is None or np.shape(C) != (3 * len(T), 3):
        bad.append("no corner normals, 3 per triangle")
    else:
        if not np.allclose(np.linalg.norm(C, axis=1), 1.0, atol=1e-5):
            bad.append("corner normals not of length 1")
        N = np.repeat(X / np.maximum(L, 1e-300)[:, None], 3, 0)
        d = np.einsum("ij,ij->i", C, N)
        if d.min() < 0.3:
            bad.append(f"corner normals {math.degrees(math.acos(max(-1.0, d.min()))):.0f} deg off their face")
    if m.look is None or len(m.look) != len(T):
        bad.append("no look per triangle")
    return bad


def folded(m) -> int:
    """Faces that lie inside the shell they belong to (a bar bent into itself)."""
    n = 0
    for s in shells(m):
        P, X, L = faces(s)
        at = P.mean(1) + X / L[:, None] * 1e-3 * np.ptp(s.verts, 0).max()
        n += int(sum((np.abs(MD.winding(q, P)) > 0.25).sum() for q in np.array_split(at, max(1, len(at) // 400))))
    return n


def either(a, b) -> float:
    return max(MD.depth(a, b), MD.depth(b, a))


SHACKLES = {**{f"{w} t": shackle_size(w) for w in (0.5, 2.0, 4.75, 55.0, 150.0)},
            "G-209 4.75 t": (0.0224, 0.0318, 0.0715, 0.0191), "wide body 150 t": (0.108, 0.147, 0.391, 0.102)}
KINDS = {}
for _n, _s in SHACKLES.items():
    KINDS[f"bow shackle {_n}"] = lambda lv, s=_s: HW.shackle(*s, lv=lv)
for _w in (0.5, 150.0):
    KINDS[f"D shackle {_w} t"] = lambda lv, w=_w: HW.shackle(*shackle_size(w, "d"), "d", lv=lv)
    KINDS[f"screw pin shackle {_w} t"] = lambda lv, w=_w: HW.shackle(*shackle_size(w), "bow", "screw", lv)
for _d in (0.007, 0.013, 0.022):
    KINDS[f"master link {_d}"] = lambda lv, d=_d: HW.master_link(1.6 * d, 10 * d, 5.6 * d, lv)
    KINDS[f"quad set {_d}"] = lambda lv, d=_d: HW.quad_set(1.9 * d, 10 * d, 5.6 * d, 1.4 * d, 6 * d, 3.2 * d, lv)
for _d, _style in ((0.021, "clevis_self_locking"), (0.03, "eye_latch"), (0.0836, "clevis_latch"), (0.066, "eye_self_locking")):
    for _latch in (True, False):
        KINDS[f"hook {_d} {_style} {_latch}"] = lambda lv, d=_d, s=_style, k=_latch: HW.hook(d, k, s, lv)
for _d in (0.008, 0.020, 0.036, 0.048):
    KINDS[f"eye bolt M{_d * 1000:.0f}"] = lambda lv, d=_d: HW.eye_bolt(d, lv)
    KINDS[f"swivel point M{_d * 1000:.0f}"] = lambda lv, d=_d: HW.swivel_point(d, lv)
for _w in (0.05, 0.5, 5.0, 150.0):
    KINDS[f"swivel {_w} t"] = lambda lv, w=_w: HW.swivel(w, lv)
    KINDS[f"padeye {_w} t"] = lambda lv, w=_w: HW.padeye(w, True, lv)
    KINDS[f"padeye without base {_w} t"] = lambda lv, w=_w: HW.padeye(w, False, lv)
for _w in (0.5, 5.0, 150.0):
    KINDS[f"lug {_w} t"] = lambda lv, w=_w: HW.lug(*shackle_size(w)[:2], lv)


# ---------------------------------------------------------------------------------------------------------------------
# solids

@pytest.mark.parametrize("lv", LEVELS)
@pytest.mark.parametrize("name", list(KINDS))
def test_every_piece_is_a_closed_solid(name, lv):
    assert faults(KINDS[name](lv)) == []


def test_far_is_lighter_than_near():
    for name, make in KINDS.items():
        assert len(make(HW.FAR).tris) < 0.6 * len(make(HW.NEAR).tris), name


def test_far_is_as_big_as_near():
    """Seen from afar the piece must not jump: 6 % of its size at most."""
    for name, make in KINDS.items():
        a, b = make(HW.NEAR), make(HW.FAR)
        off = max(np.abs(a.verts.min(0) - b.verts.min(0)).max(), np.abs(a.verts.max(0) - b.verts.max(0)).max())
        assert off < 0.06 * np.ptp(a.verts, 0).max(), (name, round(off * 1000, 1))


def test_round_faces_smooth_and_flat_faces_flat():
    m = HW.master_link(0.0208, 0.13, 0.0728)                              # round all over: one normal a point
    got = {}
    for v, n in zip(np.asarray(m.tris).ravel(), m.attrs["corner"]):
        assert float(got.setdefault(int(v), n) @ n) > 0.999
    assert len(got) == len(m.verts)
    for m in (HW.padeye(5.0), HW.lug(0.03, 0.048), HW.load_plate(["WLL 10 t"], 0.2)):
        P, X, L = faces(m)
        flat = np.abs(X[:, 1]) > 0.99999 * L                                # the plate's two sides
        for k in np.argsort(np.where(flat, L, 0.0))[-4:]:                  # the biggest triangles there
            c = m.attrs["corner"][3 * k: 3 * k + 3]
            assert (c @ (X[k] / L[k]) > 0.9999).all()


@pytest.mark.parametrize("size", [(0.0224, 0.0318, 0.0715, 0.0191), (0.0214, 0.0342, 0.0833, 0.0182), (0.12, 0.192, 0.468, 0.102),
                                  (0.0224, 0.0318, 0.0605, 0.0191),        # a standard 4.75 t D shackle, drawn with a bow by the app
                                  (0.050, 0.080, 0.125, 0.042), (0.050, 0.100, 0.150, 0.040)], ids=str)
def test_a_shackles_bow_does_not_bend_into_itself(size):
    assert folded(shells(HW.shackle(*size))[0]) == 0                       # (the body: eyes, shank and bow)


# ---------------------------------------------------------------------------------------------------------------------
# sizes

DIN = {8: (36, 20, 20, 36, 13), 10: (45, 25, 25, 45, 17), 12: (54, 30, 30, 53, 20.5), 16: (63, 35, 35, 62, 27), 20: (72, 40, 40, 71, 30),
       24: (90, 50, 50, 90, 36), 30: (108, 60, 65, 109, 45), 36: (126, 70, 75, 128, 54)}   # ring out, in, collar, height, shank


@pytest.mark.parametrize("lv", LEVELS)
@pytest.mark.parametrize("size", list(DIN))
def test_eye_bolt_after_din_580(size, lv):
    out, inn, _collar, high, shank = DIN[size]
    m = HW.eye_bolt(size / 1000.0, lv)
    V = m.verts * 1000
    zc = high - out / 2
    tol = 0.04 if lv == HW.NEAR else 0.14                                  # (far: a ring of a few straight pieces)
    assert abs(np.ptp(V[:, 1]) - out) < tol * out and abs(V[:, 2].max() - high) < tol * out
    assert abs(-V[:, 2].min() - shank) < 0.5
    assert np.allclose(m.points["eye"], (0, 0, zc / 1000.0), atol=1e-4)
    ring = V[V[:, 2] > zc]
    assert abs(np.hypot(ring[:, 1], ring[:, 2] - zc).min() - inn / 2) < tol * inn


@pytest.mark.parametrize("name", list(SHACKLES))
def test_shackle_sizes(name):
    pin, jaw, inside, bar = SHACKLES[name]
    m = HW.shackle(pin, jaw, inside, bar)
    body, rod = shells(m)[:2]
    if np.ptp(rod.verts[:, 0]) < np.ptp(body.verts[:, 0]) * 0.8 or np.ptp(body.verts[:, 2]) < inside:
        pytest.fail("the body and the pin are not the first two shells")
    near = body.verts[(np.abs(body.verts[:, 2]) < 0.6 * pin) & (np.abs(body.verts[:, 1]) < 0.6 * pin)]
    got = near[near[:, 0] > 0][:, 0].min() - near[near[:, 0] < 0][:, 0].max()
    assert abs(got - jaw) < 0.03 * jaw                                     # between the eyes
    top = body.verts[np.abs(body.verts[:, 0]) < 0.02 * jaw]
    assert abs(top[top[:, 2] > pin][:, 2].min() - inside) < 0.01 * inside  # pin's middle to the bowl
    r = rod.verts[np.abs(rod.verts[:, 0]) < jaw / 2 + 0.5 * pin]
    assert r is not None and abs(2 * np.hypot(rod.verts[:, 1], rod.verts[:, 2]).max() - pin) < 0.05 * pin or \
        np.hypot(rod.verts[:, 1], rod.verts[:, 2]).max() >= pin / 2 * 0.97
    outer = np.abs(body.verts[:, 0]).max()
    assert rod.verts[:, 0].min() < -near[:, 0].max() and rod.verts[:, 0].max() > near[:, 0].max()   # through both eyes
    assert outer >= near[:, 0].max()


@pytest.mark.parametrize("name", list(SHACKLES))
def test_head_and_nut_bear_on_the_eyes(name):
    """No more than 1 mm between the eye's outer face and what holds the pin – nor deeper than 1 mm in it."""
    pin = SHACKLES[name][0]
    ps = shells(HW.shackle(*SHACKLES[name]))
    P, X, L = faces(ps[0])
    c = P.mean(1)
    face = np.abs(c[(np.abs(X[:, 0] / L) > 0.999) & (np.hypot(c[:, 1], c[:, 2]) < pin), 0]).max()    # the eye's flat outside
    head, nut = ps[2], ps[3]
    assert np.hypot(head.verts[:, 1], head.verts[:, 2]).max() > 0.75 * pin < np.hypot(nut.verts[:, 1], nut.verts[:, 2]).max()
    gaps = [(-face - head.verts[:, 0].max()) * 1000, (nut.verts[:, 0].min() - face) * 1000]
    assert max(gaps) <= MM and min(gaps) >= -MM


@pytest.mark.parametrize("name", list(SHACKLES))
def test_head_and_nut_clear_the_bow(name):
    ps = shells(HW.shackle(*SHACKLES[name]))
    assert max(either(s, ps[0]) for s in ps[2:]) <= MM


@pytest.mark.parametrize("wll,chain", [(2.0, 7), (4.75, 13), (8.5, 16), (12.0, 22)])
def test_a_chain_link_fits_the_bowl(wll, chain):
    s, d = shackle_size(wll), chain / 1000.0
    M = np.array([[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 1, s[2] - 2.5 * d], [0, 0, 0, 1.0]])    # its bar just under the crown
    link = SH.chain_link(d).moved(M)
    for lv in LEVELS:
        assert either(HW.shackle(*s, lv=lv), link) <= MM


@pytest.mark.parametrize("d", [0.021, 0.03, 0.066, 0.0836])
def test_hook_bowl_is_the_seat(d):
    seat = SH.hook_seat(d)
    m = HW.hook(d)
    body = max(shells(m), key=lambda s: len(s.tris) * np.ptp(s.verts[:, 2])).verts
    lo = body[(np.abs(body[:, 1]) < 0.02 * d) & (np.abs(body[:, 0]) < 0.12 * d) & (body[:, 2] < 0.5 * d)]
    inner = lo[:, 2].max()
    assert abs(inner - (seat["radius"] - seat["drop"])) < 0.02 * d         # the seat's bar: its top is the bowl's floor
    assert np.allclose(m.points["seat"], 0)


@pytest.mark.parametrize("lv", LEVELS)
@pytest.mark.parametrize("d", [0.007, 0.022])
def test_master_link_inside(d, lv):
    bar, L, W = 1.6 * d, 10 * d, 5.6 * d
    v = HW.master_link(bar, L, W, lv).verts
    mid = v[np.abs(v[:, 2]) < (0.2 if lv == HW.NEAR else 0.35) * L]
    end = v[np.abs(v[:, 0]) < 0.02 * W]
    tol = 0.01 if lv == HW.NEAR else 0.06
    assert len(mid) and abs(2 * np.abs(mid[:, 0]).min() - W) < tol * W
    assert len(end) and abs(2 * np.abs(end[:, 2]).min() - L) < tol * L


def test_quad_sets_links_hang_free():
    for d in (0.007, 0.022):
        for lv in LEVELS:
            ps = shells(HW.quad_set(1.9 * d, 10 * d, 5.6 * d, 1.4 * d, 6 * d, 3.2 * d, lv))
            big = [p for p in ps if np.ptp(p.verts, 0).max() > 4 * d]
            assert len(big) == 3
            assert max(either(a, b) for i, a in enumerate(big) for b in big[:i]) <= MM


@pytest.mark.parametrize("make,size,points", [
    # the numbers of the drawings before this task: what hangs on these pieces hangs where it hung
    (SH.shackle, (0.03, 0.048, 0.117, 0.0255), {"pin": (0, 0, 0), "crown": (0, 0, 0.117)}),
    (SH.hook, (0.03,), {"seat": (0, 0, 0), "top": (0, 0, 0.0975)}),
    (SH.master_link, (0.02, 0.18, 0.1), {"top": (0, 0, 0.09), "bottom": (0, 0, -0.09)}),
    (SH.padeye, (5.0,), {"eye": (0, 0, 0.08546), "base": (0, 0, 0)}),
    (SH.swivel, (5.0,), {"top": (0, 0, 0), "bottom": (0, 0, -0.17969)}),
    (SH.swivel_point, (0.02,), {"eye": (0, 0, 0.03)})], ids=lambda x: getattr(x, "__name__", ""))
def test_points_stay_where_they_were(make, size, points):
    m = make(*size)
    for k, at in points.items():
        assert np.allclose(m.points[k], at, atol=2e-5), k


# ---------------------------------------------------------------------------------------------------------------------
# a shackle on a lug and on a padeye

def on_pin(size, eye, phi, lv):
    """The shackle with its pin through a hole along y at ``eye``, leaning ``phi`` degrees from upright."""
    M = np.array([[0, -1, 0, eye[0]], [1, 0, 0, eye[1]], [0, 0, 1, eye[2]], [0, 0, 0, 1.0]])
    return HW.shackle(*size, lv=lv).moved(M @ SH.rot((1, 0, 0), math.radians(phi)))


@pytest.mark.parametrize("name", ["0.5 t", "4.75 t", "150.0 t", "G-209 4.75 t", "wide body 150 t"])
def test_a_shackle_turns_on_its_lug_clear_of_the_box(name):
    size = SHACKLES[name]
    pin, jaw = size[:2]
    for lv in LEVELS:
        lug = HW.lug(pin, jaw, lv)
        body = lug.verts[np.unique(lug.tris[lug.look == HW.BODY])]
        assert np.ptp(body[:, 1]) < jaw
        assert abs(body[:, 2].min()) < 1e-3                                # stands on the face (its weld may bite in)
        assert lug.verts[:, 2].min() > -0.2 * pin
        for phi in (-75, -40, 0, 30, 60, 75, 90):
            sh = on_pin(size, (0, 0, HW.lug_height(pin)), phi, lv)
            assert sh.verts[:, 2].min() > 0.0, (lv, phi, "in the box")
            assert either(sh, lug) <= MM, (lv, phi)


def test_padeye_and_its_shackle():
    from fresing_render.blender import lifting_inhook as HK
    for wll in (0.05, 0.5, 5.0, 150.0):
        size = HK.lug_shackle(wll)
        for lv in LEVELS:
            pe = HW.padeye(wll, True, lv)
            eye = np.asarray(pe.points["eye"])
            v = pe.verts[np.abs(pe.verts[:, 1]) < 3 * size[0]]
            r = np.hypot(v[:, 0] - eye[0], v[:, 2] - eye[2]).min()
            assert r > size[0] / 2                                         # the pin goes in
            for phi in (0, 45, 75):
                assert either(on_pin(size, eye, phi, lv), pe) <= MM, (wll, lv, phi)


# ---------------------------------------------------------------------------------------------------------------------
# the kit's pieces

LONG = "WLL 10 t at 45 deg - S/N 0000123456789 - inspected 2026-12 " * 6


@pytest.mark.parametrize("lv", LEVELS)
@pytest.mark.parametrize("lines", [[], "", [""], ["", ""], "???", "\u20ac \u4e2d", ".", LONG, ["MAX 10 t"] * 12], ids=lambda x: repr(x)[:12])
def test_load_plate_takes_any_text(lines, lv):
    m = HW.load_plate(lines, 0.2, lv)
    assert faults(m) == []
    w, t, h = m.points["size"]
    ink = m.verts[np.unique(m.tris[m.look == HW.INK])] if (m.look == HW.INK).any() else np.zeros((1, 3))
    assert np.abs(ink[:, 0]).max() < w / 2 and np.abs(ink[:, 2]).max() < h / 2       # the text stays on the plate


@pytest.mark.parametrize("lv", LEVELS)
@pytest.mark.parametrize("text", ["8 t", "", " ", "???", LONG], ids=lambda x: repr(x)[:8])
def test_tag_takes_any_text(text, lv):
    assert faults(HW.tag(text, 0.06, lv)) == []


def test_letters():
    assert HW.letters("", 0.01, 0.001) is None and HW.letters("  ", 0.01, 0.001) is None
    left_out = [c for c in string.ascii_letters + string.digits + ".,:-/%+()" if HW.letters(c, 0.01, 0.001) is None]
    assert left_out == []                                                  # a letter left out makes another word
    for c in string.ascii_uppercase + string.digits:
        m = HW.letters(c, 0.01, 0.001)
        assert faults(HW.SH.Mesh(m.verts, m.tris, {}, HW.crisp(m).attrs, m.look)) == [], c


@pytest.mark.parametrize("lv", LEVELS)
@pytest.mark.parametrize("d,grip,nut", [(0.004, 0.002, True), (0.1, 0.5, True), (0.02, 0.04, False), (0.008, 0.0, True), (0.008, 0.0, False)])
def test_bolt(d, grip, nut, lv):
    assert faults(HW.bolt(d, grip, lv, nut)) == []


def test_washer():
    for d in (0.003, 0.1):
        for lv in LEVELS:
            m = HW.washer(d, lv)
            assert faults(HW.crisp(m)) == []


PATHS = {"two points": ([(0, 0, 0), (0.1, 0, 0)], False), "upright": ([(0, 0, 0), (0, 0, 0.1)], False),
         "a point twice": ([(0, 0, 0), (0.05, 0, 0), (0.05, 0, 0), (0.1, 0, 0)], False),
         "ring": ([(0.05 * math.cos(a), 0.05 * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)], True),
         "square": ([(0, 0, 0), (0.1, 0, 0), (0.1, 0.1, 0), (0, 0.1, 0)], True),
         "corner": ([(0, 0, 0), (0.1, 0, 0), (0.1, 0.1, 0)], False)}


@pytest.mark.parametrize("lv", LEVELS)
@pytest.mark.parametrize("name", list(PATHS))
def test_weld_bead(name, lv):
    path, closed = PATHS[name]
    for leg in (0.0002, 0.005):
        assert faults(HW.bead(np.array(path, float), leg, closed, lv)) == [], leg


@pytest.mark.parametrize("length,height", [(1.0, 0.1), (0.1, 0.1), (5.0, 0.05), (0.1, 1.0), (0.001, 1.0)])
def test_stripes_stay_in_their_field(length, height):
    m = HW.stripes(length, height)
    assert faults(m) == []
    assert np.abs(m.verts[:, 0]).max() <= length / 2 + 1e-6 and np.abs(m.verts[:, 2]).max() <= height / 2 + 1e-6


def test_a_changed_copy_leaves_the_next_one_alone():
    for make in (lambda: HW.shackle(0.03, 0.048, 0.117, 0.0255), lambda: HW.hook(0.03), lambda: HW.eye_bolt(0.02), lambda: HW.lug(0.03, 0.048),
                 lambda: HW.padeye(5.0), lambda: HW.swivel(5.0), lambda: HW.master_link(0.02, 0.18, 0.1), lambda: HW.swivel_point(0.02),
                 lambda: HW.load_plate("8 t", 0.2), lambda: HW.tag("8 t", 0.06)):
        a = make()
        kept = a.verts.copy(), a.tris.copy(), a.look.copy(), a.attrs["corner"].copy(), {k: np.array(v) for k, v in a.points.items()}
        a.verts += 1.0
        a.tris[:] = 0
        a.look[:] = 3
        a.attrs["corner"][:] = 0
        for k in list(a.points):
            np.asarray(a.points[k])[...] = 7.0
        a.points["new"] = 1
        b = make()
        assert (b.verts == kept[0]).all() and (b.tris == kept[1]).all() and (b.look == kept[2]).all()
        assert (b.attrs["corner"] == kept[3]).all() and set(b.points) == set(kept[4])
        assert all(np.array_equal(b.points[k], v) for k, v in kept[4].items())


# ---------------------------------------------------------------------------------------------------------------------
# in the app: a box on the hook

def rigid(P, Q):
    """The place (4 x 4) that takes P onto Q, and how far a point is off (m)."""
    a, b = P.mean(0), Q.mean(0)
    U, _s, V = np.linalg.svd((P - a).T @ (Q - b))
    X = V.T @ np.diag([1, 1, np.linalg.det(V.T @ U.T)]) @ U.T
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = X, b - X @ a
    return M, float(np.abs(P @ X.T + M[:3, 3] - Q).max())


def near_slot(ob, name):
    """Points (world) and triangles of an object's near level in the slot of the material ``name``."""
    me, n = ob.data, len(ob.data.polygons)
    me.calc_loop_triangles()
    lv, mi, V, T = np.zeros(n, int), np.zeros(n, int), np.zeros(3 * len(me.vertices)), np.zeros(3 * len(me.loop_triangles), int)
    me.attributes["fr_lod"].data.foreach_get("value", lv)
    me.polygons.foreach_get("material_index", mi)
    me.vertices.foreach_get("co", V)
    me.loop_triangles.foreach_get("vertices", T)
    W = np.array(ob.matrix_world)
    k = [i for i, m in enumerate(me.materials) if m is not None and m.name == name]
    T = T.reshape(-1, 3)[(lv == 1) & np.isin(mi, k)]
    return V.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3], T


def body_points(m):
    return m.verts[np.unique(m.tris[m.look == HW.BODY])]


def places(ld, lug_ob, sh_ob):
    """Where the drawn lug (None: none) and the drawn shackle stand, by their points."""
    from fresing_render.blender import lifting_inhook as HK
    _BL, RG, _RP = R._mods()
    size = HK.shackle_size(RG.shackle_of(ld))
    V, T = near_slot(sh_ob, RG._mat("shackle").name)
    S, off = rigid(body_points(HW.shackle(*size)), V[np.unique(T)])
    assert off < 1e-4
    V, T = near_slot(lug_ob, RG._mat("spreader").name)
    if not len(T):
        return size, None, S
    b = body_points(HW.lug(*size[:2]))
    L, off = rigid(b, V[np.unique(T)][:len(b)])
    assert off < 1e-4
    return size, L, S


def in_box(ld, ob, slots=("shackle",)) -> float:
    """How deep the near level of an object's slots stands in the load's box, mm (0: clear)."""
    _BL, RG, _RP = R._mods()
    B = np.array([list(v) for v in ld.box.bound_box])
    M = np.array(ld.box.matrix_world)
    deep = 0.0
    for s in slots:
        V, T = near_slot(ob, RG._mat(s).name)
        if len(T):
            v = (V[np.unique(T)] - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T
            e = np.linalg.norm(M[:3, :3], axis=0)
            deep = max(deep, float((np.minimum(v - B.min(0), B.max(0) - v) * e).min(1).max()) * 1000)
    return deep


def hung(ld, normals):
    """Every lift point's lug and shackle, checked. ``normals``: the box's own way out per point, None = no lug."""
    bpy.context.view_layer.update()
    W = np.array(ld.box.matrix_world)
    by = {r.obj.name.split()[-1]: r.obj for r in ld.rig_objects if r.obj is not None and r.obj.name.startswith("FR shackle")}
    assert len(by) == len(ld.points)
    for p, n in zip(ld.points, normals):
        ob = by[p.name]
        size, L, S = places(ld, ob, ob)
        at = (W @ np.r_[np.array(p.co), 1.0])[:3]
        if n is None:
            assert L is None and np.linalg.norm(S[:3, 3] - at) < 1e-4
            continue
        n = np.linalg.inv(W[:3, :3]).T @ n
        n /= np.linalg.norm(n)
        assert L is not None, f"no lug at {p.name}"
        assert np.linalg.norm(L[:3, 3] - at) < 1e-4                        # stands on the point
        assert L[:3, 2] @ n > 0.99999                                      # square on the face
        eye = L[:3, 3] + n * HW.lug_height(size[0])
        assert np.linalg.norm(eye - S[:3, 3]) < 1e-4                       # its hole on the shackle's pin
        assert abs(L[:3, 1] @ S[:3, 0]) > 0.9999                           # and along it


X, Y, Z = 1.3, 0.8, A.SIZE[2]
UP, LEFT, RIGHT = np.array([0, 0, 1.0]), np.array([-1.0, 0, 0]), np.array([1.0, 0, 0])


def hang(points, rot=None, scale=None, change=None, mass=4.0):
    BL, RG, _RP = R._mods()
    sc, c = A.crane_scene("AT-40")
    ld = BL.new_box(sc, A.SIZE, mass, location=(6.0, 0.0, 0.0))
    if rot:
        ld.box.rotation_euler = [math.radians(a) for a in rot]
    if scale:
        ld.box.scale = scale
    BL._update()
    ld.box.location.z -= min((ld.box.matrix_world @ __import__("mathutils").Vector(v)).z for v in ld.box.bound_box)
    BL._update()
    W = np.array(ld.box.matrix_world)
    for p in points:
        RG.add_point(sc, ld, ld.box, (W @ np.r_[p, 1.0])[:3])
    if change:
        change(ld)
    ld.leg_length = 3.0
    ld.sling = A.sling(mass, len(points), "chain").path
    over(sc, c, ld)
    RG.hang(sc, c, ld)
    return sc, c, ld


def over(sc, c, ld):
    BL, _RG, _RP = R._mods()
    p = BL.above_load(sc, ld)
    p[2] += 7.0
    a = BL.hook_to(sc, c, p, ld)
    assert a.ok, a.reason
    BL._update()


def gear(ld):
    return [r.obj for r in ld.rig_objects if r.obj is not None]


def clear(sc, c, ld):
    assert A.inside_another(sc, c, gear(ld)) == []
    for ob in gear(ld):
        if ob.name.startswith("FR shackle"):
            assert in_box(ld, ob) <= MM


@pytest.mark.parametrize("n", [1, 3, 4])
def test_box_on_the_hook_by_its_top(n):
    sc, c, ld = hang([(a, b, Z) for a, b in A.spots(n)])
    hung(ld, [UP] * n)
    clear(sc, c, ld)


def test_tilted_and_scaled_box():
    sc, c, ld = hang([(-X, 0, Z), (X, 0, Z)], rot=(10, 25, 0), scale=(1.5, 1.0, 0.5))
    hung(ld, [UP] * 2)
    clear(sc, c, ld)


def test_points_on_side_faces_with_a_spreader():
    sc, c, ld = hang([(-1.5, 0, 0.9), (1.5, 0, 0.9)], change=lambda ld: setattr(ld, "spreader", "builtin:SB-10"))
    hung(ld, [LEFT, RIGHT])
    clear(sc, c, ld)


def test_a_point_in_a_hole_and_one_inside_the_box_get_no_lug():
    def change(ld):
        ld.points[0].axis = (0, 1, 0)
        ld.points[1].co = (X, 0, Z - 0.02)
    _sc, _c, ld = hang([(-X, 0, Z), (X, 0, Z)], change=change)
    hung(ld, [None, None])


def test_hang_another_shackle_set_down_hang_again_and_remove():
    BL, RG, _RP = R._mods()
    sc, c, ld = hang([(-X, 0, Z), (X, 0, Z)])
    n = len(bpy.data.objects), len(bpy.data.meshes)
    kinds = [i.path for i in LG.builtins() if i.kind == "shackle"]
    legs = None
    for path in (kinds[-1], kinds[0]):                                     # the largest there is, then the smallest
        ld.shackle = path
        assert RG.stale(sc, ld)
        h = RG.hang(sc, c, ld)
        hung(ld, [UP] * 2)
        got = [round(lg.length, 5) for lg in h.legs]
        assert legs in (None, got)                                         # the legs stay as long as they are
        legs = got
    RG.set_down(sc, ld)
    hung(ld, [UP] * 2)
    assert abs(min((ld.box.matrix_world @ __import__("mathutils").Vector(v)).z for v in ld.box.bound_box)) < 0.011
    over(sc, c, ld)
    RG.hang(sc, c, ld)
    hung(ld, [UP] * 2)
    clear(sc, c, ld)
    assert (len(bpy.data.objects), len(bpy.data.meshes)) == n
    RG.remove(sc, ld)
    BL._update()
    assert not [o.name for o in bpy.data.objects if o.name.startswith(("FR shackle", "FR sling", "FR master link"))]
    assert len(ld.points) == 2


def test_a_load_that_is_not_the_apps_box_gets_no_lug():
    from fresing_render.blender import gear_lug
    _BL, RG, _RP = R._mods()
    sc = R._new()
    R._crane(sc)
    ld = R._skid(sc)
    assert len(ld.points) and not gear_lug.any_on(ld)
    for p in ld.points:
        assert np.allclose(RG.pin_world(ld, p), RG.point_world(p))


def test_a_beam_on_two_cranes():
    import test_lifting_multi_app as M
    from fresing_render.blender import lifting_multi as ML
    from fresing_render.core import lifting_multi as MM_
    sc, _c1, _c2, ld, it = M._two_cranes_and_a_beam()
    ML.propose(sc, it, MM_.tandem_poses(ML.core_lift(sc, it, with_motions=False), lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    master = next(m for m in sc.fresing.lead_motions if m.name == it.name)
    z = []
    for at in (0, 45, 100):
        master.position = at
        bpy.context.view_layer.update()
        W = np.array(ld.box.matrix_world)
        z.append(W[2, 3])
        for name, p in (("West A", ld.points[0]), ("East B", ld.points[1])):
            lug, sh = (bpy.data.objects[f"FR multi gear {it.name} {name} {k}"] for k in ("lug", "shackle"))
            size, L, S = places(ld, lug, sh)
            foot = (W @ np.r_[np.array(p.co), 1.0])[:3]
            assert np.linalg.norm(L[:3, 3] - foot) < 1e-4
            assert np.linalg.norm(L[:3, 3] + L[:3, 2] * HW.lug_height(size[0]) - S[:3, 3]) < 1e-3
            assert either(A.near_mesh(sh), A.near_mesh(lug)) <= MM and in_box(ld, sh) <= MM
    assert max(z) - min(z) > 0.3                                           # it did move


def test_a_new_box_of_the_same_name_is_read_anew():
    """Not of this task: a box taken out and made again in another size kept the old one's points."""
    from fresing_render.blender import lifting_wrap
    BL, _RG, _RP = R._mods()
    sc = R._new(None)
    a = BL.new_box(sc, (3, 2, 1), 2.0, name="Q")
    lifting_wrap.mesh_local(a.box)
    BL.remove_load(sc, a)
    b = BL.new_box(sc, (6, 2, 1), 2.0, name="Q")
    assert abs(np.ptp(lifting_wrap.mesh_local(b.box)[0][:, 0]) - 6.0) < 1e-6
