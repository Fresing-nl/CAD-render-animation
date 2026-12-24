"""The review of the motions in the app (task 0779, study 0749 sections 4–6): what the list, the card and their buttons
work on. ``ui_review.py`` draws, ``ops_review.py`` has the buttons and keys; this module holds the state.

* **Nothing of a review is in the project.** Which card is open, the filter and what was typed live in ``S`` (this
  session); checked marks and check results are lines in the review folder beside the project (task 0776).
* **The list is worked out in a timer, never while drawing**: ``want()`` (the panel is drawn) and ``changed()`` (the
  depsgraph, an undo, a load) ask for it, ``_tick`` works once the project has been still for ``CALM`` seconds and only
  while the panel or a card is open. ``refresh`` = the motions in 0778's order, the first look at their settings, the
  marks, and what a full check said when the motion is still the one that was checked (its print).
* **A mark falls off by itself**: it is compared with the motion at every refresh; ``S["said"]`` names the one that has
  just fallen, its row and its card say why.
* **A test move changes nothing**: ``Move`` keeps where every free joint and slider stands and puts them back at the
  end, on Esc, before a save, before an undo and when the project is closed.
* **Client view**: the list, the card and the test move. No marks, no try, no check.
"""

from __future__ import annotations

import json
import math
import time

import bpy
from bpy.app.handlers import persistent

from ..core import review_bar as B
from ..core import review_checks as C
from ..core import review_try as RC

CALM = 0.35             # s the project must be still before the list is worked out again
SECONDS = 4.0           # a test move: there and back
LEAD_ROWS = 6           # rows of a lead motion whose values the card offers

S: dict = {}
COUNTS = {"refresh": 0, "card": 0}          # how often each was worked out (tests: nothing runs while nothing changes)


MOVED: set = set()                      # (kind, name) of the motions moved through in this session (the lesson's step)


def _clean() -> None:
    MOVED.clear()
    S.update(on=False, scene="", key="", rows=None, dirty=True, at=0.0, timer=False, said="", field="", typed=None,
             small=False, job=None, words="", deep={}, move=None, card=None, side="", hover="", refused="",
             points=[], busy=False, choices=[])


_clean()


# ------------------------------------------------------------------------------------------------ the list

def key_of(step: dict) -> str:
    return json.dumps([step["kind"], step["name"], step.get("anim", ""), step.get("index", -1)])


def locked(scene) -> bool:
    from . import workspaces
    try:
        return workspaces.locked(scene)
    except Exception:  # noqa: BLE001
        return False


def _store(scene):
    """(the review folder or None, why there is none in words) – never another project's (task 0835h)."""
    from ..core.review_store import Refused
    from . import review_things as R
    try:
        st = R.state(scene)
        S["choices"] = st["choices"]
        if st["kind"] not in ("own", "broken"):
            return None, st["says"]
        return R.store(scene, make=False), st["says"]
    except (Refused, OSError) as exc:
        return None, str(exc)


def _checks(scene, step, prints: str, windows=None) -> tuple:
    """(what the checks say, worst first; whether the motion was moved for it)."""
    from . import review_motions as RM
    try:
        quick = RM.checks(scene, step, deep=False, windows=windows)
    except Exception as exc:  # noqa: BLE001 – one motion that cannot be read never stops the list
        quick = [C.check("nothing_moves", C.LOOK, f"Could not be checked: {exc}")]
    full = S["deep"].get(key_of(step))
    good = full is not None and full[0] == prints
    out = list(quick)
    if good:
        said = {c["says"] for c in quick}
        ids = {c["id"] for c in quick}
        out += [c for c in full[1] if c["says"] not in said and (c["id"] not in ids or c["level"] != C.FINE)]
        if any(c["level"] != C.FINE for c in out):             # "fine" of a kind that also has a remark: left out
            bad = {c["id"] for c in out if c["level"] != C.FINE}
            out = [c for c in out if c["level"] != C.FINE or c["id"] not in bad]
    out.sort(key=lambda c: -C.LEVELS.index(c["level"]))
    return out, good


def _other_scene(ln_scene: str, scene) -> str:
    return ln_scene if ln_scene and ln_scene != scene.name and ln_scene in bpy.data.scenes else ""


