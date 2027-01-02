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
box = 'fresing_render.core.vehicles.bodies.box'
hull = 'fresing_render.core.boats.ship_parts.cargo_hull'
assert box not in sys.modules and hull not in sys.modules

# An interrupted read after the bus designs should not poison every retry.
import importlib
from unittest.mock import patch
real_import = importlib.import_module
def fail(name, *args, **kwargs):
    if name == box:
        raise OSError("interrupted read")
    return real_import(name, *args, **kwargs)
with patch.object(importlib, "import_module", fail):
    try:
        vehicles.designs_of()
    except OSError:
        pass
    else:
        raise AssertionError("box was not consulted")
# The very first success may ask for a particular truck by name.
assert vehicles.random_spec(2, {"design":"truck_long_round"})["design"] == "truck_long_round"
sp = vehicles.read('{"kind":"truck","design":"truck_long_round"}')
assert vehicles.design_of(sp).id == 'truck_long_round'
assert box in sys.modules and hull not in sys.modules
assert truck_frame.modules('body')
assert ship_frame.modules('hull')
assert hull in sys.modules
for catalogue in (vehicles, boats):
    offered = catalogue.designs_of()
    assert offered and all(catalogue.design(d.id) is d for d in offered)
    assert catalogue.designs_of() == offered
app.unregister()
"""], cwd=Path(__file__).resolve().parents[1], check=True)
