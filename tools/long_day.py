"""One reproducible shift in a disposable, installed Fresing Render window (1055b).

python tools/long_day.py --blender /path/to/blender --wheels /path/to/linux-wheels \
    --model small --seed 1055 --minutes 60 --out results

The parent keeps the last action even on a native crash. A main-loop timer measures
the longest gap between callbacks including redraws. Time spent making the test
STEP file is outside the shift. No user project or settings folder is opened.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import traceback

CLOCK = time.monotonic
PREFIX = "LONG_DAY "
FAULT = re.compile(r"Traceback \(most recent call last\)|\bERROR\b|\bError:|Exception ignored|Segmentation fault|fatal error", re.I)


def emit(**event):
    print(PREFIX + json.dumps(event), flush=True)


def event(win, key, x, y):
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    for value in ("PRESS", "RELEASE"):
        win.event_simulate(type=key, value=value, x=x, y=y)


def view(bpy):
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def actions(bpy, pkg, day, name):
    """Yield to Blender between events. File changes must happen outside a context override."""
    def mod(key):
        return importlib.import_module(pkg + "." + key)

    def wait_for(test, seconds=15):
        until = CLOCK() + seconds
        while not test():
            if CLOCK() > until:
                raise RuntimeError(f"{name} did not finish in {seconds} s")
            yield

    shared = mod("pccheck.long_day")
    ops = bpy.ops.fresing
    if name == "generate":
        mod("pccheck.stress").make_model(str(day.work / "Stress.step"))
    elif name in ("import", "stress", "update"):
        yield from day.import_step(name)
    elif name in ("click", "dismiss"):
        win, _, r = view(bpy)
        event(win, "ESC" if name == "dismiss" else "LEFTMOUSE", r.x + r.width // 2, r.y + r.height // 2)
    elif name in ("window", "close"):
        windows = mod("blender.ops_make")
        op = ops.make_window if name == "window" else ops.make_close
        shared.finished(op(key="still"))
        yield from wait_for(lambda: bool(windows.output_windows("still")) == (name == "window"))
    elif name in ("live", "solid", "make"):
        win, area, region = view(bpy)
        with bpy.context.temp_override(window=win, area=area, region=region):
            if name == "make":
                win.scene.fresing.use_gpu = False
                shared.finished(ops.render("EXEC_DEFAULT", quality="preview"))
            else:
                shared.finished(ops.preview())
                shared.check((area.spaces.active.shading.type == "RENDERED") == (name == "live"), "wrong preview")
        if name == "make":
            yield from wait_for(lambda: bpy.app.is_job_running("RENDER"))
    elif name == "cancel":
        render = mod("blender.ops_main")
        win = bpy.context.window_manager.windows[-1]
        event(win, "ESC", win.width // 2, win.height // 2)
        yield from wait_for(lambda: not bpy.app.is_job_running("RENDER") and not render.running(), 60)
        shared.check(render._RENDER_STATE.get("cancelled"), "no render cancellation")
    else:
        day.action(name)
    yield


def window_run(config):
    import addon_utils
    import bpy
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    shared = importlib.import_module(pkg + ".pccheck.long_day")
    memory = importlib.import_module(pkg + ".pccheck.stress").current_memory_mb
    day = shared.Day(config["work"], config["model"])
    seed = config["seed"]
    last = CLOCK()
    longest = 0.0

    def shift():
        nonlocal seed, longest
        if day.model == "stress":
            yield from run("generate")
        start = CLOCK()
        yield from run("dismiss")
        yield from run("import")
        if day.model != "small":
            yield from run(day.model)
        yield from run("base")
        while True:
            yield from run("save_as")
            yield from run("reopen")
            for name in shared.plan(seed, day.model):
                yield from run(name)
            if CLOCK() - start >= 60 * config["minutes"]:
                emit(done=True, elapsed=round(CLOCK() - start, 2))
                return
            seed += 20
            yield from run("start")

    def run(name):
        nonlocal longest
        longest = 0.0
        start = CLOCK()
        emit(begin=name, seed=seed, before=round(memory(), 1))
        error = ""
        try:
            yield from actions(bpy, pkg, day, name)
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"[:1000]
            traceback.print_exc()
            yield
        emit(end=name, seconds=round(CLOCK() - start, 3), gap=round(longest, 3),
             after=round(memory(), 1), objects=len(bpy.context.scene.objects), error=error)
        if error and name in ("import", "base", "stress", "place", "generate", "save_as"):
            raise RuntimeError(error)

    work = shift()

    def tick():
        nonlocal last, longest
        now = CLOCK()
        longest = max(longest, now - last)
        last = now
        try:
            next(work)
            return 0.05
        except StopIteration:
            pass
        except Exception:
            traceback.print_exc()
        bpy.ops.wm.quit_blender()
        return None

    bpy.app.timers.register(tick, first_interval=2, persistent=True)


def trace(rows):
    """Leave room for crash examples and the runner's output in the text-only result."""
    lines = ["seed action seconds gap before_MiB after_MiB objects failed"]
    budget = 75000
    for row in rows:
        fields = ("seed", "begin", "seconds", "gap", "before", "after", "objects")
        failed = "end" not in row or bool(row["error"])
        line = " ".join(str(row.get(k, "-")) for k in fields) + f" {int(failed)}"
        budget -= len(line) + 2
        if budget < 0:
            break
        lines.append(line)
    return "\n".join(lines), len(rows) - len(lines) + 1


