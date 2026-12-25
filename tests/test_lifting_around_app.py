"""Task 0852l in the app – Blender as a Python module: the clearance sees the ship, the quay, halls, trees and what
stands on the deck.

Before, everything of the background "Quayside" was left out: the sheet said "nothing within 4.47 m" beside a container
1.52 m away. Distances are compared with ones worked out here from the meshes themselves."""

from __future__ import annotations

import json
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_zones_app as ZA  # noqa: E402

from fresing_render.core import clash  # noqa: E402
from fresing_render.core import lifting as core  # noqa: E402
from fresing_render.core import lifting_around as A  # noqa: E402

registered = ZA.registered


@pytest.fixture(scope="module")
def skid(registered):
    sc, c, ld = ZA._skid_on_at40()
    return sc, c, ld


def _mesh(ob):
    ob.data.calc_loop_triangles()
    M = np.array(ob.matrix_world)
    v = np.array([x.co for x in ob.data.vertices]) @ M[:3, :3].T + M[:3, 3]
    return v[np.array([t.vertices for t in ob.data.loop_triangles])]


def _faces(ob, material):
    """The triangles of a surroundings mesh with a material whose name holds ``material``, world."""
    names = [m.name if m else "" for m in ob.data.materials]
    ob.data.calc_loop_triangles()
    pick = [t.index for t in ob.data.loop_triangles if material in names[ob.data.polygons[t.polygon_index].material_index]]
    return _mesh(ob)[pick]


def _gap(points, tris) -> float:
    lo, hi = tris.min(axis=1), tris.max(axis=1)
    best = np.inf
    for p in points:
        g = np.maximum(0.0, np.maximum(lo - p, p - hi))
        near = tris[np.einsum("ij,ij->i", g, g) < best * best]
        if len(near):
            best = min(best, float(np.linalg.norm(clash.closest_on_triangles(p, near) - p, axis=1).min()))
    return best


def _background(sc, kind):
    sc.fresing.background = kind
    bpy.context.view_layer.update()


def _objects(role):
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and o.get("fr_env") == role]


def test_a_ship_beside_the_crane_is_seen(skid):
    """The fault: the counterweight 0.5 m from the ship's rail; the row named a container 3.45 m away, amber."""
    BL, RG, LP, LZ = ZA._mods()
    sc, c, ld = skid
    _background(sc, "QUAY")
    clr = LZ.clearance_for(sc, c, ld)
    row = clr.row(BL.values(sc, c))
    rail = np.concatenate([_faces(o, "rail_yellow") for o in sc.objects if o.type == "MESH" and o.get("fr_env")])
    cw = [o for o, k, _j in LZ.moving_objects(sc, c, ld) if "COUNTERWEIGHT" in str(o.get("fr_name", ""))]
    pts = np.concatenate([clash.triangle_points(_mesh(o), 0.05, max_split=400)[0] for o in cw])
    truth = _gap(pts, rail)
    got = float(row.value.split()[0])
    assert truth - 0.006 <= got <= truth + 0.05 and got < 1.0, (truth, row.words)
    assert row.status == core.RED and "Ship's rail" in row.words, row.words
    assert "Not looked at: the water." in row.words
    assert LZ.unseen_line(sc, c, ld).startswith("this crane's own parts") and "the water" in LZ.unseen_line(sc, c, ld)


def test_a_container_on_the_deck_counts_and_the_deck_does_not(skid):
    """On her deck: a container put 1.52 m beside the load at the pick; the deck the crane stands on is no obstacle."""
    BL, RG, LP, LZ = ZA._mods()
    from fresing_render.blender import surroundings
    sc, c, ld = skid
    _background(sc, "DECK")
    boxes = np.concatenate([_faces(o, "container") for o in _objects("contents")])
    left = max((t for t in A.things(boxes) if len(t) > 50 and t[:, :, 0].max() < 0), key=lambda t: t[:, :, 0].max())
    load = np.concatenate([_mesh(o) for o, k, _j in LZ.moving_objects(sc, c, ld) if k == "load"])
    root = surroundings.root_object()
    was = root.location.copy()
    # shift the ship under the crane: the container's end 1.52 m from the skid's side, at the skid's middle
    shift = np.array([load[:, :, 0].min() - 1.52 - left[:, :, 0].max(), load[:, :, 1].mean() - left[:, :, 1].mean(), 0.0])
    root.location.x += shift[0]
    root.location.y += shift[1]
    bpy.context.view_layer.update()
    try:
        clr = LZ.clearance_for(sc, c, ld)
        near = [(d, clr.obstacles.names[k]) for d, b, k, _p in clr.distances(BL.values(sc, c)) if b.kind == "load"]
        names = set(clr.obstacles.names)
        assert any(n.startswith("Container") for n in names) and "Ship's deck" in names, names
        # the load alone: 1.52 m to the container, the deck under it not counted
        only = type(clr)([b for b in clr.bodies if b.kind == "load"], clr.obstacles, clr.motion, clr.required_of, clr.kinds,
                         carried={k: (p.level, p.slack) for k, p in enumerate(clr.pieces) if p.level is not None})
        n = only.nearest(BL.values(sc, c))
        # by hand: everything drawn of that container (its corner castings stand out a little), without the deck under it
        round_it = left.reshape(-1, 3)
        lo, hi = round_it.min(axis=0) + shift - 0.2, round_it.max(axis=0) + shift + 0.2
        every = np.concatenate([_mesh(o) for o in _objects("contents")])
        every = every[np.all((every.min(axis=1) > lo) & (every.max(axis=1) < hi), axis=1)]
        truth = min(_gap(clash.triangle_points(_mesh(o), 0.05, max_split=400)[0], every)
                    for o, k, _j in LZ.moving_objects(sc, c, ld) if k == "load")
        assert truth == pytest.approx(1.5, abs=0.05)
        assert n.obstacle.startswith("Container") and truth - 0.005 <= n.distance <= truth + 0.05, (truth, n, near)
        assert only.row(BL.values(sc, c)).status == core.RED
    finally:
        root.location = was
        bpy.context.view_layer.update()


