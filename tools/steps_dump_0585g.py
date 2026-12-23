"""Task 0585g: the dump that proves the step kinds' move into ``blender/steps/`` changed nothing.

Blender as a Python module (the venv's bpy). Builds the test-tour sets that hold animation steps, adds in each set
project one more animation with one step of every kind (the + of 6 Animation, ``fresing.block_add``), and writes per
step: its settings, label, ``is_instant``, the list row and the step box as drawn (a recording layout), and per
animation what Build & play gives (warnings, the frame range, every keyed curve: its owner, path, index, key count and
a hash of its keys rounded to 5 decimals).

    ~/venv/bin/python tools/steps_dump_0585g.py --write                       # tests/data/steps_0585g/dump.json.gz again
    ~/venv/bin/python tools/steps_dump_0585g.py <out.json.gz> [--sets crane,linkage,...] [--jobs 1]

Made once on ``main`` before the move; ``tests/test_step_kinds_0585g.py`` runs it on the code as it is and compares. It
is the proof that a change left the steps alone. A change that means to change a step (a new row in its box) writes it
again with ``--write``; the merge train does too, where two tasks changed it (task 0853, ``tools/shared_lists.py``),
and compares the result with both tasks' dumps: what neither changed has to come out as before. ``--write`` keeps the
old entry of a keyed curve that differs only by rounding (another processor) and names it.

The sets are built in ``JOBS`` programs side by side (task 0853; one program took ~95 s on the 4-core web machine).
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")

KINDS = ("JOINT", "POSE", "CAMERA", "SHOW", "HIDE", "MOTOR", "CYLINDER", "MECHANISM", "GCODE", "FADE_OUT", "FADE_IN",
         "SEQUENCE", "WEATHER", "CAD", "VESSEL", "LEAD", "XVIEW")
# the sets whose projects hold steps (and, between them, a step of every kind the tour uses)
SETS = ("crane", "basics", "linkage", "cylinder", "mill", "tools", "flex_drawn", "tracks", "lay", "sequence",
        "sequenceframe", "productvideo", "weather", "vessel_work", "workshop_crane", "maker_doors")
FILE = os.path.join(ROOT, "tests", "data", "steps_0585g", "dump.json.gz")
#: how long a set takes on the 4-core web machine (build + dump); only for sharing them out
SECONDS = {"flex_drawn": 20, "lay": 17, "weather": 13, "vessel_work": 10, "mill": 7, "tracks": 7, "workshop_crane": 6}
JOBS = min(4, os.cpu_count() or 1)
ADDED = "Steps 0585g"          # the animation the dump adds in every set: one step of every kind


def _plain(v):
    """A value as plain JSON (numbers rounded); datablocks by name."""
    if isinstance(v, bool) or v is None or isinstance(v, str):
        return v
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return round(v, 5)
    if hasattr(v, "name") and hasattr(v, "rna_type") and hasattr(v, "users"):
        return f"<{type(v).__name__} {v.name}>"
    try:
        return [_plain(x) for x in v]
    except TypeError:
        return repr(type(v).__name__)


class Rec:
    """A layout that records every call and every setting, in order."""

    def __init__(self, log, path="L"):
        object.__setattr__(self, "_log", log)
        object.__setattr__(self, "_path", path)

    def __setattr__(self, name, value):
        self._log.append((self._path, "set", name, _plain(value)))

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)

        def call(*a, **kw):
            args = []
            for x in a:
                if isinstance(x, (str, int, float, bool)) or x is None:
                    args.append(_plain(x))
                else:
                    args.append(f"<{type(x).__name__}>")
            kws = {k: (_plain(v) if isinstance(v, (str, int, float, bool)) or v is None else f"<{type(v).__name__}>")
                   for k, v in sorted(kw.items())}
            self._log.append((self._path, name, args, kws))
            if name in ("row", "column", "box", "split", "grid_flow", "column_flow", "panel"):
                child = Rec(self._log, f"{self._path}/{name}{len(self._log)}")
                return (child, child) if name == "panel" else child
            return Op(self._log, self._path)
        return call


class Op:
    """What an operator / menu call returns: its settings are recorded."""

    def __init__(self, log, path):
        object.__setattr__(self, "_log", log)
        object.__setattr__(self, "_path", path)

    def __setattr__(self, name, value):
        self._log.append((self._path, "op.set", name, _plain(value)))

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return None


class Ctx:
    def __init__(self, bpy, scene):
        self.scene = scene
        self.region = None
        self.area = None
        self.preferences = bpy.context.preferences
        self.window_manager = bpy.context.window_manager
        self.view_layer = bpy.context.view_layer

    def __getattr__(self, name):
        import bpy
        return getattr(bpy.context, name)


def _settings(b) -> dict:
    out = {}
    for p in b.bl_rna.properties:
        k = p.identifier
        if k in ("rna_type",) or k.startswith("seq_id") or k == "step_id":
            continue
        try:
            out[k] = _plain(getattr(b, k))
        except Exception as exc:  # noqa: BLE001
            out[k] = f"error {type(exc).__name__}"
    return out


def _draw_step(bpy, scene, a, index) -> list:
    from fresing_render.blender import ui_motion
    s = scene.fresing
    s.animations_index = list(s.animations).index(a)
    a.blocks_index = index
    log: list = []
    panel = type("P", (), {"layout": Rec(log)})()
    try:
        ui_motion.FRESING_PT_animation.draw(panel, Ctx(bpy, scene))
    except Exception as exc:  # noqa: BLE001
        log.append(("error", f"{type(exc).__name__}: {exc}"))
    return log


def _draw_row(bpy, scene, a, b) -> list:
    from fresing_render.blender import ui_motion
    log: list = []
    try:
        ui_motion.FRESING_UL_blocks.draw_item(None, Ctx(bpy, scene), Rec(log), a, b, 0, a, "blocks_index", 0)
    except Exception as exc:  # noqa: BLE001
        log.append(("error", f"{type(exc).__name__}: {exc}"))
    return log


def _fcurves(idb):
    ad = getattr(idb, "animation_data", None)
    act = ad.action if ad is not None else None
    if act is None:
        return []
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def middle(pts) -> list | None:
    """What a curve does between its ends, in numbers rounding noise hardly moves: lowest, highest and mean value, mean
    frame, and a hash of the keys' interpolations (task 0853: up and down again has the same ends however high it goes)."""
    if not pts:
        return None
    values = [p[1] for p in pts]
    words = hashlib.sha1(json.dumps([p[2:] for p in pts]).encode()).hexdigest()[:8]
    return [round(min(values), 5), round(max(values), 5), round(sum(values) / len(pts), 5),
            round(sum(p[0] for p in pts) / len(pts), 4), words]


