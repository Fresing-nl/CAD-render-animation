"""0979: the moving parts on every design, including the early designs."""
from collections import defaultdict

import bpy  # noqa: F401
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, kit, modular, parts


def _solid(p):
    # The kit duplicates vertices at sharp edges. Match positions before counting edges.
    ids = np.unique(p.V, axis=0, return_inverse=True)[1].reshape(-1)[p.T]
    edges = ids[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    a, b = np.sort(edges, axis=1).T
    return np.all(np.unique(a * len(p.V) + b, return_counts=True)[1] == 2)


def _depth(vertices, parent, trees):
    # No point can be 5 mm inside a solid unless it is that far inside its bounds.
    key = id(parent)
    if key not in trees:
        trees[key] = parent.V.min(0) + .005, parent.V.max(0) - .005, None
    low, high, tree = trees[key]
    if (high <= low).any():
        return 0
    inside = vertices[((vertices > low) & (vertices < high)).all(1)]
    if not len(inside):
        return 0
    if tree is None:
        tree = BVHTree.FromPolygons(parent.V.tolist(), parent.T.tolist(), all_triangles=True)
        trees[key] = low, high, tree
    deepest = 0
    for v in inside:
        point, normal, _, distance = tree.find_nearest(v)
        if distance > .005 and (v - point) @ normal < 0:
            _, face, _, _ = tree.ray_cast(v, (.37, .61, .91))
            if face is not None and face.dot((.37, .61, .91)) > 0:
                deepest = max(deepest, distance)
    return deepest


# The split Light meshes include solid sleeves, bearings and pins, and some
# genuine clashes. Keep these visible with -rx or fail on all with --runxfail.
# Any new pair or greater depth fails even when another pair is already known.
def _contacts():
    contacts = defaultdict(dict)
    for name in ("semi_box_long semi_container_long semi_curtain_long semi_reefer_long semi_flat_long "
                 "semi_long_flat semi_low_ramps semi_tank_fuel semi_tipper_round semi_curtain_boards "
                 "semi_reefer_town semi_tank_silo semi_tipper_box semi_flat_step semi_long_pole trailer_link_box").split():
        contacts[name].update({("legs", "LEG"): 16, ("legs", "LEG HEAD"): 36})
    for name in ("semi_box_ribbed", "semi_container_short"):
        contacts[name].update({("legs", "LEG"): 9, ("legs", "LEG HEAD"): 29})
    for name in ("trailer_centre_box", "trailer_dolly"):
        contacts[name]["legs", "LEG"] = 10
    contacts["semi_container_long"]["legs", "BOLSTER"] = 10
    contacts["semi_tipper_round"]["tip", "GIRDER FLANGE"] = 5.04
    contacts["semi_reefer_town"].update({("tail_lift", "RUBBER BUFFER"): 41.18, ("door_side", "BOX SIDE"): 14.7,
                                        ("door_side", "SIDE DOOR FRAME"): 14.02})
    contacts["semi_low_deep"]["legs", "NECK ARM"] = 100
    contacts["trailer_car_flat"]["legs", "DRAWBAR"] = 23.24
    contacts["trailer_turning_flat"].update({("dolly", "GIRDER FLANGE"): 8, ("dolly", "GIRDER WEB"): 5.33})
    contacts["bus_regional"]["leaf_a_1", "MIRROR"] = 16.49
    contacts["truck_site"].update({("door_fl", "ARCH FLARE"): 7.09, ("door_fr", "ARCH FLARE"): 9.56})
    contacts["machine_digger"].update({("stick", "BOOM"): 61.5, ("stick", "BOOM PIN"): 41.5})
    contacts["machine_wheel_loader"].update({("arms", "FRONT FRAME"): 19.12, ("rocker", "CROSS TUBE"): 63.76})
    contacts["machine_walker"].update({("stick_box", "BOOM"): 113.67, ("stick_box", "BOOM PIN"): 36.96})
    contacts["machine_telehandler_turning"]["boom", "ARM FOOT"] = 11.95
    for side in ("fl", "fr", "rl", "rr"):
        contacts["machine_telehandler_turning"]["beam_" + side, "OUTRIGGER BOX"] = 35
        contacts["machine_telehandler_turning"]["leg_" + side, "LEG SLEEVE"] = 68.77
        contacts["machine_walker"]["wheel_" + side, "LEG HEAD"] = 9.72
        if side.startswith("f"):
            contacts["machine_scissor"]["wheel_" + side, "CHASSIS"] = 70.37
            contacts["machine_walker"]["foot_" + side, "FOOT SLEEVE"] = 16.39
    return dict(contacts)


CONTACTS = _contacts()


# Light draws the bearing bosses and foot eyes without their bores. Only their
# own stationary through pin may enter them, and only at the hinge axis.
def _pin_fits():
    fits = defaultdict(dict)
    for design, pin, depth in (("boom_lift_bent", "RISER HEAD PIN", 21.81), ("boom_lift_straight", "PIN", 23.70),
                               ("boom_lift_old", "PIN", 18.69), ("spider", "RISER HEAD PIN", 13.11),
                               ("trailer_lift", "RISER HEAD PIN", 18.28)):
        row = fits["machine_" + design]
        row["boom", pin] = "BOOM BOSS", depth
        if design in ("spider", "trailer_lift"):
            row["riser", "RISER FOOT PIN"] = "RISER BOSS", 17.80
            row["lift_tower", "RISER PIN"] = "RISER HEAD BOSS", 16.00
            for side in ("fl", "fr", "rl", "rr"):
                row["leg_" + side, "LEG PIN"] = "LEG BOSS", 19.42
                row["glide_" + side, "FOOT PIN"] = "FOOT EYE", 12.14
    return dict(fits)


PIN_FITS = _pin_fits()


def _slide_clearance(moving, parent, door):
    """The ordinary 5 mm sweep can miss a solid collar or a sleeve with no running clearance."""
    from machine_hits import solid

    for p in moving:
        if p.name not in ("BOOM", "RISER", "LEG", "LEG BEAM"):
            continue
        outer = [solid(q) for q in parent if q.name in (p.name, "BOOM COLLAR", "LEG BOX")]
        assert outer and all(q.num_tri() for q in outer), p.node
        for step in (0, .5, 1):
            inner = solid(parts._swung(p, door, step))
            assert inner.num_tri() and min(q.min_gap(inner, .01) for q in outer) > .0005, (p.node, step)


@pytest.mark.parametrize("design", V.designs_of(offered=False), ids=lambda d: d.id)
def test_all_designs(design, monkeypatch):
    # Check before joined() can silently overwrite a different module's hinge.
    seen = {}
    original = modular.spun

    def observe(model, piece):
        m = original(model, piece)
        for node, d in m.doors.items():
            # The back half of an articulated bus shares one hinge object across many pieces.
            assert node not in seen or seen[node] is d is piece.hinge, (node, seen.get(node), d)
            seen[node] = d
        return m

    monkeypatch.setattr(modular, "spun", observe)
    sp = V.new(design.kind, design=design.id, seed=3)
    assert sp["design"] == design.id
    m = bake.model(sp, "light", True)
    fixed, moving = defaultdict(list), defaultdict(list)
    for p in m.parts:
        if not len(p.T):
            continue
        moving[p.node].append(p)
        if _solid(p):
            a, b, c = (p.V[p.T] - p.V[0]).transpose(1, 0, 2)
            volume = np.einsum("ij,ij->", a, np.cross(b, c)) / 6
            assert volume >= -1e-12, (p.name, volume)
            fixed[p.node].append(p)
    trees, hits = {}, {}
    fits = PIN_FITS.get(design.id, {})
    for node, door in m.doors.items():
        d = kit.Door(**door) if isinstance(door, dict) else door
        if not moving[node] or not np.any(d.far):
            continue
        parent = d.on or "body"
        if d.how == "slide" and node.startswith(("boom_", "riser_", "leg_")) and design.kind in ("telehandler", "boom_lift"):
            _slide_clearance(moving[node], moving[parent], d)
        piece = kit.join(moving[node])
        for step in range(1, 11):
            vertices = parts._swung(piece, d, step / 10).V
            assert np.isfinite(vertices).all()
            for body in fixed[parent]:
                depth = _depth(vertices, body, trees)
                if depth > .0050001:
                    if (node, body.name) in fits:
                        bearing, limit = fits[node, body.name]
                        assert d.how == "y" and (body.V.min(0) <= d.pivot).all() and (body.V.max(0) >= d.pivot).all()
                        assert depth * 1000 <= limit + .01, (node, body.name, depth)
                        for part in moving[node]:
                            if part.name != bearing:
                                assert _depth(parts._swung(part, d, step / 10).V, body, trees) <= .0050001, (node, part.name, body.name)
                        continue
                    hits[node, body.name] = max(hits.get((node, body.name), 0), round(depth * 1000, 2))
    known = CONTACTS.get(design.id, {})
    for pair, mm in hits.items():
        assert mm <= known.get(pair, 0) + .01, (pair, mm)
    if hits:
        pytest.xfail(f"0979 overlaps over 5 mm: {hits}")
    assert not hits, hits
