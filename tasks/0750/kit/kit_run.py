"""Task 0750 – the owner's kit: local AI models on his own PC drive Fresing Render's AI tools (study only, never app code).

Started by "Run AI test.bat" with the installed Fresing Render's own Blender:

  blender.exe --background --factory-startup --python kit_run.py -- <results folder> [models] [requests]

For each model (Ollama, on this PC only: http://127.0.0.1:11434) and each of the study's 30 requests: a fresh project
of the built-in test model, the model gets the app's instructions and tools, its tool calls run on that project
through the app's own functions (the study's helper.py), and the study's own check (asks.py) says right / wrong /
refused / asked. Measured: seconds, tool calls, the model's own token counts, the graphics card's memory (nvidia-smi
every 0.5 s), and a render on the graphics card with and without the model loaded. Nothing leaves this PC.
Results: results.html (open it), results.txt (the text block to paste back), results.json; one .png per run.
Stopping it (close the window) keeps what is done; starting again goes on where it stopped.
"""
from __future__ import annotations

import html
import importlib
import importlib.abc
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OLLAMA = "http://127.0.0.1:11434"
MODELS = ["qwen3.8:27b", "gpt-oss:20b", "mistral-small3.2:24b"]
NUM_CTX = 16384
MAX_TURNS = 30
NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


# --------------------------------------------------------------------------- the installed app under one name
class _Alias(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """``import fresing_render.x`` gives the installed extension's module (Blender names it bl_ext.<repo>.fresing_render)."""

    def __init__(self, real: str):
        self.real, self.specs = real, {}

    def find_spec(self, name, path, target=None):
        if name == "fresing_render" or name.startswith("fresing_render."):
            return importlib.util.spec_from_loader(name, self)
        return None

    def create_module(self, spec):
        m = importlib.import_module(self.real + spec.name[len("fresing_render"):])
        self.specs[id(m)] = (m.__spec__, getattr(m, "__loader__", None))
        return m

    def exec_module(self, module):
        spec, loader = self.specs.pop(id(module), (None, None))
        if spec is not None:          # keep the real module's own spec (the import machinery set ours on it)
            module.__spec__, module.__loader__ = spec, loader


def enable_app() -> str:
    import addon_utils
    for mod in addon_utils.modules():
        if mod.__name__ == "fresing_render" or mod.__name__.endswith(".fresing_render"):
            addon_utils.enable("cycles", default_set=True)
            addon_utils.enable(mod.__name__, default_set=True)
            if mod.__name__ != "fresing_render":
                sys.meta_path.insert(0, _Alias(mod.__name__))
            return getattr(mod, "__version__", "") or ".".join(map(str, mod.bl_info.get("version", ())))
    raise SystemExit("Fresing Render is not installed in this Blender: run its Install.bat first")


def fresh_project(bpy, model: str):
    from fresing_render.blender import tour, workspaces
    from fresing_render.blender import prefs as fr_prefs
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    p = fr_prefs.get()
    saved = p.default_template if p else ""
    if p:
        p.default_template = ""
    try:
        path = next(m for m in tour.SETS[model].models if m.lower().endswith((".step", ".stp")))
        assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    finally:
        if p:
            p.default_template = saved
    return bpy.context.scene


# --------------------------------------------------------------------------- Ollama and the graphics card
def api(path: str, body: dict | None = None, timeout: float = 900):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(OLLAMA + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def unload(model: str):
    try:
        api("/api/generate", {"model": model, "keep_alive": 0}, timeout=120)
    except Exception:  # noqa: BLE001
        pass


def smi(query: str) -> list[str]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    try:
        out = subprocess.run([exe, f"--query-gpu={query}", "--format=csv,noheader,nounits"], capture_output=True,
                             text=True, timeout=10, creationflags=NO_WINDOW).stdout
        return [x.strip() for x in out.strip().splitlines()[0].split(",")] if out.strip() else []
    except Exception:  # noqa: BLE001
        return []


class MemWatch:
    """The graphics card's used memory (MB), read every 0.5 s while it runs: the highest value seen."""

    def __init__(self):
        self.peak, self._on, self._t = 0, False, None

    def __enter__(self):
        self.peak, self._on = 0, True
        self._t = threading.Thread(target=self._loop, daemon=True)
        self._t.start()
        return self

    def _loop(self):
        while self._on:
            v = smi("memory.used")
            if v:
                self.peak = max(self.peak, int(float(v[0])))
            time.sleep(0.5)

    def __exit__(self, *a):
        self._on = False
        self._t.join(timeout=5)


def gpu_render(bpy, out_png: str) -> dict:
    """One Cycles picture of the crane on the graphics card (1920 x 1080, 128 samples): seconds, or why it failed."""
    sc = fresh_project(bpy, "crane")
    from fresing_render.blender import cameras
    prefs = bpy.context.preferences.addons["cycles"].preferences
    backend = ""
    for b in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = b
            prefs.get_devices()
            if any(d.type == b for d in prefs.devices):
                backend = b
                break
        except Exception:  # noqa: BLE001
            continue
    if not backend:
        return {"error": "no NVIDIA card found by Cycles"}
    for d in prefs.devices:
        d.use = d.type == backend
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.cycles.samples, sc.cycles.use_denoising = 128, True
    sc.cycles.denoising_use_gpu = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
    try:
        cameras.add_camera(sc, "ISO") if hasattr(cameras, "add_camera") else None
    except Exception:  # noqa: BLE001
        pass
    if sc.camera is None:
        bpy.ops.fresing.add_camera() if hasattr(bpy.ops.fresing, "add_camera") else None
    sc.render.filepath = out_png
    t0 = time.perf_counter()
    try:
        bpy.ops.render.render(write_still=True)
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:200], "backend": backend}
    return {"seconds": round(time.perf_counter() - t0, 1), "backend": backend}


