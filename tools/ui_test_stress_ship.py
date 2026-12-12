"""Real-app test, task 0659c: PC check Stress on the ship – with FRESING_PCCHECK_STRESS_MODEL=ship-100k (here in its
small form, FRESING_PCCHECK_STRESS_SMALL=1: the "tiny" ship of ~2,900 parts; GitHub never makes the 100k ship) a Stress
run starts, makes the ship with ``pccheck/stress_ship.py`` and keeps it, imports it, reads its joint sheet and makes the
joints (line "joints, Build and playback"), and its run gets a key of its own in the history (mod("pccheck.stress"),
mod("pccheck.stress_ship")). A second run takes the kept ship.

    xvfb-run -a -s "-screen 0 1800x2600x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_stress_ship.py
The report and the log go to $UITEST_OUT (default ~/fresing_ui_test_stress_ship)."""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "stressship",
    "checks": 9,
    "run": "app",
    "about": ("Real app: PC check Stress on the ship (FRESING_PCCHECK_STRESS_MODEL, the small ship) – the ship made and "
              "kept, imported, its joint sheet read and its joints built; a key of its own (ui_test_stress_ship.py)"),
}

import importlib
import json
import os
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_stress_ship"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_stress_ship.log"), "w")
RESULTS = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def mod(name):
    import addon_utils
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def one_run(ids, folder):
    runner, checks = mod("pccheck.runner"), mod("pccheck.checks")
    lines = [ln for ln in checks.LINES if ln.id in ids]
    return runner.run("stress", desktop=folder, open_report=False, lines=lines)


def main():
    os.environ.update(FRESING_PCCHECK_STRESS_MODEL="ship-100k", FRESING_PCCHECK_STRESS_SMALL="1",
                      FRESING_PCCHECK_DIR=os.path.join(OUT, "history"), FRESING_PCCHECK_NO_OPEN="1")
    stress = mod("pccheck.stress")
    check("the ship's small form is chosen", stress.ship_size() == "tiny", stress.ship_size())
    run = one_run({"stress.model", "stress.import_normal", "stress.build"}, os.path.join(OUT, "first"))
    by = {r.id: r for r in run.results}
    check("three lines ran, every one OK", len(by) == 3 and all(r.status == "OK" for r in by.values()),
          "; ".join(f"{r.id} {r.status} {r.reason}" for r in run.results))
    m = by.get("stress.model")
    check("the ship was made now and named in the line", m is not None and m.note.startswith("ship-100k:")
          and m.metrics.get("made now (else kept from an earlier run)", (0,))[0] == 1, m and m.note)
    imp = by.get("stress.import_normal")
    check("the ship came in (2,000 parts or more)", imp is not None and imp.metrics.get("parts", (0,))[0] >= 2000,
          imp and imp.note)
    b = by.get("stress.build")
    check("its joint sheet was read: the crane, the davits and the deck machinery have joints",
          b is not None and b.metrics.get("joints", (0,))[0] >= 10, b and b.note)
    names = [j.name for j in bpy.context.scene.fresing.joints]
    check("the turntable and the stern gantry are among them",
          any(n.endswith(": Turntable turn") for n in names) and any(n.endswith(": Gantry tilt") for n in names),
          ", ".join(names)[:300])
    check("the run has a key of its own", run.key == "stress+ship-100k-small", run.key)
    again = one_run({"stress.model"}, os.path.join(OUT, "second"))
    m2 = again.results[0] if again.results else None
    check("a second run takes the kept ship", m2 is not None and m2.status == "OK"
          and m2.metrics.get("made now (else kept from an earlier run)", (1,))[0] == 0, m2 and m2.note)
    with open(os.path.join(OUT, "history", "history.json"), encoding="utf-8") as fh:
        keys = [r.get("key") for r in json.load(fh).get("runs", [])]
    check("the history holds both runs under the ship's key", keys == ["stress+ship-100k-small"] * 2, str(keys))


def driver():
    try:
        main()
    except Exception:
        log("ERROR", traceback.format_exc())
        check("main", False, "exception")
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