def test_along_the_path_the_sheet_says_what_is_missing_and_an_older_check_asks_once(skid):
    BL, RG, LP, LZ = ZA._mods()
    from fresing_render.blender import lifting_plan as PL
    sc, c, ld = skid
    _background(sc, "FACTORY")
    L = BL.plan(sc)
    kept = L.allowable_kpa
    L.allowable_kpa = 0.0
    hook = BL.hook_world(sc, c)
    assert LP.propose(sc, point=(hook[0] + 1.5, hook[1] + 4.0, 0.0)).ok
    out = LP.check(sc)
    clr = next(r for r in out["rows"] if r["id"] == "CLR")
    assert clr["status"] == core.RED and "Hall wall or roof" in clr["words"], clr             # the boom is through the roof
    assert LP.P.missing(LP.rows(sc)) == "not entered: ground pressure"
    assert "grey" not in L.message
    assert not LP.stale(sc) and not LP.older(sc)
    old = json.loads(L.path_result)
    del old["sees"]
    L.path_result = json.dumps(old)
    assert LP.stale(sc) and LP.older(sc)
    assert "before the clearance counted the quay, the ship" in PL.moments(sc, c)[2]
    LP.check(sc)
    assert not LP.stale(sc)
    L.allowable_kpa = kept
    from fresing_render.blender import animation
    animation.clear_keys(sc)


def test_hidden_parts_are_named(skid):
    BL, RG, LP, LZ = ZA._mods()
    from fresing_render.blender import lifting_around as AR
    sc, c, ld = skid
    _background(sc, "SKY")
    ob = next(o for o in sc.objects if "CONTAINER SHELL" in str(o.get("fr_name", "")))
    ob.hide_viewport = True
    bpy.context.view_layer.update()
    try:
        clr = LZ.clearance_for(sc, c, ld)
        assert AR.HIDDEN in clr.unseen and "CONTAINER SHELL" not in clr.obstacles.names
    finally:
        ob.hide_viewport = False
        bpy.context.view_layer.update()
    assert AR.HIDDEN not in LZ.clearance_for(sc, c, ld).unseen


def test_trees_count_where_they_stand_and_grass_is_named(skid):
    """The Outdoor tab: the ground under the crane is none, a tree counts by its light shape at its own point and size."""
    BL, RG, LP, LZ = ZA._mods()
    from fresing_render.blender import lifting_around as AR
    from fresing_render.blender import maker_scatter as MS
    from fresing_render.blender import maker_terrain
    sc, c, ld = skid
    _background(sc, "SKY")
    maker_terrain.set_up_test(sc)
    trees, grass = MS.add_layer(sc, "broadleaf").id, MS.add_layer(sc, "grass").id
    s = c.root.matrix_world.translation
    MS.paint(sc, trees, s.x, s.y, 25.0)
    MS.paint(sc, grass, s.x, s.y, 10.0)
    bpy.context.view_layer.update()
    clr = LZ.clearance_for(sc, c, ld)
    ground = [p for p in clr.pieces if p.family == "ground"]
    assert ground and all(p.level is not None for p in ground if p.hi[2] < s.z + 0.5)
    ob = MS.layer_object(sc, trees)
    pts = np.array([v.co for v in ob.data.vertices])
    got = [p for p in clr.around.pieces if p.name.startswith("Tree")]
    assert len(got) >= 1 and len(got) <= len(pts), (len(got), len(pts))
    for p in got:
        k = int(p.family.split()[-1])
        assert np.all(p.lo[:2] < pts[k, :2] + 0.5) and np.all(p.hi[:2] > pts[k, :2] - 0.5)      # round its own point
        tall = float(ob.data.attributes["fr_tall"].data[k].value) * float(ob.data.attributes["fr_scale"].data[k].value)
        assert p.lo[2] < pts[k, 2] + 0.3 and p.hi[2] - pts[k, 2] > 1.0, (p.hi, pts[k], tall)
    assert AR.SMALL_PLANTS in clr.unseen
    row = clr.row(BL.values(sc, c))
    assert "grass and small stones" in row.words
