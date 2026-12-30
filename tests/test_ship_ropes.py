"""The ropes of a ship at a quay (task 0890b): from a bollard on deck, through an opening, to a bollard on the quay; none touches the ship anywhere else. And what one sees of
her bridge, her boat and her crane."""
import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import mooring as MO, ship_frame as F, ship_lifeboat as LB
from fresing_render.core.vehicles import kit

QUAY = 3.6


def _at_the_quay(side=1, level="near", **kw):
    L = F.FRAME.layout(B.new(B.design(kw["design"]).kind if "design" in kw else "heavy", **kw))
    h = L.hull_put
    m = F.joined(L, level)
    X = [L.form.stern - 12 + 24 * i for i in range(int(L.length / 24) + 5)]
    return L, m, h.module.fairleads(h.v), MO.ropes(L.form, h.module.fairleads(h.v), m, (side * (L.beam / 2 + 4.1), QUAY), X, side)


def _apart(P, tri):
    """From points to triangles by brute force: against the sampled triangles, another way than ``mooring.distance`` goes."""
    u = np.array([(a, b) for a in np.linspace(0, 1, 9) for b in np.linspace(0, 1, 9) if a + b <= 1])
    S = tri[:, 0, None] + u[None, :, :1] * (tri[:, 1] - tri[:, 0])[:, None] + u[None, :, 1:] * (tri[:, 2] - tri[:, 0])[:, None]
    S = S.reshape(-1, 3)
    return min(float(np.linalg.norm(S - p, axis=1).min()) for p in P)


@pytest.mark.parametrize("own", [{"design": "heavy_transport", "length": n} for n in (142, 159, 173, 190, 217, 240, 265, 288)] + [{"design": "heavy_transport_open", "length": n} for n in (222, 250, 275, 299)]
                         + [{"design": "hopper_dredger", "length": n} for n in (72, 92.1, 128, 201, 225)], ids=lambda o: f"{o['design'][15:] or o['design'][:6]}{o['length']}")
@pytest.mark.parametrize("side", (1, -1))
def test_no_rope_touches_the_ship_but_in_its_opening(own, side):
    L, m, leads, got = _at_the_quay(side, **own)
    assert len(got) >= 4, "too few ropes"
    ends = [r.lead.at[0] for r in got]
    assert max(ends) > .2 * L.length and min(ends) < -.15 * L.length            # some at the bow, some at the stern
    for r in got:
        o, d, n = (np.array(q, float) for q in (r.lead.at, r.lead.along, r.lead.out))
        k = int(np.argmin(np.linalg.norm(r.path - o, axis=1)))
        assert np.linalg.norm(r.path[k] - o) < 1e-6, "not through the middle of its opening"
        assert abs(np.hypot(*(r.path[0] - r.post[:3])[:2]) - r.post[4] - MO.R) < 1e-6 and r.post[2] < r.path[0][2] < r.post[2] + r.post[3], "not fast on its bollard"
        assert abs(r.path[-1][1]) > L.beam / 2 + 3 and abs(r.path[-1][2] - QUAY) < 1e-6
        straight = r.path[k + 1] + (r.path[-1] - r.path[k + 1]) * np.linspace(0, 1, len(r.path) - k - 1)[:, None]
        sag = (straight - r.path[k + 1:])[:, 2].max()
        long = np.linalg.norm(r.path[-1] - r.path[k + 1])                       # (a share of its length: a short rope hangs through less)
        assert .02 * long < sag < min(2.5, .05 * long), (sag, long)
        Q = MO._along(r.path, .1)
        w = Q - o
        inside = (np.abs(w @ n) < .45) & (np.abs(w @ d) < max(r.lead.free, r.lead.wide / 2) + .25)
        fast = np.hypot(Q[:, 0] - r.post[0], Q[:, 1] - r.post[1]) < r.post[4] + MO.R + .30
        Q = Q[~inside & ~fast]
        hull = MO.near([p for p in m.parts if not p.name.startswith("LAMP")], Q.min(0) - .5, Q.max(0) + .5)
        assert MO.distance(Q, hull).min() > 2 * MO.R, (r.lead.at, "nearer than its own thickness")


def test_the_distance_is_measured_right():
    rng = np.random.default_rng(3)
    for _ in range(20):
        t, p = rng.uniform(-1, 1, (6, 3, 3)), rng.uniform(-1.4, 1.4, (1, 3))
        a, b = float(MO.distance(p, t)[0]), _apart(p, t)
        assert a <= b + 1e-9 and b - a < .15


