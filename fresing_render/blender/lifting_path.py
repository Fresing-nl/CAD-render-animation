"""The lift path and the checks along it (task 0348, Lifting lane L6a): 8 Lifting plan > Lift path & checks.

* **Propose**: the pick is where the load hangs now; the set-down point is clicked (or typed). ``core/lifting_path``
  works out the steps – hoist clear, slew, luff / telescope, travel (a crawler that cannot reach otherwise), lower –
  and they become ordinary "Move joint" steps of an animation "Lift <load>" (6 Animation): the user can change them,
  drag their keys in the timeline (0330 keeps them) or use any animation of their own (poses, steps) instead.
* **Check along the path**: Build, then the crane's driven joints are read from their keys (no frame is set) and every
  check is worked out at the keys and searched between them for its worst moment (``core/lifting_path.search``). The
  result (one row per check: worst value, limit, use, status, frame) is kept on the plan as JSON; Go there shows that
  frame. The rows go out of date when the path, the load, the crane's set-up or the ground change (``stale``).
* **Live**: the current pose's rows (``live_rows``), cached on the readout's key and worked out at most ``LIVE_EVERY``
  seconds apart while a joint or the load is dragged (the drag itself does no work for the plan); a use-% bar beside
  the hook (POST_PIXEL, drawn where the Lifting plan shows, never in a camera's picture).
* **Lift data box**: one tick puts a label with live fields on the hook block (``core/callouts`` ``load``, ``radius``,
  ``use``, ``worst``); labels are drawn frame by frame in renders and videos (0173's lay-data label).
"""

from __future__ import annotations

import copy
import dataclasses
import json
import math
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import lifting as core
from ..core import lifting_path as P
from ..core import units_text as ut
from . import joints, lifting, logic
from . import lifting_sea as SEA

PREFIX = "Lift · "                   # the steps Propose writes (their names)
LIVE_EVERY = 0.2                     # s: the pose looked at (and the rows worked out) at most this often
DATA_BOX = "Lift data\nLoad {load} t\nRadius {radius} m\nCrane use {use} %\nWorst so far: {worst}"
DATA_TAG = "fr_lift_data_box"        # on the label's part (the hook block): the crane's name
FIELDS = ("load", "radius", "use", "worst", "hook")


# ---------------------------------------------------------------------------------------------------------------------
# the plan's numbers for the checks

def _crane_and_load(scene, crane=None, load=None):
    crane = crane if crane is not None else lifting.active_crane(scene)
    load = load if load is not None else lifting.active_load(scene)
    return crane, load


def numbers(scene, crane, load, clearance: bool = True) -> P.Plan:
    """The plan's numbers for ``core/lifting_path.Checks`` (SI)."""
    from . import lifting_rig as RG
    L = lifting.plan(scene)
    mass = lifting.load_at(scene, crane, load)
    hung = bool(load is not None and load.rig_state == "HUNG" and load.hung_on == crane.name)
    r = RG.result(load) if hung else None
    reason = RG.changed_reason(scene, load) if hung else ""
    mat = tuple(L.mat_size) if min(L.mat_size) > 0 else None
    return P.Plan(**mass.numbers(),
                  hook_block_kg=lifting.hook_block_kg(crane),
                  counterweight_kg=core.kg(crane.counterweight),
                  spread=None if crane.spread_from_pose else float(crane.outriggers),
                  hung=hung, rig_checks=(r or {}).get("checks", []), rig_legs=(r or {}).get("legs", []),
                  rig_stale=bool(reason), rig_reason=reason, hook_fit=(r or {}).get("hook_fit", ""),
                  allowable_pa=L.allowable_kpa * 1000.0 if L.allowable_kpa > 0 else None, mat=mat,
                  line_pull=_line_pull(crane.name), hs=round(float(crane.hs), 4) or None, hold=bool(crane.hold),
                  tilting=bool(crane.tilting),
                  clearance=_clearance(scene, crane, load) if clearance else None)


def _line_pull(name: str):
    """gross kg -> C10 for the crane named ``name``, looked up when it is asked (0380 row 1: the cached checks held the
    crane itself; after Ctrl+Z it was freed and the use bar's redraw crashed Blender)."""
    def pull(gross):
        scene = bpy.context.scene
        crane = next((c for c in lifting.plan(scene).cranes if c.name == name), None) if scene is not None else None
        if crane is None:
            raise ValueError("the crane is no longer in the plan")
        return lifting.line_pull(scene, crane, gross)
    return pull


def _clearance(scene, crane, load):
    """The clearance row's function (task 0349), or None when it cannot be made (then the row is grey)."""
    from . import lifting_zones
    try:
        return lifting_zones.row_function(scene, crane, load)
    except Exception as exc:  # noqa: BLE001 - a part without a mesh, a crane being set up
        msg = str(exc).rstrip(".").lower()
        return lambda values: P.grey("CLR", msg)


def _plan_key(scene, crane, load, rest: bool = False) -> tuple:
    L = lifting.plan(scene)
    rk = None
    if load is not None:
        from . import lifting_rig as RG
        # Store the current inputs too. Two edits after a stale hang must still be two different checks.
        rk = (load.rig_state, load.hung_on, load.rig_result, RG._key(scene, load))
        if load.rig_state == "HUNG" and (why := RG.unit_problem(load)):
            rk += (why,)
    from . import cable_lift, lifting_landing, lifting_zones
    return (round(L.allowable_kpa, 6), tuple(round(x, 6) for x in L.mat_size), rk,
            cable_lift.load_key(scene, crane), lifting_landing.span(scene, crane),
            lifting_zones.fingerprint(scene, crane, load, rest))


_CHECKS: dict = {}


def _which_clearance(scene, crane, load) -> int:
    """The clearance in use: a new one when the path was built or the load stands on something else (task 0852l)."""
    from . import lifting_zones
    try:
        return id(lifting_zones.clearance_for(scene, crane, load))
    except Exception:  # noqa: BLE001 - its row says why
        return 0


def at_frame(scene, crane, load, checks, frame):
    """Reuse the crane, charts and geometry. Never mutate the cached pose or leave the scene on another frame."""
    if frame is None:
        return checks
    ck = copy.copy(checks)
    ck.plan = dataclasses.replace(checks.plan, **lifting.load_at(scene, crane, load, frame).numbers())
    return ck


def _load_moment(scene):
    from . import cable_lift, lifting_landing
    if cable_lift.sets(scene) or lifting_landing.SPAN in scene:
        return scene.frame_current, scene.frame_subframe
    return None


