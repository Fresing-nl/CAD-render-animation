"""Task 0836e3: the eight cars – each a sound shape as large as the real one it was measured from, its glass in its posts, its doors on hinges, its lamps where the law wants them."""
import bpy  # noqa: F401 – brings mathutils
import manifold3d as m3
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import car_frame as F
from fresing_render.core.vehicles import car_kit as K
from fresing_render.core.vehicles import kit, looks, van_kit
from fresing_render.core.vehicles import slots as SL

# length, width, height, wheelbase, width over the mirrors (tasks/0836/REF-cars.md)
REAL = {"small": (3.600, 1.645, 1.489, 2.420, 1.910), "hatchback": (4.284, 1.789, 1.470, 2.628, 2.073), "estate": (4.917, 1.851, 1.500, 2.839, 2.090), "saloon": (4.709, 1.827, 1.440, 2.851, 2.068),
        "electric_small": (4.261, 1.809, 1.562, 2.768, 2.070), "electric_large": (4.961, 1.862, 1.537, 2.969, 2.141), "people": (4.527, 1.829, 1.628, 2.786, 2.087), "old": (3.985, 1.665, 1.415, 2.473, 1.880)}
LIMIT = {"close": (200000, 145000), "near": (60000, 48500), "light": (12000, 9000), "distant": (1500, 1500)}                 # triangles: all of it, without its wheels
ON_TOP = ("AERIAL", "ROOF RAIL", "SHARK FIN", "ROOF FIN", "TAXI", "SIGN")


def text(name, **more):
    return V.new("car", design="car_" + name, seed=1, **more)


@pytest.fixture(scope="module")
def near():
    got = {}

    def make(name):
        if name not in got:
            sp = text(name)
            got[name] = V.design_of(sp).make(sp, "near")
        return got[name]
    return make


def test_there_are_eight_and_none_is_offered_yet():
    assert {d.id for d in V.designs_of("car", offered=False)} >= {"car_" + n for n in REAL}
    assert not [d.id for d in V.designs_of("car") if d.id.removeprefix("car_") in REAL]


@pytest.mark.parametrize("name", REAL)
def test_as_large_as_the_real_one(near, name):
    long, wide, high, base, mirrors = REAL[name]
    m = near(name)
    skin = np.concatenate([p.V for p in m.parts if not p.node.startswith("wheel") and "MIRROR" not in p.name and not p.name.startswith(ON_TOP)])
    paint = np.concatenate([p.V[np.unique(p.T)] for p in m.parts if p.mat == "body" and "MIRROR" not in p.name and "HANDLE" not in p.name])
    assert abs(np.ptp(skin[:, 0]) - long) < .02 * long
    assert abs(np.ptp(paint[:, 1]) - wide) < .02 * wide
    assert abs(skin[:, 2].max() - high) < .030
    assert abs(m.axles[0].x - m.axles[1].x - base) < .008
    ears = np.concatenate([p.V for p in m.parts if p.name.startswith("MIRROR")])
    assert abs(np.ptp(ears[:, 1]) - mirrors) < .02 * mirrors
    assert -.013 < min(p.V[:, 2].min() for p in m.parts) < .01


def further_away(sp):
    """``distant``: from Traffic's, until the frame has the level (0885a) – as ``tools/van_sheet.made``."""
    car = F.FRAME.layout(sp).pieces()[0]
    m = V.design_of(sp).make(sp, "light")
    own = car.module.distant(car.v.at("light", False))
    return kit.Model(own.parts + van_kit.distant_wheels([p for p in m.parts if p.node.startswith("wheel")]), lamps=m.lamps, axles=m.axles)


@pytest.mark.parametrize("name,level", [(n, q) for n in REAL for q in LIMIT if q != "close" or n in ("saloon", "people")])       # (Close-up takes long: two show it)
def test_sound_and_within_its_triangles(near, name, level):
    sp = text(name)
    m = near(name) if level == "near" else further_away(sp) if level == "distant" else V.design_of(sp).make(sp, level)
    for p in m.parts:
        assert np.isfinite(p.V).all() and np.isfinite(p.N).all() and p.T.max() < len(p.V), p.name
        assert p.mat in looks.KEYS, (p.name, p.mat)
    most, body = LIMIT[level]
    assert kit.triangles(m.parts) <= most and kit.triangles([p for p in m.parts if not p.node.startswith("wheel")]) <= body
    assert {"dipped", "indicator", "tail", "stop"} <= {q.kind for q in m.lamps}


