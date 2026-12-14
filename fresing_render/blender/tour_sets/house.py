"""Test tour set "house": House from House Planner – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import json
import math
import os

from ..tour import Build, DATA, OUT, _channel, _check, _shot, _update, stop, tour_set

HOUSE_MOMENT = "summer-evening"


@tour_set("house", "House from House Planner", "example-house.hpscene", added="0.2.92", changed="0.2.370", order=530)
def build_house(b: Build):
    """The made-up example house (task 0413: three storeys, 5.9 MB; before it the brick box): imported and shown on the summer evening in the view
    from the recipe's camera. Not baked here (task 0413: baking the 5.9 MB house made the stop ~80 s longer; the bake
    is tested by the PC check's house lines and tests/test_house_blender.py)."""
    import shutil

    import bpy

    from .. import house_bake, house_import
    sc = b.scene
    src = b.file("example-house.hpscene")
    shutil.copyfile(os.path.join(DATA, "example-house.hpscene"), src)
    house = house_import.import_scene(sc, src)["house"]
    cam = house.recipe.cameras.get("garden-view") or next(iter(house.recipe.cameras.values()))
    data = bpy.data.cameras.new("Tour garden")
    data.sensor_fit = "VERTICAL"
    data.angle_y = math.radians(float(cam.fov))
    ob = bpy.data.objects.new("Tour garden", data)
    sc.collection.objects.link(ob)
    ob.matrix_world = house_bake.camera_matrix(cam.position, cam.target)
    sc.camera = ob
    house_import.preview(sc, HOUSE_MOMENT)
    _update()
    _shot(b, "@house")


def _check_house(scene):
    from ...core import house_scene as hs
    from .. import house_import
    _check(house_import.has_house(scene), "no house in this project")
    h = house_import.settings(scene)
    house = house_import.house(scene)
    m = next((x for x in house.recipe.moments if x.id == HOUSE_MOMENT), None)
    _check(m is not None, f"the sample has no moment '{HOUSE_MOMENT}'")
    el, az = hs.sun_angles(m.direction)
    got = house_import._angle(el, az, _channel(scene, "sun_el"), _channel(scene, "sun_az"))
    _check(got < 0.5, f"the sky's sun is {got:.1f}° from House Planner's evening sun")
    _check(len(house.recipe.moments) == 6, f"the example house has {len(house.recipe.moments)} moments, not 6")
    return f"evening sun {el:.1f}° high; {len(house.recipe.moments)} moments"


TOOLBOX_TITLE = "Sample house – Learning hub"


def toolbox_folder() -> str:
    """The test tour's own Toolbox folder (task 0217), next to the tour project – never the real one."""
    import tempfile

    import bpy
    base = os.path.dirname(bpy.data.filepath) if bpy.data.filepath else tempfile.gettempdir()
    return os.path.join(base, "Toolbox (Learning hub)")


def _toolbox_setup(scene):
    """A house sent the way House Planner will send it, into the tour's own Toolbox folder; the app watches that
    folder until the job is over (then the real one again)."""
    import shutil
    from pathlib import Path

    from ...core import toolbox as tb
    from .. import toolbox_inbox as ti
    root = Path(toolbox_folder())
    if (root / "toolbox-folder.json").is_file() and not tb.is_link(root):
        shutil.rmtree(root, ignore_errors=True)
    ti.use_folder(root, keep=root.parent / "Toolbox (Learning hub) kept", home_after=True, samples=4, photo_samples=4,
                  quick=True)
    tb.play_house_planner(root, Path(DATA) / "sample-house.hpscene", TOOLBOX_TITLE)
    ti.look()


