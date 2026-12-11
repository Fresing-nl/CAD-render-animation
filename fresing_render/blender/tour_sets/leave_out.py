"""Test tour set "leave_out": Import options, simple bolts – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, LOOK, _camera, _check, _look, _shot, _surround, _update, stop, tour_set


@tour_set("leave_out", "Import options, simple bolts", "test_crane_a.step", added="0.2.316",
          changed="0.2.316", order=570)
def build_leave_out(b: Build):
    """Task 0342: the crane updated with the import settings' options – Bolts, nuts, washers: Simple, and the hydraulic
    cylinder's sub-assembly unticked – as Update to new revision… with the window would."""
    import bpy

    from .. import build, import_settings
    from ...importer import step_meta
    sc, s = b.scene, b.s
    _look("PRODUCT")
    root = build.model_roots(sc)[0]
    path = root.get(build.PROP_SOURCE, "")
    cyl = next(r[0] for r in step_meta.scan(path)["tree"] if r[1].startswith("HYDRAULIC CYLINDER"))
    data = import_settings.defaults()
    data.update(fasteners="SIMPLE", skip=[cyl], picked=[], paint_look_changed=False)
    data["leave"] = import_settings.leave_of(data)
    import_settings.PENDING[import_settings.path_key(path)] = data
    res = bpy.ops.fresing.import_step(filepath=path, quality="draft", update_root=root.name)
    _check(res == {"FINISHED"}, f"the model update returned {res}: {s.last_message}")
    _update()
    _surround(b, "FACTORY")
    _camera(b, "ISO", "Tour view")
    _shot(b, "@leave_out")


def _check_leave_out(scene):
    from .. import build, import_settings
    from ...importer import step_reader
    names = [o.get(build.PROP_NAME, "") for o in build.iter_parts(scene)]
    _check(not any(n.startswith("HYDRAULIC CYLINDER") for n in names), "the hydraulic cylinder is still there")
    bolts = [o for o in build.iter_parts(scene) if step_reader.is_standard_part(o.get(build.PROP_NAME, ""))]
    _check(len(bolts) == 8, f"{len(bolts)} bolts instead of 8")
    tris = max(len(o.data.polygons) for o in bolts)
    _check(tris <= 80, f"a simple bolt has {tris} faces")
    st = import_settings.settings(build.model_roots(scene)[0])
    _check(st is not None and st.fasteners == "SIMPLE" and st.skip, "the model does not keep its import options")
    lines = [ln.text for ln in scene.fresing.report_left]
    _check(any("sub-assemblies you unticked" in t for t in lines), f"the report says {lines}")
    return f"cylinder left out, 8 simple bolts (at most {tris} triangles each), {len(lines)} report line(s)"


stop("leave_out", LOOK, "leave_out", "Import options: simple bolts",
     "The test crane after Update to new revision… with two of the import settings' options: Bolts, nuts, washers on "
     "Simple – each bolt is a plain hex or round head and a shank – and the hydraulic cylinder's sub-assembly unticked "
     "under More options – it is not there. The update report in 1 Import lists it under Left out; another update with "
     "it ticked brings it back as new.",
     where="1 Import: Import STEP… / Update to new revision… → Import settings (Part size, Bolts, nuts, washers, More "
           "options)", since="0.2.316", check=_check_leave_out, order=350)