def checks(scene, crane, load, clearance: bool = True, plan_key: tuple | None = None) -> P.Checks:
    """The crane's checks (its rig and charts read once per key); ``clearance`` False: without the clearance row (the
    live rows add it themselves when the pose stands still). ``plan_key``: ``_plan_key`` when the caller just made it."""
    key = (crane.name, lifting.path_of(crane), lifting._mtime(lifting.item_at(lifting.path_of(crane)).path or ""),
           lifting._key(scene, crane, load)[3:], _load_moment(scene),
           plan_key if plan_key is not None else _plan_key(scene, crane, load),
           _which_clearance(scene, crane, load) if clearance else 0)
    got = _CHECKS.get((crane.name, clearance))
    if got is not None and got[0] == key:
        return got[1]
    c = P.Checks(lifting.item_at(lifting.path_of(crane)).data, lifting.charts_of(crane),
                 numbers(scene, crane, load, clearance))
    _CHECKS[(crane.name, clearance)] = (key, c)
    return c


# ---------------------------------------------------------------------------------------------------------------------
# live: the pose shown now

RUN = {"on": False, "cancel": False, "progress": 0.0}      # Check along the path, while its button works at the sea (task 0858e)
_LIVE: dict = {"key": None, "rows": None, "at": 0.0, "timer": False, "count": 0}


def _live_key(scene, crane, load):
    from . import lifting_ship_rows as SHIP
    return (lifting._key(scene, crane, load), _plan_key(scene, crane, load), _ground_key(scene, load),
            _load_moment(scene),
            *SHIP.live_key(scene, crane), *SHIP.film_key(scene, crane, load))      # (task 0858e: on land nothing is added)


# ---------------------------------------------------------------------------------------------------------------------
# task 0490 (0483 B7 row 1): a load in the ground (or set down in the air) – a red row, only when it is

GROUND = "GND"
_GROUND: dict = {"key": None, "row": None, "around": None, "base_key": None, "base": None}


def _ground_base(scene, load):
    """(rest points, ignored names, parts on other hooks that swing) of the live row, kept while the load's parts, rigging
    and the scene's objects stay the same: only the hang's place changes while a joint is dragged."""
    from . import lifting_rig as RG
    from . import swing
    k = (scene.name, load.name, load.rig_state, len(load.parts), load.kind, len(scene.objects), swing.shown_off(scene),
         logic._TREE["gen"], tuple((x.name, x.rig_state, x.hung_on) for x in lifting.plan(scene).loads))
    if _GROUND["base_key"] != k:
        ign = RG.ignored(scene, load)
        _GROUND.update(base_key=k, base=(RG.load_points(load, rest=True), ign, RG.on_other_hooks(scene, ign)))
    return _GROUND["base"]


def _ground_key(scene, load):
    """Where the load hangs or stands, and where those on other cranes hang (task 0928: one may pass below it); the live
    rows' key adds what else is under it."""
    if load is None or load.rig_state == "NONE":
        return None
    from . import lifting_rig as RG
    from . import swing
    E = tuple(round(float(x), 4) for x in RG.still_matrix(load).ravel())
    rest = [x.hang for x in lifting.plan(scene).loads if x.name != load.name and x.rig_state == "HUNG" and x.hang is not None]
    if rest:
        upright = swing.Still(scene, ground=False)
        rest = [tuple(np.round(upright(o), 4).ravel().tolist()) for o in rest]
    return (load.name, load.rig_state, E, tuple(rest))


def ground_row(scene, load, force: bool = False, around=None):
    """The red row of a rigged load whose lowest point is in the ground or in a surface (or, set down, above it):
    a ``P.Row`` – None when it stands or hangs clear (the row is shown only when it is red). Cached on the hang's
    place, so a redraw costs nothing; ``around``: the key of what stands round the lift, from a caller that has it (task
    0962: a part moved under the load is looked at again)."""
    key = _ground_key(scene, load)
    if key is None:
        return None
    from . import lifting_landing
    if lifting_landing.standing(load):             # task 0852m: the film shows it on the ground now …
        return landing_row(load, lifting_landing.look_live(scene, load, around))      # … or beside it (task 0962)
    if not force and _GROUND["key"] == key and (around is None or _GROUND["around"] == around):
        return _GROUND["row"]
    if force or (around is not None and _GROUND["around"] != around):
        _GROUND["base_key"] = None
    from . import lifting_rig as RG
    row = None
    try:
        g = RG.ground_gap(scene, load, base=_ground_base(scene, load), most=RG.LIVE_MOST)
    except Exception:  # noqa: BLE001 - no row rather than no panel
        g = None
    if g is not None:
        where = RG.where_words(g)
        if g["gap"] < -RG.GROUND_TOL:
            row = P.Row(GROUND, "Load above the ground", core.RED, value=f"{ut.m(-g['gap'], 2)} in {where}",
                        limit="on or above it",
                        words=f"{load.name} hangs {ut.m(-g['gap'], 2)} into {where}: hoist the hook up (the plan is not "
                              "right while it does).")
        elif load.rig_state == "DOWN" and g["gap"] > RG.GROUND_TOL:
            row = P.Row(GROUND, "Load set down", core.RED, value=f"{ut.m(g['gap'], 2)} above {where}",
                        limit="on it",
                        words=f"{load.name} is set down {ut.m(g['gap'], 2)} above {where}: it stands on nothing – hang it "
                              "and Set down again.")
    _GROUND.update(key=key, row=row, around=around if around is not None else _GROUND["around"])
    return row


def landing_row(load, seen: list):
    """The red row of a lift whose load does not stand where its film shows it standing (``lifting_landing.look_again``;
    task 0962), None: it does."""
    if not seen:
        return None
    return P.Row(GROUND, "Load at the start" if seen[0]["end"] == "take" else "Load set down", core.RED,
                 value=seen[0]["value"], limit="on what is there", words=" ".join(f"{x['words']}." for x in seen),
                 t=seen[0]["t"])


def live_rows(scene, crane=None, load=None, force: bool = False):
    """The checks at the pose shown now: [Row], or a sentence why there are none. A redraw costs next to nothing:
    the pose is looked at (``_live_key``) at most every ``LIVE_EVERY`` s – between, the last rows are given and one
    redraw is asked for when the time is up – and the rows are worked out again only when it changed. ``force``: look
    now (tests, the data box, a render)."""
    crane, load = _crane_and_load(scene, crane, load)
    if crane is None:
        return "No crane yet: place one under Equipment."
    now = time.perf_counter()
    from . import lifting_rig as RG
    selected = (scene.name, crane.name, load.name if load else "", lifting._LIB.get("at"), _load_moment(scene),
                load.get(RG.SET_KEY, "") if load else "",
                tuple((p.hole, p.plate) for p in load.points) if load else (),
                tuple(load.marker.location) if load and load.marker else None)
    if not force and _LIVE.get("selected") == selected and _LIVE["rows"] is not None and now - _LIVE["at"] < LIVE_EVERY:
        _later()
        return _LIVE["rows"]
    if load is not None and load.kind == "PARTS" and not any(r.obj is not None for r in load.parts):
        return lifting.NO_PARTS.format(name=load.name)
    from . import lifting_zones
    with lifting_zones.live_look():               # task 0660: one pass over the scene a look, none while dragging
        rows = _live_rows(scene, crane, load, force, now)
        _LIVE["selected"] = selected
        return rows


