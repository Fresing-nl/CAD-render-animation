"""Clashes are seen before the render (task 0852h): Render animation, Ctrl+F12, Start queue, Start now and Start later
check a film for clashes by themselves when it was not checked since its last change.

``before(op, context, films, props)`` stands at the top of such a button's ``invoke``: True = go on; False = a check or
a question started and the operator ends (CANCELLED). The same operator is called again (``film_ok=True``) when no film
clashes, or when the user says Render anyway / Render without the check. A check is ``clash.Check`` a little at a time in a
modal operator, so the app stays usable. A check longer than about a minute (``core.film_check.LONG``) can go on
beside the render: then the render starts and the result is told when it is there.

* **Which films** (``matters``): one with a step that moves parts, or with keys of the user's own on a joint. Never
  the Turntable, a Time test or a Quick look, a job of another project, or anything in the Client view.
* **The film as it is now:** a film that is not built, or whose settings are not those of its last check (``steps_key``),
  is built first – the renderer builds it anew too. When another film (or none)
  was built before, that one is put back when the render starts. A Build that would move the user's own keys is
  never made here: that film renders unchecked and a line says so.
* **What was found** stays on the animation (``RECORD``, JSON): ``steps_key``, the fingerprint ``key_of`` of the built
  keys, the parts and the check's settings, the clashes, and whether the user said Render anyway. It holds until one changes.
* **A check that cannot run never stops a render.**

Only a click checks: scripts, background runs and simulated clicks start at once (``FRESING_FILM_CHECK_TEST=1`` lets a
test check; ``FRESING_NO_FILM_CHECK=1`` switches it off)."""

from __future__ import annotations

import hashlib
import json
import os
import time

import bpy
from bpy.app.handlers import persistent

from ..core import clash as clash_core
from ..core import film_check as F
from . import animation, clash

ENV_TEST = "FRESING_FILM_CHECK_TEST"
ENV_OFF = "FRESING_NO_FILM_CHECK"
RECORD = "fr_film_check"              # on an animation: {"key", "n", "worst", "a", "b", "ok"} as JSON
TICK = 0.12                           # s of checking between two redraws
RUN: dict = {"job": None}             # the check or question of this session (one at a time)
_NOTES: dict = {}                     # (scene, film) -> clashes of a film just checked, for the queue's line


class NotChecked(RuntimeError):
    """This film cannot be checked: the reason in words. It renders all the same."""


class Job:
    def __init__(self, scene, films: list, idname: str, props: dict):
        self.scene_name = scene.name
        self.films = films                                  # [(animation name, (first, last))]
        self.at = 0
        self.idname, self.props = idname, props
        self.before = scene.fresing.anim_baked if clash.is_built(scene) else ""
        self.phase = "CHECK"                                # CHECK | ASK
        self.building = False
        self.progress, self.left = 0.0, None
        self.long = False                                   # expected to take more than about a minute
        self.started = False                                # the render went on; the check runs beside it
        self.asked: dict = {}                               # ASK: the record shown
        self.result: dict | None = None                     # the check of the film at ``at`` that just ended
        self.notes: list = []                               # films that could not be checked, in words
        self.gen = None

    @property
    def film(self) -> tuple:
        return self.films[self.at]


def active() -> bool:
    if os.environ.get(ENV_OFF):
        return False
    if os.environ.get(ENV_TEST):
        return True
    return not bpy.app.background and not getattr(bpy.app, "use_event_simulate", False)


def job_of(scene) -> Job | None:
    job = RUN["job"]
    return job if job is not None and scene is not None and job.scene_name == scene.name else None


# ---------------------------------------------------------------------------
# which films, and what is known of them
# ---------------------------------------------------------------------------

def matters(scene, a) -> bool:
    """A film in which parts move."""
    from . import steps, turntable
    if a is None or a.get(turntable.TAG):
        return False
    moving = steps.ids(motion=True)
    if any(b.enabled and b.kind in moving for b in a.blocks):
        return True
    if scene.fresing.anim_baked != a.name:
        return False
    for j in scene.fresing.joints:                          # only keys of the user's own (I over a joint's value)
        ad = j.motion.animation_data if j.motion is not None else None
        if ad is not None and ad.action is not None and ad.action.get(animation.TAG):
            return True
    return False


