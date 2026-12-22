"""Study 0793, kit A: runs the same three test models through Fresing Render, Godot and Unreal on this PC, one after the
other, and puts the numbers and pictures in one page and one zip. Started by "Start test.bat" with the Python that comes
with Fresing Render. Nothing leaves this PC; nothing is installed. What is done is kept: starting again goes on.

  python kit_run.py [--only yardstick,godot,unreal] [--models gantry,stress,ship] [--godot <exe>] [--unreal <exe>]
"""
from __future__ import annotations

import argparse
import glob
import html
import json
import math
import os
import shutil
import subprocess
import sys
import threading
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")
WIN = sys.platform == "win32"
MODELS = ("gantry", "stress", "ship")
NAMES = {"gantry": "Small gantry", "stress": "Offshore topside", "ship": "Ship"}
PROGRAMS = ("yardstick", "godot", "unreal")
SIZE = [int(v) for v in os.environ.get("FR0793_SIZE", "2560x1440").split("x")]
NO_WINDOW = 0x08000000 if WIN else 0


def say(text=""):
    print(text, flush=True)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "log.txt"), "a", encoding="utf-8") as fh:
        fh.write(time.strftime("%H:%M:%S ") + text + "\n")


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------------------------------------- where the programs are
def find_blender():
    got = sorted(glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "FresingRender", "blender-*-windows-x64",
                                        "blender.exe")))
    return got[-1] if got else ""


def find_unreal():
    dirs = []
    f = os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"), "Epic", "UnrealEngineLauncher",
                     "LauncherInstalled.dat")
    for a in load(f).get("InstallationList", []):
        if str(a.get("AppName", "")).startswith("UE_5"):
            dirs.append((a["AppName"], a.get("InstallLocation", "")))
    for root in (r"C:\Program Files\Epic Games", r"D:\Epic Games", r"D:\Program Files\Epic Games", r"E:\Epic Games"):
        dirs += [(os.path.basename(d), d) for d in glob.glob(os.path.join(root, "UE_5*"))]
    dirs.sort(key=lambda d: (d[0] != "UE_5.9", d[0]))
    for _n, d in dirs:
        exe = os.path.join(d, "Engine", "Binaries", "Win64", "UnrealEditor.exe")
        if os.path.isfile(exe):
            return exe
    return ""


def find_godot():
    home = os.path.expanduser("~")
    got = []
    for d in (HERE, os.path.join(home, "Downloads"), os.path.join(home, "Desktop"), os.path.join(home, "Documents"),
              os.path.join(home, "OneDrive", "Desktop"), r"C:\Godot", r"D:\Godot", r"C:\Program Files\Godot",
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs"),
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages"),
              r"C:\Program Files (x86)\Steam\steamapps\common\Godot Engine"):
        for pat in ("[Gg]odot*.exe", os.path.join("*", "[Gg]odot*.exe")):
            got += glob.glob(os.path.join(d, pat))
    got = [g for g in got if os.path.isfile(g) and "console" not in g.lower()]
    got.sort(key=lambda g: ("4.8" not in g, g))
    return got[0] if got else ""


def ask(what, pattern):
    """A file window: the owner points at the program."""
    if not WIN:
        return ""
    ps = ("Add-Type -AssemblyName System.Windows.Forms;$d=New-Object System.Windows.Forms.OpenFileDialog;"
          f"$d.Title='Where is {what}? Pick the program';$d.Filter='{what}|{pattern}|Programs|*.exe';"
          "if($d.ShowDialog() -eq 'OK'){[Console]::Out.Write($d.FileName)}")
    try:
        return subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", ps], capture_output=True, text=True,
                              timeout=600).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


# ---------------------------------------------------------------------------------------------- running one program
def card_mb():
    """(memory of the graphics card in use now, MB; its name) from NVIDIA's own tool; (None, "") without one."""
    try:
        t = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,name,driver_version", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10, creationflags=NO_WINDOW).stdout.splitlines()[0]
        a = [x.strip() for x in t.split(",")]
        return int(a[0]), f"{a[1]}, driver {a[2]}"
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None, ""


