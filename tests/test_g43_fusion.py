"""Task 0461 (AI user tests B5, 0456 row 1): Fusion puts the G43 for a new tool two lines after its M6
(``T2 M6`` / ``S… M3`` / ``G0 X Y`` / ``G43 Z H2``). Before 0461 the app took "no G43" at the M6 and kept T1's length
for all of T2: the step warned "has no G43 H2", T2 was drawn 28 mm below the program and the clash check reported it
inside the block. Here on the test tour's "Three tools" set (T2 28 mm longer than T1): Fusion's layout, the old layout
(``T2 M6 G43 H2``) and no G43 at all.
"""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, clash, gcode, tour  # noqa: E402
from fresing_render.core import clash as core_clash  # noqa: E402
from fresing_render.core import gcode as core  # noqa: E402

MM = 1e-3

OLD = "G0 Z10\nM5\nT2 M6 G43 H2\nS12000 M3\nG0 X-40 Y20 Z5\n"
# Fusion's layout for T2 (its post: tool call, spindle, coolant, the XY rapid, then G43 with the first Z)
FUSION = "G0 Z10\nM5\nT2 M6\nS12000 M3\nM8\nG0 X-40 Y20\nG43 Z5 H2\n"


@pytest.fixture(scope="module")
def tools_set(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    folder = str(tmp_path_factory.mktemp("tour"))
    out = tour.build_all(folder, "9.9.9", only=("tools",))
    assert not out["errors"], out["errors"]
    tour.open_set(folder, "9.9.9", "tools")
    yield folder
    fresing_render.unregister()


def _run(folder, name, text):
    assert OLD in tour.TOOLS_TOUR
    sc = bpy.context.scene
    a = sc.fresing.animations["Three tools"]
    b = next(x for x in a.blocks if x.kind == "GCODE")
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    b.gcode_file = path
    gcode.step_changed(sc, b)
    r = animation.bake(sc, a)
    rows = clash.check(sc, store=False).rows
    mach = gcode.Machine(sc)
    sch = core.Schedule(gcode.read_program(sc, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(sc, a, b, mach))
    return sc, a, b, r, rows, sch


def _t2_on_program(sc, a, b, sch):
    """The worst distance (mm, along z) of T2's tip from the program over T2's cuts, read from the built frames."""
    mach = gcode.Machine(sc)
    z = sc.fresing.cnc.zero_empty
    o = gcode.copies(sc)[2]
    tip = Vector(o["fr_tip"])
    fps = animation.fps_of(a)
    f0 = animation.frame_of(a, b.start)
    worst = 0.0
    feeds = [p for p in sch.pieces if p.move.kind == "FEED" and p.move.tool == 2 and p.vd > 0]
    assert feeds
    for p in feeds:
        for u in (0.25, 0.5, 0.75):
            t = p.v0 + p.vd * u
            f = f0 + t * fps
            sc.frame_set(int(math.floor(f)), subframe=f - math.floor(f))
            got = z.matrix_world.inverted() @ (o.matrix_world @ tip) / MM
            want = Vector(sch.point_at(t)) - Vector(mach.g54)
            worst = max(worst, abs(got.z - want.z))
    return worst


def test_fusion_layout_t2_at_its_own_length_no_warning_no_clash(tools_set):
    sc, a, b, r, rows, sch = _run(tools_set, "fusion.ngc", tour.TOOLS_TOUR.replace(OLD, FUSION))
    assert not [w for w in r["warnings"] if "G43" in w], r["warnings"]
    assert gcode.g43_rows(sc) == []
    assert not rows, [core_clash.row_text(x) for x in rows]
    assert _t2_on_program(sc, a, b, sch) < 0.01


def test_old_layout_unchanged(tools_set):
    sc, a, b, r, rows, sch = _run(tools_set, "old.ngc", tour.TOOLS_TOUR)
    assert not [w for w in r["warnings"] if "G43" in w], r["warnings"]
    assert not rows, [core_clash.row_text(x) for x in rows]
    assert _t2_on_program(sc, a, b, sch) < 0.01


def test_no_g43_for_t2_still_warns(tools_set):
    sc, a, b, r, rows, sch = _run(tools_set, "none.ngc", tour.TOOLS_TOUR.replace("T2 M6 G43 H2\n", "T2 M6\n"))
    lines = [w for w in r["warnings"] if "G43" in w]
    assert len(lines) == 1 and "T2 (M6 on line 10) is 28.0 mm longer than T1 and has no G43 H2" in lines[0], lines
    assert [x for x in rows if "no G43 H2" in x.a]