def _keys(bpy) -> dict:
    out = {}
    colls = ("objects", "cameras", "scenes", "materials", "worlds", "lights", "meshes", "node_groups", "curves")
    for coll in colls:
        for idb in getattr(bpy.data, coll):
            for fc in _fcurves(idb):
                pts = [(round(k.co[0], 4), round(k.co[1], 5), k.interpolation, k.easing) for k in fc.keyframe_points]
                h = hashlib.sha1(json.dumps(pts).encode()).hexdigest()[:16]
                out[f"{coll}:{idb.name}:{fc.data_path}:{fc.array_index}"] = [len(pts), h,
                                                                             list(pts[0]) if pts else None,
                                                                             list(pts[-1]) if pts else None,
                                                                             middle(pts)]
    return dict(sorted(out.items()))


def _build(bpy, scene, a) -> dict:
    from fresing_render.blender import animation
    s = scene.fresing
    s.animations_index = list(s.animations).index(a)
    try:
        r = animation.bake(scene, a)
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"}
    out = {"warnings": list(r.get("warnings", [])), "frames": [scene.frame_start, scene.frame_end],
           "keys": _keys(bpy)}
    animation.clear_keys(scene)
    return out


def _add_every_kind(bpy, scene) -> None:
    s = scene.fresing
    bpy.ops.fresing.anim_add()
    a = s.animations[s.animations_index]
    a.name = ADDED
    for k in KINDS:
        bpy.ops.fresing.block_add(kind=k)


