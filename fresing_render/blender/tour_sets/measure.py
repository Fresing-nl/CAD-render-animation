"""Test tour set "measure": Measure – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import os

from ..tour import Build, LOOK, _check, _close_camera, _ob, _shot, _studio, stop, tour_set


def _check_size_export(scene):
    """Task 0395: the base's size as Measure says it, and an STL of the shown crane with every shown triangle."""
    import os
    import struct
    import tempfile

    import bpy

    from .. import measure
    base = _ob(scene, "BASE")
    for o in bpy.context.selected_objects:
        o.select_set(False)
    base.select_set(True)
    bpy.context.view_layer.objects.active = base
    scene.fresing_measure.units = "MM"
    text = measure.size_line(bpy.context)
    _check(text == "Size: 5 000 × 3 000 × 500 mm", f"the base reads '{text}', not 'Size: 5 000 × 3 000 × 500 mm'")
    path = os.path.join(tempfile.mkdtemp(prefix="fr_tour_export_"), "crane.stl")
    _check(bpy.ops.fresing.export_mesh(filepath=path, fmt="STL", what="MODEL", units="MM") == {"FINISHED"},
           "Export mesh wrote no STL")
    with open(path, "rb") as fh:
        fh.read(80)
        n = struct.unpack("<I", fh.read(4))[0]
    _check(n > 1000, f"the STL has only {n} triangles")
    return f"5 000 × 3 000 × 500 mm; STL of {n} triangles"


@tour_set("measure", "Measure", "test_crane_a.step", added="0.2.244", changed="0.2.291", order=90)
def build_measure(b: Build):
    """Task 0322: the crane's base measured – its thickness, two bolt holes, a hole's Ø and, through a slice that takes
    the base's front half away, the cut face to the back face (``measure.set_up_test``, shared with the PC check).
    Show in renders is on here, so the tour's picture shows the labels too."""
    from mathutils import Vector

    from .. import measure
    sc = b.scene
    _studio(b)
    measure.set_up_test(sc)
    measure.settings(sc).in_renders = True
    _close_camera(b, Vector((2.5, 1.5, 0.4)), 4.2, "Tour measure")
    _shot(b, "@measure")


def _check_measure(scene):
    import bpy

    from .. import measure, ui_topbar
    rows = measure.check_test(scene)
    _check(len(rows) == 4, f"{len(rows)} of the 4 measurements are there")
    for name, got, want in rows:
        _check(got is not None, f"'{name}': a part it measures is gone")
        _check(abs(got - want) < 1e-5, f"'{name}' reads {got * 1000:.3f} mm, the base's drawing says {want * 1000:.2f} mm")
    _check(ui_topbar._draw_in_editor_menus in bpy.types.TOPBAR_MT_editor_menus._dyn_ui_initialize(),
           "the top bar has no Measure button")
    col = bpy.data.collections.get(measure.COLLECTION)
    _check(col is not None and sum(1 for o in col.objects if o.type == "FONT") == 4,
           "Show in renders is on but the labels are not in the picture")
    return "500.00 / 4 500.00 / Ø 33.00 / 1 500.00 mm, each within 0.01 mm"


stop("measure", LOOK, "measure", "Measure in the 3D view",
     "Four labels on the crane's base: its thickness 'Between the planes 500.00 mm', two bolt holes 'Distance "
     "4 500.00 mm' with X / Y / Z, a hole's 'Ø 33.00 mm', and through the slice (the base's front half is gone) the cut "
     "face to the back face '1 500.00 mm'. Then click Measure on the top bar (or press M), click a face, another face: "
     "a new label. Corners, edge middles and hole centres snap; Shift does not.", where="Top bar > Measure (key M)",
     since="0.2.244", check=_check_measure, order=110)

stop("size_export", LOOK, "measure", "Size line and Export mesh",
     "The crane's base is selected. Open Measure on the top bar: under the measure buttons it reads 'Size: 5 000 × "
     "3 000 × 500 mm'; click the line to copy it. Click the boom in the view: the size changes to the boom's. Then "
     "File > Export mesh…: pick STL, Whole model, mm and Export – an STL of the crane is saved (open it in a 3D-printing "
     "or CAD program to look); OBJ and glTF carry the looks' colours.", where="Top bar > Measure (Size line); File > "
     "Export mesh…", since="0.2.291", shot="Measure in the 3D view", select=("BASE",), check=_check_size_export,
     order=120)