def _check_toolbox(scene):
    """The tour's job: waiting (Bake now in the panel); after Bake now, baked and sent back. In the automatic runs (no
    window) only the waiting is checked: the PC check's line house.toolbox bakes and sends back."""
    import json
    from pathlib import Path

    import bpy

    from ...core import house_scene as hs
    from ...core import toolbox as tb
    from .. import toolbox_inbox as ti
    root = Path(toolbox_folder())
    inbox = root / "tools" / tb.ME / "inbox"
    _check(inbox.is_dir(), "the tour's Toolbox folder is missing: press Go again")
    jobs = []
    for d in sorted(inbox.iterdir()):
        try:
            if json.loads((d / "job.json").read_text("utf-8")).get("title") == TOOLBOX_TITLE:
                jobs.append(d)
        except (OSError, ValueError):
            continue
    _check(jobs, "no house arrived in the tour's Toolbox folder: press Go again")
    d = jobs[-1]
    st = json.loads((d / "status.json").read_text("utf-8")) if (d / "status.json").is_file() else {}
    if st.get("state") == "waiting" and bpy.app.background:
        # the automatic runs (Test tour line, mode Tour) check that the house waits for Bake now; the bake itself is
        # the PC check's line house.toolbox (~40 s: run here too it pushed the PC check past its time on GitHub)
        _check(st.get("text", "").endswith("press Bake now"), f"the house does not wait for Bake now: {st}")
        _check([j.id for j in ti.waiting()] == [d.name], "the app does not show the house with Bake now")
        return "the house waits for Bake now (the PC check's line house.toolbox bakes it and sends it back)"
    _check(st.get("state") != "waiting", "the house waits: press Bake now in 5 Scene & Render > House from House "
           "Planner, then check again when it says Sent back to House Planner")
    _check(st.get("state") != "working", "it still bakes: check again when it says Sent back to House Planner")
    _check(st.get("state") == "done", f"the job ended {st.get('state')}: {st.get('text', '')}")
    reply = root / "tools" / tb.HOUSE_PLANNER / "inbox" / st.get("reply", "-")
    _check(reply.is_dir(), "no reply job in House Planner's inbox")
    job = json.loads((reply / "job.json").read_text("utf-8"))
    bake = reply / job["files"][0]["name"]
    bad = hs.structure_problems(str(bake), hs.read_scene(os.path.join(DATA, "sample-house.hpscene")))
    _check(not bad, "the bake package sent back is not right: " + "; ".join(bad[:2]))
    _check(not any(s.name.startswith("House –") for s in bpy.data.scenes), "the house's own scene is still there")
    return f"sent back to House Planner: {bake.name}, {bake.stat().st_size / 1024:.0f} KB"


stop("house", OUT, "house", "House from House Planner",
     "The made-up example house from House Planner (three storeys, a gable roof, a terrace and a planted garden) on a "
     "summer evening: a low sun, long warm shadows across the plot (switch Live preview on, at the top of the left "
     "panel: the Solid view stays grey and the eye buttons of 5 Scene & Render show nothing in it). 5 Scene & Render > House from House Planner lists the seasons "
     "and moments (Preview shows each one). The Learning hub does not bake this house: that takes minutes.",
     where="File > Import House Planner scene (Full access: File > Import > …); 5 Scene & Render > House from House Planner", since="0.2.92",
     check=_check_house, changed="0.2.361", order=1500)

stop("house_toolbox", OUT, "house", "A house arrives by itself",
     "A house sent from House Planner waits at the top of 5 Scene & Render > House from House Planner: \"From House "
     "Planner: Sample house – Learning hub\" with Bake now and Not now. Press Bake now: a scene \"House – Sample house – "
     "Learning hub\" shows the house while it bakes (progress and Cancel in the panel), then the Learning hub comes back "
     "and the panel says Sent back to House Planner. (The Learning hub uses a Toolbox folder of its own next to its project, "
     "and bakes small: one moment, 4 samples.)",
     where="5 Scene & Render > House from House Planner", since="0.2.173", shot="House from House Planner",
     check=_check_toolbox, setup=_toolbox_setup, auto=lambda ctx, scene, st: "", order=1510)