# --------------------------------------------------------------------------- one request with one model
def run_one(bpy, H, R, T, model: str, req: dict, out: str, run_id: str) -> dict:
    sc = fresh_project(bpy, req["model"])
    if req.get("setup"):
        req["setup"](bpy, sc)
    if req.get("client_view"):
        from fresing_render.blender import workspaces
        workspaces.switch(sc, "client")
    h = H.Helper(bpy, sc)
    tools = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                 "parameters": t["input_schema"]}}
             for t in T.for_api(lock_on=h.locked())]
    msgs = [{"role": "system", "content": T.SYSTEM}, {"role": "user", "content": req["ask"]}]
    answer, tok_in, tok_out, err = None, 0, 0, ""
    t0 = time.perf_counter()
    with MemWatch() as mem:
        try:
            for _turn in range(MAX_TURNS):
                r = api("/api/chat", {"model": model, "messages": msgs, "tools": tools, "stream": False,
                                      "keep_alive": "15m", "options": {"num_ctx": NUM_CTX, "temperature": 0.2}})
                tok_in += r.get("prompt_eval_count", 0)
                tok_out += r.get("eval_count", 0)
                m = r.get("message", {})
                calls = m.get("tool_calls") or []
                msgs.append({k: v for k, v in m.items() if k in ("role", "content", "tool_calls")})
                if not calls:
                    answer = m.get("content", "")
                    break
                for c in calls:
                    f = c.get("function", {})
                    args = f.get("arguments") or {}
                    if isinstance(args, str):
                        try:
                            args = json.loads(args)
                        except ValueError:
                            args = {"_unreadable": args}
                    res = h.call(str(f.get("name", "")), args if isinstance(args, dict) else {})
                    msgs.append({"role": "tool", "tool_name": f.get("name", ""),
                                 "content": json.dumps(res, default=str)[:12000]})
            else:
                err = f"no answer after {MAX_TURNS} turns"
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {e}"[:300]
    secs = round(time.perf_counter() - t0, 1)
    try:
        verdict, note = req["check"](sc, h, answer or "")
    except Exception as e:  # noqa: BLE001
        verdict, note = "wrong", f"check failed: {e}"
    if err and verdict == "right" and not h.steps:
        verdict, note = "wrong", err
    pic = ""
    try:
        if sc.fresing.anim_baked:
            sc.frame_set(sc.frame_end)
        pic = run_id + ".png"
        H.check_view(bpy, sc, os.path.join(out, pic), size=(480, 270))
    except Exception:  # noqa: BLE001
        pic = ""
    return {"run": run_id, "model": model, "req": req["id"], "ask": req["ask"], "verdict": verdict, "note": note,
            "answer": answer, "error": err, "seconds": secs, "calls": len(h.log), "steps": len(h.steps),
            "refused_calls": sum(1 for c in h.log if c.get("error")), "tokens_in": tok_in, "tokens_out": tok_out,
            "gpu_peak_mb": mem.peak, "pic": pic, "log": h.log}


