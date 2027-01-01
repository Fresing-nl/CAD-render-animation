"""Real-app tests in one go: for the automatic tests on GitHub, and usable on a chat machine.

Installs the extension (built with Linux wheels) and the app template into a real Blender with
its own, fresh settings folder (BLENDER_USER_RESOURCES), then runs:

    ui1    tools/ui_test_app.py   - the real app on a virtual screen, simulated clicks, screenshots
    ui2    tools/ui_test_app2.py  - the remaining buttons, undo/redo
    faces  tools/ui_test_faces.py - painted faces: from CAD, 'Paint faces' with clicks in the view
    decals tools/ui_test_decals.py - logos & stickers: 'Add decal…' with a click, move with the mouse, one copy
    surroundings  tools/ui_test_surroundings.py - sea, deck, halls, props, queue (the deck video, EEVEE)
    surroundingshall  tools/ui_test_surroundings_hall.py - the same in the queue: the deck still (Cycles), the hall video
    studio  tools/ui_test_studio.py - light looks, camera views, blur + sharp spot, turntable in the queue
    callouts  tools/ui_test_callouts.py - labels on parts, picture card and music in a queued MP4, a still with a label
    video  tools/ui_test_video.py - brand kit in the library, logo, title/end card, captions, watermark in a queued MP4 and stills
    rulesets  tools/ui_test_rule_sets.py - rule sets: copy, change, save, switch with preview, undo
    milling  tools/ui_test_milling.py - milling: pick bit and block in the view, the cut follows the timeline; chips
    cylinder tools/ui_test_cylinder.py - cylinders: barrel and rod, clicks on the two pins, follow / drive, undo
    linkage tools/ui_test_linkage.py - mechanisms: Base, Add mechanism (scissor, four-bar), height, undo, Lift height
           step, save and open again, Remove
    gcode  tools/ui_test_gcode.py - CNC machine: axes, tool, workpiece, clicked work zero; Run G-code program step,
           the tip follows the program, tool change, toolpath, save and open again
    waycover tools/ui_test_waycover.py - way covers: Add way cover, axis, Add section x5, Make it, the axis drives the covers, Flip,
           Remove section, save and open again, Remove way cover
    flex   tools/ui_test_flex.py - hoses and drag chains: a click on a hose, Add hose, the arm luffs, Add cable, Find and
           add all, a hose too short warns; a click on one chain link, Add drag chain, X moves, undo, save and open again
    cables tools/ui_test_paths.py - cables and paths: a click on the rope, a mouse click on Add cable, a click on a row of
           What it touches, Remove and Add (+) with the click picker (Esc, hover highlight), Flip side, undo and redo;
           Build animation: the rope follows the luffing frame and the sheaves turn, save and open again, Remove
    spool  tools/ui_test_spool.py - drums and carousels: Add drum and a click on the drum (hover highlight), the fleet
           angle warns, "This joint follows the layer" + "level" typed in its search; Add carousel and a click on the
           turntable, undo and redo, the arm follows, its tick box off and on; Build animation, save and open again
    clash  tools/ui_test_clash.py - clash check: Build, Check for clashes, click the row (frame, red, zoom), Cancel,
           the queue note, Build again clears the result, save and open again
    paths  tools/paths_test_blender.py - paths with spaces, accents, an apostrophe and an en dash
    pccheck  the PC check (Full), started like its Tools-folder shortcut: the launcher inside the installed
           extension, in a background Blender; judged by tools/ci_check_pccheck.py (task 0032)
    update tools/ci_update_test.py --gui - in-app update: an old version with the 0.2.10 app template finds
           this version on a local GitHub-like server, Update now, closes, is updated and starts again

    python3 tools/ci_real_app.py --blender <blender program> --wheels <linux wheels dir> --out <dir>
                                 [--only ui1,paths] [--pcc <pieces json>] [--timeout-min 40]

Needs xvfb-run and ImageMagick ("import") for ui1/ui2. Every test's log and screenshots land in
<out>/<test>/; the verdict per test is printed, written to <out>/summary.md and to the GitHub job
summary. Exit code 1 when any test failed, did not finish, or reported no RESULT line.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

# task 0294: a user who has not chosen a workspace starts in Essentials; these tests and pictures start in All
# functions as before (ui_test_workspaces2.py sets it empty for its own checks)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import test_install_linux  # noqa: E402

SCREEN = "-screen 0 1800x2600x24"
SCREENS = {"layline": ("-screen 0 2560x1440x24", ["-p", "0", "0", "2560", "1440"]),   # task 0532b: the report's pictures
           "laywindow": ("-screen 0 2560x1440x24", ["-p", "0", "0", "2560", "1440"]),  # task 0532e: the same
           "sidelook": ("-screen 0 2560x1440x24", ["-p", "0", "0", "2560", "1440"]),  # task 0481a: 2560, then 1920
           "maker": ("-screen 0 1920x1080x24", ["-p", "0", "0", "1920", "1080"]),      # task 0619: fits 1080p
           "maker_cranes": ("-screen 0 1920x1080x24", ["-p", "0", "0", "1920", "1080"]),   # task 0623d: the guide's picture
           "keepopen": ("-screen 0 1800x1300x24", ["-p", "0", "0", "1800", "1300"]),          # task 0927: ten spots in the view
           "maker_terrain": ("-screen 0 1920x1080x24", ["-p", "0", "0", "1920", "1080"]),  # task 0627b
           "more_rows": ("-screen 0 1920x1300x24", ["-p", "0", "0", "1920", "1300"]),      # task 0856f: a low time line
           "raildrive": ("-screen 0 1900x1300x24", ["-p", "0", "0", "1900", "1300"]),      # task 0905e2: a line of 200 m in the view
           "windowareas_small": ("-screen 0 1800x1200x24", ["-p", "0", "0", "1000", "700"])}   # task 0821
RESULT_RE = re.compile(r"RESULT (\d+)/(\d+)")
# The whole PC check / tour run by hand (--only pccheck) gets a longer box than --timeout-min; on GitHub they run in
# pieces of ~5 minutes (tasks 0583a / 0583d, --pcc), each with the box of --timeout-min (10 there: under the job's 15).
# "startupdate" makes nearly every tour project in the app: 475 s recorded, 7.4 - 10.7 min on 23 Dec 2026 (task 0847c); its
# job gets the time too (ci_layout.plan) and its own wait is 13 min (ui_test_start.py) - past that it must be split.
LONG_MIN = {"pccheck": 60, "pccheckheavy": 25, "tour": 40, "startupdate": 14}

# Task 0585a: no list to edit – every real-app script declares itself in a ``META = {...}`` at its top (read with ast,
# no Blender): "key" (its name for --only), "checks" (the fewest checks it must report: a check that silently disappears
# turns the run red – keep it at the number the script reports, never lower it without saying why in the commit),
# "checks_quick" (with UITEST_QUICK=1, which skips renders and the queue), "run" ("app": the app under xvfb,
# "background": a background Blender, "driver": a driver script of its own) and "about" (the line in the verdict).
# A new script with a META is picked up by itself; a ui_test_*.py without one must be started by another script (the
# precheck says so). The PC check and the test tour are judged by the line ids the code declares (ci_check_pccheck.py).
SCRIPT_GLOBS = ("ui_test_*.py", "paths_test_blender.py", "ci_update_test.py")
RUN_KINDS = {"app": True, "background": False, "driver": None}
META_KEYS = {"key", "checks", "checks_quick", "run", "about", "secs"}      # "secs": until a run has recorded it (task 1022)
# the PC check and the test tour: run from the installed launcher, no script of their own
PCC_TESTS = {
    "pccheck": ("PC check, Full, from the installed launcher (pccheck/launcher.py); on GitHub in pieces (--pcc)", "",
                "pccheck"),
    "pccheckheavy": ("PC check, Heavy (scaled down), from the installed launcher", "", "pccheck"),
    "tour": ("Test tour, the automatic run (PC check mode Tour) from the installed launcher; on GitHub in pieces of "
             "stops, each building only its sets (--pcc)", "", "pccheck"),
}


def read_meta(path: str):
    """The ``META`` dict of a real-app script (None when it has none), read with ast – the script is not run."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), path)
    for node in tree.body:
        if isinstance(node, ast.Assign) and [getattr(t, "id", "") for t in node.targets] == ["META"]:
            return ast.literal_eval(node.value)
    return None