def dump(sets=SETS, folder: str | None = None) -> dict:
    import bpy  # noqa: I001 – bpy first: it puts addon_utils on the path
    import addon_utils

    import fresing_render
    from fresing_render.blender import animation, tour
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    folder = folder or tempfile.mkdtemp(prefix="steps0585g_")
    got = tour.build_all(folder, "9.9.9", only=tuple(sets))
    out = {"errors": got["errors"], "sets": {}, "kinds_seen": [], "folder": folder}
    seen = set()
    for set_id in sets:
        path = got["files"].get(set_id)
        if not path:
            continue
        bpy.ops.wm.open_mainfile(filepath=path)
        scene = bpy.context.scene
        _add_every_kind(bpy, scene)
        sd = {}
        for a in list(scene.fresing.animations):
            steps = []
            for i, b in enumerate(a.blocks):
                seen.add(b.kind)
                steps.append({"kind": b.kind, "settings": _settings(b), "label": animation.block_label(b),
                              "label_scene": animation.block_label(b, scene), "instant": animation.is_instant(b),
                              "end": round(animation.block_end(b), 5), "row": _draw_row(bpy, scene, a, b),
                              "box": _draw_step(bpy, scene, a, i)})
            sd[a.name] = {"steps": steps, "build": _build(bpy, scene, a)}
        out["sets"][set_id] = sd
    out["kinds_seen"] = sorted(seen)
    out["folder"] = folder
    fresing_render.unregister()
    return out


def text_of(data: dict) -> str:
    """The dump as text: the build folder (a new temporary one each run) written as ``<folder>``."""
    text = json.dumps(data, indent=0, sort_keys=True)
    folder = data.get("folder", "")
    return text.replace(json.dumps(folder)[1:-1], "<folder>") if folder else text


def write(data: dict, path: str) -> None:
    """The dump to ``path`` (gzip when it ends in .gz: the same bytes for the same dump, whatever the file's name). A
    file that says the same already is left alone."""
    import gzip
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    raw = text_of(data).encode("utf-8")
    opener = gzip.open if path.endswith(".gz") else open
    if os.path.isfile(path):
        try:
            with opener(path, "rb") as fh:
                if fh.read() == raw:
                    return
        except (OSError, EOFError):
            pass
    with open(path, "wb") as fh:
        fh.write(gzip.compress(raw, mtime=0) if path.endswith(".gz") else raw)


def read(path: str) -> dict:
    import gzip
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rb") as fh:
        return json.loads(fh.read().decode("utf-8"))


def near(a, b, tol=1e-4) -> bool:
    """Two key points (frame, value, interpolation, easing) alike but for rounding noise."""
    if a is None or b is None or len(a) != len(b):
        return a == b
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    return all(abs(x - y) <= tol if num(x) and num(y) else x == y for x, y in zip(a, b))


def same_key(a, b) -> bool:
    """Two entries of a keyed curve [count, hash, first, last, ``middle``] alike but for rounding: the hash is taken
    over values rounded to 5 decimals, so one on a rounding boundary flips it on another processor (task 0704). An entry
    from before task 0853 has no middle: then only the ends can be compared."""
    if a == b:
        return True
    if not (isinstance(a, list) and isinstance(b, list) and len(a) >= 4 and len(b) >= 4):
        return False
    return a[:2] == b[:2] or (a[0] == b[0] and near(a[2], b[2]) and near(a[3], b[3])
                              and (len(a) == 4 or len(b) == 4 or near(a[4], b[4])))