def _live_rows(scene, crane, load, force, now):
    try:
        key = _live_key(scene, crane, load)
    except Exception as exc:  # noqa: BLE001
        return str(exc)
    _LIVE["at"] = now
    from . import lifting_zones
    if _LIVE["key"] == key and _LIVE["rows"] is not None and (not force or lifting_zones.live_ready(key)):
        return _LIVE["rows"]
    try:
        from . import lifting_landing
        lifting.check_joints(scene, crane)
        rows = checks(scene, crane, load, clearance=False, plan_key=key[1]).at(lifting_landing.values(scene, crane))
        rows.append(lifting_zones.live_row(scene, crane, load, key, force=force))
        if lifting_zones.live_ready(key):
            from . import lifting_room
            room = lifting_room.check(scene, crane, load)
            if room is not None:
                rows.append(room)
        from . import lifting_ship_rows as SHIP      # task 0858e: a crane on a vessel, the ship's six rows
        st = SHIP.stand(scene, crane)
        if st is not None:
            rows = [SHIP.crane_use_at_sea(r, scene, crane, st) for r in rows]
            rows += SHIP.live_rows(scene, crane, load, force=force)
        gnd = ground_row(scene, load, force=force, around=key[1][-1])     # task 0490: only when red
        if gnd is not None:
            rows.append(gnd)
        rows = P.ordered({r.id: r for r in rows})
    except lifting.LR.ReachError as exc:
        rows = str(exc)
    _LIVE.update(key=key, rows=rows, at=time.perf_counter(), count=_LIVE["count"] + 1)
    return rows


def _later() -> None:
    if _LIVE["timer"] or bpy.app.background:
        return
    _LIVE["timer"] = True

    def tick():
        _LIVE["timer"] = False
        _redraw()
        return None
    bpy.app.timers.register(tick, first_interval=LIVE_EVERY)


def _redraw() -> None:
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()
    except Exception:  # noqa: BLE001
        pass


def forget() -> None:
    _LIVE.update(key=None, rows=None, at=0.0)
    _CHECKS.clear()
    from . import lifting_ship_rows
    lifting_ship_rows.forget()
    _GROUND.update(key=None, row=None, around=None, base_key=None, base=None)


def forget_live() -> None:
    """Only the live rows (the next look works them out again)."""
    _LIVE.update(key=None, rows=None, at=0.0)


# ---------------------------------------------------------------------------------------------------------------------
# propose the steps

def load_bottom(load, shown: bool = False) -> float | None:
    """The lowest point of the load (world z, m), hanging still (task 0803b). ``shown``: as it is in the picture – at the
    start and the end of a proposed lift it stands (task 0852m)."""
    from . import lifting_rig as RG
    K = Matrix() if shown else Matrix(RG.to_still(load).tolist())
    lows = []
    for ob in lifting.load_parts(load):
        M = K @ logic.world(ob)                # task 0381a: hidden parts too
        lows += [(M @ Vector(c)).z for c in ob.bound_box]
    return min(lows) if lows else None


def hook_target(scene, crane, load, point) -> np.ndarray:
    """Where the hook must end for the load to stand on ``point`` (world, m): the load hangs plumb under the hook, so
    the hook ends above the point by as far as it is above the load's bottom now. Without a hung load: the point."""
    p = np.asarray(point, float)
    if load is None or load.rig_state != "HUNG" or load.hung_on != crane.name:
        return p
    bottom = load_bottom(load)
    if bottom is None:
        return p
    hook = lifting.hook_world(scene, crane)
    return p + np.array([0.0, 0.0, float(hook[2]) - bottom])


def set_point(scene, point) -> None:
    L = lifting.plan(scene)
    L.set_down = tuple(float(x) for x in point)
    L.has_set_down = True


def _anim_named(scene, name: str):
    return scene.fresing.animations.get(name) if name else None


def path_anim(scene):
    """The animation the checks go along (None: none chosen, or it was deleted)."""
    return _anim_named(scene, lifting.plan(scene).path_anim)


def is_proposed(anim) -> bool:
    return anim is not None and len(anim.blocks) > 0 and all(b.name.startswith(PREFIX) for b in anim.blocks)


def propose(scene, crane=None, load=None, point=None) -> P.Proposal:
    """Work out the steps from the hook where it is to the set-down point and write them as an animation. The crane
    stays where it is."""
    from . import animation
    crane, load = _crane_and_load(scene, crane, load)
    L = lifting.plan(scene)
    if crane is None:
        return P.Proposal(False, reason="No crane yet: place one under Equipment.")
    if point is not None:
        set_point(scene, point)
    if not L.has_set_down:
        return P.Proposal(False, reason="No set-down point yet: click Set-down point and click where the load goes.")
    lifting.check_joints(scene, crane)
    if animation.has_keys(scene):                  # the pick is the pose before Build, not a built frame
        animation.clear_keys(scene)
    from . import lifting_hook_choice as HC
    was = HC.in_use(crane)
    other = HC.follow(scene, crane, load)                  # task 0833e: before the way is worked out
    world = hook_target(scene, crane, load, L.set_down)
    rig = lifting.rig_of(crane)
    data = lifting.item_at(lifting.path_of(crane)).data
    m = lifting.load_mass(scene, load)[0] * float(load.contingency) if load is not None else 0.0
    speeds = speeds_of(scene, crane)

    def way(values, to, least=None):
        return P.propose(rig, data, values, lifting.to_model(crane, to), L.path_clearance * 1000.0, lifting.charts_of(crane),
                         lifting.setup(scene, crane), load_kg=m, hook_block_kg=lifting.hook_block_kg(crane),
                         boom_m=lifting.boom_kept(crane), speeds=speeds, least_mm=least)
    way.speeds, way.load_kg = speeds, m
    ends = None
    if load is not None and load.rig_state == "HUNG" and load.hung_on == crane.name and lifting.load_parts(load):
        from . import lifting_landing                      # task 0852m: from the ground to the ground
        with SEA.level(scene):
            pr, ends = lifting_landing.work_out(scene, crane, load, rig, L.set_down, way)
        pr.notes += [n for n in ends.notes if n not in pr.notes]
    else:
        pr = way(lifting.values(scene, crane), world)
        pr.least = P.least_seconds(rig, pr.steps, lifting.values(scene, crane), speeds)
    if other:
        pr.notes.append(f"{other}.")
    if not pr.ok:
        HC.back(scene, crane, was)
        L.message = f"Lift path: {pr.reason}"
        return pr
    a = _write(scene, crane, load, pr)
    if ends is not None and len(a.blocks):
        a.blocks[0].lift_ground = ends.text(crane, load)
    L.path_anim = a.name
    L.path_result = ""
    if scene.fresing.lift_film_s > 0.0:
        from . import lifting_film
        short = lifting_film.retime(scene)
        if short:
            pr.notes.append(short)
    secs = max((b.start + b.duration for b in a.blocks), default=0.0) + float(a.tail)      # task 0962: as Film length says
    from .lifting_plan import PIECE
    n = len({PIECE.sub("", st.label) for st in pr.steps})      # a long luff / telescope in pieces is ONE step (0483 B7 row 6)
    L.message = (f"Lift path: {n} step{'s' if n != 1 else ''} ({len(a.blocks)} joint moves), {secs:.0f} s, in the animation "
                 f"'{a.name}' (6 Animation). "
                 + " ".join(pr.notes)).strip()
    return pr


