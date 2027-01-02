"""1054a. Use the existing crane view for a short timing exercise."""
from ..tour import HUB_SET, LOOK, _check, stop


def _check_speed(scene):
    from .. import apptools
    from ..speed_stats import project
    import bpy
    _check("fresing.speed" in apptools.entries() and bpy.ops.fresing.speed.poll(), "Recorder missing")
    n = project(bpy.context)["view_triangles"]
    _check(n > 0, "No triangles in view")
    return f"{n} triangles in view"


stop("speed_recorder", LOOK, HUB_SET, "Record what is slow",
     "Press Start, turn the crane in the view for a few seconds and click Stop in the header. "
     "Read the turning speed and the longest wait. Closing the page sends nothing.",
     where="Fresing > Tools and checks > Record what is slow…", shot="Tour view",
     check=_check_speed, since="next", order=305)
