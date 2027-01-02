"""1054e – test the first access in a process untouched by pytest collection."""
import subprocess
import sys
from pathlib import Path

import pytest


def test_catalogues_wait_for_a_request():
    pytest.importorskip("bpy")
    subprocess.run([sys.executable, "-c", """
import sys
import bpy
import fresing_render as app
bpy.ops.wm.read_factory_settings(use_empty=True)
app.register()
from fresing_render.core import vehicles, boats
from fresing_render.core.vehicles import truck_frame
from fresing_render.core.boats import ship_frame
assert not ('fresing_render.core.vehicles.bodies.box' in sys.modules)
assert not ('fresing_render.core.boats.ship_parts.cargo_hull' in sys.modules)
# A saved name can be the very first request, before any menu or search.
sp = vehicles.read('{"kind":"truck","design":"truck_long_round"}')
assert vehicles.design_of(sp).id == 'truck_long_round'
assert ('fresing_render.core.vehicles.bodies.box' in sys.modules) and not ('fresing_render.core.boats.ship_parts.cargo_hull' in sys.modules)
assert truck_frame.modules('body')
assert ship_frame.modules('hull')
assert ('fresing_render.core.boats.ship_parts.cargo_hull' in sys.modules)
for catalogue in (vehicles, boats):
    offered = catalogue.designs_of()
    assert offered and all(catalogue.design(d.id) is d for d in offered)
    assert catalogue.designs_of() == offered
app.unregister()
"""], cwd=Path(__file__).resolve().parents[1], check=True)