ROLE_WORDS = {"luff": "luff", "tele": "telescope", "second": "fold", "hoist": "hoist", "slew": "slew",
              "travel": "travel"}


def block_word(role: str | None, joint: str) -> str:
    """The word that tells a step's joints apart in its blocks' names: "Lift · Luff / telescope 2/6 luff" and "… 2/6
    telescope" (hunt 10 row 22: both had the same name)."""
    return ROLE_WORDS.get(role or "", joint.lower())


def _write(scene, crane, load, pr):
    """The steps as "Move joint" steps of the path's animation (made, or its own steps replaced)."""
    s = scene.fresing
    from . import animation
    a = path_anim(scene)
    if not is_proposed(a):
        a = s.animations.add()
        a.name = animation.unique_name(scene, f"Lift {load.name}" if load is not None else f"Lift {crane.name}")
        a.tail = 1.0
        a.quality, a.out_resolution, a.out_format = "preview", "hd", "presentation"
    a.blocks.clear()
    p = lifting.prefix(crane)
    role = {n: r for r, n in lifting.rig_of(crane).role.items()}
    t, fps = 0.0, animation.fps_of(a)
    for st, least in zip(pr.steps, pr.least or [0.0] * len(pr.steps)):
        st.seconds = P.whole(t, st.seconds, fps)
        found = [(name, v, joints.find(scene, p + name)) for name, v in st.values.items()]
        found = [(name, v, j) for name, v, j in found if j is not None]
        for name, v, j in found:
            b = a.blocks.add()
            b.kind = "JOINT"
            b.name = PREFIX + st.label + (f" {block_word(role.get(name), name)}" if len(found) > 1 else "")
            b.joint = j.name
            b.start, b.duration = round(t, 2), st.seconds
            b.easing = st.easing
            b.lift_base, b.lift_least = st.seconds, least
            b.use_from = name not in st.before
            if not b.use_from:                              # (task 0852m: lower than where the hook hangs now)
                if j.kind == "ROTATE":
                    b.from_angle = math.radians(st.before[name])
                else:
                    b.from_dist = st.before[name] / 1000.0
            if j.kind == "ROTATE":
                b.to_angle = math.radians(v)
            else:
                b.to_dist = v / 1000.0
        t = round(t + st.seconds, 2)
    a.blocks_index = 0
    s.animations_index = list(s.animations).index(a)
    return a


def speeds_of(scene, crane) -> dict:
    """{joint (file name): °/s or mm/s} of the crane's joints whose Real speed is known (4 Motion > Joints; task 0856e)."""
    from . import real_speed
    p = lifting.prefix(crane)
    out = {}
    for j in scene.fresing.joints:
        v = real_speed.speed_of(j) if j.name.startswith(p) else 0.0
        if v > 0.0:
            out[j.name[len(p):]] = math.degrees(v) if j.kind == "ROTATE" else v * 1000.0
    return out


def use_animation(scene, name: str) -> None:
    """Check along one of the project's own animations (poses, steps) instead of a proposed path."""
    L = lifting.plan(scene)
    L.path_anim = name
    L.path_result = ""
    L.message = f"Lift path: the checks go along '{name}'." if name else ""


# ---------------------------------------------------------------------------------------------------------------------
# along the path

LATER = ("machine_ramp", "lift_ground", "lift_base", "lift_least")       # steps' settings newer than the checks (0856e, 0852m)


def _fp(anim) -> str:
    """The animation's steps as text: a change of a step makes the checks out of date."""
    rows = []
    for b in anim.blocks:
        row = []
        for p in b.bl_rna.properties:
            if p.identifier in ("rna_type", "ramp_typed") or p.type in ("POINTER", "COLLECTION"):
                continue
            v = getattr(b, p.identifier)
            if p.identifier in LATER and not v:                # (not there when older checks were made)
                continue
            row.append(round(v, 6) if isinstance(v, float) else (tuple(v) if hasattr(v, "__len__") and
                                                                  not isinstance(v, str) else v))
        rows.append(row)
    return json.dumps(rows, default=lambda x: list(x) if hasattr(x, "__iter__") else str(x))


def _key_now(scene, crane, load, anim) -> str:
    try:
        if SEA.on(scene):                    # task 0833d: another frame moves the ship, not the plan
            from . import vessel_motion
            from . import lifting_ship_rows as SHIP
            place, *own = lifting._key(scene, crane, load)[2:]
            return json.dumps((crane.name, _fp(anim), anim.fps, repr(own),
                               repr(_plan_key(scene, crane, load, rest=True)), vessel_motion.motion_key(scene, seabed=False),
                               scene.render.fps / scene.render.fps_base,
                               *SHIP.live_key(scene, crane), *SHIP.load_key(scene, crane, load)), default=str)   # (0858e: winch, limits, CoG)
        k = (crane.name, _fp(anim), anim.fps, repr(lifting._key(scene, crane, load)[2:]),
             repr(_plan_key(scene, crane, load)))
    except Exception:  # noqa: BLE001
        return ""
    return json.dumps(k, default=str)