def is_current(scene, name: str) -> bool:
    """The film is built and no step got another time since."""
    return clash.is_built(scene) and scene.fresing.anim_baked == name and not animation.is_stale(scene)


# what a Build reads: a change of a step's angle, a pose or a cable's speed takes no built animation off and marks nothing
# (``animation.is_stale`` knows only times and motion), so the settings themselves are compared
READ_BY_BUILD = ("joints", "cylinders", "mechanisms", "loops", "lead_motions", "drives", "exploded_views", "waycovers",
                 "milling", "cnc", "vessel", "vessel_work", "flex", "cables", "spools", "tracks", "vehicle_rigs",
                 "track_rides", "transporters", "floating")
NAMED_IN_STEPS = ("poses", "visibility_sets", "shots")     # big ones: only those a step or the film names
_NOT = {"rna_type", "position", "seq_preview", "value",        # shown or worked out while playing or building
        "along_info", "last", "FRCylinder.stroke", "FRDrive.home"}


def _plain(x, depth: int = 0):
    """A property group as plain data (names for objects; what is picked in a list or shown left out)."""
    if not isinstance(x, bpy.types.PropertyGroup):
        return getattr(x, "name", "") if x is not None else ""
    out = []
    for p in x.bl_rna.properties:
        n = p.identifier
        if n in _NOT or f"{type(x).__name__}.{n}" in _NOT or n.endswith("_index") or n.startswith("print_"):
            continue
        v = getattr(x, n)
        if p.type == "COLLECTION":
            v = [_plain(y, depth + 1) for y in v] if depth < 5 else len(v)
        elif p.type == "POINTER":
            v = _plain(v, depth + 1) if depth < 5 else ""
        elif p.type == "FLOAT":
            v = [round(y, 6) for y in v] if getattr(p, "is_array", False) and p.array_length else round(v, 6)
        elif getattr(p, "is_array", False) and p.array_length:
            v = list(v)
        out.append((n, v))
    return out


def steps_key(scene, a) -> str:
    """The film's steps and all a Build reads for them. Another one = the film is built again before it is judged (the
    built keys then say whether anything really changed)."""
    s = scene.fresing
    steps_text = repr([_plain(b) for b in a.blocks])
    out = [steps_text, a.fps, round(a.tail, 4), a.start_shot]
    for b in a.blocks:
        path = bpy.path.abspath(b.gcode_file) if b.gcode_file else ""
        if path and os.path.isfile(path):
            st = os.stat(path)
            out.append((path, st.st_size, int(st.st_mtime)))
    for n in READ_BY_BUILD:
        v = getattr(s, n)
        out.append((n, _plain(v) if isinstance(v, bpy.types.PropertyGroup) else [_plain(x) for x in v]))
    for n in NAMED_IN_STEPS:
        out.append((n, [_plain(x) for x in getattr(s, n) if x.name == a.start_shot or repr(x.name) in steps_text]))
    return hashlib.blake2b(repr(out).encode("utf-8", "replace"), digest_size=8).hexdigest()


def _driver_text(fc) -> str:
    d = fc.driver
    out = [fc.data_path, fc.array_index, d.type, d.expression if d.type == "SCRIPTED" else ""]
    out += [(v.name, [(t.id.name if t.id else "", t.data_path) for t in v.targets]) for v in d.variables]
    for m in fc.modifiers:
        for p in m.bl_rna.properties:
            if p.type in ("FLOAT", "INT", "BOOLEAN") and not p.is_readonly:
                v = getattr(m, p.identifier)
                out.append((p.identifier, [round(x, 6) for x in v] if getattr(p, "is_array", False) else round(v, 6)))
    out.append([(round(k.co[0], 5), round(k.co[1], 5)) for k in fc.keyframe_points])
    return repr(out)


