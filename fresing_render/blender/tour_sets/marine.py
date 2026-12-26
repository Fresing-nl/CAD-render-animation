"""Test tour set "marine": Marine looks – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, LOOK, _camera, _check, _look, _shot, _update, stop, tour_set

# task 0234: the marine set stands a monopile with its transition piece in the open sea (12 m deep, 9 m of the pile in
# the seabed), the cut-away round it with the ground open: the pile is seen from its toe to the platform
OFFSHORE_DEPTH, OFFSHORE_EMBED = 12.0, 9.0      # water depth, the pile's length in the seabed (m)

OFFSHORE_TOP = 18.0                             # the transition piece's platform over the water (m)

OFFSHORE_PARTS = {           # name: (material id, colour, radius, z from, z to (m over the water), x, y) - cylinders
    "MONOPILE": ("paint_marine_growth", "RAL 1023", 2.5, -OFFSHORE_DEPTH - OFFSHORE_EMBED, 3.0, 0.0, 0.0),
    "TRANSITION PIECE": ("paint_marine_streaks", "RAL 1023", 2.75, 2.0, OFFSHORE_TOP, 0.0, 0.0),
    "BOAT LANDING PS": ("paint_marine_growth", "RAL 1023", 0.2, -3.0, 9.0, -3.25, 0.75),
    "BOAT LANDING SB": ("paint_marine_growth", "RAL 1023", 0.2, -3.0, 9.0, -3.25, -0.75),
    "PLATFORM": ("paint_marine_streaks", "RAL 7035", 5.0, OFFSHORE_TOP, OFFSHORE_TOP + 0.4, 0.0, 0.0),
}

OFFSHORE_MATTRESS = ("SCOUR MATTRESS", 7.0, 0.35)   # a concrete mattress round the pile on the seabed: half size, height


def offshore_structure(scene) -> dict:
    """Task 0234: a monopile and its transition piece (with a platform and a boat landing) and a concrete scour
    mattress, made as parts of the model so the sea is built round them (the test crane's own parts are left out);
    the water's surface at world z 0. Returns {part name: object}."""
    import bmesh
    import bpy

    from .. import build, logic, materials
    root = build.model_roots(scene)[0]
    logic.exclude([ob for ob in root.children if ob.get(build.PROP_KIND) in ("part", "assembly")])
    made = {}

    def part(name, bm, mat_id, colour):
        me = bpy.data.meshes.new(f"Offshore {name}")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(f"Offshore {name}", me)
        scene.collection.objects.link(ob)
        ob.parent = root
        ob.matrix_parent_inverse = root.matrix_world.inverted()
        ob[build.PROP_KIND], ob[build.PROP_NAME], ob[build.PROP_UID] = "part", name, f"offshore {name.lower()}"
        materials.assign(ob, materials.ensure_material(f"Offshore: {name.title()}", mat_id, colour))
        for poly in me.polygons:
            poly.use_smooth = len(poly.vertices) == 4
        made[name] = ob
    for name, (mat_id, colour, r, z0, z1, x, y) in OFFSHORE_PARTS.items():
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48 if r > 1.0 else 16, radius1=r, radius2=r, depth=z1 - z0)
        bmesh.ops.translate(bm, vec=(x, y, (z0 + z1) / 2), verts=bm.verts)
        part(name, bm, mat_id, colour)
    name, half, h = OFFSHORE_MATTRESS
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(2 * half, 2 * half, h), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -OFFSHORE_DEPTH + h / 2 - 0.05), verts=bm.verts)
    part(name, bm, "concrete", "")
    _update()
    return made