def reader(scene, crane, *, clip=True):
    """(values at a frame, the key frames, (first, last frame)) of the crane's driven joints along the built
    animation: read from their keys, no frame is set."""
    from . import paths
    p = lifting.prefix(crane)
    curves, still = {}, {}
    keys = set()
    for j in scene.fresing.joints:
        if not j.name.startswith(p) or j.follows or j.motion is None:
            continue
        name = j.name[len(p):]
        f = 180.0 / math.pi if j.kind == "ROTATE" else 1000.0
        fc = next((c for c in paths._fcurves(j.motion) if c.data_path == joints.COUPLING_PATH), None)
        if fc is None or len(fc.keyframe_points) == 0:
            still[name] = joints.get_value(j) * f
            continue
        curves[name] = (fc, f)
        keys |= {float(k.co[0]) for k in fc.keyframe_points}

    from . import lifting_landing
    free = lifting_landing.clipped(scene, crane)       # task 0852m: while the load stands, as when it comes free

    def at(frame: float) -> dict:
        out, frame = dict(still), free(frame) if clip else frame
        for n, (fc, f) in curves.items():
            out[n] = float(fc.evaluate(frame)) * f
        return out
    return at, sorted(keys), (float(scene.frame_start), float(scene.frame_end))


def check(scene, crane=None, load=None, build: bool = True, reference: bool = False) -> dict:
    """Build the path's animation and work out every check along it: the result (also kept on the plan)."""
    from ..core.lifting_ship_path import run
    return run(check_steps(scene, crane, load, build, reference))


def check_steps(scene, crane=None, load=None, build: bool = True, reference: bool = False):
    """``_check_steps``, every part of it written in the units of its start: the user may pick others while it works."""
    from ..core import units as U
    said, gen = U.current(), _check_steps(scene, crane, load, build, reference)
    try:
        while True:
            with U.using(said):
                try:
                    share = next(gen)
                except StopIteration as stop:
                    return stop.value
            yield share
    finally:
        gen.close()


def _check_steps(scene, crane, load, build: bool, reference: bool):
    """``check`` in parts: a generator that gives the share done (0 … 1) and returns the result. On land it comes to its end
    without a stop. At sea (task 0858e) everything but the waves after the film and the ship's rows is kept first – those say they
    are not looked at yet –, then it works at them, with numbers only; closed before its end (Cancel) that stays."""
    from . import animation
    from . import lifting_ship_rows as SHIP
    crane, load = _crane_and_load(scene, crane, load)
    L = lifting.plan(scene)
    a = path_anim(scene)
    if crane is None:
        raise ValueError("No crane yet: place one under Equipment.")
    if a is None:
        raise ValueError("No lift path yet: Propose the steps, or pick one of your animations.")
    lifting.check_joints(scene, crane)
    from . import lifting_landing
    stood = lifting_landing.standing(load)
    gnd = ground_row(scene, load, force=True)       # task 0490: the load at the pick, before the path is built
    t_build, wrong, landed = 0.0, [], None
    if build or scene.fresing.anim_baked != a.name:
        t0 = time.perf_counter()
        s = scene.fresing
        s.animations_index = list(s.animations).index(a)
        built = animation.bake(scene, a)
        wrong = [w for w in built.get("warnings", []) if w.endswith("Propose again")]     # task 0852m
        landed = lifting_landing.LAST.get("seen", []) if not lifting_landing._others_move(a) else None
        t_build = time.perf_counter() - t0
    if landed is None:
        landed = lifting_landing.look_again(scene, crane, load, a) if load is not None else []
    at_vals, keys, (f0, f1) = reader(scene, crane)
    from . import cable_lift, lifting_zones
    cable = cable_lift.load_key(scene, crane)
    ends = lifting_landing.span(scene, crane)
    keys = [*keys, *(x for x in ends if x is not None)]
    if cable:
        # A support can take the cable for a single picture between two identical crane poses.
        keys.extend(range(int(f0), int(f1) + 1))

    free = lifting_landing.clipped(scene, crane)
    loads = {}

    def pose_at(t):
        if cable:
            return at_frame(scene, crane, load, ck, t)
        if ends == (None, None):
            return ck
        # The pose can change continuously, the load only twice.
        hangs = free(t) == t
        if hangs not in loads:
            loads[hangs] = at_frame(scene, crane, load, ck, t)
        return loads[hangs]

    sea = None
    if SEA.on(scene):                               # task 0833d: the ship moves under the lift
        try:
            sea = SEA.Clearance(scene, crane, load, (f0, f1))
            blind = None
        except Exception as exc:  # noqa: BLE001 - a part without a mesh: grey with the reason, as on land
            blind = P.grey("CLR", str(exc).rstrip(".").lower())
        ck = checks(scene, crane, load, clearance=False)

        def rows_at(t):
            v = at_vals(t)
            return P.ordered({r.id: r for r in pose_at(t).at(v) + [blind or sea.row(v, t)]})
    else:
        ck = checks(scene, crane, load)

        def rows_at(t):
            return pose_at(t).at(at_vals(t))
    t0 = time.perf_counter()
    found = P.search(rows_at, f0, f1, keys=keys, step=0.01, inner=1,
                     spacing=max(float(a.fps) / 5.0, 1.0))          # the grid at least every 0.2 s
    for cid, row in found.worst.items():
        if row.t is not None and not (sea is not None and cid == "CLR"):         # (the ship moves on while the load stands)
            row.t = free(row.t)
    from . import lifting_room
    # The hook continues to move while the load stands. Do not clip its travel.
    raw = reader(scene, crane, clip=False)[0]
    times = [t for t in keys if f0 <= t <= f1] + [t for t, _ in found.moments]
    room = lifting_room.check(scene, crane, load, raw, times)
    if room is not None:
        found.worst[room.id] = room
        if room.t is not None:
            found.moments.append((room.t, room.status))
            found.moments.sort()
    t_search = time.perf_counter() - t0
    if stood and (landed or not wrong):              # (the film shown stood on the ground: both ends are looked at below)
        gnd = None
    land = landing_row(load, landed)                 # task 0962: what the load stands on moved since it was proposed
    if land is not None:
        gnd = land if gnd is None else dataclasses.replace(gnd, words=f"{gnd.words} {land.words}")
    out = {"key": _key_now(scene, crane, load, a), "keys": keys_print(scene, crane), "anim": a.name,
           "crane": crane.name, "sees": SEES, "rules": RULES, "tail": round(float(a.tail), 4),
           "load": load.name if load is not None else "", "frames": [f0, f1],
           "rows": [r.to_dict() for r in P.ordered(found.worst)] + ([gnd.to_dict()] if gnd is not None else []),
           "moments": sorted([[round(t, 3), st] for t, st in found.moments] + [[x["t"], core.RED] for x in landed]),
           "evaluations": found.evaluations, "seconds": round(t_search, 4), "build_seconds": round(t_build, 3)}
    try:
        with SEA.level(scene):                       # (at sea: as the lift is on a still sea, whatever frame is shown)
            out["view"] = lifting_zones.path_view(scene, crane, load, at_vals, f0, f1, found)
    except Exception as exc:  # noqa: BLE001 - the plan sheet then draws the pose shown
        out["view_error"] = str(exc)
    if reference:
        t0 = time.perf_counter()
        frames = np.arange(f0, f1 + 0.5)
        ref = P.every(rows_at, frames)
        reference_hit = lifting_room.check(scene, crane, load, raw, frames, every=True)
        if reference_hit is not None:
            ref.worst[reference_hit.id] = reference_hit
        out["every"] = {"evaluations": ref.evaluations, "seconds": round(time.perf_counter() - t0, 4),
                        "rows": [r.to_dict() for r in P.ordered(ref.worst)]}
    from ..core import units as U
    out["units"] = U.current().as_units()         # task 0536k: the rows' words are in these (the plan sheet rewrites them)
    st = SHIP.stand(scene, crane)                 # task 0858e: the ship's own rows, in slices
    clr, scene_name = found.worst.get("CLR") if sea is not None else None, scene.name
    if st is not None or clr is not None:
        base = [P.Row.from_dict(r) for r in out["rows"]]
        base = [(SHIP.crane_use_at_sea(r, scene, crane, st) if st is not None else r).to_dict() for r in base]
        ship = SHIP.along(scene, crane, load, a, at_vals, f0, f1) if st is not None else iter(())
        waves = sea.steps(at_vals, found) if clr is not None else iter(())

        def keep(clearance, six, more=()):
            out["rows"] = _in_order([clearance.to_dict() if clearance is not None and r["id"] == "CLR" else r for r in base], six)
            _keep(scene_name, out, found, t_search, [*wrong, *more])
        later, six, got = "The sea is not looked at yet", [], None
        first, begun = next(ship, None), False    # (what it needs of the scene is read here …)
        if first is not None:
            six = SHIP.greys(SHIP.NOT_YET)
        if clr is not None:                       # the waves after the film (task 0833d)
            try:
                share, begun = next(waves), True  # (… and here)
                keep(SHIP.cut_short(clr), six, [later])
                yield 0.0
                got = yield from SHIP.SP._share(waves, 0.0, 0.3 if first is not None else 1.0)
            except StopIteration as stop:
                got = stop.value
            clr = SEA.after_film(clr, got)
        if first is not None:
            keep(clr, six, [later])
            yield 0.3 if begun else 0.0
            try:
                more = yield from SHIP.SP._share(ship, 0.3 if begun else 0.0, 1.0)
            except (ValueError, lifting.LR.ReachError) as exc:
                more = {"rows": SHIP.greys(str(exc).rstrip(".")), "how": {}}
            six = more["rows"]
            out["ship"] = {k: more[k] for k in ("how", "poses", "seconds") if k in more}
            out["moments"] = sorted(out["moments"] + [[r.t, r.status] for r in six if r.t is not None])
        keep(clr, six)
        return out
    _keep(scene_name, out, found, t_search, wrong)
    return out