def key_of(scene, piece=(0, 0)) -> str:
    """What a result belongs to: the built keys (``clash.build_signature``), the parts – where they stand, their shape,
    shown or not, what they hang on – and the check's own settings. The same at every frame of the film."""
    c = clash.settings(scene)
    h = hashlib.blake2b(digest_size=12)
    h.update(clash.build_signature(scene).encode())
    h.update(repr((round(c.depth, 6), bool(c.check_hoses), tuple(piece or (0, 0)))).encode())
    parts = clash.objects(scene)
    cut = clash.workpieces(scene)                           # milled: another mesh at every frame
    mine = {ob.name for ob in parts}
    seen: dict = {}
    for ob in parts:
        while ob is not None and ob.name not in seen:
            seen[ob.name] = ob
            ob = ob.parent
    for name in sorted(seen):
        ob = seen[name]
        built = bool(ob.get(animation.TAG))                 # its keys are in the signature already
        ad = ob.animation_data
        drivers = list(ad.drivers) if ad is not None else []
        out = [name, ob.parent.name if ob.parent is not None else ""]
        if name in mine and name not in cut:
            out += [ob.data.name, len(ob.data.vertices)]
        if not built:
            out.append(ob.hide_render)
            if not drivers:
                out.append([round(x, 5) + 0.0 for row in ob.matrix_basis for x in row])
        out += [(k.type, getattr(getattr(k, "target", None), "name", "")) for k in ob.constraints]
        h.update(repr(out).encode())
        for fc in drivers:
            h.update(_driver_text(fc).encode())
    return h.hexdigest()


def _kept(a) -> dict:
    try:
        rec = json.loads(a.get(RECORD) or "{}")
        return rec if isinstance(rec, dict) else {}
    except ValueError:
        return {}


def record_of(scene, name: str, piece=(0, 0), fresh: bool = False) -> dict | None:
    """What is known of the film as its steps are now (None: not built, or changed since its check). ``fresh``: it was
    built just now, so its built keys alone decide."""
    a = scene.fresing.animations.get(name)
    if a is None or not a.get(RECORD) or not is_current(scene, name):
        return None
    rec = _kept(a)
    if not fresh and rec.get("steps") != steps_key(scene, a):
        return None
    return rec if rec.get("key") == key_of(scene, piece) else None


def _usable(scene, rec: dict | None, piece) -> bool:
    """A known result that needs no new check: none, accepted, or its list is still there for Look."""
    return rec is not None and (not rec["n"] or rec["ok"] or
                                (clash.state(scene)["checked"] and bool(_rows(scene, piece))))


def _rows(scene, piece) -> list:
    """(index, row) of the clashes in the film's piece, the deepest first."""
    rows = [(i, r) for i, r in enumerate(clash.settings(scene).rows)
            if r.kind == "CLASH" and F.in_piece(r.frame_from, r.frame_to, piece)]
    return sorted(rows, key=lambda x: -x[1].depth)


def note_check(scene, piece=None, fresh: bool = False) -> dict | None:
    """Keep the result of the check that just ended with its film. ``fresh``: the film was built for this check; after
    Check for clashes nobody knows whether a step changed since the Build, so the next click builds it once more."""
    name = scene.fresing.anim_baked
    a = scene.fresing.animations.get(name)
    if a is None or not clash.state(scene)["checked"]:
        return None
    if piece is None:
        from . import queue
        piece = queue.piece_of(a)
    rows = _rows(scene, piece)
    whole = not (piece and piece[0])
    rec = {"key": key_of(scene, piece), "n": int(clash.settings(scene).clashes) if whole else len(rows), "ok": False}
    if rows:
        r = rows[0][1]
        la, lb = (r.label_b, r.label_a) if r.part_a in clash.workpieces(scene) else (r.label_a, r.label_b)
        rec.update(worst=round(r.depth, 6), a=la, b=lb)
    old = _kept(a)
    rec["ok"] = bool(old.get("key") == rec["key"] and old.get("ok"))          # checked again, nothing changed
    if fresh:
        rec["steps"] = steps_key(scene, a)
    a[RECORD] = json.dumps(rec)
    return rec


