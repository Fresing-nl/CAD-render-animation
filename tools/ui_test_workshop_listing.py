"""Real Blender (background), task 0625a (prep P0625 finding F2): a project saved by a version before 0625 has no
workshop in its hidden model list – Add model from project… then reads it in a background Blender started with
``--factory-startup`` (the add-on is OFF there), and ``models_listing.workshop`` must fall back to the raw ID
properties. This script:

* makes a project with a workshop and a DXF floor plan and no model, in a folder with an accent;
* saves it WITHOUT its model list (as an older version saved it);
* reads it as the window does: ``ops_from_project.start_reading`` (the real Blender program, ``--factory-startup``)
  → the scene is listed with its workshop's settings text;
* reads it in this Blender with the add-on on (``models_listing.read_slowly``: linked for a moment) → the plan too;
* brings it with ``maker_presets.bring_from_project`` into a new project → the same workshop and plan place;
* a project saved by this version has the workshop in its list (``models_listing.read``).

    blender --background --python-exit-code 1 --python tools/ui_test_workshop_listing.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "wslisting",
    "checks": 9,
    "run": "background",
    "about": ("Real Blender, background: a project saved without its model list (as before 0625) still lists its "
              "workshop when the window reads it in a background Blender with the add-on off; read with the add-on "
              "on, its floor plan too; brought into a new project the same (ui_test_workshop_listing.py)"),
}

import importlib
import json
import os
import shutil
import tempfile
import time
import traceback

import addon_utils
import bpy

RES = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name, detail, flush=True)


def main():
    pk = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    addon_utils.enable(pk, default_set=True)
    mod = lambda n: importlib.import_module(pk + "." + n)  # noqa: E731
    MW, MP, MS = mod("blender.maker_workshop"), mod("blender.maker_plan"), mod("blender.maker_presets")
    ML, FP, W = mod("blender.models_listing"), mod("blender.ops_from_project"), mod("core.workshop")
    work = tempfile.mkdtemp(prefix="fr_wslisting_")
    folder = os.path.join(work, "Hallen é")
    os.makedirs(folder)
    try:
        bpy.ops.wm.read_homefile(use_empty=True)
        sc = bpy.context.scene
        MP.set_up_test(sc, folder, "DXF", in_picture=False)
        MW.new_from(sc, W.rectangle(40.0, 22.0, 7.0, "flat", name="Hal één"))
        text = sc.fresing.maker.workshop
        place = (sc.fresing.maker.plan.x, sc.fresing.maker.plan.y)
        old = os.path.join(folder, "older project.blend")
        kept, ML.write = ML.write, (lambda *a, **k: None)          # saved as an older version did: no list inside
        try:
            for t in [t for t in bpy.data.texts if t.name == ML.NAME]:
                bpy.data.texts.remove(t)
            bpy.ops.wm.save_as_mainfile(filepath=old, copy=True)
        finally:
            ML.write = kept
        new = os.path.join(folder, "this version.blend")
        bpy.ops.wm.save_as_mainfile(filepath=new, copy=True)

        bpy.ops.wm.read_homefile(use_empty=True)
        MW.forget()
        check("The older project has no model list inside", ML.read(old) is None)
        t0 = time.perf_counter()
        started = FP.start_reading(old)
        proc, out = FP.READING["proc"], FP.READING["out"]
        code = proc.wait(timeout=300) if proc is not None else None
        got = json.load(open(out, encoding="utf-8")) if out and os.path.isfile(out) else {}
        FP.stop_reading()
        secs = time.perf_counter() - t0
        scenes = got.get("scenes", [])
        ws = scenes[0].get("workshop") if scenes else None
        check("A background Blender (add-on off) reads it", started and code == 0 and got.get("version") == ML.VERSION,
              f"code {code}, {secs:.1f} s")
        check("… and lists its one scene (the workshop's door models beside it)", len(scenes) == 1 and
              all(m.get("uid", "").startswith("fr-ws-") for m in scenes[0]["models"]), json.dumps(scenes)[:200])
        check("… whose settings are the project's (the raw properties' fallback)", ws is not None and
              ws.get("text") == text, str(ws)[:120])

        slow = ML.read_slowly(old)
        entry = slow["scenes"][0].get("workshop") if slow.get("scenes") else None
        check("Read with the add-on on: the workshop and its plan's choices", entry is not None and
              entry["text"] == text and entry.get("plan", {}).get("kind") == "DXF", str(entry)[:120])
        check("… nothing of it left here", not bpy.data.libraries and len(bpy.data.scenes) == 1)

        sc = bpy.context.scene
        said = MS.bring_from_project(sc, old, entry, where="own")
        got_ws = MW.get(sc)
        plain = {k: v for k, v in W.to_data(got_ws).items() if k != "source_key"} if got_ws else {}
        check("Brought into a new project: the same workshop", plain == json.loads(text), said[:120])
        p = sc.fresing.maker.plan
        check("… with its plan at its place", p.kind == "DXF" and abs(p.x - place[0]) < 1e-6
              and abs(p.y - place[1]) < 1e-6, f"{p.x:.3f}, {p.y:.3f}")

        listed = ML.read(new)
        check("A project saved by this version lists its workshop", listed is not None and
              listed["scenes"][0]["workshop"]["text"] == text)
    finally:
        shutil.rmtree(work, ignore_errors=True)


try:
    main()
except Exception:  # noqa: BLE001
    traceback.print_exc()
    RES.append(False)
print(f"RESULT {sum(RES)}/{len(RES)}", flush=True)
if not RES or not all(RES):
    raise SystemExit(1)