def run(cmd, log, env, limit_s, result):
    """Runs one program to its end; returns (seconds, highest card memory above the start in MB, how it ended). A program
    that wrote no new result for ``limit_s`` is stopped (only that one, by its own process number)."""
    base = card_mb()[0]
    top = [base or 0]
    stop = threading.Event()

    def watch():
        while not stop.wait(1.0):
            top[0] = max(top[0], card_mb()[0] or 0)
    if base is not None:
        threading.Thread(target=watch, daemon=True).start()
    e = dict(os.environ)
    for k in ("PYTHONHOME", "PYTHONPATH", "PYTHONSTARTUP"):
        e.pop(k, None)
    e.update(env)
    t0, seen, how = time.time(), time.time(), "ended"
    with open(log, "w", encoding="utf-8", errors="replace") as fh:
        p = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT, env=e, cwd=HERE)
        try:
            while p.poll() is None:
                time.sleep(0.5)
                if os.path.isfile(result):
                    seen = max(seen, os.path.getmtime(result))
                if time.time() - seen > limit_s:
                    how = f"stopped by the kit: nothing new for {limit_s / 60:.0f} minutes"
                    kill(p)
                    break
        except KeyboardInterrupt:
            kill(p)
            raise
    stop.set()
    return round(time.time() - t0, 1), (top[0] - base if base is not None else None), how, p.returncode


def kill(p):
    if WIN:
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=NO_WINDOW)
    else:
        p.kill()
    p.wait()


def checks(info):
    """For each joint: one part it moves and where that part must land (metres, Fresing's world) at a test value."""
    J = {j["id"]: j for j in info["joints"]}
    out = []
    for j in info["joints"]:
        k = next((i for i, r in enumerate(info["rows"]) if r["joint"] == j["id"]), None)
        if k is None:
            continue
        m = info["rows"][k]["m"]
        p = [m[3], m[7], m[11]]
        vals, c, n = {}, j, 0
        while c is not None:                           # this joint and the ones it rides on, inside out
            v = (0.15 if c["kind"] == "slide" else 0.4) * (1 if n % 2 == 0 else -1)
            vals[c["id"]] = v
            p = moved(p, c, v)
            c, n = J.get(c["rides_on"]), n + 1
        out.append({"part": k, "joints": vals, "place": p})
    return out


def moved(p, j, v):
    a, o = j["axis"], j["origin"]
    if j["kind"] == "slide":
        return [p[i] + a[i] * v for i in range(3)]
    d = [p[i] - o[i] for i in range(3)]
    dot = sum(a[i] * d[i] for i in range(3))
    x = [a[1] * d[2] - a[2] * d[1], a[2] * d[0] - a[0] * d[2], a[0] * d[1] - a[1] * d[0]]
    c, s = math.cos(v), math.sin(v)
    return [o[i] + d[i] * c + x[i] * s + a[i] * dot * (1 - c) for i in range(3)]