def refresh(scene) -> list:
    """The whole list, worked out now. Changes nothing in the project."""
    from . import review_motions as RM
    from . import review_try as RT
    t0 = time.perf_counter()
    COUNTS["refresh"] += 1
    before = {r["key"]: r["mark"] for r in S["rows"] or ()} if S["scene"] == scene.name else {}
    lock = locked(scene)
    all_steps = RM.steps(scene)
    marks, prints, why = {}, {}, ""
    S["choices"] = []
    if not lock and all_steps:
        store, why = _store(scene)
        if store is not None:
            try:
                for m in RM.marks_now(scene, store, all_steps):
                    if m["step"] is not None:
                        marks[key_of(m["step"])] = m
                last = RM.last_checks(scene, store)
            except Exception as exc:  # noqa: BLE001 – a folder that cannot be read: the list without it
                why, last = f"The review notes could not be read: {exc}", {}
            by_id = {k: ln for k, ln in last.items() if isinstance(ln.get("checks"), list)
                     and isinstance(ln.get("print", ""), str)}
            for st in all_steps:
                ln = by_id.get(C.about(st["link"], "c"))
                if ln is not None and key_of(st) not in S["deep"]:
                    S["deep"][key_of(st)] = (ln.get("print", ""), [c for c in ln["checks"] if _is_check(c)])
        kids = RM._cad_children(scene) if S["deep"] else None
        prints = {key_of(st): RM.print_now(scene, st, kids)["print"] for st in all_steps if key_of(st) in S["deep"]}
    elif not lock:                                        # no motions, but perhaps notes of cards: still asked
        _none, why = _store(scene)
        why = why if S["choices"] else ""
    windows = RM._step_windows(scene) if all_steps else None
    rows = []
    for i, st in enumerate(all_steps):
        k = key_of(st)
        cs, deep = ([], False) if lock else _checks(scene, st, prints.get(k, ""), windows)
        m = marks.get(k)
        row = {"key": k, "step": st, "i": i + 1, "name": st["name"], "kind": st["kind"], "depth": st["depth"],
               "on": st["below"][0] if st["below"] else "", "checks": cs, "level": C.worst(cs), "deep": deep,
               "mark": m["state"] if m is not None else "", "day": B.day(m["when"]) if m is not None else "",
               "by": m["by"] if m is not None else "", "why": "", "elsewhere": ""}
        if m is not None:
            row["elsewhere"] = _other_scene(m.get("scene", ""), scene)
            if m["state"] == "fell":
                row["why"] = B.fallen(m["says"], row["day"])
        rows.append(row)
    if not lock and RT.blocked(scene):                    # a tried value counts for nothing yet: no mark moves for it
        old = {r["key"]: r for r in S["rows"] or ()} if S["scene"] == scene.name else {}
        for r in rows:
            if r["key"] in old:
                r.update({k: old[r["key"]][k] for k in ("mark", "day", "by", "why", "elsewhere")})
    for r in rows:
        if r["mark"] == "fell" and before.get(r["key"]) == "stands":
            S["said"] = f"'{r['name']}' is no longer checked: {r['why'][:1].lower()}{r['why'][1:]}"
    S.update(scene=scene.name, rows=rows, dirty=False, no_store=why, ms=(time.perf_counter() - t0) * 1000.0)
    if S["on"] and find(S["key"]) is None:                # the motion is gone (or was renamed): its card closes
        S["said"] = "The motion on the card is no longer in the project"
        close()
    if S["on"]:
        load_card(scene)
    _fill(scene)
    return rows


def _is_check(c) -> bool:
    return isinstance(c, dict) and c.get("level") in C.LEVELS and isinstance(c.get("says"), str) and "id" in c


def find(key: str) -> dict | None:
    return next((r for r in S["rows"] or () if r["key"] == key), None)


def shown(flt: str) -> list:
    """The rows the filter keeps: OPEN = not checked yet (or fallen), SAYS = a check says something, ALL."""
    rows = S["rows"] or []
    if flt == "OPEN":
        return [r for r in rows if r["mark"] != "stands"]
    if flt == "SAYS":
        return [r for r in rows if r["level"] != C.FINE]
    return list(rows)


def flt() -> str:
    wm = bpy.context.window_manager
    return getattr(wm, "fresing_review_filter", "ALL") if wm is not None else "ALL"


def tally() -> tuple:
    rows = S["rows"] or []
    return sum(1 for r in rows if r["mark"] == "stands"), len(rows)


def state_words(r: dict) -> str:
    if r["mark"] == "stands":
        return f"✓ {r['day']}".strip()
    return "changed" if r["mark"] == "fell" else ""


def line(r: dict) -> str:
    """The one line under a motion: where it sits, why its mark fell, else what its checks say."""
    if r["why"]:
        return r["why"]
    if r["elsewhere"]:
        return f"Checked in the scene '{r['elsewhere']}'; this scene's own copy is the same"
    bad = [c for c in r["checks"] if c["level"] != C.FINE]
    if bad:
        return bad[0]["says"] + (f" (+{len(bad) - 1} more)" if len(bad) > 1 else "")
    return f"{kind_words(r)}{f" on '{r['on']}'" if r["on"] else ''}"


