"""Task 0876a (0788 T7): how long do real-app tests take when the graphics card draws the app's window? On the owner's PC, in
the Ubuntu of task 0770 (WSL2). Does it alone, ~10 minutes:

    cd ~/fr && git fetch -q origin main && git checkout -q FETCH_HEAD && python3 tasks/0876/window_on_card.py

It first asks Blender who draws a window on the virtual screen: normally the processor ("llvmpipe"); with Mesa's own driver for
WSL2 (GALLIUM_DRIVER=d3d12) it should be the card. If the card cannot be reached it says so and stops (that is an answer too).
Else the same tests run twice, once each way. Renders stay on the processor in both, so only the window differs.
"""
import json
import os
import re
import resource
import shutil
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import local_run as R  # noqa: E402

TESTS = os.environ.get("FR_TESTS", "look,colours,anim_bars,maker_doors,measure,paintundo")
OUT = os.path.join(R.HOME, "fr-window")
CARD = {"GALLIUM_DRIVER": "d3d12", "MESA_D3D12_DEFAULT_ADAPTER_NAME": "NVIDIA"}
ASK = ("import bpy, gpu, os\n"
       "def go():\n"
       "    print('WHO DRAWS:', gpu.platform.renderer_get(), '|', gpu.platform.version_get(), '|', gpu.platform.backend_type_get(), flush=True)\n"
       "    os._exit(0)\n"
       "bpy.app.timers.register(go, first_interval=2.0)\n")


def env_of(card, name):
    folder = os.path.join(OUT, name)
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    env = R.piece_env(folder, type("O", (), {"gpu": False})())
    env.pop("GALLIUM_DRIVER", None)
    if card:
        env.update(CARD)
    return env, folder


def who(card):
    env, _f = env_of(card, "ask")
    try:
        r = subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 1280x800x24", R.BLENDER, "--factory-startup", "--python-expr", ASK],
                           env=env, cwd=ROOT, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return "no answer in 2 minutes"
    m = re.search(r"WHO DRAWS: (.*)", r.stdout)
    return m[1] if m else f"Blender did not start its window (exit {r.returncode}): " + (r.stdout + r.stderr)[-300:].replace("\n", " ")


def tests(card):
    name = "card" if card else "processor"
    env, folder = env_of(card, name)
    c0, t0 = resource.getrusage(resource.RUSAGE_CHILDREN), time.time()
    with open(os.path.join(folder, "log.txt"), "w+", encoding="utf-8") as fh:
        try:
            subprocess.run([os.path.join(R.VENV, "bin", "python"), "tools/ci_real_app.py", "--blender", R.BLENDER, "--wheels", R.WHEELS,
                            "--out", os.path.join(folder, "out"), "--only", TESTS, "--pcc", "", "--timeout-min", "3"],
                           cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT, timeout=480)
        except subprocess.TimeoutExpired:
            pass
        fh.seek(0)
        rows = R.real_rows(fh.read())
    c1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"seconds": round(time.time() - t0), "processor_s": round(c1.ru_utime + c1.ru_stime - c0.ru_utime - c0.ru_stime),
            "tests": [{k: r[k] for k in ("title", "ok", "secs")} for r in rows]}


def main():
    for p in (R.BLENDER, R.VENV, R.WHEELS):
        if not os.path.exists(p):
            print("First this line, once:  python3 tools/local_run.py --setup")
            return 2
    os.makedirs(OUT, exist_ok=True)
    r = {"cards": R.gpu_info(), "cpu": R.cpu_info(), "processor": {"drawn_by": who(False)}, "card": {"drawn_by": who(True)}}
    w = ["RESULT window on the card (task 0876a)", f"normally drawn by: {r['processor']['drawn_by']}", f"with the card:     {r['card']['drawn_by']}"]
    if not re.search(r"D3D12|NVIDIA", r["card"]["drawn_by"], re.I):
        w.append("THE CARD CANNOT DRAW THE WINDOW THIS WAY on this PC. That is the answer; nothing more to do.")
    else:
        for k in ("processor", "card"):
            print(f"The tests with the window drawn by the {k} (~4 min) …", flush=True)
            r[k].update(tests(k == "card"))
            w.append(f"{k}: {r[k]['seconds']} s, {r[k]['processor_s']} processor-seconds; "
                     + ", ".join(f"{t['title'].split(' (')[0].split(' – ')[0]} {t['secs']} s{'' if t['ok'] else ' FAILED'}" for t in r[k]["tests"]))
    with open(os.path.join(OUT, "result.json"), "w", encoding="utf-8") as fh:
        json.dump(r, fh, indent=1)
    print("\n" + "\n".join(w) + "\n\nCopy these lines into the lead chat.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
