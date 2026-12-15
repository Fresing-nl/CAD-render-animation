"""Task 0536i, Blender as a Python module: a project whose "Units for outputs" are Imperial exports a 3D page that
carries them (its settings' ``units`` block), keeps its model and numeric data SI (the same .glb as in Metric), writes a
label's live numbers in feet / pounds on the page and in renders (``callouts.label_text``), and the export window says
which units the page speaks.
"""

import json
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import callouts, ui_web3d, units_choice, web3d  # noqa: E402
from fresing_render.core import units as U, web3d_env as env  # noqa: E402

HERE = os.path.dirname(__file__)
MILL = os.path.join(HERE, "data", "test_mill.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _settings(page: str) -> dict:
    start = page.index('id="fr-env">') + len('id="fr-env">')
    return json.loads(page[start:page.index("</script>", start)])


def _glb(data: bytes):
    import struct
    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + n])
    return doc, data[20 + n:]


def test_an_imperial_project_exports_an_imperial_page(tmp_path, monkeypatch):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=MILL, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    sc.fresing.web3d.texture_size = "512"
    sc.fresing.web3d.light = "LIVE"    # task 0742: not about light – as before
    sc.fresing.web3d.hide_names = False                     # the labels become the parts' cards
    part = next(ob for ob in sc.objects if ob.type == "MESH" and ob.name.startswith("BED"))
    callouts.add(sc, part, part.matrix_world.translation, text="Load {load} t\nRadius {radius} m")
    monkeypatch.setattr(callouts, "live_values", lambda scene, p: {"load": 12.5, "radius": 2.0})

    units_choice.set_output(None)                           # As my units: the user's (Metric here)
    assert ui_web3d.units_text(sc).startswith("Units for outputs: As my units")
    metric = str(tmp_path / "metric.html")
    assert bpy.ops.fresing.web3d_export(filepath=metric) == {"FINISHED"}
    glb_metric = open(web3d.settings(sc).last_path, "rb").read()
    assert web3d.part_labels(sc)[part.name] == "Load 12.50 t\nRadius 2.0 m"

    units_choice.set_output(U.Choice(U.IMPERIAL, decimal=","))
    assert ui_web3d.units_text(sc) == "Units for outputs: Imperial"
    assert callouts.label_text(sc, sc.fresing.callouts[0]) == "Load 27 558 lb\nRadius 6′ 6 3/4″"
    imperial = str(tmp_path / "imperial.html")
    assert bpy.ops.fresing.web3d_export(filepath=imperial) == {"FINISHED"}
    glb_imperial = open(web3d.settings(sc).last_path, "rb").read()

    a = _settings(open(metric, encoding="utf-8").read())
    b = _settings(open(imperial, encoding="utf-8").read())
    assert a["units"]["units"]["size"] == "mm" and a["units"]["units"]["distance"] == "m"
    assert b["units"]["units"] == U.IMPERIAL_UNITS and b["units"]["decimal"] == ","
    assert U.from_dict(b["units"])[0].units == U.IMPERIAL_UNITS
    a.pop("units"), b.pop("units")
    assert a == b                                           # everything else on the page is the same
    # the model: the same bytes but the label's card (a node's extras.fr_card) – the page's data stays SI
    ja, ba = _glb(glb_metric)
    jb, bb = _glb(glb_imperial)
    cards = [nd["extras"].pop("fr_card") for nd in jb["nodes"] if "fr_card" in nd.get("extras", {})]
    [nd["extras"].pop("fr_card") for nd in ja["nodes"] if "fr_card" in nd.get("extras", {})]
    assert "Load 27\u00a0558 lb\nRadius 6′ 6 3/4″" in cards
    assert ja == jb and ba == bb
    assert "FRUnits" in open(imperial, encoding="utf-8").read()
    units_choice.set_output(None)
