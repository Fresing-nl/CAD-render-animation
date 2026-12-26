"""Test tour set "pattern": copies in a row and in a circle (task 0798) – its build and its stop."""

from __future__ import annotations

import math

from ...core import places
from ..tour import ALL, Build, MOTION, _camera, _check, _ob, _shot, _studio, _update, stop, tour_set

DIST = 12.0                         # metres between the cranes' middles


@tour_set("pattern", "Copies in a pattern", "test_crane_a.step", added="0.2.639", changed="0.2.685", order=625)
def build_pattern(b: Build):
    """The crane with the crane lesson's joints: a row of four – three light copies, the last made a working copy with
    its boom up 25° –, and the original's boom up 10°, which the light copies show too."""
    from .. import animation, joints, lesson, pattern
    sc = b.scene
    lesson.run(sc, "crane")
    animation.clear_keys(sc)
    _studio(b)
    p = pattern.make(sc, _ob(sc, "TEST.CRANE"), {"layout": "ROW", "count": 4, "dist": DIST, "axis": "Y"}, "LIGHT")
    pattern.make_working(sc, p, [p.copies[2].key])
    joints.set_value(joints.find(sc, "Boom"), math.radians(10.0))
    joints.set_value(joints.find(sc, "Boom (2)"), math.radians(25.0))
    _update()
    _camera(b, "ISO", "Tour view")
    _shot(b, "@pattern")


def _pattern_setup(scene):
    from .. import panels
    try:
        panels.open_to("FRESING_PT_patterns")
    except Exception:  # noqa: BLE001 - the stop still opens
        pass


def _check_pattern(scene):
    from .. import joints, pattern
    _check(len(scene.fresing.patterns) == 1, f"{len(scene.fresing.patterns)} patterns, not one")
    p = scene.fresing.patterns[0]
    t = pattern.tally(p)
    _check(t == {"LIGHT": 2, "WORKING": 1, "OUT": 0}, f"the copies are {t}")
    ys = [c.ob.matrix_world.translation.y - p.source.matrix_world.translation.y
          for c in p.copies if c.kind == "WORKING"]
    _check(abs(ys[0] - 3 * DIST) < 1e-3, f"the working copy stands {ys[0]:.3f} m along the row, not {3 * DIST:.0f}")
    for k, c in enumerate(p.copies[:2], 1):
        d = pattern.shift(c.ob).translation
        _check(abs(d.y - k * DIST) < 1e-3 and abs(d.x) + abs(d.z) < 1e-3, f"light copy {k} stands at {tuple(d)}")
    up = [math.degrees(joints.get_value(joints.find(scene, n))) for n in ("Boom", "Boom (2)")]
    _check(abs(up[0] - 10.0) < 0.05 and abs(up[1] - 25.0) < 0.05, f"the booms are at {up}, not 10° and 25°")
    return f"row of 4, {DIST:.0f} m apart: 2 light copies, 1 working copy (boom {up[1]:.0f}°, original {up[0]:.0f}°)"


stop("pattern", MOTION, "pattern", "Pattern: a row of cranes",
     "Four cranes in a row. The first is the original, its boom up 10°. The next two are light copies: they show the "
     "original, so their booms are up 10° too – move the original's boom (4 Motion > Joints) and they follow. The last "
     "is a working copy with its own joint 'Boom (2)', up 25°. 2 Structure > Patterns has the row's line: Change… opens "
     "it with its number and distance.",
     where=places.where("FRESING_PT_patterns"), since="0.2.639", select=("TEST.CRANE",),
     check=_check_pattern, setup=_pattern_setup, models=ALL, order=1005)