def kind_words(r: dict) -> str:
    if r["kind"] == "step":
        return f"Step of the animation '{r['step']['anim']}'"
    return {"coupling": "Joint that follows another"}.get(r["kind"], C.capital(C.KIND_WORDS[r["kind"]]))


_FILLING = [False]


def _fill(scene) -> None:
    """The rows of the list in the left panel (the window manager's: never saved)."""
    wm = bpy.context.window_manager
    coll = getattr(wm, "fresing_review_rows", None)
    if coll is None:
        return
    _FILLING[0] = True
    try:
        keep = shown(flt())
        if [(it.key, it.name) for it in coll] != [(r["key"], r["name"]) for r in keep]:
            coll.clear()
            for r in keep:
                it = coll.add()
                it.name = r["name"]
                it.key = r["key"]
        wm.fresing_review_index = next((i for i, r in enumerate(keep) if r["key"] == S["key"]), -1)
    finally:
        _FILLING[0] = False
    redraw()


def redraw() -> None:
    wm = bpy.context.window_manager
    for win in wm.windows if wm is not None else ():
        for ar in win.screen.areas:
            if ar.type == "VIEW_3D":
                ar.tag_redraw()


# ------------------------------------------------------------------------------------------------ when it is worked out

def looked_at() -> bool:
    from . import panels
    return S["on"] or panels.is_open("FRESING_PT_review")


def want(scene) -> None:
    """The panel is drawn: the list is made when there is none for this scene, or it is no longer right."""
    if S["rows"] is None or S["dirty"] or S["scene"] != scene.name:
        _start_timer(0.01 if S["rows"] is None or S["scene"] != scene.name else CALM)


def changed() -> None:
    """Something in the project changed: the list is looked at again once it is still."""
    if S["rows"] is None or S["busy"] or S["move"] is not None:
        return
    S["dirty"], S["at"] = True, time.monotonic()
    _start_timer(CALM)


def _start_timer(wait: float) -> None:
    if S["timer"] or bpy.app.background:
        return
    S["timer"] = True
    bpy.app.timers.register(_tick, first_interval=wait)


def _playing() -> bool:
    wm = bpy.context.window_manager
    return any(w.screen.is_animation_playing for w in wm.windows)


def _tick():
    if S["job"] is not None or S["move"] is not None or _playing():
        return CALM
    still = time.monotonic() - S["at"]
    if still < CALM:
        return max(0.02, CALM - still)
    S["timer"] = False
    scene = bpy.context.scene
    if scene is None or not hasattr(scene, "fresing") or not looked_at():
        return None                                       # nobody looks: made when the panel is opened again
    try:
        refresh(scene)
        S["refused"] = ""
    except Exception as exc:  # noqa: BLE001 – said in the panel, never a timer that dies silently
        S.update(rows=[], scene=scene.name, dirty=False, refused=f"The motions could not be read: {exc}")
        print("Fresing Render (review):", exc)
        redraw()
    S["at"] = 0.0
    S["dirty"] = False
    return None


@persistent
def _on_update(_scene, depsgraph) -> None:
    if S["rows"] is not None and not S["dirty"]:
        changed()


@persistent
def _on_undo(*_args) -> None:
    S["typed"] = None
    changed()


@persistent
def _before(*_args) -> None:
    """Before an undo or a save: a test move that runs is put back first."""
    stop_move()


@persistent
def _on_load(*_args) -> None:
    _clean()
    show_handler(False)
    _FILLING[0] = True
    try:
        coll = getattr(bpy.context.window_manager, "fresing_review_rows", None)
        if coll is not None:
            coll.clear()
    finally:
        _FILLING[0] = False


# ------------------------------------------------------------------------------------------------ the card

def current() -> dict | None:
    return find(S["key"]) if S["on"] else None


def _path(scene, step) -> tuple:
    """The rows of the right-hand panel's lists for a motion (``find_in.go``)."""
    s = scene.fresing
    k, n = step["kind"], step["name"]
    if k in ("joint", "coupling"):
        return (("joints", s.joints.find(n)),)
    if k == "mechanism":
        return (("mechanisms", s.mechanisms.find(n)),)
    if k == "cylinder":
        return (("cylinders", s.cylinders.find(n)),)
    if k == "step":
        return (("animations", s.animations.find(step["anim"])), ("steps", step["index"]))
    return (("lead", s.lead_motions.find(n)),)