def test_a_rope_that_would_cut_the_plate_is_not_given():
    """The opening closed: no rope runs through the plate beside it."""
    L, m, leads, got = _at_the_quay(design="heavy_transport", length=217)
    lead = next(r.lead for r in got if r.lead.at[2] > 15)
    wall = kit.rbox("PLATE", "hull", (3.0, 3.0, 3.0), tuple(np.array(lead.at) + np.array(lead.out) * 1.9), 0, 0)
    X = [L.form.stern - 12 + 24 * i for i in range(14)]
    again = MO.ropes(L.form, leads, type(m)([*m.parts, wall], many=m.many), (L.beam / 2 + 4.1, QUAY), X)
    assert all(r.lead.at != lead.at for r in again)


def test_ropes_hold_close_by_too():
    _L, m, _leads, got = _at_the_quay(design="heavy_transport", length=217, level="close")
    for r in got:
        assert MO.clear(r.path, r.lead, r.post, m.parts) > .04, r.lead.at


def test_a_lifeboat_has_what_a_real_one_has():
    with kit.at_level("close"):
        P = LB.boat()
    names = {p.name for p in P}
    assert {"LIFEBOAT HATCH", "LIFEBOAT WINDOW", "LIFEBOAT CABIN", "LIFEBOAT RAIL", "LIFEBOAT LINE", "LIFEBOAT RUDDER", "NOZZLE", "LIFEBOAT HOOK", "LIFEBOAT TAPE", "LIFEBOAT NUMBER"} <= names
    V = np.concatenate([p.V for p in P if p.name == "LIFEBOAT"])
    assert abs(V[:, 1].min() + V[:, 1].max()) < .01 and 2.4 < np.ptp(V[:, 1]) < 2.8
    body = LB.Body(8.2)                                                  # what is laid on it lies on it
    for p in P:
        if p.name in ("LIFEBOAT TAPE", "LIFEBOAT HATCH"):
            x, y, z = p.V.T
            q = np.degrees(np.arctan2(np.abs(y), z - LB.GUNWALE))
            near = min(np.linalg.norm(body.at(np.full(181, x[0]), np.linspace(0, 180, 181)) * [1, np.sign(y[0]), 1] - p.V[0], axis=1))
            assert near < .08, (p.name, near, q[0])


@pytest.mark.parametrize("own", [{"design": "heavy_transport", "length": 217}, {"design": "heavy_transport_open", "length": 275}], ids=("fore", "open"))
def test_the_bridge_is_not_empty(own):
    m = F.joined(F.FRAME.layout(B.new("heavy", **own)), "close")
    names = [p.name for p in m.parts]
    for n in ("CONSOLE", "SCREEN", "CHAIR", "WHEEL", "CHART TABLE", "CEILING LAMP", "BLIND", "DESK LID"):
        assert any(q.startswith(n) for q in names), n
    assert sum(len(P) for i, _own, P in m.many if i == "person") == 2
    assert {p.mat for p in m.parts if p.name == "SCREEN"} == {"display"} and all(p.mat in ("ceiling_lamp",) for p in m.parts if p.name == "CEILING LAMP")


@pytest.mark.parametrize("module", ("bow_house", "casing"))
def test_no_two_walls_lie_in_one_plane(module):
    """Two faces on top of each other come out black (the top of the house under the bridge's deck did)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    p = next(p for p in F.FRAME.layout(B.new("heavy", design="heavy_transport", length=217)).pieces() if p.module.id == module)
    with kit.at_level("close"):
        P = [q for q in p.module.make(p.v.at("close", False)).parts if q.name in ("HOUSE", "DECK", "DECK EDGE", "PARAPET", "PARAPET CAP", "STRINGER", "COAMING", "EYEBROW", "BRIDGE ROOF", "WING GIRDER", "TOWER RIB")]
    V, o = np.concatenate([q.V for q in P]), np.cumsum([0, *[len(q.V) for q in P]])
    T, who = np.concatenate([q.T + k for q, k in zip(P, o)]), np.repeat(np.arange(len(P)), [len(q.T) for q in P])
    a, b, c = (V[T[:, i]] for i in range(3))
    n = np.cross(b - a, c - a)
    A = np.linalg.norm(n, axis=1) / 2
    n /= np.maximum(1e-12, 2 * A)[:, None]
    tree, rng, bad = BVHTree.FromPolygons(V.tolist(), T.tolist()), np.random.default_rng(1), {}
    for t in np.flatnonzero(A > .05):
        for _ in range(4):
            u, v = sorted(rng.random(2))
            x = a[t] * u + b[t] * (v - u) + c[t] * (1 - v)
            if x[2] < .05:
                continue
            for _co, _n, i, _d in tree.find_nearest_range(Vector(x), .001):
                if who[i] != who[t] and n[i] @ n[t] > .999:
                    k = tuple(sorted((P[who[i]].name, P[who[t]].name)))
                    bad[k] = bad.get(k, 0) + 1
    assert max(bad.values(), default=0) < 6, bad
