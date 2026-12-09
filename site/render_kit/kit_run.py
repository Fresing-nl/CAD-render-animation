"""The render kit's run control (task 0144): no Blender, plain Python.

- the owner's choices (graphics-card load, max temperature, quiet hours, what happens at the end) and the standard
  kept outside the kit (``%LOCALAPPDATA%\\Fresing Render\\site_kit.json``) so a newly downloaded kit keeps them;
- the expected wall time with those choices (``wall_seconds``; kit_window.ps1 has the same loop for its live label);
- the ``Pacer``: pauses between frames so the graphics card works about ``load`` % of the time (after a frame of t s
  it waits t * (100 / load - 1) s), a temperature guard (``nvidia-smi``, read-only, no admin rights), Pause / Resume /
  Stop from the status window (``output/control.txt``) and ``output/status.json`` for that window;
- the ``RunState`` (``output/run_state.json``): which pictures and clips of a run are finished, so a run that stopped
  (PC restarted, window closed, Stop) can be continued.

Task 0567: the rules themselves (choices, quiet hours, the expected time, nvidia-smi, the pacer) moved to the app's
``fresing_render/core/render_pace.py`` – the app's render queue uses them too; the kit carries a copy of that file.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

STANDARD_FILE = "site_kit.json"
CONTROL = "control.txt"
STATUS = "status.json"
STATE = "run_state.json"
RESULT = "run_result.txt"         # the run's exit code for the .bat (Blender cannot pass 4 through)
STOPPED_CODE = 4                  # the .bat: "Stopped – double-click again to continue"


def _rules():
    """Task 0567: the rules (choices, quiet hours, the expected time, nvidia-smi, the pacer) are the app's own
    ``fresing_render/core/render_pace.py`` – ONE copy. The kit zip carries that file next to this one
    (``tools/make_site_projects.py`` ``KIT_FILES``); in the repository it is read from the app's folder."""
    try:
        import render_pace as rp           # next to this file (the kit)
        return rp
    except ImportError:
        pass
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                        "fresing_render", "core", "render_pace.py")
    spec = importlib.util.spec_from_file_location("render_pace", path)
    rp = importlib.util.module_from_spec(spec)
    sys.modules["render_pace"] = rp
    spec.loader.exec_module(rp)
    return rp


render_pace = _rules()
DEFAULT_STANDARD = render_pace.DEFAULT_STANDARD
WHEN_DONE = render_pace.WHEN_DONE
LOAD_MIN, LOAD_MAX = render_pace.LOAD_MIN, render_pace.LOAD_MAX
TEMP_MIN, TEMP_MAX = render_pace.TEMP_MIN, render_pace.TEMP_MAX
COOL_BY = render_pace.COOL_BY
GPU_READ_EVERY = render_pace.GPU_READ_EVERY
STEP = render_pace.STEP
Stopped = render_pace.Stopped
clean = render_pace.clean
in_quiet = render_pace.in_quiet
limits_at = render_pace.limits_at
wall_seconds = render_pace.wall_seconds
say_time = render_pace.say_time
read_gpu = render_pace.read_gpu
parse_gpu = render_pace.parse_gpu


# ---------------------------------------------------------------------------
# choices and the standard
# ---------------------------------------------------------------------------

def standard_path() -> str:
    """Where the standard choices live: next to the app's own folder, never inside the kit (a new kit keeps them).
    ``FRESING_KIT_STANDARD`` overrides it (tests)."""
    if os.environ.get("FRESING_KIT_STANDARD"):
        return os.environ["FRESING_KIT_STANDARD"]
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, "Fresing Render", STANDARD_FILE)


def _read_json(path: str):
    try:
        with open(path, encoding="utf-8-sig") as fh:          # PowerShell may write a BOM
            return json.load(fh)
    except (OSError, ValueError):
        return None


def load_standard(path: str | None = None) -> dict:
    return clean(_read_json(path or standard_path()))


def save_standard(choices: dict, path: str | None = None) -> str:
    path = path or standard_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    keep = {k: clean(choices)[k] for k in DEFAULT_STANDARD}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(keep, fh, indent=1)
    return path


def load_choices(path: str = "") -> dict:
    """The window's answer (``--choices=<file>``) or, without one (the console fallback), the saved standard."""
    raw = _read_json(path) if path else None
    if raw is None:
        return load_standard()
    return clean(raw)


# ---------------------------------------------------------------------------
# the pacer
# ---------------------------------------------------------------------------