@tour_set("marine", "Marine looks", "test_crane_a.step", added="0.2.94", changed="0.2.203", order=60)
def build_marine(b: Build):
    """Task 0234: the marine looks on a monopile in the open sea (study 0224: the pile standing in the real sea with
    the sea cut-away, the waterline from the sea, the whole pile in frame)."""
    import numpy as np
    from mathutils import Vector

    from .. import build, marine_looks
    sc, s = b.scene, b.s
    _look("PRODUCT")
    offshore_structure(sc)
    low = float(build.world_bounds(list(build.iter_parts(sc)))[0][2])
    s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
    s.sea_depth, s.sea_clarity = OFFSHORE_DEPTH, 12.0
    s.water_level = float(-low)                    # the water's surface at world z 0
    s.sea_cut_auto = False                         # the box from the pile's axis towards the camera (-x): the
    s.sea_cut_length, s.sea_cut_width = 36.0, 30.0  # pile stands in its far wall, its front seen down to the toe
    from .. import surroundings
    mn, mx = surroundings._model_box(sc)
    s.sea_cut_start = float(mn[0])
    s.sea_cut_side = -float(mn[1] + mx[1]) / 2.0
    s.sea_cutaway = True                           # (the ground goes on by itself: the pile reaches into the seabed)
    _update()
    marine_looks.sync(sc)
    eye, at = Vector((-52.0, -24.0, 38.0)), Vector((0.0, 0.0, -3.0))
    cam = _camera(b, "ISO", "Tour marine", lens=24.0)
    cam.matrix_world = Matrix_look(eye, at)
    cam.data.clip_end = 2000.0
    _shot(b, "@marine")


def Matrix_look(eye, at):
    """A camera matrix at ``eye`` looking at ``at`` (up: +z)."""
    from mathutils import Matrix
    return Matrix.Translation(eye) @ (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()


def _check_marine(scene):
    """The monopile's growth below the sea's waterline and the transition piece's streaks, the concrete mattress on
    the seabed, the ground open in the cut-away, the whole pile (toe to platform) inside the picture."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from .. import marine_looks, surroundings
    want = {"MONOPILE": "paint_marine_growth", "TRANSITION PIECE": "paint_marine_streaks",
            OFFSHORE_MATTRESS[0]: "concrete"}
    got = {n: bpy.data.objects.get(f"Offshore {n}") for n in want}
    _check(all(got.values()), f"missing: {', '.join(n for n, o in got.items() if o is None)}")
    for n, mat in want.items():
        _check(got[n].active_material is not None and got[n].active_material.get("fr_material") == mat,
               f"the {n.lower()} is not {mat}")
    _check(marine_looks.nodes_of(got["MONOPILE"].active_material), "the monopile's material has no marine growth")
    water = marine_looks.waterline(scene)
    sea = surroundings.waterline(scene)
    _check(sea is not None and abs(water - sea) < 1e-3, f"the growth's waterline {water:.2f} m is not the sea's")
    _check(abs(water) < 0.05, f"the sea's surface is at {water:.2f} m, not at the pile's 0")
    s = scene.fresing
    _check(s.sea_cutaway and s.sea_cut_ground, "the cut-away or its ground is off")
    cam = scene.camera
    ends = {"toe": Vector((0.0, 0.0, water - OFFSHORE_DEPTH - OFFSHORE_EMBED)),
            "platform": Vector((0.0, 0.0, water + OFFSHORE_TOP + 0.4))}
    for n, p in ends.items():
        v = world_to_camera_view(scene, cam, p)
        _check(0.02 < v.x < 0.98 and 0.02 < v.y < 0.98 and v.z > 0, f"the pile's {n} is outside the picture")
    return (f"growth below the waterline at {water:+.2f} m (the sea's), streaks, concrete; the pile from its toe "
            f"{OFFSHORE_DEPTH + OFFSHORE_EMBED:.0f} m down to the platform in the picture")


stop("marine", LOOK, "marine", "Marine growth, streaks, concrete",
     "A yellow monopile stands in the open sea, seen through a cut-away down to its toe 9 m in the seabed: dark "
     "green-brown growth with a ragged top just below the waterline, a greenish splash zone with thin rust streaks "
     "above it; the transition piece above it is clean yellow with faint run-down streaks under its grey platform, and "
     "a light grey concrete mattress lies round the pile on the seabed.",
     where="3 Looks: Ready-made material… (Marine paint, growth below the waterline; Marine paint, run-down "
           "streaks; Concrete); 5 Scene & Render > Background: Open sea, cut-away with the ground", since="0.2.94",
     check=_check_marine, changed="0.2.196", order=140)