def write_job(program, model, **more):
    folder = os.path.join(HERE, "models", model)
    job = {"model": model, "folder": folder.replace("\\", "/"), "size": SIZE,
           "out": os.path.join(OUT, f"{program}_{model}.json").replace("\\", "/"),
           "pics": os.path.join(OUT, "pictures", f"{program}_{model}").replace("\\", "/"), **more}
    path = os.path.join(OUT, f"job_{program}_{model}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(job, fh)
    return path, job


def finish(job, secs, mem, how, code):
    r = load(job["out"])
    r.update({"run_s": secs, "card_memory_above_start_MB": mem, "ended": how, "exit_code": code})
    if not r.get("done") and "error" not in r:
        r["error"] = f"{how} (code {code}), last step: {r.get('stage') or r.get('now') or 'start'}"
    with open(job["out"], "w", encoding="utf-8") as fh:
        json.dump(r, fh, indent=1)
    say("      " + (f"FAILED: {r['error']}" if r.get("error") else "done") + f" ({secs:.0f} s)")
    return r


def yardstick(exe, model):
    _p, job = write_job("yardstick", model)
    blend = os.path.join(HERE, "models", model, "project.blend")
    cmd = [exe, "-p", "0", "0", str(SIZE[0]), str(SIZE[1]), "--app-template", "fresing_render", blend, "--python",
           os.path.join(HERE, "yardstick.py"), "--", job["out"], job["pics"]]
    env = {"FRESING_NO_WELCOME": "1", "FRESING_NO_USAGE": "1", "FR0793_SIZE": "x".join(map(str, SIZE))}
    for _try in (1, 2):                                # once more when it stopped at the very start
        got = run(cmd, os.path.join(OUT, f"yardstick_{model}.log"), env, 900, job["out"])
        if load(job["out"]).get("done"):
            break
    return finish(job, *got)


def godot(exe, model):
    info = load(os.path.join(HERE, "models", model, "model.json"))
    want = checks(info)
    path, job = write_job("godot", model, check=want)
    cmd = [exe, "--path", os.path.join(HERE, "godot"), *os.environ.get("FR0793_GODOT_ARGS", "").split(), "--",
           "--job=" + path, "--mode=measure"]
    r = finish(job, *run(cmd, os.path.join(OUT, f"godot_{model}.log"), {}, 300, job["out"]))
    return joint_error(r, job, want)


def unreal(exe, model):
    proj = os.path.join(HERE, "unreal", "FresingTest.uproject")
    want = checks(load(os.path.join(HERE, "models", model, "model.json")))
    path, job = write_job("unreal", model, check=want)
    imp_path, imp = write_job("unreal-import", model, **(
        {"step": os.path.join(HERE, "models", "gantry", "test_gantry.step").replace("\\", "/")}
        if model == "gantry" else {}))
    if not load(imp["out"]).get("done"):
        say("      Unreal reads the model (a window opens; the first time it prepares itself, 5 to 15 minutes) ...")
        r = finish(imp, *run([exe, proj, "-unattended", "-nosplash", "-NoSound", "-stdout", "-FullStdOutLogOutput"],
                             os.path.join(OUT, f"unreal_import_{model}.log"),
                             {"FR0793_JOB": imp_path, "FR0793_MODE": "import",
                              "FR0793_IMPORT": os.path.join(HERE, "unreal_import.py")}, 1500, imp["out"]))
        if "error" in r and not r.get("steps", {}).get("save"):
            return r
        say("      Unreal shows the model ...")
    r = finish(job, *run([exe, proj, "-immersive", "-unattended", "-nosplash", "-NoSound", "-stdout",
                          "-FullStdOutLogOutput"],
                         os.path.join(OUT, f"unreal_{model}.log"), {"FR0793_JOB": path, "FR0793_MODE": "measure"},
                         900, job["out"]))
    return joint_error(r, job, want)


def joint_error(r, job, want):
    """How far the engine's parts are from where Fresing Render has them, at the test values of every joint."""
    if r.get("check"):
        r["joint_error_mm"] = round(max(1000 * math.dist(a, w["place"]) for a, w in zip(r["check"], want)), 4)
        with open(job["out"], "w", encoding="utf-8") as fh:
            json.dump(r, fh, indent=1)
    return r


# ---------------------------------------------------------------------------------------------- the page and the text
def cell(d, *keys):
    for k in keys:
        d = d.get(k) if isinstance(d, dict) else None
    return d


def rows_of():
    out = []
    for m in MODELS:
        y, g, u = (load(os.path.join(OUT, f"{p}_{m}.json")) for p in PROGRAMS)
        imp = load(os.path.join(OUT, f"unreal-import_{m}.json"))
        out.append([NAMES[m], "Fresing Render, Solid", cell(y, "solid", "pictures_per_s"),
                    cell(y, "solid_joint", "pictures_per_s"), y.get("first_picture_s"),
                    None, y.get("view"), y.get("error")])
        out.append([NAMES[m], "Fresing Render, EEVEE", cell(y, "eevee", "pictures_per_s"),
                    cell(y, "eevee_joint", "pictures_per_s"), y.get("eevee_ready_s"), y.get("card_memory_above_start_MB"),
                    y.get("view"), y.get("error")])
        c1 = y.get("cycles_1_samples_s")
        out.append([NAMES[m], "Fresing Render, Cycles (1 sample a picture)", round(1 / c1, 1) if c1 else None, None,
                    y.get("cycles_first_s"), None, SIZE, y.get("error")])
        out.append([NAMES[m], "Godot, plain light", cell(g, "plain", "pictures_per_s"), None, g.get("ready_s"), None,
                    g.get("view"), g.get("error")])
        out.append([NAMES[m], "Godot, best light", cell(g, "turning", "pictures_per_s"), cell(g, "joint", "pictures_per_s"),
                    g.get("ready_s"), g.get("card_memory_above_start_MB"), g.get("view"), g.get("error")])
        s = sum(v for v in (imp.get("steps") or {}).values() if isinstance(v, (int, float)))
        out.append([NAMES[m], "Unreal", cell(u, "turning", "pictures_per_s"), cell(u, "joint", "pictures_per_s"),
                    round(s) if s else None, u.get("card_memory_above_start_MB"), u.get("view"),
                    u.get("error") or imp.get("error")])
    return out


def report():
    head = ["Model", "Shown by", "Pictures a second, turning", "Pictures a second, joint moving", "Ready after (s)",
            "Card memory (MB)", "Picture size", "Problem"]
    rows = rows_of()
    show = lambda v: "–" if v is None else "x".join(map(str, v)) if isinstance(v, list) else str(v)  # noqa: E731
    h = ["<!doctype html><meta charset=utf-8><title>Fresing engine test</title><style>body{font:15px sans-serif;margin:24px;"
         "max-width:1500px}table{border-collapse:collapse}td,th{border:1px solid #bbb;padding:5px 9px;text-align:left}"
         ".g{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}img{width:100%}h2{margin-top:34px}</style>",
         f"<h1>Fresing engine test</h1><p>{html.escape(card_mb()[1])}. Send the file <b>SEND THIS.zip</b> to the chat.</p>",
         "<table><tr>" + "".join(f"<th>{x}</th>" for x in head) + "</tr>"]
    h += ["<tr>" + "".join(f"<td>{html.escape(show(v))}</td>" for v in r) + "</tr>" for r in rows]
    h.append("</table>")
    pics = (("yardstick", "cycles.png", "Cycles – the final picture"), ("yardstick", "eevee.png", "EEVEE"),
            ("godot", "live.png", "Godot, live"), ("unreal", "live.png", "Unreal, live"),
            ("unreal", "path_tracer.png", "Unreal, its own final picture (path tracer)"))
    for m in MODELS:
        h.append(f"<h2>{NAMES[m]}</h2><div class=g>")
        for p, f, t in pics:
            rel = f"pictures/{p}_{m}/{f}"
            if os.path.isfile(os.path.join(OUT, *rel.split("/"))):
                h.append(f"<div><b>{t}</b><br><a href='{rel}'><img src='{rel}'></a></div>")
        h.append("</div>")
    with open(os.path.join(OUT, "results.html"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(h))
    with open(os.path.join(OUT, "results.txt"), "w", encoding="utf-8") as fh:
        fh.write(card_mb()[1] + "\n" + "\n".join(" | ".join(show(v) for v in r) for r in [head] + rows) + "\n")
    z = os.path.join(HERE, "SEND THIS.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for d, _s, fs in os.walk(OUT):
            for f in fs:
                p = os.path.join(d, f)
                if f.endswith(".log") and os.path.getsize(p) > 3_000_000:      # the end of a long log is enough
                    with open(p, "rb") as fh:
                        fh.seek(-3_000_000, 2)
                        zf.writestr(os.path.relpath(p, OUT), fh.read())
                else:
                    zf.write(p, os.path.relpath(p, OUT))
    return z


def about(exe):
    """How big each engine is on the disk, and the licence text that came with Unreal (Epic's site shows it to people only)."""
    path = os.path.join(OUT, "about.json")
    got = load(path)
    roots = {"godot": exe.get("godot", ""), "unreal": exe.get("unreal", "")}
    if roots["unreal"]:
        roots["unreal"] = os.path.abspath(os.path.join(os.path.dirname(roots["unreal"]), "..", "..", ".."))
    for k, root in roots.items():
        if not root or got.get(k):
            continue
        n = size = 0
        texts = []
        for d, ds, fs in os.walk(root) if os.path.isdir(root) else [(os.path.dirname(root), [], [os.path.basename(root)])]:
            for f in fs:
                try:
                    size += os.path.getsize(os.path.join(d, f))
                except OSError:
                    continue
                n += 1
                if k == "unreal" and f.lower().endswith((".txt", ".pdf", ".rtf", ".html", ".md")) and (
                        "eula" in f.lower() or (f.lower().startswith("license") and os.path.relpath(d, root).count(os.sep) < 1)):
                    texts.append(os.path.join(d, f))
        for t in texts[:12]:
            os.makedirs(os.path.join(OUT, "licence"), exist_ok=True)
            shutil.copy(t, os.path.join(OUT, "licence", os.path.relpath(t, root).replace(os.sep, "__")))
        got[k] = {"GB": round(size / 1e9, 2), "files": n, "licence files": len(texts)}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(got, fh, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=",".join(PROGRAMS))
    ap.add_argument("--models", default=",".join(MODELS))
    for p in ("blender", "godot", "unreal"):
        ap.add_argument("--" + p, default="")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    keep = load(os.path.join(OUT, "programs.json"))
    exe = {}
    only = [p for p in PROGRAMS if p in a.only.split(",")]
    for p, k, what, find, pat in (("yardstick", "blender", "Fresing Render (blender.exe)", find_blender, "blender.exe"),
                                  ("godot", "godot", "Godot 4.8", find_godot, "*odot*.exe"),
                                  ("unreal", "unreal", "UnrealEditor.exe", find_unreal, "UnrealEditor.exe")):
        if p not in only:
            continue
        got = getattr(a, k) or keep.get(k) or find()
        if not got or not os.path.isfile(got):
            say(f"  {what} was not found by itself: pick it in the window that opens (Cancel = leave it out).")
            got = ask(what, pat)
        exe[p] = keep[k] = got if got and os.path.isfile(got) else ""
        say(f"  {what}: {exe[p] or 'left out'}")
    with open(os.path.join(OUT, "programs.json"), "w", encoding="utf-8") as fh:
        json.dump(keep, fh, indent=1)
    say(f"  Graphics card: {card_mb()[1] or 'no NVIDIA card found'}")
    try:
        about(exe)
    except OSError as exc:
        say(f"  (sizes not read: {exc})")
    todo = [(p, m) for p in only if exe[p] for m in MODELS if m in a.models.split(",")]
    for n, (p, m) in enumerate(todo, 1):
        name = {"yardstick": "Fresing Render", "godot": "Godot", "unreal": "Unreal"}[p]
        say(f"\n  {n} of {len(todo)}: {name} - {NAMES[m]}")
        if load(os.path.join(OUT, f"{p}_{m}.json")).get("done"):
            say("      already done")
            continue
        try:
            {"yardstick": yardstick, "godot": godot, "unreal": unreal}[p](exe[p], m)
        except OSError as exc:
            say(f"      FAILED: {exc}")
        report()
    z = report()
    say(f"\n  Ready. Send this file to the chat:\n  {z}")


if __name__ == "__main__":
    main()
