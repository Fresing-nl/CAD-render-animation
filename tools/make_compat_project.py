"""Make the compatibility test project of the running app version (task 0352).

    ~/venv/bin/python tools/make_compat_project.py <out folder>            # Blender as a Python module
    blender -b --factory-startup --python tools/make_compat_project.py -- <out folder>

Writes ``<out>/format_<FORMAT>/``: one small project per test-tour set in ``COMPAT_SETS`` (``<set>.blend``, saved
compressed, no packed pictures, no bakes – a tour project opens unbuilt), ``summary.json`` (each project's stored
choices: ``blender/compat.summary``, the saved-data list of the task's step 1) and ``<set>.png`` (a tiny Cycles
picture on the processor). Together they use every function family that stores data (``core/compat.FAMILY_DATA``):
the sets are the test tour's own builds, kept working by the tour's tests.

Before the baseline nothing is kept: CI makes the project in the current version and opens it again
(``tests/test_compat_projects.py``). From the baseline on, a release that raises ``FORMAT`` runs this and commits the
folder into ``tests/data/compat/`` (CLAUDE.md section 7); the precheck fails a raised ``FORMAT`` without it.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# test-tour sets (fresing_render/blender/tour.py) whose functions cover every family that stores data:
# crane = looks, motion, scene, animation, video, queue, web, panel; copies = import (copies of a model); mill = milling;
# tools = cnc (the tool library); cylinder = machines; cables = offshore; house = house; lifting = lifting.
# tests/test_compat_projects.py works the coverage out again from core/functions.py and the tour's stops, and fails
# when a family that stores data is missing.
COMPAT_SETS = ("crane", "copies", "mill", "tools", "cylinder", "cables", "house", "lifting", "outdoor",
               "maker",   # outdoor: task 0627b (the terrain store); maker: task 0620e (the workshop)
               "leave_out", "tracks")   # task 0671a: parts left out at import (skip), a track (its rows)


# ---------------------------------------------------------------------------
# task 0671a: the user's hand work the tour's builds do not make, added to a set's project before it is kept – each
# with the app's own calls, as a click would make it. A kept project must hold an example of every choice stored as
# JSON text (fields.json "json": true) and of the hand work the summary compares whole (blender/compat.LONG_CHOICES).
# ---------------------------------------------------------------------------

HAND_GROUP = "Painted by hand (compat)"


def _hand_edits(sc) -> str:
    """Keys changed by hand (``fr_anim_edits``): Build "Boom up", move its last boom key, take the Build off – the
    edit is kept for the animation's next Build (0380)."""
    from fresing_render.blender import animation, joints
    a = sc.fresing.animations["Boom up"]
    animation.bake(sc, a)
    fc = animation._bag(joints.find(sc, "Boom").motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    k = fc.keyframe_points[-1]
    v = k.co[1] - 0.05
    k.co[1] = k.handle_left[1] = k.handle_right[1] = v
    fc.update()
    animation.clear_keys(sc)
    return "keys changed by hand: " + ", ".join(animation.kept_edits(sc, a.name))


def _parts(sc, name: str) -> list:
    from fresing_render.blender import build
    return sorted((o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == name),
                  key=lambda o: build.uid_scope(build.model_root_of(o)))


def _hand_paint(sc) -> str:
    """Painted faces: one face of the boom on every copy (``fr_face_sets``), one only on the second crane's
    (``fr_face_copy``), sorted (``fr_face_groups``: the group each set has on a copy)."""
    from fresing_render.blender import faces, logic
    s = sc.fresing
    logic.ensure_group(s, HAND_GROUP)
    s.groups[HAND_GROUP].material = "paint_gloss"
    s.groups[HAND_GROUP].color = "RAL 3020"
    first, second = _parts(sc, "BOOM")[:2]
    faces.paint(first, [0], HAND_GROUP)
    faces.paint(second, [1], HAND_GROUP, only_this_copy=True)
    logic.apply_rules(sc)                  # Sort parts into groups: each copy's sets get their group (fr_face_groups)
    return f"painted faces on {first.name}, one on {second.name} only"


def _a_copy(sc) -> str:
    """Copy / Paste of a wheel of the first crane (``fr_copy_of``, ``fr_copy_group``)."""
    from fresing_render.blender import copy
    part = _parts(sc, PASTE_PART)[0]
    p = copy.paste(sc, [part])
    return f"pasted {p['roots']}"


def _a_removal(sc) -> str:
    """Remove of one part of the second crane (``fr_removed`` on its model root: a model update keeps it out)."""
    from fresing_render.blender import remove
    part = _parts(sc, REMOVE_PART)[-1]
    name = part.name
    remove.remove(sc, [part])
    return f"removed {name}"


def _workshop_crane(sc) -> str:
    """The set's own overhead crane in the hall (task 0623d; ``fr_wcrane``: its choices on its root) made a small single
    girder with the crane's own settings, as a user may – so the project stays small (the tour's 10 t double girder
    adds ~0.25 MB). Until 0623d the set had no crane and the free-standing one was added here."""
    from fresing_render.blender import maker_cranes, maker_workshop
    runway = maker_workshop.get(sc).cranes[0]["id"]
    maker_cranes.set_crane(sc, runway, 0, **WORKSHOP_CRANE)
    return f"overhead crane {maker_cranes.roots(sc)[runway].name}"


def _workshop_w4(sc) -> str:
    """The hall's saw-tooth roof with its own settings and its roof steel, a mezzanine with a stair and floor markings
    (task 0624d): what 0624 stores in the workshop's settings."""
    from fresing_render.blender import maker_workshop as mw
    mw.set_up_w4(sc, mezzanine=True, markings=True)
    mw.set_room(sc, mw.get(sc).rooms[0].id, roof="sawtooth", pitch=22.0, teeth=3, glazing=75.0, saw_flip=True,
                steel="rafters")
    ws = mw.get(sc)
    return f"a saw-tooth roof, {len(ws.mezzanines)} mezzanine, {len(ws.markings)} markings"


def _own_workspace(sc) -> str:
    """An own workspace (``ws_data``: the project keeps what it shows), saved into a scratch folder – never the user's
    library."""
    from fresing_render.blender import workspaces
    os.environ[workspaces.ENV_FOLDER] = _scratch("workspaces")
    workspaces.save_own(sc, "Compat workspace", note="made by make_compat_project")
    return "own workspace Compat workspace"


def _own_material(sc) -> str:
    """An own material made from the first group's look (``FRProjectMaterial.data``: the project keeps its copy),
    its folder in a scratch folder."""
    import bpy

    from fresing_render.blender import material_picker
    g = sc.fresing.groups[0]
    e = material_picker.save_from_group(bpy.context, g, "Compat blue", "made by make_compat_project",
                                        _scratch("materials"))
    return f"own material {e.key}"


def _lead_recording(sc) -> str:
    """Record a lead motion, step 1 (``lead_rec``: where every joint is when the recording started) – saved in the
    middle of a recording, as a user may."""
    from fresing_render.blender import lead_motions
    return f"lead motion recording of {lead_motions.record_start(sc)} joints"


def _a_weld(sc) -> str:
    """A weld between the pedestal and the base on their touching faces (``seam_data``, ``faces_a`` / ``faces_b``,
    ``prints_a`` / ``prints_b``)."""
    from fresing_render.blender import welds
    a, b = _parts(sc, "PEDESTAL")[0], _parts(sc, "BASE")[0]
    fa = sorted(set(int(f) for f in welds.mesh_tables(a.data)[2]))
    fb = sorted(set(int(f) for f in welds.mesh_tables(b.data)[2]))
    it = welds.make(sc, a, fa, b, fb)
    return f"weld {it.name}"


def _pack_looks(sc) -> str:
    """"Use the new Fresing looks" with the test assets pack (``fr_asset`` on the brought items, ``fr_look_src`` on the
    group materials): the project keeps its own copies, so it opens with the same looks where there is no pack (CI, a
    client's PC). The pack is made at the start of ``make`` (``_PACK``) and looked at only for this one call."""
    from fresing_render.blender import assets, assets_looks
    from fresing_render.core import assets_pack as ap
    was = os.environ.get(ap.ENV)
    os.environ[ap.ENV] = _PACK["folder"]
    assets.SWITCH["read"] = None
    assets.forget()
    assets_looks.forget()
    try:
        res = assets.apply(sc, backup=False)
        done = getattr(res, "done", None)
        return f"pack looks {assets.registry().version}: {len(done) if done is not None else res} changes"
    finally:
        if was is None:
            os.environ.pop(ap.ENV, None)
        else:
            os.environ[ap.ENV] = was
        assets.SWITCH["read"] = None
        assets.forget()
        assets_looks.forget()


_PACK: dict = {}


def _make_pack() -> None:
    from fresing_render.core import assets_pack as ap
    from fresing_render.pccheck import assets_test_pack as tp
    folder = os.path.join(_scratch("pack"), ap.FOLDER)
    tp.make(folder, tp.VERSIONS[0])
    _PACK["folder"] = folder


_SCRATCH: list = []


def _scratch(name: str) -> str:
    path = tempfile.mkdtemp(prefix=f"fr_compat_{name}_")
    _SCRATCH.append(path)
    return path


WORKSHOP_CRANE = {"girders": 1, "capacity_t": 2.0, "walkway": "NO"}
PASTE_PART = "WHEEL"
REMOVE_PART = "ISO 4762 M24 x 60 - 12.9"


def _on_the_ground(sc) -> str:
    """Task 0797: "Follow the ground" chosen for the crane (``fr_ground``, JSON)."""
    from fresing_render.blender import build, ground_drag
    root = build.model_roots(sc)[0]
    ground_drag.set_mode(root, ground_drag.G.FOLLOW)
    return f"Follow the ground on '{root.name}'"


def _field_edge(sc) -> str:
    """Keep both forms of the garden request, one object and a repeated patch (1015c, 1028b)."""
    from fresing_render.blender import garden_things
    from fresing_render.core import garden_things as things
    garden_things.add(sc, things.ask("field_gate", style="rails"), (4, 4, 0))
    patch = things.ask("grass", stage="stubble")
    garden_things.add_many(sc, [(patch, (x, 5, 0), 0) for x in (3, 4)])
    return "a field gate and two patches of cut grass"


# set -> what is added to its project before it is kept (in this order)
def _yard_things(sc) -> str:
    """Task 1015d: a thing of a yard by itself and two in one object, one of them always drawn far."""
    from fresing_render.blender import yard_things as T
    from fresing_render.core import yard_things as Y
    T.add(sc, Y.ask("bollard", kind="double", colour="green", wear=.7), (-30, 0, 0), 20)
    ob = T.add_many(sc, [(Y.ask("cone", wear=.5), (-31, 2, 0), 0), (Y.ask("drums", number=2), (-33, 2, 0), 45)], "Yard things")
    T.set_level(ob, "FAR")
    return "yard things: one by itself, two in one object"


def _garden_things(sc) -> str:
    """1015g: exercise both forms of the garden JSON with one shared mesh."""
    from fresing_render.blender import garden_things as T
    from fresing_render.core import garden_things as G
    a = G.ask("ball", colour="red", number=1)
    T.add(sc, a, (-31, -2, 0))
    T.add_many(sc, [(a, (-32, -2, 0), 0), (G.again(a, colour="blue"), (-33, -2, 0), 45)])
    return "garden things: a single ball and a pair"


HAND_WORK = {
    "crane": (_hand_edits, _own_workspace, _own_material, _lead_recording, _a_weld, _on_the_ground, _yard_things, _garden_things),
    "copies": (_hand_paint, _a_copy, _a_removal),
    "cylinder": (_pack_looks,),
    "maker": (_workshop_crane, _workshop_w4),
    "house": (_field_edge,),
}


def add_hand_work(set_id: str, log=print) -> None:
    import bpy
    sc = bpy.context.scene
    for fn in HAND_WORK.get(set_id, ()):
        log(f"compat project {set_id}: {fn(sc)}")


def covered_families(sets=COMPAT_SETS) -> set:
    """The function families shown by the tour stops of ``sets`` (core/functions.py: each function names its stops)."""
    from fresing_render.blender import tour
    from fresing_render.core import functions
    stop_set = {s.id: s.set for s in tour.STOPS}
    return {f.family for f in functions.FUNCTIONS.values() if any(stop_set.get(st) in sets for st in f.tour)}


def folder_of(out: str, fmt: int | None = None) -> str:
    from fresing_render.core import compat as core
    return os.path.join(out, f"format_{core.FORMAT if fmt is None else fmt}")


def make(out: str, sets=COMPAT_SETS, *, log=print) -> dict:
    """Build the projects into ``folder_of(out)``. Returns {"folder", "files": {set: path}, "errors": {set: text},
    "seconds"}."""
    import bpy

    from fresing_render import __version__
    from fresing_render.blender import compat, tour
    from fresing_render.core import compat as core
    dest = folder_of(out)
    os.makedirs(dest, exist_ok=True)
    t0 = time.time()
    work = tempfile.mkdtemp(prefix="fr_compat_")
    result = {"folder": dest, "files": {}, "errors": {}, "seconds": 0.0}
    summaries = {"format": core.FORMAT, "app": __version__, "projects": {}}
    try:
        if any(_pack_looks in HAND_WORK.get(k, ()) for k in sets):
            _make_pack()
        built = tour.build_all(work, __version__, only=tuple(sets))
        result["errors"].update(built["errors"])
        for set_id in sets:
            src = built["files"].get(set_id)
            if not src:
                continue
            bpy.ops.wm.open_mainfile(filepath=src)
            add_hand_work(set_id, log)
            path = os.path.join(dest, f"{set_id}.blend")
            bpy.ops.wm.save_as_mainfile(filepath=path, check_existing=False, compress=True, relative_remap=True)
            bpy.ops.wm.open_mainfile(filepath=path)   # task 0671a: the summary of the file as kept (what a save
            #                                           drops – a material nothing uses any more – is not in it)
            summaries["projects"][set_id] = compat.summary()
            pic = os.path.join(dest, f"{set_id}.png")
            if not compat.picture(bpy.context.scene, pic):
                log(f"compat project {set_id}: no camera, no picture")
            result["files"][set_id] = path
            log(f"compat project {set_id}: {os.path.getsize(path) // 1024} KB")
    finally:
        shutil.rmtree(work, ignore_errors=True)
        while _SCRATCH:
            shutil.rmtree(_SCRATCH.pop(), ignore_errors=True)
    with open(os.path.join(dest, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summaries, fh, indent=1, sort_keys=True)
    result["seconds"] = round(time.time() - t0, 1)
    return result


def _start_module() -> None:
    """Blender as a Python module: register the app as the tests do."""
    import addon_utils
    import bpy

    import fresing_render
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    if not argv:
        print(__doc__)
        return 2
    os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
    import bpy
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    if not hasattr(bpy.types.Scene, "fresing"):
        _start_module()
    res = make(os.path.abspath(argv[0]))
    print(json.dumps({k: v for k, v in res.items()}, indent=1))
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