def meta_problems(name: str, meta) -> list[str]:
    """What is wrong with one script's META (task 0585a)."""
    if not isinstance(meta, dict):
        return [f"tools/{name}: META is not a dict"]
    out = []
    if set(meta) - META_KEYS:
        out.append(f"tools/{name}: META has unknown keys {sorted(set(meta) - META_KEYS)} (known: {sorted(META_KEYS)})")
    if not isinstance(meta.get("key"), str) or not re.fullmatch(r"[a-z0-9_]+", meta.get("key", "")):
        out.append(f"tools/{name}: META \"key\" must be a short name of a-z, 0-9 and _")
    for k in ("checks", "checks_quick", "secs"):
        if k in meta or k == "checks":
            v = meta.get(k)
            if not isinstance(v, int) or isinstance(v, bool) or v < 1:
                out.append(f"tools/{name}: META \"{k}\" must be a whole number of at least 1")
    if meta.get("run") not in RUN_KINDS:
        out.append(f"tools/{name}: META \"run\" must be one of {', '.join(RUN_KINDS)}")
    if not isinstance(meta.get("about"), str) or not meta.get("about"):
        out.append(f"tools/{name}: META \"about\" must say what the test does")
    return out


def scan(tools_dir: str | None = None):
    """(tests, min_checks, min_quick, problems) from the scripts' META (task 0585a)."""
    import glob
    tools_dir = tools_dir or os.path.dirname(os.path.abspath(__file__))
    tests, mins, quick, problems, owner = dict(PCC_TESTS), {}, {}, [], {}
    names = sorted({os.path.basename(p) for g in SCRIPT_GLOBS for p in glob.glob(os.path.join(tools_dir, g))})
    texts = {}
    for name in names:
        path = os.path.join(tools_dir, name)
        try:
            meta = read_meta(path)
        except (SyntaxError, ValueError) as exc:
            problems.append(f"tools/{name}: META cannot be read ({type(exc).__name__}: {exc})")
            continue
        if meta is None:
            texts[name] = None
            continue
        bad = meta_problems(name, meta)
        if bad:
            problems += bad
            continue
        key = meta["key"]
        if key in tests:
            problems.append(f"tools/{name}: META \"key\" {key!r} is taken by {owner.get(key, 'the PC check')}")
            continue
        owner[key] = f"tools/{name}"
        tests[key] = (meta["about"], name, RUN_KINDS[meta["run"]])
        mins[key] = meta["checks"]
        if "checks_quick" in meta:
            quick[key] = meta["checks_quick"]
    if texts:                                    # a ui_test_*.py without META must be a helper another script starts
        alltext = ""
        for name in names:
            with open(os.path.join(tools_dir, name), encoding="utf-8") as fh:
                alltext += fh.read() if name not in texts else ""
        for name in texts:
            if name.startswith("ui_test_") and name not in alltext:
                problems.append(f"tools/{name} has no META and no other test starts it: give it a META = {{\"key\": …, "
                                "\"checks\": …, \"run\": \"app\", \"about\": …}} at its top (see tools/ci_real_app.py)")
    mins.update({"pccheck": 1, "pccheckheavy": 1, "tour": 1})    # judged by their line ids (ci_check_pccheck.py)
    return tests, mins, quick, problems