def keep_rounding(new: dict, old: dict) -> list[str]:
    """Put the old entry of every curve that differs only by rounding back into ``new``; the curves' names."""
    out = []
    for s, anims in new["sets"].items():
        for n, a in anims.items():
            keys = a["build"].get("keys", {})
            was = old.get("sets", {}).get(s, {}).get(n, {}).get("build", {}).get("keys", {})
            for k, v in keys.items():
                if k in was and v != was[k] and same_key(v, was[k]):
                    if v[:4] != was[k][:4]:
                        out.append(f"{s} / {n}: {k}")
                    keys[k] = was[k] if len(was[k]) > 4 else [*was[k], *v[4:]]
    return out


def shares(sets, jobs: int) -> list[list[str]]:
    """The sets in ``jobs`` heaps of about the same seconds (``SECONDS``)."""
    heaps = [[] for _ in range(max(1, min(jobs, len(sets))))]
    for s in sorted(sets, key=lambda x: -SECONDS.get(x, 5)):
        min(heaps, key=lambda h: sum(SECONDS.get(x, 5) for x in h)).append(s)
    return heaps


def dump_side_by_side(sets, jobs: int) -> dict:
    """``dump`` in ``jobs`` programs of their own, put together in the order of ``sets``."""
    import subprocess
    out = {"errors": {}, "sets": {}, "kinds_seen": [], "folder": "<folder>"}
    with tempfile.TemporaryDirectory(prefix="steps0585g_") as tmp:
        parts = []
        for i, heap in enumerate(shares(sets, jobs)):
            part, log = os.path.join(tmp, f"{i}.json"), open(os.path.join(tmp, f"{i}.log"), "w+", encoding="utf-8")
            parts.append((part, log, subprocess.Popen([sys.executable, os.path.abspath(__file__), part, "--jobs", "1",
                                                       "--sets", ",".join(heap)], stdout=log, stderr=log, cwd=ROOT)))
        try:
            for part, log, p in parts:
                if p.wait() or not os.path.isfile(part):
                    log.seek(0)
                    raise RuntimeError("the step dump failed: " + log.read()[-3000:])
                got = read(part)
                out["errors"].update(got["errors"])
                out["sets"].update(got["sets"])
                out["kinds_seen"] = sorted({*out["kinds_seen"], *got["kinds_seen"]})
        finally:
            for _, log, p in parts:
                if p.poll() is None:
                    p.kill()
                    p.wait()
                log.close()
    out["sets"] = {s: out["sets"][s] for s in sets if s in out["sets"]}
    return out


def main(argv=None) -> int:
    import argparse
    import time
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out", nargs="?", default="")
    ap.add_argument("--write", action="store_true", help="write tests/data/steps_0585g/dump.json.gz again")
    ap.add_argument("--sets", default=",".join(SETS))
    ap.add_argument("--jobs", type=int, default=JOBS)
    args = ap.parse_args(argv)
    if bool(args.out) == args.write:
        ap.error("give a file to write to, or --write")
    if args.write and args.sets != ",".join(SETS):
        ap.error("--write writes every set")
    t0 = time.monotonic()
    sets = tuple(x for x in args.sets.split(",") if x)
    data = dump(sets) if args.jobs <= 1 else dump_side_by_side(sets, args.jobs)
    kept = []
    if args.write:
        if data["errors"]:
            print(f"Not written – these sets could not be built: {data['errors']}")
            return 1
        if os.path.isfile(FILE):
            kept = keep_rounding(data, read(FILE))
    write(data, args.out or FILE)
    print(f"{len(data['sets'])} sets, kinds {len(data['kinds_seen'])}, errors {sorted(data['errors'])}, "
          f"{time.monotonic() - t0:.0f} s" + (f"; only rounding, kept as it was: {len(kept)} curves ("
                                               + "; ".join(kept[:5]) + (" …" if len(kept) > 5 else "") + ")" if kept else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