def report(lines, code, config):
    """Each flushed begin survives a crash. Console messages include asynchronous draw errors."""
    rows, faults, complete, elapsed = [], [], False, 0
    for line in lines:
        if not line.startswith(PREFIX):
            if FAULT.search(line) and not line.startswith("ALSA lib "):
                faults.append([len(rows), line.strip()[:300]])
            continue
        ev = json.loads(line[len(PREFIX):])
        if "begin" in ev:
            rows.append(ev)
        elif "end" in ev:
            rows[-1].update(ev)
        elif ev.get("done"):
            complete, elapsed = True, ev["elapsed"]
    first = next((r["after"] for r in rows if r.get("end") == "import"), None)
    readings = [r["after"] for r in rows if r.get("end") == "small" and not r["error"]]
    growth = round(readings[-1] - first, 1) if first and readings else None
    worst = sorted((r for r in rows if r["begin"] != "generate" and r.get("gap", 0) > 2), key=lambda r: -r["gap"])
    errors = [r for r in rows if r.get("error") or "end" not in r]
    text, omitted = trace(rows)
    return dict(trace=text, omitted=omitted, seed=config["seed"], model=config["model"], minutes=config["minutes"],
                exit=code, elapsed=elapsed,
                complete=complete and code == 0 and elapsed >= config["minutes"] * 60, actions=len(rows),
                small_mb=readings, growth_mb=growth, freezes=len(worst), worst=worst[:10], errors=len(errors),
                examples=errors[:12], console_count=len(faults), console=faults[:10], last=rows[-1:] or [],
                counts={name: sum(r["begin"] == name for r in rows) for name in sorted({r["begin"] for r in rows})})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", required=True)
    parser.add_argument("--wheels", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=1055)
    parser.add_argument("--minutes", type=int, choices=range(1, 61), default=60)
    parser.add_argument("--model", choices=("small", "stress", "place"), default="small")
    a = parser.parse_args()
    import ci_real_app
    a.out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix="long_day_") as work:
        user = os.path.join(work, "settings")
        ci_real_app.install(a.blender, os.path.abspath(a.wheels), user, work)
        config = dict(seed=a.seed, model=a.model, minutes=a.minutes, work=work)
        env = dict(os.environ, BLENDER_USER_RESOURCES=user, TOOLBOX_HOME=os.path.join(work, "Toolbox"),
                   PYTHONUNBUFFERED="1", FRESING_SELFTEST_NO_GPU="1", FR_LONG_DAY=json.dumps(config))
        cmd = ["xvfb-run", "-a", "-s", ci_real_app.SCREEN, a.blender, "-p", "0", "0", "1600", "1100",
               "--app-template", "fresing_render", "--enable-event-simulate", "--python-exit-code", "1",
               "--python", os.path.abspath(__file__)]
        log = a.out / "console.log"
        # The existing runner kills the whole Blender/Xvfb group on timeout.
        code, _, _ = ci_real_app.run(cmd, env, str(log), 60 * (a.minutes + 9))
        with log.open(encoding="utf-8", errors="replace") as stream:
            result = report(stream, code, config)
        print(json.dumps(result, indent=2))
        (a.out / "shift.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        return int(not result["complete"] or result["errors"] or result["console_count"]
                   or result["growth_mb"] is None or result["growth_mb"] > 300)


if __name__ == "__main__":
    if "bpy" in sys.modules and os.environ.get("FR_LONG_DAY"):
        window_run(json.loads(os.environ["FR_LONG_DAY"]))
    else:
        sys.exit(main())