TESTS, MIN_CHECKS, MIN_CHECKS_QUICK, META_PROBLEMS = scan()


def stated_secs(keys, tests=None, tools_dir: str | None = None) -> dict:
    """{key: the seconds its META states ("secs")} for real-app tests no run has recorded yet (task 1022)."""
    tools_dir = tools_dir or os.path.dirname(os.path.abspath(__file__))
    out = {}
    for k in keys:
        name = (tests or TESTS)[k][1] if k in (tests or TESTS) and k not in PCC_TESTS else ""
        secs = ((read_meta(os.path.join(tools_dir, name)) or {}).get("secs") if name else None)
        if secs:
            out[k] = float(secs)
    return out



OVER = "its time was over"
LINE_BEGINS = re.compile(r"^\[(\d+)/\d+\] ")          # the PC check's words when a line begins (pccheck/runner.py)
LINE_AT = {"t": 0.0}                                  # when the last one began


def run(cmd, env, log_path, timeout, ask=None):
    """Run cmd, write all output to log_path (and echo it). Returns (exit code or None, seconds, text). ``ask`` (seconds,
    a call): what to do after so long to let it end by itself (task 1022: the PC check stops after its line)."""
    t0 = LINE_AT["t"] = time.time()
    out: list[str] = []
    with open(log_path, "w", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, errors="replace", start_new_session=True)

        def pump():
            for line in proc.stdout:
                if LINE_BEGINS.match(line):
                    LINE_AT["t"] = time.time()
                log.write(line)
                log.flush()
                out.append(line)
                sys.stdout.write(line)
                sys.stdout.flush()

        reader = threading.Thread(target=pump, daemon=True)
        reader.start()
        soft = threading.Timer(ask[0], ask[1]) if ask else None
        if soft:
            soft.daemon = True
            soft.start()
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)    # Blender and xvfb (a render queue has its own session)
            except ProcessLookupError:
                pass
            proc.wait()
            code = None
        if soft:
            soft.cancel()
        reader.join(timeout=30)
        if code is None:
            log.write(f"\n*** stopped after {timeout / 60:.0f} minutes ***\n")
    return code, time.time() - t0, "".join(out)