def _parts(scene, step) -> tuple:
    """(the parts a motion moves, those with a joint of their own too)."""
    from . import joint_show, part_rows
    from . import review_motions as RM
    r = RM.ref(scene, step)
    if r is None:
        return [], []
    if step["kind"] in ("joint", "coupling"):
        return joint_show.joint_parts(scene, r)
    if step["kind"] == "mechanism":
        return joint_show.mechanism_parts(scene, r)
    key = {"cylinder": "cylinders", "lead": "lead", "step": "steps"}[step["kind"]]
    got = part_rows.parts_of(scene, key, r, _path(scene, step)[-1][1])
    return got["main"], got["riders"]


def go(context, key: str, said: str = "") -> bool:
    """Open the card of a motion: its parts light up, its row in the right-hand panel is picked. The caller has put an
    open try back."""
    from . import find_in, part_rows, part_show
    from . import review_motions as RM
    scene = context.scene
    stop_move()
    row = find(key)
    if row is None or RM.ref(scene, row["step"]) is None:
        S["said"] = "That motion is no longer in the project"
        S["dirty"] = True
        redraw()
        return False
    step = row["step"]
    from . import review_proposals
    review_proposals.close()                              # one card over the view at a time (task 0780)
    S.update(on=True, key=key, said=said, field="", typed=None, hover="", side="")
    path = _path(scene, step)
    ok = False
    if step["kind"] == "lead":                            # its editor is a window of its own: not opened over the view
        scene.fresing.lead_index = path[0][1]
        ok = bool(part_rows.show_row(scene, "lead", scene.fresing, path[0][1]).get("shown"))
    elif not locked(scene):
        ok, _words = find_in.go(context, path)
    main, riders = _parts(scene, step)
    if not ok and (main or riders):                       # the Client view, a list this workspace does not show
        part_show.show(scene, main, kind="joints", label=step["name"], riders=riders, source=("review", key),
                       still=lambda _context=None: S["on"] and S["key"] == key)
    S["n_parts"] = len(main) + len(riders)
    load_card(scene)
    _points(scene, step, main + riders)
    show_handler(True)
    _fill(scene)
    return True


def close() -> None:
    from . import part_show
    stop_move()
    if S["on"] and (part_show._S.get("source") or ("",))[0] == "review":
        part_show.clear()
    S.update(on=False, key="", card=None, typed=None, field="", hover="")
    from . import review_proposals
    show_handler(bool(review_proposals.S["open"]))
    wm = bpy.context.window_manager
    if hasattr(wm, "fresing_review_index"):
        _FILLING[0] = True
        wm.fresing_review_index = -1
        _FILLING[0] = False
    redraw()


def close_quietly() -> None:
    """The extension is switched off: the test move put back, the drawing taken away."""
    stop_move()
    show_handler(False)


def beside(way: int, unchecked: bool = False) -> str:
    """The key of the next (``way`` 1) or the row before in the list as it is filtered; ``unchecked`` = the next one
    that has no standing mark, from the top again after the last. "" = there is none."""
    rows = S["rows"] or []
    keep = shown(flt())
    order = [r["key"] for r in rows]
    if S["key"] not in order:
        return keep[0]["key"] if keep else ""
    at = order.index(S["key"])
    ids = {r["key"] for r in keep}
    if unchecked:
        around = rows[at + 1:] + rows[:at]
        return next((r["key"] for r in around if r["mark"] != "stands" and r["key"] in ids),
                    next((r["key"] for r in around if r["mark"] != "stands"), ""))
    side = order[at + 1:] if way > 0 else order[:at][::-1]
    return next((k for k in side if k in ids), "")


def _axis_words(j) -> str:
    from . import joints
    if j.frame is None:
        return ""
    _o, d = joints.axis_world(j)
    name = next((a for a, v in zip("XYZ", d) if abs(v) > math.cos(math.radians(1.0))), "")
    if j.kind == "ROTATE":
        return f"turns about {name}" if name else "turns about a slanted axis"
    return f"slides along {name}" if name else "slides along a slanted axis"