def _in_order(rows: list, more: list) -> list:
    """The rows (dicts) with ``more`` ([P.Row]) where the table's order has them; the ground's row stays last."""
    own = {r["id"]: P.Row.from_dict(r) for r in rows if r["id"] != GROUND}
    own.update({r.id: r for r in more})
    return [r.to_dict() for r in P.ordered(own)] + [r for r in rows if r["id"] == GROUND]


def _keep(scene_name: str, out: dict, found, t_search: float, wrong) -> None:
    """The result of a check, kept on the plan, with its sentence."""
    scene = bpy.data.scenes.get(scene_name)
    if scene is None:                             # (removed while the check ran)
        return
    L = lifting.plan(scene)
    L.path_result = json.dumps(out, default=float)
    drawn = [P.Row.from_dict(r) for r in out["rows"]]
    worst = P.worst_of(drawn)
    words = "" if worst == core.NOT_CHECKED else f" ({core.STATUS_WORDS[worst].lower()})"
    L.message = (f"Checked along '{out['anim']}': {P.headline(drawn)}{words}, "
                 f"{found.evaluations} moments worked out in {t_search * 1000:.0f} ms." + "".join(f" {w}." for w in wrong))


def result(scene) -> dict | None:
    L = lifting.plan(scene)
    try:
        return json.loads(L.path_result) if L.path_result else None
    except ValueError:
        return None


def rows(scene, reason=None) -> list:
    """Only show the stored values while their inputs still match. A stale frame is no Go there target."""
    r = result(scene)
    if not r:
        return []
    if reason is None:
        reason = stale_reason(scene)
    return [P.grey(d["id"], reason) if reason else P.Row.from_dict(d) for d in r.get("rows", [])]


def keys_print(scene, crane) -> str:
    """The built keys of the crane's driven joints as text (0380 row 11: a key changed by hand in the timeline or the
    Graph Editor left the checks as they were)."""
    from . import paths
    p = lifting.prefix(crane)
    rows = []
    for j in scene.fresing.joints:
        if not j.name.startswith(p) or j.follows or j.motion is None:
            continue
        fc = next((c for c in paths._fcurves(j.motion) if c.data_path == joints.COUPLING_PATH), None)
        if fc is None or not fc.keyframe_points:
            rows.append([j.name, round(joints.get_value(j), 7)])
            continue
        keys = [(round(k.co[0], 4), round(k.co[1], 7), k.interpolation,
                 tuple(round(x, 7) for x in k.handle_left), tuple(round(x, 7) for x in k.handle_right))
                for k in fc.keyframe_points]
        rows.append([j.name, fc.mute, fc.extrapolation, keys])
    return json.dumps(rows, default=str)


SEES = 3                               # what the clearance looks at: 1 = the ship, the quay, halls, trees too (task 0852l),
                                       # 2 = at sea the ship's motion between them (task 0833d), 3 = a crane on a vessel: her
                                       # own rows C11 – C16, the rope the winch pays out in the clearance (task 0858e)
OLDER_WORDS = ("checked before the clearance counted the quay, the ship and her deck cargo, halls, fences and trees – "
               "Check along the path again")
OLDER_SHIP_WORDS = "checked before the ship's own rows (chart at sea, rope lean, winch) were there – Check along the path again"
OLDER_SEA_WORDS = "checked before the clearance followed the ship's motion – Check along the path again"

RULES = 4                              # task 0962: the rules the rows along a path are worked out by. Raise it when a row would
                                       # come out otherwise: a path checked before is then out of date
OLDER_RULES_WORDS = "checked by the rules of an older version – Check along the path again"


def _saw_less(scene) -> bool:
    r = result(scene) or {}
    need = 1
    if SEA.on(scene):
        from . import lifting_ship_rows as SHIP
        crane = next((c for c in lifting.plan(scene).cranes if c.name == r.get("crane")), None)
        need = 3 if SHIP.stand(scene, crane) is not None else 2
    return int(r.get("sees", 0)) < need


