"""The render server, the app's side (task 0878a; the panel: ops_server.py, ui_server.py; hand-over note tasks/0878/SERVER-API.md).

Nothing here reaches the network and nothing of it runs until a server is set up (``save``): then each copy of a project
the queue makes gets a list of the files outside it beside it (``write_outside``: another project's copy cannot be asked
later), and while the server is switched on (``set_on``) the queue starts ``server/sender.py`` in place of
queue_runner.py. On the server ``put_paths`` points a copy's outside files at the ones that were sent."""

from __future__ import annotations

import contextlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time

import bpy

from ..server import parts as P

STATE = "fresing_server.json"                     # {"address", "key", "on", "forget"} in this user's settings folder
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
    if not P.is_key(key.strip()):
        raise ValueError(client.BAD_KEY)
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


def set_forget(on: bool) -> None:
    """The server deletes the project's files too as soon as everything is back (task 0878b)."""
    _write(dict(state(), forget=bool(on)))


def is_set_up() -> bool:
    st = state()
    return bool(st.get("address") and st.get("key"))


_HERE = [0]


@contextlib.contextmanager
def here():
    """Task 0878b, "Render it on this PC": a start in here stays on this PC, the setting stays as it is."""
    _HERE[0] += 1
    try:
        yield
    finally:
        _HERE[0] -= 1


def is_on() -> bool:
    return not _HERE[0] and is_set_up() and bool(state().get("on"))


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


def _pages(files, earlier):
    """Wrap long paths, keep the size beside the file and let even a long sequence fit a small window."""
    import textwrap
    pages, lines = [], []
    for group, items in (("Send", files), ("If needed", earlier)):
        for path, size in items.items():
            name = json.dumps(path, ensure_ascii=False)[1:-1].replace("\\\\", "\\")
            wrapped = textwrap.wrap(name, width=64, replace_whitespace=False, drop_whitespace=False)
            if lines and len(lines) + len(wrapped) > 12:
                pages.append(lines)
                lines = []
            for i, line in enumerate(wrapped):
                if len(lines) == 12:
                    pages.append(lines)
                    lines = []
                lines.append((group if not i else "", line, f"{size:,} bytes" if not i else ""))
    return pages + [lines]


_REVIEWS = {}  # Only the queue that opened the dialog may be approved. Never accept a path from an operator.


class FRESING_OT_server_files(bpy.types.Operator):
    """Check each file that can go to the server. Send starts the transfer. Cancel keeps the files here"""

    bl_idname = "fresing.server_files"
    bl_label = "Files for the render server"
    bl_options = {"INTERNAL"}
    fr_form = "popup"  # confirmation for one start
    fr_client_view = "only confirms the run already restricted by queue.own_only"

    ticket: bpy.props.StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    page: bpy.props.IntProperty(name="Page", min=1, default=1, options={"SKIP_SAVE"},
                                description="Show another page of the files and their sizes before sending")

    def invoke(self, context, event):
        if self.ticket not in _REVIEWS:
            return {"CANCELLED"}
        _, data = _REVIEWS[self.ticket]
        self._pages = _pages(data["files"], data["earlier"])
        return context.window_manager.invoke_props_dialog(self, width=790, confirm_text="Send")

    def check(self, context):
        self.page = min(self.page, len(self._pages))
        return True

    def draw(self, context):
        _, data = _REVIEWS[self.ticket]
        layout = self.layout
        layout.label(text=f"Send to {data['address']}   ·   Up to {data['bytes']:,} bytes", icon="FILE_TICK")
        layout.label(text="Project copies include saved settings, local paths and packed files.")
        if data["earlier"]:
            layout.label(text="Earlier frames go only if the film matches and the server needs them.")
        if len(self._pages) > 1:
            layout.prop(self, "page", text=f"Page of {len(self._pages)}")
        box = layout.box()
        for group, line, size in self._pages[min(self.page, len(self._pages)) - 1]:
            row = box.split(factor=0.13)
            row.label(text=group)
            rest = row.split(factor=0.78)
            rest.label(text=line, translate=False)
            rest.label(text=size)

    def _answer(self, ok):
        from ..server import sender
        item = _REVIEWS.pop(self.ticket, None)
        if item:
            if not sender.write_json(item[0] + ".answer", ok):
                # If the disk is full, removing the request also cancels the wait.
                with contextlib.suppress(OSError):
                    os.remove(item[0])
                self.report({"ERROR"}, "Could not save your answer. Stop the queue and check the disk space")

    def cancel(self, context):
        self._answer(False)

    def execute(self, context):
        if not hasattr(self, "_pages") or self.ticket not in _REVIEWS:
            return {"CANCELLED"}
        self._answer(True)
        return {"FINISHED"}