def mover(scene, step: dict) -> dict:
    """What a test move of this motion drives: {"joint" | "lead": name, "lo", "hi", "unit", "said"} or {"why": …}."""
    from . import animation, cylinders, joints, linkages
    from . import review_motions as RM
    r = RM.ref(scene, step)
    s = scene.fresing
    if r is None:
        return {"why": "This motion is no longer in the project"}
    if animation.has_keys(scene):
        return {"why": f"The film '{s.anim_baked}' is built and holds the model. Take it off first (Stop, left panel)"}
    k, j, ends = step["kind"], None, None
    lead = None
    if k in ("joint", "coupling"):
        j = r
    elif k == "cylinder":
        j = cylinders.arm_joint(scene, r)[0]
    elif k == "mechanism":
        j = linkages.input_joint(scene, r)
    elif k == "lead":
        lead = r
    elif k == "step":
        if r.kind == "LEAD":
            lead = s.lead_motions.get(r.lead)
        elif r.kind == "CYLINDER" and s.cylinders.get(r.cylinder) is not None:
            j = cylinders.arm_joint(scene, s.cylinders[r.cylinder])[0]
        elif r.kind == "MECHANISM" and r.mechanism and linkages.find(scene, r.mechanism) is not None:
            j = linkages.input_joint(scene, linkages.find(scene, r.mechanism))
        elif r.kind in ("JOINT", "MOTOR") and s.joints.get(r.joint) is not None:
            j = s.joints[r.joint]
            if r.kind == "JOINT":
                ends = tuple(float(v) for v in animation._block_values(j, r))
    if lead is not None:
        if not len(lead.rows):
            return {"why": "This lead motion has no rows yet: nothing to move"}
        return {"lead": lead.name, "lo": 0.0, "hi": 100.0, "unit": "%"}
    if j is None or j.motion is None:
        return {"why": "This step has no joint of its own to move: Build & play shows it" if k == "step"
                else "Nothing drives this motion yet, so there is no test move"}
    top = RM._driver(scene, j)
    if top is None or top.motion is None:
        return {"why": f"'{j.name}' follows a joint that is not there: nothing to move"}
    if ends is None or top.name != j.name or abs(ends[1] - ends[0]) < 1e-9:
        _now, vals, _said = RM.sweep_values(scene, top)
        ends = (min(vals), max(vals))
    if not all(math.isfinite(v) for v in ends) or abs(ends[1] - ends[0]) < 1e-9:
        return {"why": f"'{top.name}' has no way to go: its lowest and highest value are the same"}
    return {"joint": top.name, "lo": ends[0], "hi": ends[1], "unit": "deg" if top.kind == "ROTATE" else "mm"}


def _chips(scene, step) -> list:
    """What the card offers to try: [{"id", "words", "now", "on", "field", "kind", "row", "unit", "value"}]."""
    from . import review_motions as RM
    from . import review_try as RT
    r = RM.ref(scene, step)
    kind = C.LINK_KIND.get(step["kind"], step["kind"])
    out = []

    def add(fs, kind_, row=-1, head=""):
        for f in fs:
            if f["field"] == "axis" or isinstance(f["now"], (str, dict)):
                continue                            # an axis is set in the view, a list of choices in its own panel
            flip = f["field"] == "flip"
            out.append({"id": f"{row}:{f['field']}", "field": f["field"], "kind": kind_, "row": row,
                        "words": "Try the other way round" if flip else head + f["words"], "unit": f["unit"],
                        "now": "" if flip else RC.show(f["unit"], f["now"]), "value": f["now"], "on": False,
                        "switch": isinstance(f["now"], bool)})

    add(RT.fields(scene, kind, r), kind)
    if step["kind"] == "lead":
        for i, row in enumerate(r.rows[:LEAD_ROWS]):
            add([f for f in RT.fields(scene, "lead_row", row) if f["field"] in ("v0", "v1")], "lead_row", i,
                f"{row.joint} ")
    return out


def load_card(scene) -> None:
    """The open card worked out again (after its own buttons; the whole list follows when the project is still)."""
    from . import animation
    from . import review_motions as RM
    from . import review_try as RT
    row = current()
    if row is None:
        return
    COUNTS["card"] += 1
    step = row["step"]
    r = RM.ref(scene, step)
    if r is None:
        return
    lock = locked(scene)
    words = [kind_words(row)]
    if step["kind"] in ("joint", "coupling"):
        words.append(_axis_words(r))
        if r.follows:
            from . import joints
            words.append(f"follows {joints.leader_words(r)}")
    if row["on"]:
        words.append(f"on '{row['on']}'")
    from ..core.words import plural
    words.append(f"moves {plural(S.get('n_parts', 0), 'part')}")
    t = RT.read_try(scene)
    if not lock:
        prints = RM.print_now(scene, step)["print"] if row["key"] in S["deep"] else ""
        row["checks"], row["deep"] = _checks(scene, step, prints)
        row["level"] = C.worst(row["checks"])
    no_try = f"The film '{scene.fresing.anim_baked}' is built: take it off first to try a value" \
        if animation.has_keys(scene) else ""
    S["card"] = {"sub": " · ".join(w for w in words if w), "fields": [] if lock or no_try else _chips(scene, step),
                 "no_try": no_try, "mover": mover(scene, step), "try": RC.line(t) if t else "", "at": _where(scene, step)}
    if S["field"] and not any(c["id"] == S["field"] for c in S["card"]["fields"]):
        S.update(field="", typed=None)
    if not S["field"]:
        f = next((c for c in S["card"]["fields"] if not c["switch"]), None)
        S["field"] = f["id"] if f else ""