def older(scene) -> bool:
    """The path was checked by a version whose clearance did not look at the surroundings, or at sea not at the ship's
    motion, or by older rules (``RULES``): once "check again"."""
    r = result(scene)
    return r is not None and (_saw_less(scene) or int(r.get("rules", 0)) < RULES)


def older_words(scene) -> str:
    if not _saw_less(scene):
        return OLDER_RULES_WORDS
    return {1: OLDER_SEA_WORDS, 2: OLDER_SHIP_WORDS}.get(int((result(scene) or {}).get("sees", 0)), OLDER_WORDS)


def stale_reason(scene, crane=None, load=None) -> str:
    """Match the lift being shown, including an explicit selection on a sheet."""
    r = result(scene)
    if r is None:
        return ""
    if older(scene):
        return older_words(scene)
    crane, load = _crane_and_load(scene, crane, load)
    a = path_anim(scene)
    again = " – Check along the path again"
    if crane is None or crane.name != r.get("crane") or (load.name if load else "") != r.get("load"):
        return "a different crane or load is selected" + again
    if a is None or a.name != r.get("anim"):
        return "the path changed" + again
    key = _key_now(scene, crane, load, a)
    if not key or key != r.get("key"):
        if load is not None and load.rig_state == "HUNG":
            from . import lifting_rig as RG
            reason = RG.changed_reason(scene, load)
            if reason:
                return reason + " – Hang on the hook again, then Check along the path again"
        return "the path, crane, load or ground changed" + again
    if r.get("tail") is not None and abs(float(r["tail"]) - float(a.tail)) > 1e-4:
        return "the end hold changed" + again
    if scene.fresing.anim_baked == a.name:
        if r.get("frames") != [scene.frame_start, scene.frame_end]:
            return "the film length changed" + again
        if r.get("keys") is not None and keys_print(scene, crane) != r["keys"]:
            return "the crane's keys changed" + again
    return ""


def stale(scene, crane=None, load=None) -> bool:
    return bool(stale_reason(scene, crane, load))


def go_to(scene, check_id: str) -> float | None:
    """Show the worst moment of a check (its frame): the frame, or None."""
    from . import animation
    r = result(scene)
    row = next((x for x in (r or {}).get("rows", []) if x["id"] == check_id), None)
    if row is None or row.get("t") is None:
        return None
    if scene.fresing.anim_baked != r.get("anim"):
        a = _anim_named(scene, r.get("anim", ""))
        if a is None:
            return None
        s = scene.fresing
        s.animations_index = list(s.animations).index(a)
        animation.bake(scene, a)
    t = min(float(row["t"]), float(scene.frame_end))           # (a film made shorter since: its last frame, task 0930b)
    f = int(math.floor(t))
    scene.frame_set(f, subframe=t - f)
    forget()
    return t


def worst_so_far(scene, frame: float | None = None) -> str:
    """The worst status up to ``frame`` along the checked path (the live status when there is none)."""
    r = result(scene)
    f = scene.frame_current + scene.frame_subframe if frame is None else frame
    live = live_rows(scene, force=True)
    now = P.worst_of(live) if isinstance(live, list) else core.NOT_CHECKED
    if r is None or scene.fresing.anim_baked != r.get("anim"):
        return now
    if stale(scene):
        return core.worst_status([core.NOT_CHECKED, now])
    return core.worst_status([P.worst_so_far([tuple(m) for m in r.get("moments", [])], f), now])


# ---------------------------------------------------------------------------------------------------------------------
# the lift data box (a label with live fields on the hook block)

def _hook_part(scene, crane):
    from . import logic, sheet
    data = lifting.item_at(lifting.path_of(crane)).data
    m = sheet.Model(scene, lifting.sheet_of(data), root=crane.root, prefix=lifting.prefix(crane))
    from . import lifting_hook_choice as HC
    hits = m.by_name.get(HC.assembly(crane), [])               # (the hook in use: a loader crane has two, task 0833e)
    if not hits:
        return None
    ob = hits[0]
    if ob.type != "MESH":
        ob = next((o for o in logic.descendants(ob) if o.type == "MESH"), ob)
    return ob


def data_box_label(scene):
    return next((c for c in scene.fresing.callouts if c.part is not None and c.part.get(DATA_TAG)
                 and c.text == DATA_BOX), None)


def data_box_changed(scene) -> None:
    """The tick: on – a label with the lift's live numbers on the active crane's hook block; off – it goes."""
    if scene is None:
        return
    from . import callouts
    L = lifting.plan(scene)
    have = data_box_label(scene)
    if not L.data_box:
        if have is not None:
            s = scene.fresing
            i = list(s.callouts).index(have)
            have.part.pop(DATA_TAG, None)
            s.callouts.remove(i)
            s.callouts_index = max(0, min(s.callouts_index, len(s.callouts) - 1))
        return
    if have is not None:
        return
    crane = lifting.active_crane(scene)
    part = _hook_part(scene, crane) if crane is not None else None
    if part is None:
        L.message = "Lift data box: the crane's hook block is not found."
        return
    part[DATA_TAG] = crane.name
    callouts.add(scene, part, part.matrix_world.translation, DATA_BOX)
    scene.fresing.callouts_on = True


def live_values(scene, part) -> dict:
    """The numbers the lift data box shows at the frame shown ({} for any other part)."""
    if part is None or not part.get(DATA_TAG):
        return {}
    crane = next((c for c in lifting.plan(scene).cranes if c.name == part.get(DATA_TAG)), None)
    if crane is None:
        return {}
    load = lifting.active_load(scene)
    ro = lifting.readout(scene, crane, load)
    if isinstance(ro, str):
        return {"worst": "–"}
    if ro.gross is None:
        return {"load": None, "radius": ro.radius, "use": None, "hook": ro.height, "worst": ro.words}
    return {"load": core.tonnes(ro.load + ro.rigging), "radius": ro.radius,
            "use": None if ro.use is None else ro.use * 100.0, "hook": ro.height,
            "worst": core.STATUS_WORDS[worst_so_far(scene)]}


# ---------------------------------------------------------------------------------------------------------------------
# the use bar beside the hook

_DRAW = {"handle": None}
BAR_RGB = {core.OK: (0.30, 0.69, 0.31), core.AMBER: (0.98, 0.66, 0.15), core.RED: (0.90, 0.22, 0.21),
           core.NOT_CHECKED: (0.6, 0.6, 0.6)}


def bar_numbers(scene):
    """(C1 use or None, the worst status now, its words) for the bar; None when nothing to draw."""
    crane = lifting.active_crane(scene)
    if crane is None or crane.root is None:
        return None
    rs = live_rows(scene, crane)
    if isinstance(rs, str):
        return None
    c1 = next((r for r in rs if r.id == "C1"), None)
    worst = P.worst_of(rs)
    bad = [r for r in rs if r.status == worst and r.id != "C1"]
    words = f"{TITLE_SHORT.get(bad[0].id, bad[0].id)}: {P.COLOUR[worst]}" if bad and worst in (core.RED, core.AMBER) \
        else ""
    return (c1.use if c1 is not None else None), worst, words