class Pacer(render_pace.Pacer):
    """The app's pacer (``core/render_pace.Pacer``) with the kit's status window: Pause / Resume / Stop from
    ``output/control.txt`` and ``output/status.json`` for that window."""

    def __init__(self, choices: dict, out: str = "", log=print, clock=time.time, sleep=time.sleep, gpu=read_gpu):
        super().__init__(choices, log=log, clock=clock, sleep=sleep, gpu=gpu)
        self.out = out
        if out:
            os.makedirs(out, exist_ok=True)
            self._write_control("run")

    # --- control file and status ---
    def _write_control(self, word: str) -> None:
        try:
            with open(os.path.join(self.out, CONTROL), "w", encoding="ascii") as fh:
                fh.write(word + "\n")
        except OSError:
            pass

    def control(self) -> str:
        if not self.out:
            return "run"
        try:
            with open(os.path.join(self.out, CONTROL), encoding="utf-8-sig", errors="replace") as fh:
                word = fh.read().strip().lower()
        except OSError:
            return "run"
        return word if word in ("pause", "stop") else "run"

    def publish(self) -> None:
        """Update status.json (the status window reads it every 2 s)."""
        if not self.out:
            return
        self.status["updated"] = self.clock()
        tmp = os.path.join(self.out, STATUS + ".tmp")
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(self.status, fh, ensure_ascii=True)
            for attempt in range(3):             # the status window may be reading it (Windows: no replace then)
                try:
                    os.replace(tmp, os.path.join(self.out, STATUS))
                    break
                except OSError:
                    if attempt == 2:
                        raise
                    time.sleep(0.05)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# the run's state: continue a run that stopped
# ---------------------------------------------------------------------------

class RunState:
    """output/run_state.json: {"started": "2026-11-15 23:10", "models": [ids], "units": {id: [unit keys]},
    "done": {id: [unit keys]}, "items": {id: [items]}, "complete": [ids], "finished": bool, "choices": {...}}.
    A unit is one still ("still:<view>") or one model's clip ("video")."""

    def __init__(self, out: str, data: dict | None = None):
        self.out = out
        self.data = data or {}

    @property
    def path(self) -> str:
        return os.path.join(self.out, STATE)

    @classmethod
    def load(cls, out: str) -> "RunState | None":
        data = _read_json(os.path.join(out, STATE))
        if not isinstance(data, dict) or not isinstance(data.get("models"), list):
            return None
        for key in ("units", "done", "items"):
            if not isinstance(data.get(key), dict):
                data[key] = {}
        if not isinstance(data.get("complete"), list):
            data["complete"] = []
        return cls(out, data)

    @classmethod
    def new(cls, out: str, models: list[dict], choices: dict, when: float | None = None) -> "RunState":
        when = time.time() if when is None else when
        st = cls(out, {"started": time.strftime("%Y-%m-%d %H:%M", time.localtime(when)), "models": [m["id"] for m in models],
                       "units": {m["id"]: units_of(m) for m in models}, "done": {}, "items": {}, "complete": [],
                       "finished": False, "choices": clean(choices),
                       "pitch": {m["id"]: list(m["pitch"]) for m in models if m.get("pitch")}})
        st.save()
        return st

    def save(self) -> None:
        os.makedirs(self.out, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, indent=1, ensure_ascii=True)
        os.replace(tmp, self.path)

    def is_done(self, model: str, unit: str) -> bool:
        return unit in self.data["done"].get(model, [])

    def record(self, model: str, unit: str, item: dict | None) -> None:
        done = self.data["done"].setdefault(model, [])
        if unit not in done:
            done.append(unit)
        items = self.data["items"].setdefault(model, [])
        if item is not None:
            items[:] = [i for i in items if i.get("file") != item.get("file")] + [item]
        self.save()

    def complete(self, model: str) -> None:
        if model not in self.data["complete"]:
            self.data["complete"].append(model)
        self.save()

    def finish(self) -> None:
        self.data["finished"] = True
        self.save()

    def counts(self) -> tuple[int, int]:
        """(finished pictures and clips, all of the run)."""
        total = sum(len(u) for u in self.data["units"].values())
        done = sum(len(set(d) & set(self.data["units"].get(m, []))) for m, d in self.data["done"].items())
        return done, total

    def all_items(self) -> list[dict]:
        return [it for m in self.data["models"] for it in self.data["items"].get(m, [])]


def units_of(m: dict) -> list[str]:
    return [f"still:{v.lower()}" for v in m["views"]] + ([] if m.get("video", "none") == "none" else ["video"])


def resume_info(out: str) -> dict | None:
    """The run that can be continued: {'started', 'done', 'total', 'models'} – None when there is none (no run, or it
    finished)."""
    st = RunState.load(out)
    if st is None or st.data.get("finished"):
        return None
    done, total = st.counts()
    if total == 0 or done >= total and len(st.data["complete"]) >= len(st.data["models"]):
        return None
    return {"started": st.data.get("started", "?"), "done": done, "total": total, "models": list(st.data["models"])}


def resume_text(info: dict) -> str:
    return f"Continue the run of {info['started']} ({info['done']} of {info['total']} done)"