def _where(scene, step) -> float | None:
    """The value the test move's slider starts from."""
    from . import joints
    m = mover(scene, step)
    if "lead" in m:
        return float(scene.fresing.lead_motions[m["lead"]].position)
    if "joint" in m:
        return float(joints.get_value(scene.fresing.joints[m["joint"]]))
    return None


def chip(id: str = "") -> dict | None:
    id = id or S["field"]
    return next((c for c in (S["card"] or {}).get("fields", ()) if c["id"] == id), None)


def model(scene) -> dict | None:
    """The card as plain data for ``core/review_bar.layout`` (read at every draw: only what is already worked out)."""
    row, c = current(), S["card"]
    if row is None or c is None:
        return None
    keep = [r["key"] for r in shown(flt())]
    if row["key"] not in keep:
        keep = [r["key"] for r in S["rows"]]
    m = c["mover"]
    sl = None
    mv = S["move"]
    if "why" not in m:
        v = mv.value if mv is not None else c["at"]
        span = (m["hi"] - m["lo"]) or 1.0
        sl = {"at": ((v if v is not None else m["lo"]) - m["lo"]) / span, "lo": RC.show(m["unit"], m["lo"]),
              "hi": RC.show(m["unit"], m["hi"]), "now": RC.show(m["unit"], v)}
    f = chip()
    box = S["typed"] + "|" if S["typed"] is not None else (f["now"] if f and not f["switch"] else "")
    state = {"stands": f"✓ checked {row['day']}", "fell": "changed since it was checked"}.get(row["mark"],
                                                                                              "not checked yet")
    if locked(scene):                                     # a visitor is told nothing about marks
        state = ""
    elif c["try"]:
        state = "trying a value"
    said = S["said"] or row["why"] or (line(row) if row["elsewhere"] else "")
    if not said and not locked(scene):
        said = ("A test move looks at a few places only: Check for clashes (6 Animation) looks at the whole film"
                if row["deep"] else "A first look at the settings. Check this motion moves it and looks for clashes")
    hover = S["hover"]
    if S["job"] is not None:
        said = S["words"] or said
    return {"i": keep.index(row["key"]) + 1, "n": len(keep), "title": row["name"], "sub": c["sub"], "state": state,
            "state_level": {"stands": C.FINE, "fell": C.LOOK}.get("" if c["try"] else row["mark"], ""), "locked": locked(scene),
            "small": S["small"], "slider": sl, "playing": mv is not None and mv.playing, "no_move": m.get("why", ""),
            "fields": [dict(x, on=x["id"] == S["field"] and not x["switch"]) for x in c["fields"]], "box": box,
            "typing": S["typed"] is not None, "try": c["try"], "no_try": c["no_try"], "checks": row["checks"],
            "said": said, "checked": row["mark"] == "stands", "deep": row["deep"], "busy": S["job"] is not None,
            "hint": B.hint_of(hover, bool((chip(hover[6:]) or {}).get("switch")) if hover.startswith("field:")
                              else False)}


# ------------------------------------------------------------------------------------------------ the test move