def note(scene, a) -> str:
    """The one line when a film goes into the queue ('' = nothing to say)."""
    if not matters(scene, a):
        return ""
    n = _NOTES.pop((scene.name, a.name), None)
    return clash.queue_note(scene, a.name) if n is None else clash_core.queue_note(a.name, True, n)


# ---------------------------------------------------------------------------
# before a render starts
# ---------------------------------------------------------------------------

def queued(scene) -> list:
    """The films Start queue renders that belong to this project."""
    from . import queue
    return [(j.animation, (j.piece_first, j.piece_last) if j.piece_first else (0, 0)) for j in queue.pending(scene)
            if j.kind == "ANIMATION" and queue.is_own(scene, j)]


def before(op, context, films: list, props: dict | None = None) -> bool:
    """See the top of this file."""
    if getattr(op, "film_ok", False) or not active():
        return True
    from . import queue
    scene = context.scene
    if queue.client_view(scene):
        return True
    job = RUN["job"]
    if job is not None and job.started and job.phase == "CHECK":
        return True                                         # a check goes on beside a render that started
    if job is not None and job.phase == "CHECK":
        op.report({"INFO"}, "The clash check before the render is running already")
        return False
    if job is not None:                                     # an old question nobody answered: this click asks anew
        _end(job)
    films = [f for f in dict.fromkeys(films) if matters(scene, scene.fresing.animations.get(f[0]))]
    if not films or queue.busy_job(scene):                  # (a busy project: the start itself says so)
        return True
    known = [record_of(scene, *f) for f in films]
    if all(r is not None and (not r["n"] or r["ok"]) for r in known):
        for f, r in zip(films, known):
            _NOTES[(scene.name, f[0])] = r["n"]
        return True
    RUN["job"] = Job(scene, films, op.bl_idname, dict(props or {}))
    _next(context, RUN["job"])
    return False


def _next(context, job: Job) -> None:
    """The next film that needs something: a check, a question; none left: the render."""
    scene = context.scene
    while job.at < len(job.films):
        name, piece = job.film
        rec = job.result
        if rec is None:
            rec = record_of(scene, name, piece)
            if not _usable(scene, rec, piece):              # (its list is gone: check again, so Look has its rows)
                rec = None
        job.result = None
        if rec is None:
            job.phase, job.progress, job.left = "CHECK", 0.0, None
            bpy.ops.fresing.film_check("INVOKE_DEFAULT")
            return
        if rec["n"] and not rec["ok"]:
            _ask(context, job, rec)
            return
        _NOTES[(scene.name, name)] = rec["n"]
        job.at += 1
    _end(job)
    if job.started:
        _say(scene, "The clash check beside the render is done" + ("" if job.notes else ": no new clashes"))
    else:
        _go(job)


def _say(scene, text: str) -> None:
    scene.fresing.last_message = text
    redraw()


def _go(job: Job) -> None:
    """The button's own work, without checking again."""
    cat, name = job.idname.split("_OT_", 1) if "_OT_" in job.idname else job.idname.split(".", 1)
    fn = getattr(getattr(bpy.ops, cat.lower()), name)
    props = dict(job.props, film_ok=True)
    if bpy.app.background:
        fn("EXEC_DEFAULT", **props)
    else:
        fn("INVOKE_DEFAULT", True, **props)


def _halt(job: Job) -> None:
    """Stop the check that is going (its helpers too)."""
    gen, job.gen = job.gen, None
    if gen is not None:
        gen.close()
    scene = bpy.data.scenes.get(job.scene_name)
    if scene is not None:
        rt = clash.runtime(scene)
        if rt.get("film"):
            for k in ("film", "beside", "progress", "cancel"):
                rt.pop(k, None)
            rt["running"] = False


def _end(job: Job) -> None:
    _halt(job)
    if RUN["job"] is job:
        RUN["job"] = None
    redraw()


def _put_back(scene, job: Job) -> bool:
    """The film that was built before the check (or none) stands again. True when something changed."""
    now = scene.fresing.anim_baked if clash.is_built(scene) else ""
    if now == job.before:
        return False
    a = scene.fresing.animations.get(job.before) if job.before else None
    if a is not None:
        animation.bake(scene, a)
    else:
        animation.clear_keys(scene)
    return True