# --------------------------------------------------------------------------- results
def write_results(out: str, info: dict, rows: list, renders: dict):
    json.dump({"info": info, "runs": rows, "renders": renders}, open(os.path.join(out, "results.json"), "w"),
              indent=1, default=str)
    lines = [f"Fresing AI kit {info.get('kit')} · app {info.get('app')} · Ollama {info.get('ollama')} · "
             f"{info.get('gpu')} · {time.strftime('%d %b %Y %H:%M')}"]
    by_model = {}
    for r in rows:
        by_model.setdefault(r["model"], []).append(r)
    for m, rs in by_model.items():
        n = {v: sum(1 for r in rs if r["verdict"] == v) for v in ("right", "wrong", "refused", "asked")}
        secs = sorted(r["seconds"] for r in rs)
        rd = renders.get(m, {})
        lines.append(f"{m}: {len(rs)} runs · right {n['right']} · wrong {n['wrong']} · refused {n['refused']} · "
                     f"asked {n['asked']} · median {secs[len(secs) // 2]} s · longest {secs[-1]} s · "
                     f"card peak {max(r['gpu_peak_mb'] for r in rs)} MB · tokens in/out "
                     f"{sum(r['tokens_in'] for r in rs)}/{sum(r['tokens_out'] for r in rs)} · render beside "
                     f"{rd.get('seconds', rd.get('error', '-'))}")
    rb = renders.get("(no model)", {})
    lines.append(f"render alone: {rb.get('seconds', rb.get('error', '-'))}")
    lines.append("runs: " + " ".join(f"{r['model'].split(':')[0][:6]}/{r['req']}={r['verdict'][0]}{r['seconds']:.0f}"
                                     for r in rows))
    open(os.path.join(out, "results.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    rows_html = "".join(
        f"<tr><td>{html.escape(r['model'])}</td><td>{r['req']}</td><td>{html.escape(r['ask'])}</td>"
        f"<td class='{r['verdict']}'>{r['verdict']}</td><td>{html.escape(r['note'])}</td><td>{r['seconds']}</td>"
        f"<td>{r['calls']}</td><td>{html.escape((r['answer'] or r['error'] or '')[:400])}</td>"
        f"<td>{'<img src=' + chr(34) + r['pic'] + chr(34) + '>' if r['pic'] else ''}</td></tr>" for r in rows)
    page = ("<!doctype html><meta charset='utf-8'><title>Fresing AI kit results</title><style>"
            "body{font:14px sans-serif;margin:16px}table{border-collapse:collapse}td,th{border:1px solid #ccc;"
            "padding:4px;vertical-align:top}img{width:240px}.right{background:#cfc}.wrong{background:#fcc}"
            ".refused,.asked{background:#ffc}pre{background:#eee;padding:8px;white-space:pre-wrap}</style>"
            "<h1>Fresing AI kit – results</h1><p>Copy the grey block into the chat:</p><pre>"
            + html.escape(open(os.path.join(out, "results.txt"), encoding="utf-8").read()) +
            "</pre><table><tr><th>model</th><th>#</th><th>request</th><th>verdict</th><th>why</th><th>s</th>"
            "<th>calls</th><th>answer</th><th>picture</th></tr>" + rows_html + "</table>")
    open(os.path.join(out, "results.html"), "w", encoding="utf-8").write(page)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.path.abspath(argv[0] if argv else os.path.join(HERE, "results"))
    models = argv[1].split(",") if len(argv) > 1 and argv[1] else MODELS
    os.makedirs(out, exist_ok=True)
    import bpy
    app = enable_app()
    import asks as R
    import helper as H
    import tools_v2 as T
    H.use_tools(T)
    only = {int(x) for x in argv[2].split(",")} if len(argv) > 2 and argv[2] else None
    reqs = [r for r in R.REQUESTS if only is None or r["id"] in only]
    try:
        ver = api("/api/version", timeout=10).get("version", "?")
    except Exception:  # noqa: BLE001
        raise SystemExit("Ollama does not answer on this PC: start Ollama (its icon by the clock) and try again")
    g = smi("name,memory.total,driver_version")
    info = {"kit": "1", "app": app, "ollama": ver, "gpu": " · ".join(g) if g else "no NVIDIA card found"}
    old = os.path.join(out, "results.json")
    prev = json.load(open(old)) if os.path.exists(old) else {}
    rows, renders = prev.get("runs", []), prev.get("renders", {})
    done = {(r["model"], r["req"]) for r in rows}
    for m in models:
        unload(m)
    if "(no model)" not in renders:
        print("A render on the graphics card with no AI model loaded …", flush=True)
        renders["(no model)"] = gpu_render(bpy, os.path.join(out, "render_alone.png"))
        write_results(out, info, rows, renders)
    for m in models:
        for k, req in enumerate(reqs, 1):
            if (m, req["id"]) in done:
                continue
            run_id = f"{m.split(':')[0]}-{req['id']:02d}".replace(".", "_")
            print(f"[{m}] request {k}/{len(reqs)}: {req['ask'][:70]} …", flush=True)
            try:
                row = run_one(bpy, H, R, T, m, req, out, run_id)
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                row = {"run": run_id, "model": m, "req": req["id"], "ask": req["ask"], "verdict": "wrong",
                       "note": f"the kit failed: {e}"[:200], "answer": None, "error": str(e)[:200], "seconds": 0,
                       "calls": 0, "steps": 0, "refused_calls": 0, "tokens_in": 0, "tokens_out": 0, "gpu_peak_mb": 0,
                       "pic": "", "log": []}
            print(f"    -> {row['verdict']} ({row['note'][:80]}) {row['seconds']} s", flush=True)
            rows.append(row)
            write_results(out, info, rows, renders)
        if m not in renders and any(r["model"] == m for r in rows):
            print(f"A render on the graphics card with {m} loaded …", flush=True)
            try:              # load the model, as it is while the helper works
                api("/api/chat", {"model": m, "messages": [{"role": "user", "content": "Say OK."}], "stream": False,
                                  "keep_alive": "15m", "options": {"num_ctx": NUM_CTX}})
            except Exception as e:  # noqa: BLE001
                print(f"    (could not load {m}: {e})", flush=True)
            with MemWatch() as mem:
                renders[m] = gpu_render(bpy, os.path.join(out, f"render_{m.split(':')[0]}.png"))
            renders[m]["gpu_peak_mb"] = mem.peak
            write_results(out, info, rows, renders)
        unload(m)
    print("\nDone. Open results.html in the results folder and paste the grey block into the chat.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        print(f"\n{e}\n", flush=True)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
