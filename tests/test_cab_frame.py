"""1017q. Measure the parts in cab coordinates, including the split rig."""
from dataclasses import replace

import bpy  # noqa: F401
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core.vehicles import cab_kit as K, cab_move as M, cab_room as R, parts

SECS = 185  # First estimate until the run records this file.
ALL = [(c.id, s.id) for c in K.cabs().values() for s in c.sizes]
STEPS = np.linspace(0, 1, 26)


def centre(p):
    return (p.V.min(0) + p.V.max(0)) / 2


def tree(p):
    return BVHTree.FromPolygons(p.V, p.T, all_triangles=True)


def named(ps, name):
    return [p for p in ps if p.name == name]


def closures(st, cab):
    """Measure the two distinct leaves on a crew cab as separate assemblies."""
    place = st.place
    m = st.part.make(st.v.at("full", True))
    if place.slot == "behind_roof":
        vent = m.doors["vent"]
        journals = named(m.parts, "VENT HINGE PIN")
        assert len(journals) == 2
        for p in journals:
            assert np.allclose(centre(p)[::2], vent.pivot[::2], atol=1e-6)
        catch = named(m.parts, "VENT RELEASE")
        hook = named(m.parts, "VENT KEEPER")
        for f in (0., .5, 1.):
            lever, keeper = parts.opened(catch+hook, m.doors, {"catch": 1., "vent": f})
            assert not tree(lever).overlap(tree(keeper))
            if f:
                assert centre(keeper)[2] > centre(hook[0])[2]
        return
    pivot = cab.doors[place.on]
    pins = named(m.parts, "HINGE PIN")
    checks = named(m.parts, "CHECK PIN")
    assert len(pins) == 2 and len(checks) == 1
    assert all(p.node == "pillar" for p in pins+checks)
    for pin in pins:
        assert np.allclose((centre(pin) + place.at)[:2], pivot.pivot[:2], atol=.0001)
    # The moving jaw surrounds the cross-pin when closed. After release
    # it has to pass outside the keeper through the first few degrees too.
    keeper, = named(m.parts, "LOCK KEEPER")
    fork, = named(m.parts, "LATCH FORK")
    pin = keeper.V[:, 0].max()-.006
    assert fork.V[:, 0].min() < pin < fork.V[:, 0].max()
    assert abs(centre(keeper)[2]-centre(fork)[2]) < .001
    assert m.doors["check"].on == "pillar"
    # Local door coordinates before mirroring. The real hung module
    # renames these nodes, verified in the installed model in q/check.py.
    doors = {n: replace(d, on=d.on or "leaf") for n, d in m.doors.items()}
    doors["leaf"] = replace(pivot, pivot=tuple(np.subtract(pivot.pivot, place.at)), on="")
    for neck in named(m.parts, "HINGE NECK"):
        assert all(not tree(neck).overlap(tree(p)) for p in pins)
    static = tree(keeper)
    for f in STEPS:
        moved = parts.opened([fork]+pins+checks, doors, {"leaf": f, "latch": float(f > 0), "check": f})
        assert not static.overlap(tree(moved[0]))
        for old, new in zip(pins+checks, moved[1:]):
            assert np.array_equal(old.V, new.V)
    assert len(named(m.parts, "BEAM ANCHOR")) == len(named(m.parts, "DOOR EDGE CHANNEL")) == 2
    for anchor in named(m.parts, "BEAM ANCHOR"):
        assert any(tree(anchor).overlap(tree(q)) for q in named(m.parts, "DOOR EDGE CHANNEL"))