def _ask(context, job: Job, rec: dict) -> None:
    job.phase, job.asked = "ASK", rec
    text = question(job)
    _say(context.scene, text)

    def draw(menu, _context):
        layout = menu.layout
        layout.operator_context = "EXEC_DEFAULT"
        layout.operator("fresing.film_check_look", icon="ZOOM_SELECTED")
        layout.operator("fresing.film_check_anyway", text=anyway_text(job), icon="PLAY")
        if not job.started:
            layout.separator()
            layout.operator("fresing.film_check_cancel", icon="CANCEL")

    if not bpy.app.background:
        context.window_manager.popup_menu(draw, title=text, icon="ERROR")


def question(job: Job) -> str:
    r = job.asked
    return F.question(r["n"], r.get("worst", 0.0), r.get("a", "?"), r.get("b", "?"),
                      job.film[0] if len(job.films) > 1 or job.started else "")


def anyway_text(job: Job) -> str:
    return "Let it render" if job.started else "Render anyway"


def redraw() -> None:
    from . import queue
    queue.redraw()


# ---------------------------------------------------------------------------
# the check, a little at a time
# ---------------------------------------------------------------------------

def work(scene, job: Job):
    """Check the film at ``job.at``: yields the share done; its record is ``job.result`` at the end."""
    name, piece = job.film
    a = scene.fresing.animations.get(name)
    if a is None:
        raise NotChecked("it is not in the project any more")
    rec = _kept(a)
    if not (is_current(scene, name) and rec.get("steps") == steps_key(scene, a)):     # as its steps are now
        if animation.hand_moves(scene, a):
            raise NotChecked("a Build would move your own keys – Build & play it yourself first")
        job.building = True
        yield 0.0                                           # (drawn once: the Build itself stops the app for a moment)
        yield 0.0
        try:
            animation.bake(scene, a)
        finally:
            job.building = False
        rec = record_of(scene, name, piece, fresh=True)     # nothing really changed since its check
        if _usable(scene, rec, piece):
            rec["steps"] = steps_key(scene, a)
            a[RECORD] = json.dumps(rec)
            job.result = rec
            return
        yield 0.0
    run = clash.Check(scene)
    t0 = time.time()
    for p in run.steps():
        total = F.total_time(time.time() - t0, p)
        if total is not None:
            job.left = max(0.0, total - (time.time() - t0))
            job.long = job.long or total > F.LONG
        yield p
    if not clash.save(scene, run):
        raise NotChecked("it was built again while the check ran")
    job.result = note_check(scene, piece, fresh=True)
    if job.result is None:
        raise NotChecked("its result could not be kept")