CLASSES = (FRESING_OT_server_files,)


def command(qdir: str) -> list[str]:
    cmd = [*_program(), qdir, state_path()]
    if bpy.app.background:
        return cmd
    from ..server import sender
    ticket = os.urandom(16).hex()
    path = os.path.join(qdir, ticket + ".review")
    window = bpy.context.window
    start = time.monotonic()

    def show():
        data = sender.read_json(path, None)
        if data is None:
            status = sender.read_json(os.path.join(qdir, "status.json"), {})
            if sender.read_json(os.path.join(qdir, sender.RUN), {}).get("started"):
                return None
            if time.monotonic() - start < 10:  # an interrupted upload may still show the previous sender's PID
                return 0.25
            if not status or status.get("running") is False:
                return None
            if status.get("pid") and not sender.alive(status["pid"]):
                return None
            return 0.25
        _REVIEWS[ticket] = path, data
        try:
            windows = list(bpy.context.window_manager.windows)
            if windows:
                with bpy.context.temp_override(window=window if window in windows else windows[0]):
                    if "RUNNING_MODAL" in bpy.ops.fresing.server_files("INVOKE_DEFAULT", ticket=ticket):
                        return None
        except (RuntimeError, ReferenceError):
            pass
        _REVIEWS.pop(ticket, None)
        sender.write_json(path + ".answer", False)

    bpy.app.timers.register(show, first_interval=0.25, persistent=True)
    return [*cmd, str(os.getpid()), ticket]


def queue_keys(ending: bool = False) -> dict:
    """What a run's queue.json says when it goes to the server, {} = this PC renders. Raises with the reason when it may
    not go there; ``ending`` (the app closes, nobody can answer): this PC renders then."""
    if ending or not is_on():  # a new start at exit has no window to check the files
        return {}
    if not _online():
        raise RuntimeError(OFFLINE)
    return {"server": True, "app": sys.modules[__package__.rpartition(".")[0]].__version__,
            "blender": bpy.app.version_string, **({"server_forget": True} if state().get("forget") else {})}


def goes_there(qdir: str) -> bool:
    """This run's queue.json says it goes to the server."""
    try:
        with open(os.path.join(qdir, "queue.json"), encoding="utf-8") as fh:
            return bool(json.load(fh).get("server"))
    except (OSError, ValueError, AttributeError):
        return False


