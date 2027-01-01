"""Loose supports, in metres and tonnes."""

SECS = 16  # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core.vehicles import dunnage as D


@pytest.mark.parametrize("kind", D.TITLES)
def test_mesh_has_a_foot_and_a_contact(kind):
    p = D.Piece(kind)
    parts = D.draw(p)
    v = np.concatenate([a.V for a in parts])
    assert np.isfinite(v).all() and min(v[:, 2]) == pytest.approx(0, abs=0.0001)
    assert max(v[:, 2]) == pytest.approx(p.h, abs=0.0001)
    assert 0 < D.area(p) <= p.l * p.w


def test_pressure_and_ribs():
    p = D.Piece("pad", 1, 0.2, 0.02)
    assert D.pressure(p, 20)[0] == pytest.approx(0.981)
    assert "OVER" in D.message(p, 100)
    assert "guess" in D.message(p, 1)
    assert "OVER" not in D.message(p, 1)
    assert D.area(D.Piece("ribs", 1, 0.2, 0.02)) < D.area(p)
    assert D.area(D.Piece("studs", 1, 0.2, 0.02)) < D.area(p)


@pytest.mark.parametrize("kind", ["round", "vee", "saddle"])
@pytest.mark.parametrize("radius", [0.09, 0.5, 2.8])
def test_seat_is_tangent(kind, radius):
    p = D.Piece(kind, 1.8, 0.22, 0.26, radius)
    y, z = np.array(D.seat(p)).T
    dist = np.hypot(y, z - p.bearing - radius)
    assert min(dist) >= radius - 1e-6
    if kind == "vee":
        assert (p.bearing + radius - z[1]) / math.hypot(1, p.slope) == pytest.approx(radius)
        assert p.bearing - radius * (math.sqrt(1 + p.slope**2) - 1) > 0
    else:
        assert min(dist) == pytest.approx(radius)


from test_vehicle_supports import addon, scene  # noqa: E402,F401


def test_loose_on_a_pipe(scene):
    from fresing_render.blender import dunnage as B

    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.5, depth=4, rotation=(0, math.pi / 2, 0))
    pipe = bpy.context.active_object
    op = bpy.ops.fresing.dunnage
    assert op(tonnes=10) == {"FINISHED"}
    ob = bpy.context.active_object
    assert len(B.pieces(scene, pipe)) == 2 and "5 t" in ob[B.NOTE]
    assert "Round notch" in ob.name
    assert ob.dimensions.y == pytest.approx(1.1, abs=0.02)
    pipe.scale = (2, 2, 2)
    bpy.context.view_layer.update()
    assert pipe.session_uid in B._pending
    B.refresh()
    bpy.context.view_layer.update()
    assert ob.dimensions.y == pytest.approx(2.2, abs=0.02)
    assert op(action="fit") == {"FINISHED"}
    assert ob.dimensions.y == pytest.approx(2.2, abs=0.02)
    assert op(action="edit", kind="vee", length=3, tonnes=200, wear="SLIGHT", turn=0.12) == {"FINISHED"}
    assert "OVER" in ob[B.NOTE] and ob.dimensions.y > 2.9
    assert ob[B.CO.EDGE][0] > 0 and ob[B.CO.RUST][2] > 0
    assert ob.data.materials[0].node_tree.nodes["Compressed grain"].invert
    assert op(action="copy", kind="stand", along=0.1, tonnes=10) == {"FINISHED"}
    assert len(B.pieces(scene, pipe)) == 3


def test_flat(scene):
    from fresing_render.blender import dunnage as B

    bpy.ops.mesh.primitive_cube_add()
    ob = bpy.context.active_object
    assert bpy.ops.fresing.dunnage(lift=True, tonnes=12) == {"FINISHED"}
    assert ob.location.z == pytest.approx(0.025)
    assert "Ribbed" in bpy.context.active_object.name
    assert len(B.pieces(scene, ob)) == 2


def test_loose_example(scene):
    from fresing_render.blender import dunnage, tour
    seats = dunnage.example(scene)
    bpy.context.view_layer.update()
    assert len(seats) == 2
    assert seats[0].dimensions.y == pytest.approx(4.4, abs=.06)
    assert "30 t on" in tour.find("loose_supports").check(scene)


def test_loose_follows_during_render(scene):
    from fresing_render.blender import dunnage as B

    bpy.ops.mesh.primitive_cube_add()
    load = bpy.context.active_object
    assert bpy.ops.fresing.dunnage(tonnes=12) == {"FINISHED"}
    ob = bpy.context.active_object
    before = ob.matrix_world.translation.copy()
    load.location.x += 8
    bpy.context.view_layer.update()  # No timer callback during a film.
    assert ob.matrix_world.translation.x == pytest.approx(before.x + 8)
    B.refresh()
    bpy.context.view_layer.update()
    assert ob.matrix_world.translation.x == pytest.approx(before.x + 8)
    assert len(ob.constraints) == 1
    other = next(o for o, _ in B.pieces(scene, load) if o != ob)
    bpy.data.objects.remove(other, do_unlink=True)
    bpy.context.view_layer.update()
    B.refresh()
    assert "12 t on" in ob[B.NOTE]