TITLE_SHORT = {"C5": "outriggers", "C6": "tracks", "SETUP": "set-up", "BACK": "backward stability", "C10": "line pull",
               "CLR": "clearance",
               "C2": "sling legs", "C3": "sling legs", "C4": "gear", "C11": "chart at sea", "C12": "rope lean",
               "C13": "winch speed", "C14": "hook motion", "C15": "peak weight", "C16": "swing"}


MARK_R = 0.6                         # m: the set-down marker's ring (task 0490, 0483 B7 row 4)
MARK_RGB = (1.0, 0.55, 0.05, 0.95)


def set_down_marker(scene) -> dict | None:
    """The set-down point's marker (world, m): a ring on the point, a cross in it and a post 1.5 m up – None when
    no point was clicked."""
    L = lifting.plan(scene)
    if not L.has_set_down:
        return None
    c = np.array(tuple(L.set_down), float)
    ring = [tuple(c + MARK_R * np.array([math.cos(a), math.sin(a), 0.0]))
            for a in np.linspace(0.0, 2 * math.pi, 33)]
    k = MARK_R * 0.7
    cross = [[tuple(c + np.array([-k, -k, 0.0])), tuple(c + np.array([k, k, 0.0]))],
             [tuple(c + np.array([-k, k, 0.0])), tuple(c + np.array([k, -k, 0.0]))]]
    post = [tuple(c), tuple(c + np.array([0.0, 0.0, 1.5]))]
    return {"point": tuple(c), "ring": ring, "cross": cross, "post": post}


def _under():
    """The dark under-line colour for texts and lines with no backing (task 0549a3); None = nothing to add."""
    try:
        from . import ui_colours
        return ui_colours.palette().under
    except Exception:  # noqa: BLE001 - no theme / no Blender: draw as before
        return None


def _draw_marker(scene, region, rv3d) -> None:
    m = set_down_marker(scene)
    if m is None:
        return
    import blf
    import gpu
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from gpu_extras.batch import batch_for_shader

    def flat(pts):
        out = [location_3d_to_region_2d(region, rv3d, Vector(p)) for p in pts]
        return [(q.x, q.y) for q in out if q is not None]
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    under = _under()
    lines = [xy for xy in (flat(pts) for pts in [m["ring"], m["post"]] + m["cross"]) if len(xy) >= 2]
    if under is not None:
        gpu.state.line_width_set(6.5)
        for xy in lines:
            b = batch_for_shader(sh, "LINE_STRIP", {"pos": xy})
            sh.uniform_float("color", under)
            b.draw(sh)
    gpu.state.line_width_set(2.5)
    for xy in lines:
        b = batch_for_shader(sh, "LINE_STRIP", {"pos": xy})
        sh.uniform_float("color", MARK_RGB)
        b.draw(sh)
    gpu.state.line_width_set(1.0)
    top = location_3d_to_region_2d(region, rv3d, Vector(m["post"][1]))
    if top is not None:
        blf.size(0, 12)
        if under is not None:
            blf.color(0, *under)
            blf.position(0, top.x + 7, top.y - 1, 0)
            blf.draw(0, "Set-down point")
        blf.color(0, *MARK_RGB)
        blf.position(0, top.x + 6, top.y, 0)
        blf.draw(0, "Set-down point")
    gpu.state.blend_set("NONE")


def _draw_bar():
    ctx = bpy.context
    scene = getattr(ctx, "scene", None)
    if scene is None or not hasattr(scene, "fresing") or not scene.fresing.lifting.cranes:
        return
    region, rv3d = ctx.region, ctx.region_data
    if region is None or rv3d is None:          # task 0533 (T3): a camera view too, never a render
        return
    if not lifting.cog_shown(scene) or not lifting.understood():
        return
    try:
        _draw_marker(scene, region, rv3d)
    except Exception:  # noqa: BLE001 - a drawing never stops the view
        pass
    got = bar_numbers(scene)
    if got is None:
        return
    use, worst, words = got
    crane = lifting.active_crane(scene)
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    try:
        hook = lifting.hook_world(scene, crane)
    except Exception:  # noqa: BLE001
        return
    p = location_3d_to_region_2d(region, rv3d, Vector(hook))
    if p is None:
        return
    import blf
    import gpu
    from gpu_extras.batch import batch_for_shader
    x, y, w, h = p.x + 18, p.y + 10, 90.0, 9.0
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")

    def rect(x0, y0, x1, y1, col):
        b = batch_for_shader(sh, "TRIS", {"pos": [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]}, indices=[(0, 1, 2), (0, 2, 3)])
        sh.uniform_float("color", col)
        b.draw(sh)
    rect(x - 1, y - 1, x + w + 1, y + h + 1, (0.05, 0.05, 0.05, 0.85))
    rect(x, y, x + w, y + h, (0.2, 0.2, 0.2, 0.9))
    if use is not None:
        rect(x, y, x + w * min(max(use, 0.0), 1.0), y + h, (*BAR_RGB[worst], 1.0))
    lim = core.DEFAULT_LIMITS.crane
    rect(x + w * lim - 1, y - 2, x + w * lim + 1, y + h + 2, (1.0, 1.0, 1.0, 0.9))
    blf.size(0, 12)
    text = (f"{use * 100:.0f} %" if use is not None else "no chart") + (f" · {words}" if words else "")
    under = _under()
    if under is not None:
        blf.color(0, *under)
        blf.position(0, x + w + 7, y - 1, 0)
        blf.draw(0, text)
    blf.color(0, 1.0, 1.0, 1.0, 1.0)
    blf.position(0, x + w + 6, y, 0)
    blf.draw(0, text)
    gpu.state.blend_set("NONE")


_HANDLERS = ("load_post", "undo_post", "redo_post")


def register():
    if _DRAW["handle"] is None and not bpy.app.background:
        _DRAW["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw_bar, (), "WINDOW", "POST_PIXEL")
    for h in _HANDLERS:                      # 0380 row 1: undo / redo replace the datablocks the caches pointed at
        lst = getattr(bpy.app.handlers, h)
        if _load_post not in lst:
            lst.append(_load_post)


def unregister():
    if _DRAW["handle"] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW["handle"], "WINDOW")
        _DRAW["handle"] = None
    for h in _HANDLERS:
        lst = getattr(bpy.app.handlers, h)
        if _load_post in lst:
            lst.remove(_load_post)


@bpy.app.handlers.persistent
def _load_post(*_args):
    lifting.forget()                         # its readouts, these checks and the clearance (lifting_zones) with them