def check_frame(kind, size):
    c = K.cab(kind, size, "full", split=True)
    seats = named(c.cab, "CAB SEAT CLAMP SLEEVE")
    assert len(seats) == 8
    for hand in ("left", "right"):
        r = R.room(kind, size, hand)
        for st in R.filled(r, style="work")[0]:
            if hand == "left" and st.place.slot in ("behind_door", "behind_roof"):
                closures(st, c)
            if st.place.slot not in ("in_driver_seat", "in_passenger_seat"):
                continue
            bolts = [p for p in st.part.make(st.v.at("full", True)).parts if p.name.endswith("FLOOR BOLT")]
            assert len(bolts) == 4
            for bolt in bolts:
                at = centre(bolt) + st.place.at
                assert min(np.linalg.norm((centre(p) - at)[:2]) for p in seats) < .0001
    for tunnel in named(c.cab, "ENGINE TUNNEL REAR"):
        assert not any(tree(tunnel).overlap(tree(q)) for q in named(c.cab, "CAB REAR BEAM"))
    if not c.tilt:
        assert not named(c.parts, "CAB HINGE")
        return
    ps, doors, _ = M.split(c, kind)
    assert np.allclose(doors["cab"].pivot, c.pivot)
    pins = named(ps, "CAB HINGE PIN")
    assert len(pins) == len(named(ps, "CAB HINGE")) == 2
    for p in pins + named(ps, "CAB HINGE"):
        assert np.allclose(centre(p)[::2], c.pivot[::2], atol=1e-6)
    ram = next(k for k in c.links if k.kind == "cylinder")
    assert np.allclose(centre(named(ps, "TILT CYLINDER PIN")[0]), ram.a)
    moving = [p for p in ps if p.node == M.LINKS and p.name != "CAB LOOM"]
    rig = replace(c, cab=named(c.cab, "CAB HINGE"))
    rest = np.linalg.norm(np.subtract(ram.b, ram.a))
    last = rest
    for f in sorted((*STEPS, .05, .0501)):
        angle = np.radians(c.tilt * f)
        mat = np.eye(4)
        mat[:3, :3] = K._ry(angle)
        mat[:3, 3] = c.pivot - mat[:3, :3] @ c.pivot
        length = np.linalg.norm(mat[:3, :3] @ ram.b + mat[:3, 3] - ram.a)
        assert length >= last-1.e-6
        assert rest-.123 > .067 + (length-rest)/2  # intermediate sleeve still captured
        assert rest-.081 > .102 + (length-rest)/2
        if f == 1.:
            assert length == pytest.approx(rest+ram.stroke)
        last = length
        for p in moving:
            v = M.follow(p.V, p.tie, mat)
            if p.name.startswith("CAB TILT"):
                # Distances to two material points stay fixed, including
                # on the rotating (faceted) eye at the tip of the rod.
                for i in (0, len(v)//2):
                    assert np.allclose(np.linalg.norm(v-v[i], axis=1), np.linalg.norm(p.V-p.V[i], axis=1), atol=2e-6)
            elif "DAMPER" in p.name or "SPRING" in p.name:
                assert np.allclose(v, p.V, atol=1e-6)
        posed = rig.posed(tilt=f)
        for name in ("CAB REAR DAMPER EYE", "CAB FRONT DAMPER EYE"):
            assert np.allclose(list(map(centre, named(posed, name))), list(map(centre, named(c.parts, name))))
        for p in named(posed, "CAB HINGE"):
            assert np.allclose(centre(p)[::2], c.pivot[::2], atol=1e-6)


@pytest.mark.parametrize("kind,size", ALL[:5])
def test_frame(kind, size):
    check_frame(kind, size)


def test_fittings_go_with_the_tilting_cab():
    from fresing_render.core.vehicles import modular, spec, truck_frame

    sp = spec.change(spec.new("truck", design="truck_long_round", seed=3, quality="full"),
                     cab="sleeper", cab_set="work", cab_load="few")
    pieces = modular.pieces_at(truck_frame.FRAME.layout(sp), "full")
    things = [p for p in pieces if p.prefix.startswith("in_things_")]
    assert things and any(p.node == "cab" for p in things)
    assert all(p.node in ("cab", "in_bunk_low.lift") for p in things)