def install(blender: str, wheels: str, user_res: str, work: str) -> str:
    """Build the Linux zip, install + enable it in a fresh settings folder, copy the app template."""
    env = dict(os.environ, BLENDER_USER_RESOURCES=user_res)
    zip_path = test_install_linux.build_linux_zip(wheels, os.path.join(work, "build"), blender=blender)
    subprocess.check_call([blender, "--factory-startup", "--command", "extension", "install-file",
                           "-r", "user_default", "-e", zip_path], env=env, timeout=600)
    dst = os.path.join(user_res, "scripts", "startup", "bl_app_templates_user", "fresing_render")
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "app_template", "fresing_render"), dst,
                    ignore=shutil.ignore_patterns("__pycache__"))
    return zip_path


def forget_locations(user_res: str) -> None:
    """Task 0876b: the user's folders and set-ups a test before left in the job are taken away – a made library folder
    (ui_test_lifting_make.py) made ui_test_locations.py's "first start" fail when both ran in one piece."""
    config = os.path.join(user_res, "config")
    shutil.rmtree(os.path.join(config, "fresing_setups"), ignore_errors=True)
    try:
        os.remove(os.path.join(config, "fresing_locations.json"))
    except OSError:
        pass


def fake_install(blender: str, folder: str) -> str:
    """Task 0563: a made-up Install.bat folder (``installed.txt`` beside Blender's folder) whose Blender is this one –
    its program linked (or copied) in, everything else beside it linked – so ``bpy.app.binary_path`` lies inside."""
    src = os.path.dirname(os.path.abspath(blender))
    bdir = os.path.join(folder, "blender-dir")
    os.makedirs(bdir, exist_ok=True)
    with open(os.path.join(folder, "installed.txt"), "w", encoding="utf-8") as fh:
        fh.write("ci\n")
    for name in os.listdir(src):
        dst = os.path.join(bdir, name)
        if os.path.lexists(dst):
            continue
        if os.path.join(src, name) == os.path.abspath(blender):
            try:
                os.link(blender, dst)
            except OSError:
                shutil.copy2(blender, dst)
        else:
            os.symlink(os.path.join(src, name), dst)
    return os.path.join(bdir, os.path.basename(blender))


def not_done(rows, ids) -> tuple[list[str], str, float]:
    """Task 1022: of a PC-check piece the clock ended: (its lines that have no result yet, the line it was in, that one's
    seconds). A line that needs one of them was skipped for it: not done either."""
    by = {r[1]: r for r in rows}
    cut = next((r for r in rows if "cancelled by you" in r[3]), None)
    done = {i for i, r in by.items() if r is not cut and r[0] != "SKIP not allowed"}
    return [i for i in ids if i not in done], cut[1] if cut else "", float(cut[2]) if cut else 0.0


def line_begun(text: str, mode: str, ids) -> str:
    """The PC-check line a run that said nothing more was in: its last "[3/12] …", counted in the check's order."""
    import ci_layout
    begun = [int(m[1]) for m in map(LINE_BEGINS.match, text.splitlines()) if m]
    order = [i for i, _ in ci_layout.tour_stops()] if mode == "tour" else ci_layout.lines("H" if mode == "heavy" else "F")
    todo = sorted(ids, key=lambda i: order.index(i) if i in order else -1)      # sorted keeps the piece's order for the rest
    return todo[begun[-1] - 1] if begun and begun[-1] <= len(todo) else ""