class FRESING_OT_film_check(bpy.types.Operator):
    """Checks the film for clashes before it renders, with progress; the render starts by itself when there are none"""

    bl_idname = "fresing.film_check"
    bl_label = "Clash check before the render"
    bl_options = {"UNDO", "INTERNAL"}

    _timer = None
    _job = None

    def execute(self, context):
        """All at once (tests, a background run)."""
        job = job_of(context.scene)
        if job is None:
            return {"CANCELLED"}
        job.gen = work(context.scene, job)
        try:
            for job.progress in job.gen:
                pass
        except Exception as exc:  # noqa: BLE001 - a check that cannot run never stops a render
            self._could_not(context.scene, job, exc)
        self._done(context, job)
        return {"FINISHED"}

    def invoke(self, context, event):
        job = job_of(context.scene)
        if job is None:
            return {"CANCELLED"}
        if bpy.app.background:
            return self.execute(context)
        self._job = job
        job.gen = work(context.scene, job)
        clash.runtime(context.scene).update(running=True, cancel=False, progress=0.0, film=True, beside=job.started)
        self._timer = context.window_manager.event_timer_add(0.01, window=context.window)
        context.window_manager.modal_handler_add(self)
        redraw()
        return {"RUNNING_MODAL"}

    def _stop_timer(self, context) -> None:
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None

    def _could_not(self, scene, job: Job, exc: Exception) -> None:
        """This film goes on unchecked, and a line says why."""
        name = job.film[0]
        job.result = None
        job.at += 1
        if isinstance(exc, clash.ClashError):               # fewer than two parts: nothing to check
            _NOTES[(scene.name, name)] = 0
            return
        text = f"'{name}' was not checked for clashes: {exc}"
        job.notes.append(text)
        scene.fresing.last_message = text
        self.report({"WARNING"}, text)

    def _done(self, context, job: Job) -> None:
        """The film's check ended: what was built before stands again when nothing is left to ask, then the next."""
        scene = context.scene
        _halt(job)
        rec = job.result
        clear = rec is None or not rec["n"] or rec["ok"]
        last = job.at + (1 if rec is not None else 0) >= len(job.films)
        if clear and last:
            _put_back(scene, job)
        if bpy.app.background:
            _next(context, job)
            return
        win = context.window

        def go_on():                                        # after this operator's own undo step
            if RUN["job"] is not job:
                return None
            w = win if any(x == win for x in bpy.context.window_manager.windows) else \
                bpy.context.window_manager.windows[0]
            with bpy.context.temp_override(window=w):
                _next(bpy.context, job)
            return None
        bpy.app.timers.register(go_on, first_interval=0.01)

    def modal(self, context, event):
        from . import longjob
        job = self._job
        if RUN["job"] is not job or job.gen is None:        # answered, cancelled, or another project was opened
            self._stop_timer(context)
            return {"CANCELLED"}
        if longjob.swallow_undo(self, context, event, "clash check", esc=not job.started):
            return {"RUNNING_MODAL"}
        if clash.runtime(context.scene).get("cancel") or (event.type == "ESC" and event.value == "PRESS"
                                                          and not job.started):
            self._stop_timer(context)
            cancel(context.scene, job)
            self.report({"INFO"}, context.scene.fresing.last_message)
            return {"FINISHED"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        t0 = time.perf_counter()
        try:
            while time.perf_counter() - t0 < TICK:
                job.progress = next(job.gen)
                if job.building:
                    break
        except StopIteration:
            self._stop_timer(context)
            self._done(context, job)
            return {"FINISHED"}
        except Exception as exc:  # noqa: BLE001 - a check that cannot run never stops a render
            self._stop_timer(context)
            self._could_not(context.scene, job, exc)
            self._done(context, job)
            return {"FINISHED"}
        clash.runtime(context.scene)["progress"] = job.progress
        redraw()
        return {"RUNNING_MODAL"}


def cancel(scene, job: Job) -> None:
    started = job.started
    _end(job)
    _put_back(scene, job)
    _say(scene, "The clash check is stopped; the render goes on" if started else "Cancelled: nothing renders")


class _Answer:
    """A button of the check or of its question."""

    @classmethod
    def poll(cls, context):
        return job_of(context.scene) is not None


class FRESING_OT_film_check_skip(_Answer, bpy.types.Operator):
    """Starts the render now. A short check stops; one that takes longer than about a minute goes on beside the render
    and says what it found"""

    bl_idname = "fresing.film_check_skip"
    fr_try_gate = "starts a render"
    bl_label = F.SKIP
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        job = job_of(context.scene)
        if job is None or job.started or job.building:
            return {"CANCELLED"}
        if job.long and job.phase == "CHECK":
            job.started = True
            clash.runtime(context.scene)["beside"] = True
        else:
            _end(job)
            _put_back(context.scene, job)
        _go(job)
        redraw()
        return {"FINISHED"}


class FRESING_OT_film_check_look(_Answer, bpy.types.Operator):
    """Opens the list in 6 Animation > Clash check on the deepest clash: the time line goes to that moment, both parts are
    selected and drawn red. Nothing renders until you press the button again"""

    bl_idname = "fresing.film_check_look"
    bl_label = "Look"
    bl_options = {"UNDO", "INTERNAL"}

    @classmethod
    def description(cls, context, properties):
        job = job_of(context.scene)
        text = " ".join(cls.__doc__.split())
        return f"{question(job)}. {text}" if job is not None and job.phase == "ASK" else text

    def execute(self, context):
        from . import panels
        scene = context.scene
        job = job_of(scene)
        if job is None or job.phase != "ASK":
            return {"CANCELLED"}
        rows = _rows(scene, job.film[1])
        text = question(job)
        _end(job)
        if not rows:
            self.report({"WARNING"}, "The list was cleared: press Check for clashes")
            return {"CANCELLED"}
        clash.settings(scene).rows_index = rows[0][0]       # as a click on the row: the moment, both parts, red
        panels.open_to("FRESING_PT_clash")
        _say(scene, text)
        return {"FINISHED"}


class FRESING_OT_film_check_anyway(_Answer, bpy.types.Operator):
    """Renders the film with its clashes. It is not asked again until the film, a part or the clash depth changes"""

    bl_idname = "fresing.film_check_anyway"
    fr_try_gate = "starts a render"
    bl_label = "Render anyway"
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        scene = context.scene
        job = job_of(scene)
        if job is None or job.phase != "ASK":
            return {"CANCELLED"}
        a = scene.fresing.animations.get(job.film[0])
        if a is not None:
            a[RECORD] = json.dumps(dict(job.asked, ok=True))
        _NOTES[(scene.name, job.film[0])] = job.asked["n"]
        job.at += 1
        if job.at >= len(job.films):
            _put_back(scene, job)
        _next(context, job)
        return {"FINISHED"}


class FRESING_OT_film_check_cancel(_Answer, bpy.types.Operator):
    """Stops the clash check and starts no render"""

    bl_idname = "fresing.film_check_cancel"
    bl_label = "Cancel"
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        job = job_of(context.scene)
        if job is None:
            return {"CANCELLED"}
        cancel(context.scene, job)
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# in the panels
# ---------------------------------------------------------------------------

def draw_row(layout, context, height: float) -> bool:
    """In place of the button that starts the render, at the same height (the panel stays still): the progress and the
    choice, or the question. False = nothing going on, draw the button."""
    job = job_of(context.scene)
    if job is None or (job.started and job.phase == "CHECK"):
        return False
    row = layout.row(align=True)
    row.scale_y = height
    if job.phase == "CHECK":
        part = row.split(factor=0.2, align=True)
        part.progress(factor=job.progress, text="Build" if job.building else f"{job.progress * 100:.0f}%")
        sub = part.row(align=True)
        sub.operator("fresing.film_check_skip", text=F.BESIDE if job.long else F.SKIP)
        sub.operator("fresing.film_check_cancel", text="", icon="CANCEL")
        return True
    look = row.row(align=True)
    look.alert = True                                       # (the whole question: its tooltip, the line below, the status bar)
    look.operator("fresing.film_check_look", text=F.look(job.asked["n"]))
    row.operator("fresing.film_check_anyway", text=anyway_text(job))
    row.operator("fresing.film_check_cancel", text="", icon="CANCEL")
    return True


def line(scene) -> str:
    """The sentence on the row under the button that is always there ('' = nothing going on)."""
    job = job_of(scene)
    if job is None:
        return ""
    if job.phase == "ASK":
        return question(job)
    if job.started:
        return ""
    return F.line(job.progress, job.left, job.long, f"'{job.film[0]}'", job.building)


# ---------------------------------------------------------------------------
# another project, an undo from the menu: the check goes
# ---------------------------------------------------------------------------

@persistent
def _drop(*_args) -> None:
    job = RUN["job"]
    if job is None:
        return
    RUN["job"] = None
    try:
        _halt(job)
    except Exception:  # noqa: BLE001 - the scene it read is on its way out
        pass


@persistent
def _on_load(*_args) -> None:
    _drop()
    _NOTES.clear()


def _hooks() -> tuple:
    h = bpy.app.handlers
    return (h.undo_pre, _drop), (h.redo_pre, _drop), (h.load_pre, _on_load)


def register() -> None:
    for lst, fn in _hooks():
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    _drop()
    for lst, fn in _hooks():
        while fn in lst:
            lst.remove(fn)


CLASSES = (FRESING_OT_film_check, FRESING_OT_film_check_skip, FRESING_OT_film_check_look, FRESING_OT_film_check_anyway,
           FRESING_OT_film_check_cancel)
