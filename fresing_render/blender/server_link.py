"""The render server, the app's side (task 0878a; the panel is part b; hand-over note tasks/0878/SERVER-API.md).

Nothing here reaches the network and nothing of it runs until a server is set up (``save``): then each copy of a project
the queue makes gets a list of the files outside it beside it (``write_outside``: another project's copy cannot be asked
later), and while the server is switched on (``set_on``) the queue starts ``server/sender.py`` in place of
queue_runner.py. On the server ``put_paths`` points a copy's outside files at the ones that were sent."""

from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys
import time

import bpy

from ..server import parts as P

STATE = "fresing_server.json"                     # {"address", "key", "on"} in this user's settings folder
_SEEN = {"path": "", "online": True}              # asked while the app runs; it may be closing when they are needed

# ---------------------------------------------------------------------------------------------------------------------
# the settings
# ---------------------------------------------------------------------------------------------------------------------


def state_path() -> str:
    own = os.environ.get("FRESING_SERVER_FILE")
    if own:
        return own
    if not _SEEN["path"]:
        _SEEN["path"] = os.path.join(bpy.utils.user_resource("CONFIG"), STATE)
    return _SEEN["path"]


def state() -> dict:
    try:
        with open(state_path(), encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write(data: dict) -> None:
    path = state_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with os.fdopen(os.open(tmp, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    os.replace(tmp, path)


def save(address: str, key: str) -> None:
    """The server's address and this user's key. ``ValueError`` in words when the address is none."""
    from ..server import client
    try:
        client.split_address(address)
    except client.Refused as exc:
        raise ValueError(str(exc)) from None
    _write(dict(state(), address=address.strip(), key=key.strip()))


def forget() -> None:
    """No server any more: the file with the key goes."""
    try:
        os.remove(state_path())
    except FileNotFoundError:
        pass


def set_on(on: bool) -> None:
    """Render on the server (True) or on this PC."""
    _write(dict(state(), on=bool(on)))


def is_set_up() -> bool:
    st = state()
    return bool(st.get("address") and st.get("key"))


def is_on() -> bool:
    return is_set_up() and bool(state().get("on"))


OFFLINE = ("Blender may not go online (Edit > Preferences > System > Network > Allow Online Access), so nothing can be sent "
           "to the render server: allow it, or render on this PC")


def _online() -> bool:
    try:
        _SEEN["online"] = bool(bpy.app.online_access)
    except AttributeError:                        # Python ends
        pass
    return _SEEN["online"]


def hello() -> dict:
    """What the server says it is ({"cards", "apps", "user", "free_gb"}), or {"error": words}. Waits up to ~10 s."""
    if not _online():
        return {"error": OFFLINE}
    try:
        run = subprocess.run([*_program(), "--hello", state_path()], capture_output=True, text=True, timeout=30,
                             encoding="utf-8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return json.loads(run.stdout.strip().splitlines()[-1])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return {"error": "The server could not be asked"}

# ---------------------------------------------------------------------------------------------------------------------
# the queue's run (called by queue.py)
# ---------------------------------------------------------------------------------------------------------------------


def _program() -> list[str]:
    from ..importer import runner
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return [runner.python_executable(), os.path.join(here, "server", "sender.py")]


def command(qdir: str) -> list[str]:
    return [*_program(), qdir, state_path()]


def queue_keys(ending: bool = False) -> dict:
    """What a run's queue.json says when it goes to the server, {} = this PC renders. Raises with the reason when it may
    not go there; ``ending`` (the app closes, nobody can answer): this PC renders then."""
    if not is_on():
        return {}
    if not _online():
        if ending:
            return {}
        raise RuntimeError(OFFLINE)
    return {"server": True, "app": sys.modules[__package__.rpartition(".")[0]].__version__,
            "blender": bpy.app.version_string}


def goes_there(qdir: str) -> bool:
    """This run's queue.json says it goes to the server."""
    try:
        with open(os.path.join(qdir, "queue.json"), encoding="utf-8") as fh:
            return bool(json.load(fh).get("server"))
    except (OSError, ValueError, AttributeError):
        return False


PICK_UP_S = 60.0


def pick_up(qdir: str, spawn, alive, host: str) -> int:
    """The PC was off (or the sender was ended) while the server rendered: the sender goes on where it was. The number of
    the sender that has this run now, -1 while another window starts it, 0 = there is nothing to go on with."""
    try:
        with open(os.path.join(qdir, "status.json"), encoding="utf-8") as fh:
            st = json.load(fh)
    except (OSError, ValueError):
        return 0
    if not st.get("running") or not st.get("server") or st.get("host") != host or not is_set_up() or not _online() \
            or not os.path.exists(os.path.join(qdir, "server_run.json")):
        return 0
    pid = int(st.get("pid") or 0)
    if alive(pid):                                # another window did
        return pid
    lock = os.path.join(qdir, "picked_up")
    try:
        old = time.time() - os.path.getmtime(lock)
        if old < PICK_UP_S:
            return -1
        if old < 10 * PICK_UP_S:                  # it was, and ended again at once: never round and round
            return 0
        os.remove(lock)
    except FileNotFoundError:
        pass
    except OSError:
        return 0
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        return -1
    except OSError:
        return 0
    return spawn(qdir).pid

# ---------------------------------------------------------------------------------------------------------------------
# the files outside a project
# ---------------------------------------------------------------------------------------------------------------------


def _groups(owner, depth=0):
    """``owner`` and every property group below it (its lists, lists in lists)."""
    yield owner
    if depth > 6:
        return
    for p in owner.bl_rna.properties:
        if p.identifier == "rna_type":
            continue
        if p.type == "COLLECTION":
            for it in getattr(owner, p.identifier):
                if isinstance(it, bpy.types.PropertyGroup):
                    yield from _groups(it, depth + 1)
        elif p.type == "POINTER":
            it = getattr(owner, p.identifier)
            if isinstance(it, bpy.types.PropertyGroup):
                yield from _groups(it, depth + 1)


NOT_READ = {"step_file", "source", "last_bake"}   # the model's own files: a render never opens them


def _walk(visit) -> None:
    """``visit(path, owner)`` for every file a render can read; what it returns (not None) takes the path's place – as a
    plain property, so nothing is worked out again."""
    bpy.data.file_path_foreach(lambda owner, path, _meta: visit(path, owner) if path else None,
                               flags={"SKIP_PACKED", "SKIP_WEAK_REFERENCES"})
    from . import gcode, liquid

    def put(group, key):
        val = group.get(key)
        new = visit(val, None) if isinstance(val, str) and val else None
        if new is not None:
            group[key] = new
    for sc in bpy.data.scenes:
        if sc.library is not None or not hasattr(sc, "fresing"):
            continue
        for g in _groups(sc.fresing):
            for p in g.bl_rna.properties:
                if p.type != "STRING" or p.subtype != "FILE_PATH" or p.identifier in NOT_READ:
                    continue
                val = getattr(g, p.identifier)
                new = visit(val, None) if val else None
                if new is not None:
                    g[p.identifier] = new
            for key in (gcode.PROGRAM_ABS, gcode.TABLE_ABS):
                put(g, key)
        for shot in sc.fresing.shots:             # a saved scene keeps its 360° photo in its settings' text
            try:
                data = json.loads(shot.world or "{}")
            except ValueError:
                continue
            new = {k: visit(data[k], None) for k in ("hdri_path", "light_hdri_path") if data.get(k)}
            new = {k: v for k, v in new.items() if v is not None}
            if new:
                shot["world"] = json.dumps({**data, **new})
        put(sc, liquid.CACHE_PROP)


def _many(owner) -> bool:
    """A datablock that reads a row of files where its path names one."""
    return getattr(owner, "source", "") == "SEQUENCE" or bool(getattr(owner, "is_sequence", False))


def _files_of(full: str, owner) -> list[str]:
    """The files ``full`` stands for: itself, all numbered ones like it, all tiles, the liquid's second file."""
    name = os.path.basename(full)
    if tile := next((t for t in P.TILES if t in name), ""):
        a, b = name.split(tile, 1)
        num = r"\d{4}" if tile == "<UDIM>" else r"u\d+_v\d+"
        rule = re.compile(re.escape(a) + num + re.escape(b))
    elif _many(owner) and (m := re.fullmatch(r"(.*?)(\d+)(\D*)", name, re.S)):
        rule = re.compile(re.escape(m[1]) + r"\d+" + re.escape(m[3]))
    else:
        return [p for p in (full, full + ".beds.npz") if os.path.isfile(p)] if os.path.isfile(full) else []
    try:
        names = sorted(n for n in os.listdir(os.path.dirname(full)) if rule.fullmatch(n))
    except OSError:
        return []
    return [os.path.join(os.path.dirname(full), n) for n in names]


def outside(blend: str) -> dict:
    """The list that goes with the copy ``blend`` of the open project: {"home": the copy's folder, "files": [{"said": the
    path as the project says it, "full": the whole path, "files": […]}], "cache": [{"full", "to"}], "refuse": words}. A
    path whose file is not there is left out: the render says so itself, here as on the server."""
    rows, seen = [], set()

    def visit(path, owner):
        if path not in seen:
            seen.add(path)
            full = os.path.normpath(bpy.path.abspath(path))
            files = _files_of(full, owner)
            if files:
                rows.append({"said": path, "full": full, "files": files})
    _walk(visit)
    cache, refuse = [], ""
    if any(lib.users_id for lib in bpy.data.libraries):
        refuse = ("This project uses parts linked from another Blender file: the server cannot render it. Render it on "
                  "this PC")
    from . import sea_detail                      # the finer sea, worked out once on this PC
    for sc in bpy.data.scenes:
        use = sea_detail.in_use(sc) if sc.library is None and hasattr(sc, "fresing") else None
        if use:
            up = os.path.dirname(os.path.dirname(use[1]))
            cache += [{"full": f, "to": "sea/" + os.path.relpath(f, up).replace(os.sep, "/")}
                      for f in sorted(glob.glob(os.path.join(glob.escape(use[1]), "**"), recursive=True))
                      if os.path.isfile(f)]
    return {"home": os.path.dirname(os.path.abspath(blend)), "files": rows, "cache": cache, "refuse": refuse}


def write_outside(blend: str) -> None:
    """Beside the queue's copy, only when a server is set up."""
    if is_set_up():
        with open(blend + P.OUTSIDE, "w", encoding="utf-8") as fh:
            json.dump(outside(blend), fh, indent=1)

# ---------------------------------------------------------------------------------------------------------------------
# on the server (called by server/card.py)
# ---------------------------------------------------------------------------------------------------------------------


def use_folders(run: str, own: str) -> None:
    """This Blender keeps what it works out in ``own`` and reads the finer sea that was sent with the run."""
    from . import ops_import, sea_detail
    ops_import.use_cache_root(os.path.join(own, "cache"))
    sea_detail._CACHE_IN.append(os.path.join(run, "cache", "sea"))


def put_paths(rows: dict, run: str) -> None:
    """The open copy's outside files are the ones that were sent. A path that was not sent names nothing here – also when
    this machine happens to have such a file. ``queue.PATHS_BACK`` keeps how the project said it: the film's stamp is the
    same as on the PC."""
    from . import queue
    queue.PATHS_BACK.clear()
    changed = []
    inside = [os.path.realpath(p) + os.sep for p in (os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                     bpy.utils.resource_path("LOCAL"), run) if p]

    def visit(path, owner):
        to = rows["said"].get(path) or rows["full"].get(P.pc_path(path, rows["home"]))
        if to:
            new = os.path.join(run, *to.split("/"))
        else:
            full = os.path.realpath(bpy.path.abspath(path))
            if not os.path.exists(full) or any(full.startswith(d) for d in inside):
                return None
            new = os.path.join(run, "not sent", P.safe_name(path) or "file")
        queue.PATHS_BACK.setdefault(new, path)
        if owner is not None:
            changed.append(owner)
        return new
    _walk(visit)
    for owner in changed:                         # what read the old path when the project was opened reads the new one
        try:
            owner.filepath = owner.filepath
        except (AttributeError, TypeError):
            pass
    for tree in [*bpy.data.node_groups, *(sc.node_tree for sc in bpy.data.scenes if getattr(sc, "node_tree", None))]:
        for n in tree.nodes:                      # a project's own extra files would be written anywhere on the server
            if n.bl_idname == "CompositorNodeOutputFile":
                n.mute = True