class Move:
    """The model taken through a motion and put back. ``to`` = a value, ``at_time`` = there and back in ``SECONDS``."""

    def __init__(self, scene, m: dict):
        from . import joints
        self.scene, self.m = scene, m
        s = scene.fresing
        self.playing = False
        self.t0 = time.perf_counter()
        self.before = {j.name: float(joints.get_value(j)) for j in s.joints if not j.follows and j.motion is not None}
        self.leads = {lm.name: float(lm.position) for lm in s.lead_motions}
        self.last = s.lead_last
        self.start = self.value = (self.leads[m["lead"]] if "lead" in m else self.before.get(m["joint"], 0.0))

    def to(self, v: float) -> None:
        from . import joints, lead_motions
        m, s = self.m, self.scene.fresing
        self.value = min(max(float(v), m["lo"]), m["hi"])
        if "lead" in m:
            lm = s.lead_motions.get(m["lead"])
            if lm is not None:
                lead_motions.set_position(lm, self.value)
        elif s.joints.get(m["joint"]) is not None:
            joints.set_value(s.joints[m["joint"]], self.value, use_limits=False)

    def at_time(self, t: float) -> bool:
        """The value ``t`` seconds after the start: from where it stands to one end, the other end and back. False =
        the way is done."""
        m = self.m
        a = min(max(self.start, m["lo"]), m["hi"])
        first, second = (m["hi"], m["lo"]) if m["hi"] - a >= a - m["lo"] else (m["lo"], m["hi"])
        legs = [(a, first), (first, second), (second, a)]
        total = sum(abs(y - x) for x, y in legs) or 1.0
        way = min(max(t / SECONDS, 0.0), 1.0)
        go_ = way * total
        for x, y in legs:
            d = abs(y - x)
            if go_ <= d or (x, y) == legs[-1]:
                self.to(x + (y - x) * (min(go_ / d, 1.0) if d else 1.0))
                break
            go_ -= d
        return way < 1.0

    def back(self) -> None:
        from . import joints, lead_motions
        s = self.scene.fresing
        for name, v in self.leads.items():
            lm = s.lead_motions.get(name)
            if lm is not None and abs(lm.position - v) > 0:
                lead_motions.set_position(lm, v, move=False)
        for name, v in self.before.items():
            j = s.joints.get(name)
            if j is not None and j.motion is not None and abs(joints.get_value(j) - v) > 0:
                joints.set_value(j, v, use_limits=False)
        if s.lead_last != self.last:
            s.lead_last = self.last


def start_move(scene) -> str:
    """Begin a test move of the open card's motion. "" or why not."""
    stop_move()
    row = current()
    if row is None:
        return "Click a motion in the list first"
    if S["job"] is not None:
        return "The motions are being checked: wait, or press Stop"
    m = mover(scene, row["step"])
    if "why" in m:
        return m["why"]
    S["move"] = Move(scene, m)
    MOVED.add((row["kind"], row["name"]))
    return ""


def stop_move() -> None:
    """The model back where it stood before the test move (nothing when none runs)."""
    mv, S["move"] = S["move"], None
    if mv is None:
        return
    try:
        mv.back()
    except ReferenceError:                                # the project was closed meanwhile
        return
    if S["card"] is not None and "why" not in S["card"]["mover"]:
        S["card"]["at"] = mv.start
    redraw()


# ------------------------------------------------------------------------------------------------ try, mark, check

class No(Exception):
    """A plain reason why a button did nothing."""


def _open_card(scene) -> dict:
    row = current()
    if row is None:
        raise No("Click a motion in the list first")
    if locked(scene):
        raise No("In the Client view the motions can only be looked at")
    return row


def try_value(scene, id: str, text: str = "") -> str:
    """Try the typed ``text`` on the card's value ``id`` (a switch: the other way). Returns the words of the try."""
    from . import review_motions as RM
    from . import review_try as RT
    row = _open_card(scene)
    stop_move()
    f = chip(id)
    if f is None:
        raise No((S["card"] or {}).get("no_try") or "Click the value you want to try first")
    if f["switch"]:
        t = RT.read_try(scene)
        same = t is not None and t.get("field") == f["field"]
        if same:                                          # pressed again: back as it was
            raise No("It is tried already: Apply keeps it, Reset puts it back")
        value = not f["value"]
    else:
        try:
            value = B.parse(text, f["unit"])
        except ValueError as exc:
            raise No(str(exc)) from None
    ref = RM.ref(scene, row["step"])
    inside = scene.fresing.animations.get(row["step"]["anim"]) if row["step"]["kind"] == "step" else None
    if f["row"] >= 0:
        inside, ref = ref, ref.rows[f["row"]]
    try:
        t = RT.open_try(scene, f["kind"], ref, f["field"], value, inside)
    except RT.TryRefused as exc:
        load_card(scene)
        raise No(str(exc)) from None
    S.update(field=f["id"], typed=None, said="")
    load_card(scene)
    return t["words"]


def end_try(scene, keep: bool) -> str:
    """Apply (``keep``) or Reset the open try; what happened, in words."""
    from . import review_try as RT
    if RT.STAMP not in scene:
        return ""
    stop_move()
    try:
        if keep:
            rec = RT.apply_try(scene)
            said = f"Applied: {rec['title']}" + (f" – {rec['not_written']}" if rec.get("not_written") else "")
        else:
            said = C.capital(RT.reset_try(scene))
    except RT.TryRefused as exc:
        said = str(exc)
    S.update(said=said, typed=None)
    load_card(scene)
    return said