def _where(poly, z, pick):
    P = np.asarray(poly, float)
    r = [a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(P, np.roll(P, -1, 0)) if (a[1] - z) * (b[1] - z) < 0]
    return pick(r) if r else None


@pytest.mark.parametrize("name", REAL)
def test_skin_is_one_piece_and_the_front_post_has_a_width(name):
    """The screen and the side window come from two photos: between them stands a painted post, 3 cm and more each way."""
    c = F.module("car", name).car
    f = K.CarForm(**c.form)
    P, Q = f.mesh(.046)
    T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    M = m3.Manifold(m3.Mesh(P.astype(np.float32), T.astype(np.uint32)))
    assert M.status() == m3.Error.NoError and len(M.decompose()) == 1
    screen = K.sym(c.screen)
    top = max(q[1] for q in c.screen) - .09
    for z in np.arange(min(q[1] for q in c.glass) + .10, top, .05):
        y, x = _where(screen, z, max), _where(c.glass, z, max)
        if y is None or x is None:
            continue
        xs, ys = np.linspace(1, -1.6, 1301), np.linspace(1.1, .3, 801)
        at = xs[np.argmax(f.field(np.stack([xs, 0 * xs + y, 0 * xs + z], 1)) < 0)]
        side = ys[np.argmax(f.field(np.stack([0 * ys + x, ys, 0 * ys + z], 1)) < 0)]
        assert at - x > .015 and side - y > .025 and np.hypot(at - x, side - y) > .040, (round(float(z), 2), at - x, side - y)


@pytest.mark.parametrize("name", REAL)
def test_its_slots_are_right_and_have_a_choice(name):
    t = F.module("car", name)
    v = F.FRAME.layout(text(name)).shell_values()
    assert SL.check_type(t, v, F.modules("part")) == []
    assert {"headlamps", "taillamps", "mirrors", "handles", "plateholder"} <= {s.id for s in t.slots}


@pytest.mark.parametrize("name", ["small", "saloon", "old"])
def test_another_part_keeps_its_place(name):
    """As ``tests/test_slots.py`` asks of the vans and trucks: every part the slots offer fits its place or is refused with a reason."""
    sp, seen, bad = text(name), 0, []
    for f in V.fields(sp):
        for o in f.options if f.id in SL.SLOTS else ():
            if o.id in (SL.STANDARD, SL.NONE):
                continue
            if V.why_not(sp, f.id, o.id):
                continue
            a = F.FRAME.layout(V.change(sp, **{f.id: o.id}))
            for g in a.parts:
                bad += [f"{f.id} = {o.id}, {g.slot.id}: {x}" for x in SL.check_part(g.part, g.slot, g.v, F.BUDGET)]
            seen += 1
    assert not bad and seen >= 3, bad


@pytest.mark.parametrize("name", ["small", "estate", "saloon"])
def test_doors_turn_on_their_hinges(name):
    sp = text(name)
    m = V.design_of(sp).make(sp, "near", split=True)
    nodes = {p.node for p in m.parts}
    want = {"door_fl", "door_fr", "tailgate"} | ({"door_rl", "door_rr"} if len(F.module("car", name).car.doors) > 1 else set())
    assert want <= nodes
    for n in want - {"tailgate"}:
        P = np.concatenate([p.V for p in m.parts if p.node == n])
        glass = [p for p in m.parts if p.node == n and p.name.startswith("DOOR GLASS")]
        assert glass and np.ptp(P[:, 0]) > .5 and np.ptp(P[:, 2]) > .8
        assert abs(m.doors[n].pivot[0] - P[:, 0].max()) < .18                                                # (hinged at its front edge)


@pytest.mark.parametrize("name", ["hatchback", "estate"])
def test_what_can_be_put_on(name):
    lo = {f.id: [o.id for o in f.options] for f in V.fields(text(name))}
    for key, values in (("sign", ("taxi", "school")), ("on_roof", ("bars", "box")), ("tow", ("ball",))):
        for q in values:
            assert q in lo[key]
            sp = text(name, **{key: q})
            assert not V.problems(sp)
            assert kit.triangles(V.design_of(sp).make(sp, "light").parts) <= 12000 + 400


def test_the_glass_is_where_the_real_one_has_it():
    """Within 30 mm, and 2° for a slope (the brief), on two of them; ``tools/car_measure.py`` says it for all eight."""
    import importlib.util
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("car_measure", os.path.join(root, "tools", "car_measure.py"))
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    for name in ("estate", "old"):
        got = M.measure(name)["rows"]
        assert len(got) >= 16 and not [r for r in got if abs(r[3]) > (2 if r[4] == "°" else 30)], got
