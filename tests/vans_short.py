"""What the tests of the medium and of the electric van share (task 0887c): the same questions as test_vans_new.py asks of the large one."""
import bpy  # noqa: F401 – brings mathutils
import numpy as np

from test_vans_new import MEASURE, SHEET, body, itself
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, kit, looks, slots, van_kit as K

MADE: dict = {}
MOST = (("close", 145000, 200000), ("near", 50500, 60000), ("light", 9000, 12000), ("distant", 1000, 1500))
LAMPS = {"dipped", "main", "daytime", "front_position", "indicator", "tail", "stop", "reversing", "rear_fog", "plate"}                    # under 6 m the law asks for no side markers


def van(kind, size="", level="light"):
    if (kind, size, level) not in MADE:
        MADE[kind, size, level] = SHEET.made(kind, size, level)
    return MADE[kind, size, level]


def measured(kind):
    """The rows of the page's tables; the van it measured stays as Close-up."""
    if ("rows", kind) not in MADE:
        m, rows, _lines, steps = MEASURE.measure_read(kind)
        MADE["rows", kind], MADE[kind, "", "close"] = (rows, steps), m
    return MADE["rows", kind]


def the_glass_is_the_real_one(kind):
    """Within 30 mm, and 2° for a slope; pieces stand before and behind each other as they should."""
    rows, steps = measured(kind)
    assert sum(r[0].startswith(("Windscreen", "Upper", "Bend", "Door")) for r in rows) >= 14
    off = [r for r in rows if abs(r[3]) > (2 if r[4] == "°" else 30)]
    assert not off, off
    for what, want, got in steps:
        low, _, high = want.replace("≥", "").partition("–")
        assert got >= float(low) and (not high or got <= float(high)), (what, want, got)


def a_level_keeps_its_limit(kind, level, most, whole):
    if level == "close":
        measured(kind)
    m = van(kind, level=level)
    assert .5 * most < itself(m) <= most and K.triangles(m.parts) <= whole
    if level != "close":                                                                   # the measuring lets the van down on its springs
        a, b = (np.concatenate([p.V for p in q.parts if not p.name.startswith(("MIRROR", "AERIAL", "DOOR HANDLE", "DOOR LOCK")) and not p.node.startswith("wheel")])
                for q in (m, van(kind, level="near")))                                      # (handles are left away further off)
        assert np.abs(a.max(0) - b.max(0)).max() < .03 and np.abs(a.min(0)[:2] - b.min(0)[:2]).max() < .03


def the_outline_stays(kind, size=""):
    """From the front and the corners 99 % of the outline's points stay within what one sees at that distance; nothing one can look through."""
    for level, most in (("light", 18), ("distant", 80)):
        got = MEASURE.outline_off(van(kind, size, "near"), van(kind, size, level))
        assert max(got[s][1] for s in ("front", "front corner", "rear corner")) <= most, (level, got)
        assert max(q[2] for q in got.values()) < 90, (level, got)


def a_pane_keeps_its_corners(kind, names):
    def area(m, name):
        return sum(np.linalg.norm(np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]]), axis=1).sum() / 2 for p in m.parts if p.name == name)
    for name in names:
        full = area(van(kind, level="near"), name)
        assert full > .02 and abs(area(van(kind, level="light"), name) / full - 1) < .07, (name, full)


def nothing_runs_through_a_recess(kind, names):
    """Between the bottom of a recess and the outside there is no lining: what drew a black shape through the plate's."""
    from mathutils.bvhtree import BVHTree
    m, seen = van(kind, level="near"), set()
    lining = kit.join([p for p in m.parts if p.name in ("JOINT BACK", "INNER SHELL")])
    tree = BVHTree.FromPolygons(lining.V.tolist(), lining.T.tolist())
    for p in m.parts:
        for q in (K.halves(p) if p.V[:, 1].min() < 0 < p.V[:, 1].max() else [p]) if p.name in names else ():
            P = q.V[q.T]
            n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            a = np.linalg.norm(n, axis=1)
            out = n.sum(0) / np.linalg.norm(n.sum(0))
            floor = (n @ out > .8 * a) & (a > 2e-5)
            if floor.sum() >= 2:
                seen.add(p.name)
                hits = [c.round(3).tolist() for c in P.mean(1)[floor] if tree.ray_cast((c + out * .001).tolist(), out.tolist(), .06)[0] is not None]
                assert not hits, (p.name, hits[:3])
    assert seen == set(names)


def built_of_pieces_with_every_lamp(kind, names):
    m = van(kind, level="near")
    assert not set(names) - {p.name for p in m.parts}
    assert LAMPS <= {a.kind for a in m.lamps}
    ids = [a.name for a in m.lamps]
    assert len(ids) == len(set(ids))
    assert {p.mat for p in m.parts} <= set(looks.PLAIN) | set(looks.GLASS) | set(looks.SPECIAL)


def a_size(kind, size, wheelbase, long, high):
    """Longer and higher in steps as sold; screen, door glass and lamps stay the same pieces."""
    m, one = van(kind, size), van(kind)
    P = body(m)
    assert abs(np.ptp(P[:, 0]) - long) < .035 and abs(m.axles[0].x - m.axles[1].x - wheelbase) < 1e-6
    assert abs(max(p.V[:, 2].max() for p in m.parts if p.name in ("BODY", "ROOF")) - high) < .025
    box = lambda v, n: np.concatenate([[p.V.min(0), p.V.max(0)] for p in v.parts if p.name == n]).round(2)       # noqa: E731
    for n in ("WINDSCREEN", "DOOR GLASS", "HEAD LAMP COVER"):
        assert np.abs(box(m, n) - box(one, n)).max() < .02, n


def a_build(kind, more):
    """In Traffic, with its wheels, within the limit."""
    m = bake.model(SHEET.spec_of(kind, more), "light")
    assert 3000 < K.triangles(m.parts) <= 12000


def the_nose_can_be_changed(kind):
    """His brief: at least two more bumpers, headlamps and grilles, each a shape of its own with a name of its own."""
    from fresing_render.core.vehicles import van_frame as F
    from fresing_render.core.vehicles.modular import Piece, model_of
    sp = V.new("van", design="van_" + kind)
    got = {f.id: [(o.id, o.label) for o in f.options if o.id.startswith(kind + "_")] for f in V.fields(sp) if f.id in slots.SLOTS}
    for i in ("bumper", "headlamps", "grille"):
        assert len(got[i]) >= 2 and len({name for _i, name in got[i]}) == len(got[i]), (i, got[i])
        P = []
        for o, _name in got[i]:
            fit = F.FRAME.layout(V.change(sp, **{i: o})).parts.fits[i]
            P.append(np.concatenate([p.V for p in model_of(Piece(fit.part, fit.v, (0.0, 0.0, 0.0), kind="part"), "near", False, F.BUDGET).parts]))
        assert len({(len(q), round(float(np.abs(q).sum()), 2)) for q in P}) == len(P), i