def mark(scene) -> str:
    """The card's motion is checked: a line in the review folder. Returns the key of the next motion to look at."""
    from ..core.review_store import Refused
    from . import review_motions as RM
    from . import review_try as RT
    row = _open_card(scene)
    if RT.STAMP in scene:
        raise No("A value is being tried: Apply or Reset it first")
    if RT.blocked(scene):                                 # in another scene that shows the same parts (task 0835h)
        raise No(RT.blocked(scene))
    if RM.ref(scene, row["step"]) is None:
        raise No("That motion is no longer in the project")
    stop_move()
    try:
        RM.mark_checked(scene, row["step"])
    except (Refused, OSError) as exc:
        raise No(str(exc)) from None
    name, key = row["name"], row["key"]
    refresh(scene)
    S["said"] = f"'{name}' is checked"
    return beside(1, unchecked=True) if find(key) is not None else ""


def job_start(scene, only: str = ""):
    """Check every motion (or one) by moving it: a job for ``ops_review``'s timer, or run to its end."""
    from . import review_motions as RM
    from . import review_try as RT
    if locked(scene):
        raise No("In the Client view the motions can only be looked at")
    if RT.STAMP in scene:
        raise No("A value is being tried: Apply or Reset it first")
    if RT.blocked(scene):                                 # in another scene that shows the same parts (task 0835h)
        raise No(RT.blocked(scene))
    if S["job"] is not None:
        raise No("The motions are being checked already")
    stop_move()
    if S["rows"] is None or S["scene"] != scene.name or S["dirty"]:
        refresh(scene)
    steps = [r["step"] for r in S["rows"] if not only or r["key"] == only]
    if not steps:
        raise No("There is no motion to check yet")
    S["job"] = RM.Job(scene, deep=True, only=steps)
    S["words"] = S["job"].words
    return S["job"]


def job_end(scene) -> str:
    """The job is over (or was stopped): its results kept, in the review folder when there is one."""
    from ..core.review_store import Refused
    from . import review_motions as RM
    job, S["job"] = S["job"], None
    if job is None:
        return ""
    said = job.words
    if job.results:
        for r in job.results:
            S["deep"][key_of(r["step"])] = (RM.print_now(scene, r["step"])["print"], r["checks"])
        try:
            RM.write(scene, job.results)
        except (Refused, OSError) as exc:
            said += f" – not kept with the project: {exc}"
        refresh(scene)
    S.update(words="", said=said)
    redraw()
    return said


def runtime(scene) -> dict:
    """For the queue and the backups (``queue.busy_job``): a check or a test move is moving the model."""
    return {"running": S["job"] is not None or S["move"] is not None}


# ------------------------------------------------------------------------------------------------ where the parts are

def _points(scene, step, objs) -> None:
    """World points round everything the motion sweeps: the box of its parts, turned or slid through its range."""
    from mathutils import Matrix, Vector

    from . import joints, logic
    from . import review_motions as RM
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for ob in objs:
        m = logic.world(ob)
        for c in ob.bound_box:
            p = m @ Vector(c)
            for a in range(3):
                lo[a], hi[a] = min(lo[a], p[a]), max(hi[a], p[a])
    if not objs or lo[0] == math.inf:
        S["points"] = []
        return
    box = [Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    out = list(box)
    m = (S["card"] or {}).get("mover") or {}
    j = RM.ref(scene, step) if step["kind"] == "joint" else None
    if j is not None and m.get("joint") == j.name and j.frame is not None:
        now = float(joints.get_value(j))
        o, d = joints.axis_world(j)
        for i in range(7):
            v = m["lo"] + (m["hi"] - m["lo"]) * i / 6 - now
            t = Matrix.Translation(d * v) if j.kind == "SLIDE" else \
                Matrix.Translation(o) @ Matrix.Rotation(v, 4, d) @ Matrix.Translation(-o)
            out += [t @ p for p in box]
    S["points"] = out


# ------------------------------------------------------------------------------------------------ registering

def show_handler(on: bool) -> None:
    from . import ui_review
    ui_review.handler(on)


_HANDLERS = (("depsgraph_update_post", _on_update), ("undo_pre", _before), ("redo_pre", _before),
             ("undo_post", _on_undo), ("redo_post", _on_undo), ("save_pre", _before), ("load_pre", _before),
             ("load_post", _on_load))


def register() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.insert(0, fn) if name == "save_pre" else lst.append(fn)


def unregister() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn in lst:
            lst.remove(fn)
    _clean()