def judge(key: str, code, text: str, timeout_min: float, quick: bool = False, minimum: int | None = None):
    """Verdict of one test from its exit code (None = stopped at the timeout) and its output.

    Returns (passed, detail, failure lines)."""
    lines = text.splitlines()
    fails = [ln.strip() for ln in lines if re.match(r"^(\[UITEST\] )?FAIL ", ln.strip()) or "ERROR in" in ln]
    m = None
    for m in RESULT_RE.finditer(text):
        pass
    # Python errors outside the test steps (a panel that fails to draw, a handler, an operator)
    # do not show up as a failed check: count them separately.
    stray = [i for i, ln in enumerate(lines) if "Traceback (most recent call last)" in ln and "ERROR in" not in ln]
    if key == "blendkit":             # their add-on's own tracebacks (its helper program is not running here) are theirs
        stray = [i for i in stray if "fresing_render" in "\n".join(lines[i:i + 80])
                 or "blenderkit/" not in "\n".join(lines[i:i + 80])]
    if minimum is None:                           # task 0583a: a piece of the PC check / tour – every line of the piece
        minimum = (MIN_CHECKS_QUICK if quick else {}).get(key, MIN_CHECKS[key])
    if code is None:
        verdict, detail = False, f"did not finish within {timeout_min:.0f} minutes"
    elif m is None:
        verdict, detail = False, f"no RESULT line (Blender exit code {code}): it stopped half-way"
    else:
        passed, total = int(m.group(1)), int(m.group(2))
        verdict = passed == total and total >= minimum
        detail = f"{passed}/{total} passed"
        if total < minimum:
            detail += f", but at least {minimum} checks expected"
    never = sum(ln.strip().startswith("[UITEST] FAIL waited ") for ln in lines)     # ui_wait.more (task 0791)
    if never:
        verdict = False
        detail += f"; {never} thing(s) waited for never came"
    if stray:
        verdict = False
        i = stray[0]
        err = next((ln.strip() for ln in lines[i + 1:i + 40] if re.match(r"^\w*(Error|Exception)\b", ln.strip())), "")
        detail += f"; {len(stray)} Python error(s) outside the test steps"
        fails.append(f"Python error: {err or lines[i].strip()} (see blender_output.log)")
    return verdict, detail, fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender", required=True)
    ap.add_argument("--wheels", required=True, help="folder with the Linux OpenCascade wheels")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default=",".join(TESTS), help="tests to run, comma-separated (default: all)")
    ap.add_argument("--timeout-min", type=float, default=15, help="per test (they take 1-7 minutes)")
    ap.add_argument("--pcc", default="", help="task 0583a: pieces of the PC check / Heavy / test tour as JSON "
                    "[{\"pcc\": \"full\"|\"heavy\"|\"tour\", \"ids\": [line ids], \"with\": [lines they need], "
                    "\"sets\": [tour sets]}] (tools/ci_layout.py), each run like its whole test with only those lines")
    args = ap.parse_args(argv)

    blender = os.path.abspath(args.blender)
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    work = tempfile.mkdtemp(prefix="fr_ci_")
    user_res = os.path.join(work, "blender_user")
    print("== installing the extension and the app template into", user_res, flush=True)
    t0 = time.time()
    install(blender, os.path.abspath(args.wheels), user_res, work)
    print(f"== installed in {time.time() - t0:.0f} s", flush=True)

    base_env = dict(os.environ, BLENDER_USER_RESOURCES=user_res, PYTHONUNBUFFERED="1",
                    TOOLBOX_HOME=os.path.join(work, "Toolbox é"))   # task 0217: never the runner's own home folder
    import test_reach                                # task 0877b, on trial: what each test uses, in a full run only
    reach = test_reach.RealApp(blender, os.environ.get("FR_REACH_PARTS", ""))
    rows = []
    heavy_notes = []
    keys = [k.strip() for k in args.only.split(",") if k.strip()]
    pieces = {}                                      # task 0583a: "pccheck#3" -> {"pcc", "ids", "with", "sets"}
    for n, piece in enumerate(json.loads(args.pcc) if args.pcc else [], 1):
        base = {"full": "pccheck", "heavy": "pccheckheavy", "tour": "tour"}[piece["pcc"]]
        pieces[f"{base}#{n}"] = piece
        keys.append(f"{base}#{n}")
    import ci_rest
    clock, over = ci_rest.Clock(), []                # task 1022: what this piece has no time for goes to a new one
    known, line_known = {}, {}
    if clock.on:
        import ci_layout
        times = ci_layout.load()
        known, line_known = times.get("real_app", {}), times.get("pcc_linux", {})
    secs_of = {}                                     # task 0583a: seconds per test, for ci_status.py --record
    for key in keys:
        piece = pieces.get(key)
        key, part = (key.split("#")[0], key) if piece else (key, key)
        run_ids = list(piece["ids"]) + list(piece.get("with", [])) if piece else []
        title, script, gui = TESTS[key]
        if piece:
            title = f"{title.split(',')[0].split(' (')[0]} – piece {part.split('#')[1]}: {len(piece['ids'])} lines"
        if not clock.may_start(0.0 if piece else float(known.get(key, 0.0))):
            over.append({"pcc": piece["pcc"], "ids": piece["ids"]} if piece else {"key": key, "secs": 0.0})
            if clock.round == 2:
                print(ci_rest.over_words(part, 0.0), flush=True)
            continue
        folder = os.path.join(out, part)
        os.makedirs(folder, exist_ok=True)
        env = dict(base_env, UITEST_OUT=folder)
        # task 0515: the PC's one render queue lives in the settings folder – each test gets an empty one of its own
        # (the tests before it in the same job would otherwise leave their jobs in its list)
        env["FRESING_QUEUE_STORE"] = os.path.join(folder, "pc_queue", "queue.json")
        forget_locations(user_res)
        if key == "workspaces2":                     # task 0294: a real new user – not chosen means Essentials
            env["FRESING_WORKSPACE_START"] = ""
        if key in ("start", "startupdate"):          # task 0199: the welcome shows although events are simulated
            env.update(FRESING_WELCOME_TEST="1")
            # task 0583d: both begin as a new user – the start file a test before them in the job left is taken away
            # (the update half ran after "start" and found its file: What's new instead of the first-start set-up)
            try:
                os.remove(os.path.join(user_res, "config", "fresing_start.json"))
            except OSError:
                pass
        if key == "locations":                       # task 0819: begins with the first start's own folders – "liftingmake"
            try:                                     # before it in the same job left its test folder as the user's
                os.remove(os.path.join(user_res, "config", "fresing_locations.json"))
            except OSError:
                pass
        if key == "locations":                       # task 0873a: a first start too – without the folders another test in
            try:                                     # the job left ("liftingmake" stores its own temporary library)
                os.remove(os.path.join(user_res, "config", "fresing_locations.json"))
            except OSError:
                pass
        if key == "locations":                       # task 0871: it checks the FIRST start's own folders – the folders
            try:                                     # a test before it in the job set (liftingmake) are taken away
                os.remove(os.path.join(user_res, "config", "fresing_locations.json"))
            except OSError:
                pass
        if key == "locations":                       # task 0863e: begins as a new user too – "liftingmake" and "panel"
            try:                                     # before it in the job point the own folders at a temporary one
                os.remove(os.path.join(user_res, "config", "fresing_locations.json"))
            except OSError:
                pass
        if key == "locations":                       # task 0846d: its first check is a new user's folders – what a test
            try:                                     # before it in the job chose (liftingmake: its own folder) goes
                os.remove(os.path.join(user_res, "config", "fresing_locations.json"))
            except OSError:
                pass
        if key == "locations":                       # task 0873a: a first start too – without the folders another test in
            try:                                     # the job left ("liftingmake" stores its own temporary library)
                os.remove(os.path.join(user_res, "config", "fresing_locations.json"))
            except OSError:
                pass
        if key == "locations":                       # task 0873a: a first start too – without the folders another test in
            try:                                     # the job left ("liftingmake" stores its own temporary library)
                os.remove(os.path.join(user_res, "config", "fresing_locations.json"))
            except OSError:
                pass
        if key == "firstsetup":                      # task 0276: a new settings folder of its own – no Blender
            first = os.path.join(work, "first setup é")         # preferences, no start file –, the PC lines shortened
            shutil.rmtree(first, ignore_errors=True)
            shutil.copytree(user_res, first, symlinks=True)
            config = os.path.join(first, "config")
            # task 0521: a new user has none of the app's own files either – the tests before it in the same job left
            # their settings file (a workspace chosen) and the start file; and a Documents folder of its own: "start"
            # makes this version's whole Learning hub in the shared one, and the set-up then found it made
            for name in ["userpref.blend"] + [n for n in os.listdir(config) if n.startswith("fresing_")
                                              and n.endswith(".json")] if os.path.isdir(config) else []:
                try:
                    os.remove(os.path.join(config, name))
                except OSError:
                    pass
            home = os.path.join(work, "first setup home é")
            shutil.rmtree(home, ignore_errors=True)
            os.makedirs(os.path.join(home, "Documents"), exist_ok=True)
            env.update(FRESING_WELCOME_TEST="1", BLENDER_USER_RESOURCES=first, HOME=home,
                       FRESING_SETUP_PROBE_LINES="app.start,gpu.device")
        if key == "backups":                         # task 0246: backups and the start question with simulated events
            env.update(FRESING_BACKUP_TEST="1")
        if key in ("usage", "settings"):             # task 0181 / 0271: the usage tracker counts although events are simulated
            env.update(FRESING_USAGE_TEST="1")
        if key == "rulesets":                        # its own rule-set library; folds open so it can click in them
            env.update(FRESING_RULE_SETS_DIR=os.path.join(folder, "library", "Rule sets"), FRESING_UI_OPEN_FOLDS="1")
        script_path = os.path.join(ROOT, "tools", script)
        if gui == "pccheck":                         # as the Tools-folder shortcut starts it (screen: for EEVEE)
            launcher = os.path.join(user_res, "extensions", "user_default", "fresing_render", "pccheck", "launcher.py")
            env.update(FRESING_PCCHECK_DIR=os.path.join(folder, "history"), FRESING_PCCHECK_NO_OPEN="1")
            cmd = ["xvfb-run", "-a", "-s", SCREEN, blender, "--background", "--online-mode", "--python-exit-code", "1",
                   "--python", launcher, "--"]
            if key == "tour" and (not piece or "tour.demo" in run_ids):
                # The demo stop checks a separate Help > Make demo project build in Documents.
                env["HOME"] = tempfile.mkdtemp(prefix="tour_home_", dir=work)
                code, secs, _text = run(cmd + ["demobuild", "", "small"], env, os.path.join(folder, "demo_project.log"),
                                        max(5.0, clock.left()) if clock.on else args.timeout_min * 60)
                late = clock.on and code is None               # task 1022: the piece's time was over: all of it to a new one
                if late and (clock.round == 1 or not ci_rest.hangs(secs)):
                    over.append({"pcc": piece["pcc"], "ids": piece["ids"]} if piece else {"key": key, "secs": round(secs, 1)})
                    print(ci_rest.over_words(part, secs, "the demo project") if clock.round == 2 else
                          f"-- {title}: its time was over after {secs:.0f} s, in the demo project", flush=True)
                    continue
                if code != 0:
                    detail = "the demo project " + (f"did not end in {secs / 60:.0f} min" if code is None else
                                                    f"was not made (exit code {code})")
                    rows.append((title, False, detail, secs, [detail]))
                    print(f"== {title}: FAIL - {detail} ({secs:.0f} s)", flush=True)
                    continue
            cmd += [folder, {"pccheckheavy": "heavy", "tour": "tour"}.get(key, "full")]
            if key == "pccheckheavy":
                env["FRESING_PCCHECK_HEAVY_SMALL"] = "1"
            if piece:                                  # task 0583a: only this piece's lines (and the tour sets they use)
                env["FRESING_PCCHECK_ONLY"] = ",".join(run_ids)
                if piece.get("sets"):
                    env["FRESING_TOUR_SETS"] = ",".join(piece["sets"])
        elif gui is None:                            # a driver of its own (own settings folder and screen)
            cmd = [sys.executable, script_path, "--gui", "--blender", blender, "--wheels", os.path.abspath(args.wheels),
                   "--out", folder, "--timeout-min", str(args.timeout_min)]
        elif key == "applayout":                    # task 0563: the app's own Blender started without its template
            fake = fake_install(blender, os.path.join(work, "FresingRender é"))
            env["FRESING_APP_LAYOUT_DRY"] = "1"
            cmd = ["xvfb-run", "-a", "-s", SCREEN, fake, "--enable-event-simulate", "--python-exit-code", "1",
                   "--python", script_path]
        elif gui:
            # --python-exit-code: an error while loading the script closes Blender instead of
            # leaving it open with nothing to drive it until the timeout
            screen, window = SCREENS.get(key, (SCREEN, []))
            cmd = ["xvfb-run", "-a", "-s", screen, blender, *window, "--app-template", "fresing_render",
                   "--enable-event-simulate", "--python-exit-code", "1", "--python", script_path]
        else:
            pdir = os.path.join(work, "pad test", "Mijn Projecten é ü", "Klant O'Brien – 2026")
            os.makedirs(pdir, exist_ok=True)
            for src, name in (("test_crane_a.step", "Kraan ontwerp – rev A é.step"),
                              ("test_crane_b.step", "Kraan ontwerp – rev B é.step")):
                shutil.copy2(os.path.join(ROOT, "tests", "data", src), os.path.join(pdir, name))
            env["PATHS_TEST_DIR"] = pdir
            cmd = [blender, "--background", "--python-exit-code", "1", "--python", script_path]
        print(f"\n== {title}", flush=True)
        crash_files = [os.path.join(tempfile.gettempdir(), n) for n in ("blender.crash.txt",)]
        for cf in crash_files:
            if os.path.isfile(cf):
                os.remove(cf)
        minutes = args.timeout_min if piece else max(args.timeout_min, LONG_MIN.get(key, 0))
        reach.before(env, part)
        if clock.on and (piece or clock.round == 2):
            minutes = 60                                       # the job's clock ends it: all of the time there is, on any machine
        box = min(minutes * 60, max(5.0, clock.left()))        # its own limit, or the piece's stop when that comes first
        cancel = os.path.join(folder, "history", "cancel.flag")
        soft = {"ask": (max(1.0, box - ci_rest.SOFT_MIN * 60), lambda f=cancel: open(f, "w").close())} \
            if gui == "pccheck" and clock.on else {}
        code, secs, text = run(cmd, env, os.path.join(folder, "blender_output.log"), box, **soft)
        if code not in (0, 1):                       # Blender itself stopped (139 = it crashed): show where
            import glob
            for cf in sorted(set(crash_files + glob.glob(os.path.join(tempfile.gettempdir(), "*.crash.txt")))):
                if os.path.isfile(cf):
                    with open(cf, encoding="utf-8", errors="replace") as fh:
                        print(f"-- Blender's crash file {cf} (exit code {code}):\n" + fh.read()[:6000], flush=True)
        verdict, detail, fails = judge(key, code, text, box / 60, bool(os.environ.get("UITEST_QUICK")),
                                       len(run_ids) if piece else None)
        slow = clock.on and code is None                       # stopped by the clock: no verdict of the test itself ...
        if slow and not fails and gui != "pccheck" and (clock.round == 1 or not ci_rest.hangs(secs, float(known.get(key, 0)))):
            over.append({"key": key, "secs": round(secs, 1)})
            print(ci_rest.over_words(part, secs) if clock.round == 2 else
                  f"-- {title}: its time was over after {secs:.0f} s", flush=True)
            continue
        if not piece:
            secs_of[key] = round(secs, 1)
        bad_lines, line_secs = [], {}
        if gui == "pccheck":                         # skips only for "no graphics card", every line there
            import ci_check_pccheck
            block = os.path.join(folder, "history", "last_run.txt")
            text_block = open(block, encoding="utf-8").read() if os.path.isfile(block) else ""
            # task 0585a: every line id of the piece, or every id the code declares for a whole run
            want = run_ids if piece else ci_check_pccheck.declared({"pccheckheavy": "heavy",
                                                                    "tour": "tour"}.get(key, "full"))
            _rows, problems = ci_check_pccheck.judge(text_block, len(want), want)
            if clock.on and piece and (slow or any("cancelled by you" in r[3] for r in _rows)):      # ... nor of the lines not done
                rest, at, at_secs = not_done(_rows, piece["ids"])
                if not _rows:                          # it did not end by itself: the line it was in, from its own words
                    at, at_secs = line_begun(text, piece["pcc"], run_ids), time.time() - LINE_AT["t"]
                need = {*rest, at}
                problems = list(fails)                         # what failed before the time was over is red at once
                if clock.round == 2 and at and ci_rest.hangs(at_secs, float(line_known.get(at, 0.0))):
                    problems.append(f"{at}: did not end in {at_secs / 60:.0f} min")
                    rest = [i for i in rest if i != at]
                if rest or not problems:
                    over.append({"pcc": piece["pcc"], "ids": rest or piece["ids"]})
                    if clock.round == 2:
                        print(ci_rest.over_words(part, secs, at), flush=True)
                verdict, fails, run_ids = not problems, [], [i for i in run_ids if i not in need and _rows]
                detail = f"{OVER}: {len(piece['ids']) - len(rest)} of {len(piece['ids'])} lines done"
                want = [i for i in want if i not in need]
                _rows = [r for r in _rows if r[0] != "SKIP not allowed"]
            ci_check_pccheck.print_line_secs(_rows, "linux")
            line_secs = {r[1]: float(r[2]) for r in _rows}
            bad_lines = [r[1] for r in _rows if r[0] not in ("OK", "skipped")] + [i for i in want if i not in line_secs][:1]
            if key == "pccheckheavy":
                import ci_slow
                notes, overruns = ci_slow.compare({lid: float(s) for state, lid, s, _ in _rows if state == "OK"})
                heavy_notes.extend(notes)
                problems.extend(overruns)
            if problems:
                verdict = False
                detail += "; " + "; ".join(problems[:3])
                fails += problems
        reach.after(part, verdict, secs, bad_lines if run_ids else fails, run_ids, line_secs)
        rows.append((title, verdict, detail, secs, fails))
        word = "FAIL" if not verdict else "OUT OF TIME" if detail.startswith(OVER) else "PASS"
        print(f"== {title}: {word} - {detail} ({secs:.0f} s)", flush=True)

    reach.close(os.environ.get("FR_REACH_JOB", "real app"))
    if over and clock.round == 1:
        ci_rest.hand_over(clock, "r", over)
    if secs_of:                                      # task 0583a: read by ci_status.py --record
        print("REALAPP_SECS " + json.dumps(secs_of, sort_keys=True), flush=True)
    lines = ["### Real app (Linux, virtual screen)", "", "| Test | Result | Time |", "| --- | --- | --- |"]
    for title, ok, detail, secs, _ in rows:
        lines.append(f"| {title} | {'❌' if not ok else '⏳' if detail.startswith(OVER) else '✅'} {detail} | {secs / 60:.1f} min |")
    for title, ok, detail, secs, fails in rows:
        if fails:
            lines += ["", f"**{title}** - failing checks:", ""] + [f"- `{f[:200]}`" for f in fails[:30]]
    if heavy_notes:
        lines += ["", "### Slow Heavy lines", ""] + [f"- {note}" for note in heavy_notes]
    summary = "\n".join(lines) + "\n"
    with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(summary + "\n")
    print("\n" + summary)
    for title, ok, detail, _, fails in rows:
        if not ok:
            print(f"::error title={title}::{detail}" + (f" - first failure: {fails[0][:200]}" if fails else ""))
    shutil.rmtree(work, ignore_errors=True)
    if over and clock.round == 2:
        return 1
    return 0 if (rows or over) and all(r[1] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