def leave(qdir: str) -> None:
    """The sender of this run was ended at once (Stop now, the second time): the server is told to stop it – now when it
    answers, else at the next contact (task 0937: it rendered the job to its end)."""
    from ..server import sender
    if goes_there(qdir) and sender.leave(qdir, state_path()) and _online():
        try:
            _TELLS[:] = [p for p in _TELLS if p.poll() is None]
            _TELLS.append(subprocess.Popen([*_program(), "--hello", state_path()], stdin=subprocess.DEVNULL,
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
        except OSError:
            pass


_TELLS: list = []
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
    """On the server remap even inactive settings to prevent a path resolving to a local file.
    This broad walk must never be used to select uploads."""
    bpy.data.file_path_foreach(lambda owner, path, _meta: visit(path, owner) if path else None,
                               flags={"SKIP_PACKED", "SKIP_WEAK_REFERENCES"})
    from . import gcode, liquid, screens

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
    # A screen checks the path on its mesh or object before using the movie image.
    for item in _screens():
        if item.video is None:
            put(item, "video_beside")
    screens.relink()
    screens.check_videos()


def _screens():
    for blocks in (bpy.data.meshes, bpy.data.objects):
        for block in blocks:
            if block.is_property_set("fresing_screens"):
                yield from block.fresing_screens


def _many(owner) -> bool:
    """A datablock that reads a row of files where its path names one."""
    return getattr(owner, "source", "") == "SEQUENCE" or bool(getattr(owner, "is_sequence", False))


LONGER = {"GCODE", "DRIVE", "BED", "CABLE_LIFT", "SHIP", "TRAIN", "RAIL_WORK", "TRUCK_CRANE"}  # steps that can run past the length the film says before its Build
FOR_EVER = 1_048_574                              # Blender's last frame


def _spans() -> list[tuple[int, int]]:
    """The frames this project can render, as (first, last) pieces: its films, and the frames its pictures are taken at. The
    end is open where only Build knows it (a program that takes longer, keys set by hand)."""
    from ..core import hand_keys
    from . import animation, queue
    out = []
    for sc in bpy.data.scenes:
        if sc.library is not None:
            continue
        here = sc.frame_current
        out.append((here, here))
        ends = [sc.frame_end]
        if hasattr(sc, "fresing"):
            anims = sc.fresing.animations
            ends += [animation.frame_of(a, animation.length_seconds(a)) for a in anims]
            if sc.get(animation.EDITS) or sc.get(hand_keys.KEY) or any(b.kind in LONGER for a in anims for b in a.blocks):
                ends.append(FOR_EVER)
            out += [(int(f), int(f)) for sh in sc.fresing.shots if (f := sh.get(queue.SHOT_FRAME)) is not None]
        if sc.render.frame_map_old != sc.render.frame_map_new:
            ends.append(FOR_EVER)
        out.append((min(1, sc.frame_start), max(ends)))
    last = max((math.ceil(act.frame_range[1]) for act in bpy.data.actions), default=1)     # (keys changed since the last Build)
    return [*out, (1, max(1, min(last, FOR_EVER)))]


def row_numbers(spans, start: int, length: int, offset: int, mode: str) -> set[int]:
    """The numbers of the pictures a row shows in the frames ``spans``, as Blender 5.2.3 counts them (tests render it).
    ``mode``: IMAGE (a picture stands still before and after; number 0 before the first), CLIP, EXTEND, REPEAT."""
    out: set[int] = set()
    if length <= 0:
        return {0} if mode == "IMAGE" else out
    for lo, hi in spans:
        a, b = lo - start + 1, hi - start + 1
        if mode == "REPEAT":
            out.update(range(1, length + 1) if b - a + 1 >= length else ((x - 1) % length + 1 for x in range(a, b + 1)))
        elif mode == "CLIP":
            out.update(range(max(1, a), min(length, b) + 1))
        else:
            least = 0 if mode == "IMAGE" else 1
            out.update(range(max(least, min(a, length)), max(least, min(b, length)) + 1))
    return {n + offset for n in out}


def _moves(*owners) -> bool:
    """Which picture of a row is shown is animated here (keys, a driver, the NLA editor)."""
    from . import queue
    for o in owners:
        ad = getattr(o, "animation_data", None)
        if ad is None:
            continue
        curves = [*ad.drivers, *(fc for bag in (queue._fcurves(ad.action) if ad.action else ()) for fc in bag)]
        if len(ad.nla_tracks) or any("frame" in fc.data_path.rsplit(".", 1)[-1] for fc in curves):
            return True
    return False


def _shown(im, spans, users=None) -> set[int] | None:
    """The numbers of a picture row that this project's renders show; None: not known, so all of them."""
    out: set[int] = set()
    if users is None:
        users = bpy.data.user_map(subset=[im]).get(im)
    if not users:
        return None                               # (kept without a use: nobody knows what for)
    for idb in users:
        if isinstance(idb, (bpy.types.Screen, bpy.types.WindowManager, bpy.types.WorkSpace, bpy.types.Camera)):
            continue                              # an open image editor, a camera's background: never rendered
        if isinstance(idb, bpy.types.Object) and idb.type == "EMPTY" and idb.data == im and not idb.modifiers:
            continue
        tree = idb if isinstance(idb, bpy.types.NodeTree) else getattr(idb, "node_tree", None)
        if isinstance(idb, bpy.types.Texture):
            found = [idb.image_user]
        elif tree is not None:
            nodes = [n for n in tree.nodes if getattr(n, "image", None) == im]
            found = [getattr(n, "image_user", None) or n for n in nodes]
            sockets = [k for n in tree.nodes for k in n.inputs if k.type == "IMAGE"]
            if any(k.default_value == im for k in sockets) or any(
                    getattr(it, "default_value", None) == im for it in tree.interface.items_tree):
                return None                       # Geometry Nodes work the picture's number out themselves
        else:
            return None
        if not found or _moves(idb, tree) or not all(hasattr(u, "frame_duration") for u in found):
            return None
        for u in found:
            out |= row_numbers(spans, u.frame_start, u.frame_duration, u.frame_offset,
                               "REPEAT" if u.use_cyclic else "IMAGE")
    return out


def _row_of(owner, first: int) -> set[int] | None:
    """The numbers of the files ``owner``'s row needs (``first``: the number its path names); None = all."""
    spans = _spans()
    if isinstance(owner, bpy.types.Image):
        return _shown(owner, spans)
    if _moves(owner):
        return None
    if isinstance(owner, bpy.types.MovieClip):
        return {first + f - owner.frame_start + owner.frame_offset for f in _each(spans)} if _closed(spans) else None
    wide = [(a - 1, b + 1) for a, b in spans]         # (motion blur looks at the frame beside it)
    if isinstance(owner, bpy.types.Volume):
        if owner.sequence_mode == "PING_PONG":
            return {n + owner.frame_offset for n in range(1, owner.frame_duration + 1)}
        return row_numbers(wide, owner.frame_start, owner.frame_duration, owner.frame_offset, owner.sequence_mode)
    if isinstance(owner, bpy.types.CacheFile):
        if owner.override_frame:
            return {int(owner.frame)}
        return set(_each(wide)) if _closed(spans) else None
    return None


def _closed(spans) -> bool:
    return all(b < FOR_EVER for _a, b in spans)


def _each(spans):
    return (f for a, b in spans for f in range(a, b + 1))


def _files_of(full: str, owner) -> list[str]:
    """The files ``full`` stands for: itself, the numbered ones like it that a render shows (task 0945; and the one the
    project names), all tiles, the liquid's second file."""
    name, want, width = os.path.basename(full), None, 0
    if tile := next((t for t in P.TILES if t in name), ""):
        a, b = name.split(tile, 1)
        num = r"\d{4}" if tile == "<UDIM>" else r"u\d+_v\d+"
        rule = re.compile(re.escape(a) + num + re.escape(b))
    elif _many(owner) and (m := re.fullmatch(r"(.*?)(\d+)(\D*)", os.path.splitext(name)[0], re.S)):
        rule = re.compile(re.escape(m[1]) + r"(\d+)" + re.escape(m[3] + os.path.splitext(name)[1]))
        width = len(m[2])
        want = _row_of(owner, int(m[2]))
    else:
        return [full] if os.path.isfile(full) else []
    try:
        names = sorted(n for n in os.listdir(os.path.dirname(full))
                       if (r := rule.fullmatch(n)) and (not width or r[1] == str(int(r[1])).zfill(width))
                       and (want is None or n == name or int(r[1]) in want))
    except OSError:
        return []
    return [os.path.join(os.path.dirname(full), n) for n in names]


FONT, KIT = "fresing:font:", "fresing:kit:"       # rows that are no path: a font datablock's file, a brand kit by its name


def _sea_bakes(scene, worlds):
    """Find each saved sea's own bake without applying the shot or changing the open scene."""
    from ..core import weather
    from . import animation, sea_detail, sea_settings

    bakes = {}
    if not worlds or not scene.fresing.sea.bake_project:
        return bakes
    for name, data in worlds.items():
        values = sea_settings.values(scene)
        if sea := data.get("sea"):
            values.update({k: v for k, v in {**data, **sea}.items() if k in values})
            values["seed"] = int(values["seed"])
            kind = sea.get("type", scene.fresing.sea.type)
            if kind not in sea_settings.T.TYPES or values["quality"] == "LOW":
                continue
            bow = (data.get("weather") or {}).get("bow", "AUTO")
            az = weather.bow_az(bow) if bow != "AUTO" else sea_settings._bow(scene)
            spec = sea_settings._spec(kind, tuple(sorted(values.items())), az)
        else:
            spec = sea_settings.spec(scene)
        rates = {"world:" + name: sea_detail.fps(scene)}
        rates.update({"build:" + a.name: animation.fps_of(a) for a in scene.fresing.animations if a.start_shot == name})
        for use, rate in rates.items():
            plan = sea_detail.D.plan(spec, values["quality"], rate, values["foam_fade"])
            if plan and sea_detail.is_ready(folder := sea_detail.folder(scene, plan), plan):
                bakes.setdefault(folder, (plan, []))[1].append(use)
    return bakes


def _inputs(scene, take):
    """Record the uses of each app file while the project is open. The actual jobs (including Render again)
    are known only later, in sender.for_jobs. Never treat a file picker, import or export setting as a render input."""
    from ..core import brand, surroundings
    from . import callouts, gcode, ground_cut, liquid, queue, video

    s = scene.fresing
    starts, frames, kits, seas = {}, {}, {}, {}
    stills, keep_cards, mp4 = {"": scene.frame_current}, [], []
    labels = callouts.any_labels(scene)
    if liquid.asked(scene):
        take(scene.get(liquid.CACHE_PROP), "*", beds=True)
    if ground_cut.wanted(scene) and ground_cut.settings(scene).brand:
        take(s.brand_font, "*")
    if s.still_logo in brand.CORNERS:
        take(s.brand_logo, "still")
    if s.still_logo in brand.CORNERS or labels:
        take(s.brand_font, "still")
    if s.wm_kind == "KIT_LOGO":
        take(s.brand_logo, "watermark")
    take(s.brand_font, "watermark")

    def world(name, data):
        use = "world:" + name
        bg = data.get("background", s.background)
        if bg == "HDRI":
            take(data.get("hdri_path", s.hdri_path), use)
        elif bg != "SKY" and bg not in surroundings.SKY_LIT and data.get("lighting", s.lighting) == "HDRI":
            take(data.get("light_hdri_path", s.light_hdri_path), use)
        if bg in surroundings.SEA_KINDS:
            seas[name] = data
            ship = data.get("ship") or {}
            if bg in ("DECK", "QUAY") and ship.get("logo", s.ship.logo):
                take(s.brand_logo, use)
        if bg == "SHOWROOM":
            kit = data.get("env_stand_kit", s.env_stand_kit).strip().lower()
            if kit:
                kits.setdefault(kit, []).append(use)
            else:
                take(s.brand_logo, use)
                take(s.brand_font, use)

    world("", {})
    for shot in s.shots:
        try:
            data = json.loads(shot.world or "{}")
        except ValueError:
            data = {}
        world(shot.name, data if isinstance(data, dict) else {})
        stills[shot.name] = int(shot.get(queue.SHOT_FRAME, scene.frame_current))
        if film := shot.get(queue.SHOT_FILM):
            frames[shot.name] = film
    if kits:
        for kit, folder, _badge in video.all_kits():
            uses = kits.pop(kit.name.strip().lower(), []) if folder else []
            if uses:
                path = brand.kit_files(folder, kit.name)[0]
                logo = brand.logo_path(folder, kit)
                for use in uses:
                    take(path, use, said=KIT + kit.name, extra=logo)
                    take(kit.font, use)

    for a in s.animations:
        starts[a.name] = a.start_shot if a.start_shot in stills else ""
        build = "build:" + a.name
        for b in a.blocks:
            if b.enabled and b.kind == "GCODE" and b.gcode_file:
                take(gcode.file_path(b.gcode_file, b.get(gcode.PROGRAM_ABS, "")), build, said=b.gcode_file)
                if s.cnc.tool_table:
                    take(gcode.file_path(s.cnc.tool_table, s.cnc.get(gcode.TABLE_ABS, "")), build, said=s.cnc.tool_table)
        if a.video != "MP4":
            continue
        mp4.append(a.name)
        finish, movie = "finish:" + a.name, "movie:" + a.name
        if a.get("fr_email"):
            keep_cards.append(a.name)
        # MP4 loads the font in build_sequence. A time test only finishes a picture with an overlay.
        overlay = labels or a.fin_logo in brand.CORNERS or (a.fin_lift and any(
            b.enabled and b.kind == "LEAD" for b in a.blocks))
        take(s.brand_font, finish if overlay else "encode:" + a.name)
        if a.fin_logo in brand.CORNERS:
            take(s.brand_logo, finish)
        if a.fin_title_on or a.fin_end_on:
            take(s.brand_logo, movie)
        if a.music_on:
            take(video.music_path(a), movie, said=a.music_file)
        for card in a.cards:
            if card.enabled and card.path and video.C.is_picture(card.path):
                take(card.path, movie)
    return {"starts": starts, "frames": frames, "baked": s.anim_baked,
            "stills": stills, "keep_cards": keep_cards, "mp4": mp4}, _sea_bakes(scene, seas)


def _in_scene(owner, scene, users, *, through_world=True):
    """Walk Blender's own references back to the rendering scene, ignoring editor-only uses."""
    seen, todo = set(), [owner]
    while todo:
        item = todo.pop()
        if item == scene:
            return True
        if not through_world and item == scene.world:
            continue
        if isinstance(owner, bpy.types.Image):
            if isinstance(item, bpy.types.Camera) or (isinstance(item, bpy.types.Object) and item.type == "EMPTY"
                                                      and item.data == owner and not item.modifiers):
                continue
        if item in seen or isinstance(item, (bpy.types.Screen, bpy.types.WindowManager, bpy.types.WorkSpace)):
            continue
        seen.add(item)
        todo.extend(users.get(item, ()))
    return False


def _python() -> bool:
    """The project runs Python while it renders and this user lets it (Auto Run): the server never does."""
    if not bpy.context.preferences.filepaths.use_scripts_auto_execute:
        return False
    if any(t.use_module for t in bpy.data.texts):
        return True

    def runs(idb):
        ad = getattr(idb, "animation_data", None)
        return ad is not None and any(d.driver.type == "SCRIPTED" and not d.driver.is_simple_expression for d in ad.drivers)
    for p in bpy.data.bl_rna.properties:
        if p.type == "COLLECTION":
            for idb in getattr(bpy.data, p.identifier):
                if runs(idb) or runs(getattr(idb, "node_tree", None)) or runs(getattr(idb, "shape_keys", None)):
                    return True
    return False


def outside(blend: str) -> dict:
    """The copy's local inventory. Only the rows needed by the selected jobs go on the wire (sender.for_jobs)."""
    from . import screens, sea_detail, surroundings
    scene = bpy.context.scene
    rows, folders, cache = {}, [], []

    def add(said, full, files, use):
        if not files:
            return
        row = rows.setdefault((said, full), {"said": said, "full": full, "files": set(), "uses": set()})
        row["files"].update(files)
        if use:
            row["uses"].add(use)

    def take(path, use, *, said=None, beds=False, extra=None):
        if not path:
            return
        full = os.path.normpath(bpy.path.abspath(path))
        files = _files_of(full, None)
        if beds:
            extra = full + ".beds.npz"
        if extra and os.path.isfile(extra):
            files.append(extra)
        add(said or path, full, files, use)

    inputs, bakes = _inputs(scene, take)
    users = None
    packed = {im[screens.CARRIER_TAG] for im in bpy.data.images if screens.CARRIER_TAG in im and im.packed_file}
    for item in _screens():
        if item.video_beside and item.video is None and not item.hidden and not item.lost:
            if users is None:
                users = bpy.data.user_map()
            if _in_scene(item.id_data, scene, users):
                take(item.video_beside, "*")

    def visit(owner, path, _meta):
        nonlocal users
        if not path or isinstance(owner, (bpy.types.Text, bpy.types.Library)):
            return
        full = os.path.normpath(bpy.path.abspath(path))
        if users is None:
            users = bpy.data.user_map()
        if isinstance(owner, bpy.types.Image) and owner.get(screens.MOVIE_TAG) in packed:
            return  # the movie is regenerated from the packed carrier
        live = _in_scene(owner, scene, users)
        if live and isinstance(owner, bpy.types.Image) and not _in_scene(owner, scene, users, through_world=False):
            # The current sky is rebuilt from the selected shot. A shared texture still counts on its own.
            if any(row["full"] == full and "world:" in row["uses"] for row in rows.values()):
                return
        if not live and not (_many(owner) or any(t in path for t in P.TILES) or owner.use_fake_user):
            return
        if isinstance(owner, bpy.types.Object) and os.path.isdir(full):
            if live:
                folders.append(owner.name)
            return
        files = _files_of(full, owner)
        if isinstance(owner, bpy.types.Image) and owner.get(surroundings.TAG) == "sea_fine":
            # Nodes of an already built sea can still point to the tile sequence.
            if live and (bake := bakes.get(os.path.dirname(full))):
                for use in bake[1]:
                    add(path, full, files, use)
            return
        add(path, full, files, "*" if live else "")
        if (live and len(files) > 1 and isinstance(owner, bpy.types.Image) and _many(owner)
                and scene.render.frame_map_old == scene.render.frame_map_new):
            # A film's stamp reads the full project range. A still only needs its own frame and the named file.
            by_number = {int(re.findall(r"\d+", os.path.splitext(os.path.basename(f))[0])[-1]): f for f in files}
            row = rows[path, full]
            named = full in files
            if row.get("stills", {}) is not None:
                per_frame = row.setdefault("stills", {})
                for frame in set(inputs["stills"].values()):
                    numbers = _shown(owner, [(frame, frame)], users.get(owner))
                    if numbers is None:
                        row["stills"] = None  # an unknown use wins, also when several images share this row
                        break
                    picked = per_frame.setdefault(str(frame), set())
                    if named:
                        picked.add(full)
                    picked.update(by_number[n] for n in numbers if n in by_number)
        if isinstance(owner, bpy.types.VectorFont) and path != "<builtin>":
            add(FONT + owner.name, full, files, "*" if live else "")

    bpy.data.file_path_foreach(visit, flags={"SKIP_PACKED", "SKIP_WEAK_REFERENCES"})
    refuse = ""
    if any(lib.users_id for lib in bpy.data.libraries):
        refuse = ("This project uses parts linked from another Blender file: the server cannot render it. Render it on "
                  "this PC")
    elif folders:
        refuse = (f"'{folders[0]}' in this project reads a folder with a simulation worked out before (sea, liquid, smoke), "
                  "which is not sent to the server. Render it on this PC")
    elif _python():
        refuse = ("This project runs Python of its own while it renders (Auto Run Python Scripts is on), and the server never "
                  "does: the pictures could look different. Render it on this PC")
    for folder, (plan, uses) in bakes.items():
        names = [sea_detail.D.INFO] + [sea_detail.D.FILE.format(tile=i, frame=f)
                                       for i in range(2) for f in range(1, plan.frames + 1)]
        up = os.path.dirname(os.path.dirname(folder))
        for name in names:
            path = os.path.join(folder, name)
            if os.path.isfile(path):
                cache.append({"full": path, "uses": uses, "to": "sea/" + os.path.relpath(path, up).replace(os.sep, "/")})
    for row in rows.values():
        row.update(files=sorted(row["files"]), uses=sorted(row["uses"]))
        if per_frame := row.pop("stills", None):
            row["stills"] = {k: sorted(fs) for k, fs in per_frame.items() if fs}
    return {"home": os.path.dirname(os.path.abspath(blend)), "files": list(rows.values()), "cache": cache,
            "refuse": refuse, "inputs": inputs}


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


def _put_kits(rows: dict, run: str) -> None:
    """The brand kits that were sent are this Blender's Brand kits folder, each with its logo and font."""
    from ..core import brand
    from . import video
    kits = {said[len(KIT):]: to for said, to in rows["said"].items() if said.startswith(KIT)}
    os.environ[video.ENV_FOLDER] = folder = tempfile.mkdtemp(prefix="kits_")      # (never this machine's own ones)
    for name, to in kits.items():
        sent = os.path.dirname(os.path.join(run, *to.split("/")))
        with open(os.path.join(run, *to.split("/")), encoding="utf-8") as fh:
            kit = brand.BrandKit.from_dict(json.load(fh))
        font = rows["said"].get(kit.font) if kit.font else None
        if font:
            kit.font = os.path.join(run, *font.split("/"))
        logo = os.path.join(sent, P.safe_name(kit.logo)) if kit.logo else ""
        brand.save_kit(folder, kit, logo if os.path.isfile(logo) else "")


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
        # (Blender wrote a datablock's "//…" anew for the copy: what it says now is read from the copy's folder; the app's
        # own settings say what they said in the project)
        full_to = rows["full"].get(P.pc_path(path, rows["home"]))
        to = full_to if owner is not None else rows["said"].get(path) or full_to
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
    for said, to in rows["said"].items():
        font = bpy.data.fonts.get(said[len(FONT):]) if said.startswith(FONT) else None
        if font is not None:                      # (Blender took its built-in letters already: loaded anew)
            font.user_remap(bpy.data.fonts.load(os.path.join(run, *to.split("/")), check_existing=False))
    _put_kits(rows, run)
    for owner in changed:                         # what read the old path when the project was opened reads the new one
        try:
            owner.filepath = owner.filepath
        except (AttributeError, TypeError):
            pass
    for tree in [*bpy.data.node_groups, *(sc.node_tree for sc in bpy.data.scenes if getattr(sc, "node_tree", None))]:
        for n in tree.nodes:                      # a project's own extra files would be written anywhere on the server
            if n.bl_idname == "CompositorNodeOutputFile":
                n.mute = True
