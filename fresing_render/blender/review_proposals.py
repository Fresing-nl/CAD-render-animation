"""What a helper proposes, on cards the user accepts or skips (task 0780; study 0749 sections 3, 9 and 11).

* ``Sink(scene)`` is where the tool layer (``core/helper_tools.py``) hands its proposals: one tool call = one card (a
  joint with its limits is one card), one record per value in the project's review folder (``core/review_store.py``),
  with the value that stands now (``before``), the parts it is about and the checks, filled by the app.
* **Accept** writes the card's values with the app's own functions, reads each one back into its record, checks again
  and leaves ONE undo step. **Skip** changes nothing but the record. **Accept all** takes a run's waiting cards in
  their order, one undo step each, and stops at the first one in doubt.
* A value that is no longer what it was when the card came is said, and nothing is written until Accept is pressed
  again. A card that cannot be done whole is not done at all.
* **Undo:** the scene carries which cards of this session are accepted (``ACCEPTED``), so Ctrl+Z takes a card back to
  waiting and a redo accepts it again – the change and its card always agree.
* Nothing here is saved in the project but that stamp; the records lie beside it. An unsaved project keeps them in
  memory until it is saved.
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core import helper_tools as H
from ..core import review_checks as C
from ..core import review_store as RS
from ..core import review_things as T
from ..core import review_try as RT_CORE
from ..core.words import plural

ACCEPTED = "fr_rv_accepted"            # on the scene: the ids of this session's accepted cards (undo goes with it)
WAITING, DONE, SKIPPED = "waiting for the user", "accepted", "skipped"
LIMITS = ("rot_min", "rot_max", "slide_min", "slide_max")
SCENE_FIELDS = {"light_look": "looks.light_look", "background": "scene.surroundings",
                "sun_elevation": "scene.surroundings"}
STORE_LEVEL = {H.EVERY_STEP: "each_step", H.STOPS_IN_DOUBT: "stop_at_doubt"}
APPS = {"mcp:claude-desktop": "Claude Desktop", "mcp:claude-code": "Claude Code", "rules": "the app",
        "lesson": "a lesson"}

S: dict = {}


class No(Exception):
    """Why a card cannot be done now, in words for its line."""


def _clean() -> None:
    S.update(cards={}, runs={}, order=[], open="", said="", held=[], wrote={}, kept=set(), folder="", busy=False)


_clean()


def by(helper: str) -> str:
    """Who proposed it, as a person reads it: "Claude Desktop", "the app"."""
    if helper in APPS:
        return APPS[helper]
    kind, _, name = helper.partition(":")
    if kind == "note":
        return "Film note"
    if kind == "app" or not name:
        return "the app"
    return name.replace("-", " ").replace("_", " ").strip().capitalize() or "a helper"


# ------------------------------------------------------------------------------------------------ the records

def _keep(scene, event: str, id: str, body: dict) -> None:
    """One line into the review folder; held in memory while there is no folder to write to (said on the card)."""
    S["held"].append((event, id, body))
    _write_held(scene)


def _write_held(scene) -> None:
    from . import review_things as R
    if not S["held"]:
        return
    try:
        if not R.may_write():
            raise RS.Refused("This project is open to look at only: the change list is not written")
        store = R.store(scene)                  # (never another project's folder: refused in words, task 0835h)
        while S["held"]:
            try:
                store.append(*S["held"][0])
            except UnicodeError as exc:         # no file can ever hold it: it never stands in the way of the next lines
                print("Fresing Render: a line of the change list was not written:", exc)
            S["held"].pop(0)
        S["folder"] = ""
        _warm_changes()
    except (RS.Refused, OSError) as exc:
        S["folder"] = str(exc)


def changes(scene, state: str) -> list:
    """The records of the change list for a helper: this session's own and what the review folder holds."""
    from . import review_marks
    store, _why = review_marks._store(scene)
    rows: dict = {}
    for ln in list(store.lines() if store is not None else ()) + [dict(b, e=e, id=i) for e, i, b in S["held"]]:
        if ln["e"] == "record":
            rows[ln["id"]] = {"id": ln["id"], "title": ln.get("title", ""), "state": ln.get("state", ""),
                              "thing": ln["thing"].get("name", "") if isinstance(ln.get("thing"), dict) else "",
                              "field": ln.get("field", "")}
        elif ln["e"] == "record.set" and ln["id"] in rows:
            rows[ln["id"]]["state"] = ln.get("state", "")
    return [r for r in rows.values() if state in ("all", "", r["state"])]


# ------------------------------------------------------------------------------------------------ what a proposal is about

def _anim(scene, name: str):
    a = scene.fresing.animations.get(name)
    if a is None:
        raise No(f"The animation '{name}' is not in the project (any more)")
    return a


def target(scene, thing: str, field: str, new=()) -> tuple:
    """(kind, the scene's item, inside) of a proposal that sets a value. ``new`` = the joints an earlier record of the
    same card makes (their item is None: not there yet). Refused in words when there is no such value."""
    from . import helper
    s = scene.fresing
    if thing == "scene":
        if field in SCENE_FIELDS:
            return "function", scene, None
        raise H.Refused(f"The scene has no value '{field}' a helper may propose: {', '.join(SCENE_FIELDS)}.")
    if field == "answer":
        return "note", None, None
    if field in ("fin_captions", "built"):
        if s.animations.get(thing) is None:
            raise H.Refused(f"No animation named '{thing}'.")
        return "animation", s.animations[thing], None
    if field in ("hide_render", "material"):
        if not helper.objects(scene, thing):
            raise H.Refused(f"No part named '{thing}'.")
        return "part", None, None
    if field in LIMITS or field == "parts":
        if thing in new:
            return "joint", None, None
        j = s.joints.get(thing)
        if j is None:
            raise H.Refused(f"No joint named '{thing}'.")
        if field in LIMITS and field.startswith("rot") != (j.kind == "ROTATE"):
            raise H.Refused(f"'{thing}' {'turns' if j.kind == 'ROTATE' else 'slides'}: it has no {field}.")
        return "joint", j, None
    for kind, items in (("joint", s.joints), ("cylinder", s.cylinders), ("lead", s.lead_motions)):
        if field in RT_CORE.FIELDS[kind] and items.get(thing) is not None and field not in ("value", "flip", "axis"):
            return kind, items[thing], None
    if field in ("start", "duration", "cut_camera") and thing.startswith("film-step:"):
        from . import review_things
        found = [t for t in review_things.things(scene, "step", sure=False)
                 if t.id and t.id == thing[10:]]
        if len(found) != 1 or not found[0].ref.enabled:
            raise H.Refused("The film step is missing or ambiguous")
        b = found[0].ref
        if field == "cut_camera" and (b.kind != "CAMERA" or b.camera_mode != "CUT" or not b.camera):
            raise H.Refused("This step no longer cuts to a camera")
        if field == "start" and b.start_rule != "AT" or field == "duration" and b.length_rule != "OWN":
            raise H.Refused("This time is calculated by the film")
        return "step", b, found[0].inside
    if field in ("start", "duration", "easing", "enabled", "to"):
        from .review_motions import _step_words
        found = [(a, b) for a in s.animations for b in a.blocks if _step_words(scene, b) == thing]
        if len(found) == 1:
            return "step", found[0][1], found[0][0]
        if found:
            raise H.Refused(f"{len(found)} steps are called '{thing}': a helper cannot tell which one.")
    raise H.Refused(f"'{thing}' has no value '{field}' that a helper may propose.")


def _step_field(scene, b, field: str) -> str:
    if field != "to":
        return field
    j = scene.fresing.joints.get(b.joint)
    if b.kind != "JOINT" or j is None:
        raise H.Refused("Only a Move joint step has a target a helper may propose.")
    return "to_angle" if j.kind == "ROTATE" else "to_dist"


def read(scene, thing: str, field: str):
    """The value as it stands now, in the app's own units (None: there is none yet)."""
    from ..core import studio
    from . import animation, build, helper, joints
    s = scene.fresing
    kind, ref, _inside = target(scene, thing, field)
    if kind == "function":
        if field == "light_look":
            return next((k for k in studio.LOOKS if studio.look_matches(k, s)), "")
        return getattr(s, field) if field == "background" else float(getattr(s, field))
    if kind == "note":
        return None
    if field == "built":
        return s.anim_baked == thing and not animation.is_stale(scene)
    if field == "hide_render":
        return all(bool(o.hide_render) for o in helper.meshes(scene, helper.objects(scene, thing)))
    if field == "material":
        looks = set()
        for o in helper.meshes(scene, helper.objects(scene, thing)):
            g = s.groups.get(str(o.get(build.PROP_GROUP, "")))
            looks.add((g.material, g.color, round(float(g.wear), 4)) if g is not None else ("", "", 0.0))
        return [list(x) for x in sorted(looks)]
    if field == "parts":
        return sorted({str(o.get(build.PROP_NAME, o.name)) for o in joints.members(ref)})
    if field in LIMITS:
        return float(getattr(ref, field)) if ref.use_limits else None
    if field == "cut_camera":
        from . import review_ai
        return review_ai.camera_value(ref.camera)
    if kind == "step":
        field = _step_field(scene, ref, field)
    v = getattr(ref, field)
    return v if isinstance(v, (bool, str)) else float(v)


def _unit(field: str, spec=None) -> str:
    if field.startswith("rot_") or field.endswith("_angle"):
        return "deg"
    if field.startswith("slide_") or field in ("full_stroke", "closed_length"):
        return "mm"
    return "s" if field in ("start", "duration", "seconds") else ""


def words(field: str, v) -> str:
    """A value as the card shows it."""
    if v is None:
        return "none yet"
    if field == "cut_camera":
        return v["name"]
    if field == "material":
        if isinstance(v, dict):
            return v["material"].replace("_", " ") + (f" {v['colour']}" if v.get("colour") else "")
        names = [(m.replace("_", " ") + " " + c).strip() or "no look" for m, c, _w in v]
        return names[0] if len(names) == 1 else f"{len(names)} looks"
    if field == "parts":
        return C.listed(v) if isinstance(v, list) else str(v)
    if field == "hide_render":
        return "hidden" if v else "shown"
    if field == "sun_elevation":
        return f"{float(v):g}°"
    if isinstance(v, dict):
        return ""
    return RT_CORE.show(_unit(field), v)


def _link(scene, rec: dict) -> dict:
    """The link of a record's thing. Before it is accepted nothing gets an id: a skipped card leaves the project as it
    was."""
    from ..core import functions as F
    from . import helper
    from . import review_things as R
    p = rec["p"]
    give = rec["state"] == DONE
    if rec["op"] == "make":
        make = p["value"]["make"]
        s = scene.fresing
        if make in ("world_edits", "world_take_back"):
            return R.link_to(scene, "function", F.FUNCTIONS["scene.world_ai"])
        if make == "queue_job":
            return R.link_to(scene, "function", F.FUNCTIONS["queue.video" if p["value"]["kind"] == "ANIMATION"
                                                            else "queue.still"])
        inside = None
        if make == "step":
            a = s.animations.get(p["value"]["animation"])
            inside = R.link_to(scene, "animation", a, give=give) if a is not None else None
            if give and a is not None:
                return R.link_to(scene, "step", a.blocks[len(a.blocks) - 1], a)
        elif give:
            item = {"joint": s.joints, "cylinder": s.cylinders, "camera": scene.objects, "scene": s.shots,
                    "animation": s.animations}.get(make)
            ref = item.get(rec["made"]) if item is not None else s.callouts[len(s.callouts) - 1]
            if ref is not None:
                return R.link_to(scene, make, ref)
        return T.link(make, "", p["thing"], inside)
    kind, ref, inside = target(scene, p["thing"], p["field"], () if give else rec["new"])
    if kind == "function":
        return R.link_to(scene, "function", F.FUNCTIONS[SCENE_FIELDS[p["field"]]], field=p["field"])
    if kind == "note":
        return R.link_to(scene, "function", F.FUNCTIONS["motion.review"], field="answer")
    if kind == "part":
        ob = helper.objects(scene, p["thing"])[0]
        return R.link_to(scene, "part" if ob.type == "MESH" else "assembly", ob, give=give)
    if ref is None:
        return T.link("joint", "", p["thing"], field=p["field"])
    return R.link_to(scene, kind, ref, inside, p["field"], give=give)


def _objects(scene, p: dict) -> list:
    """The parts a proposal is about."""
    from . import helper, joints
    v = p["value"]
    names = []
    if isinstance(v, dict) and "make" in v:
        names = v.get("parts") or [v[k] for k in ("barrel", "rod", "part") if v.get(k)]
        if v["make"] == "step" and scene.fresing.joints.get(v["joint"]) is not None:
            return joints.members(scene.fresing.joints[v["joint"]])
    elif p["field"] in ("hide_render", "material"):
        names = [p["thing"]]
    elif p["field"] == "parts":
        names = [v]
    elif scene.fresing.joints.get(p["thing"]) is not None and p["field"] in LIMITS:
        return joints.members(scene.fresing.joints[p["thing"]])
    return [o for n in names for o in helper.objects(scene, n)]


# ------------------------------------------------------------------------------------------------ checks before Accept

def _left(name: str, got: dict) -> list:
    out = []
    if got["left_behind"]:
        n = got["left_behind"]
        out.append(C.check("left_behind", C.PROBLEM, f"Left behind: {C.listed(n)} "
                           f"{'stays' if len(n) == 1 else 'stay'} where {'it was' if len(n) == 1 else 'they were'} "
                           f"when '{name}' moves"))
    else:
        out.append(C.fine("left_behind", "Nothing that was close stays behind"))
    if got["off_rail"]:
        out.append(C.check("limits", C.PROBLEM, f"It runs {got['off_rail']['by_mm']} mm off {got['off_rail']['part']}"))
    return out


def _would_move(scene, kind: str, name: str, objs: list, origin, d, lo, hi) -> list:
    """The parts taken along the axis in numbers only (the project is not touched): what would stay behind."""
    from . import helper, logic
    from . import review_motions as RM
    if lo is None or hi is None:
        lo, hi = 0.0, (math.radians(30) if kind == "ROTATE" else
                       max(0.05, 0.3 * max(helper.box(scene, objs)[1])))
    with logic.awake(scene):
        geo = RM.geo_of(scene)
        m0 = geo.mats()
    moving = {o.name for o in helper.meshes(scene, objs)}
    idx = [i for i, n in enumerate(geo.names) if n in moving]
    if not idx:
        return [C.check("nothing_moves", C.PROBLEM, "It moves nothing that is shown")]
    v = hi if abs(hi) >= abs(lo) else lo
    o = Vector(origin)
    t = Matrix.Translation(d * v) if kind == "SLIDE" else \
        Matrix.Translation(o) @ Matrix.Rotation(v, 4, d) @ Matrix.Translation(-o)
    m1 = m0.copy()
    m1[idx] = np.array(t) @ m0[idx]
    return _left(name, helper.measure(scene, geo, m0, m1, np.array(d) if kind == "SLIDE" else None))


def _pre_checks(scene, recs: list) -> list:
    """What the app can say about a card before anything is changed."""
    from . import animation, helper, joints
    from . import review_motions as RM
    from . import review_try as RT
    out: list = []
    first = recs[0]["p"]
    v = first["value"]
    lims = {r["p"]["field"]: r["p"]["value"] for r in recs if r["p"]["field"] in LIMITS}
    lo = next((x for f, x in lims.items() if f.endswith("min")), None)
    hi = next((x for f, x in lims.items() if f.endswith("max")), None)
    if isinstance(v, dict) and v.get("make") == "joint":
        origin, d, _ref = helper.joint_axis(scene, v)
        objs = [o for n in v["parts"] for o in helper.objects(scene, n)]
        return _would_move(scene, v["kind"], first["thing"], objs, origin, d, lo, hi)
    if first["field"] == "parts":
        j = joints.find(scene, first["thing"])
        objs = joints.members(j) + [o for r in recs for o in helper.objects(scene, r["p"]["value"])]
        o, d = joints.axis_world(j)
        lim = joints.limits(j) if j.use_limits and not joints.is_motor(j) else (None, None)
        return _would_move(scene, j.kind, j.name, objs, o, d, *lim)
    if first["field"] in LIMITS:
        j = joints.find(scene, first["thing"])
        if RT.blocked(scene) or animation.has_keys(scene):
            return [C.check("limits", C.LOOK, "Not tried on the model now: a try is open or an animation is built")]
        try:
            for f, x in lims.items():                      # one value after the other: a try holds one
                j = joints.find(scene, first["thing"])     # (a try may change the joint list)
                RT.open_try(scene, "joint", j, f, x, show=False)
                try:                      # each comes merged already: one line of a kind, but both limits' own remarks
                    said = {(c["id"], c["level"], c["says"] if c["id"] == "limits" else "") for c in out}
                    out += [c for c in RM.checks(scene, RM.find_step(scene, "joint", first["thing"]))
                            if (c["id"], c["level"], c["says"] if c["id"] == "limits" else "") not in said]
                finally:
                    RT.reset_try(scene)
        except RT.TryRefused as exc:
            return [C.check("limits", C.LOOK, f"Not tried on the model: {exc}")]
        said = {c["id"] for c in out if c["level"] != C.FINE}
        out = [c for c in out if c["level"] != C.FINE or c["id"] not in said]
        return sorted(out, key=lambda c: -C.LEVELS.index(c["level"]))      # the worst first
    if first["field"] == "built" and animation.hand_moves(scene, _anim(scene, first["thing"])):
        lines = animation.hand_moves(scene, _anim(scene, first["thing"]))
        return [C.check("limits", C.LOOK, "Build moves your own keys: " + "; ".join(lines))]
    return out


# ------------------------------------------------------------------------------------------------ the sink

class Sink:
    """Where the tool layer hands its proposals (``core.helper_tools.ProposalSink``)."""

    def __init__(self, scene):
        from .helper import Bound
        self._bound = Bound(scene)

    def propose(self, run: H.Run, proposals: list, *, film_fix=None) -> str:
        scene = self._bound.scene
        for p in proposals:
            if tuple(p) != H.PROPOSAL_KEYS:
                raise ValueError(f"a proposal holds only {H.PROPOSAL_KEYS}: {sorted(p)}")
            if not film_fix and (p["field"] == "cut_camera" or
                                 p["field"] in ("start", "duration") and p["thing"].startswith("film-step:")):
                raise H.Refused("Use the film question for this fix")
        proposals = [dict(p, title=RS.clean(p["title"]), why=RS.clean(p["why"])) for p in proposals]
        recs = _records(scene, proposals)
        checks = _pre_checks(scene, recs)
        if run.id not in S["runs"]:
            S["runs"][run.id] = {"id": run.id, "ask": run.ask, "helper": run.helper, "level": run.level, "stop": ""}
            _keep(scene, "run", run.id, RS.run_body(run.ask, run.helper, STORE_LEVEL[run.level]))
        r = S["runs"][run.id]
        r["level"] = run.level
        cid = RS.new_id("c")
        step = 1 + sum(1 for c in S["cards"].values() if c["run"] == run.id)
        card = {"id": cid, "scene": scene.session_uid, "run": run.id, "step": step, "records": recs, "state": WAITING, "checks": checks,
                "title": recs[0]["p"]["title"], "notes": [], "said": "", "why": ""}
        if film_fix:
            card["film_fix"] = film_fix
        if recs[0]["op"] == "make" and recs[0]["p"]["value"]["make"] in ("world_edits", "world_take_back"):
            from . import world_ai
            world_ai.prepare(scene, card)
        for rec in recs:
            body = _body(scene, card, rec)
            rec["link"] = body["thing"]
            _keep(scene, "record", rec["id"], body)
        S["cards"][cid] = card
        S["order"].append(cid)
        wait, why = _waits(scene, card, run.level)
        if run.helper.startswith("note:"):
            wait, why = True, "Check the proposed fix first"
        if card.get("doubt"):
            wait, why = True, card["doubt"]
        if r["stop"]:
            wait, why = True, r["stop"]
        if not wait:
            try:
                accept(scene, cid, by_itself=True)
            except No as exc:
                wait, why = True, str(exc)
        if wait:
            card["why"] = why
            if run.level == H.STOPS_IN_DOUBT:
                r["stop"] = f"the run waits at '{card['title']}'"
        _redraw()
        return cid

    def state(self, card: str) -> dict:
        c = S["cards"].get(card)
        if c is None:
            raise H.Refused(f"No card '{card}'.")
        out = {"card": card, "state": c["state"], "checks": [_check_words(x) for x in c["checks"]]}
        if c["state"] == DONE:
            out["result"] = [{"thing": r["p"]["thing"], "field": r["p"]["field"] or "made",
                              "written": r["said"]} for r in c["records"]]
        if c["notes"]:
            out["app_notes"] = list(c["notes"])
        if c["state"] == WAITING and c["why"]:
            out["why"] = c["why"]
        return out


def _check_words(c: dict) -> str:
    return {C.FINE: "fine: ", C.LOOK: "look at this: ", C.PROBLEM: "problem: "}[c["level"]] + c["says"]


def _records(scene, proposals: list) -> list:
    """The card's records, each value read from the project. Refused in words when one is not possible."""
    recs, new = [], []
    for p in proposals:
        make = isinstance(p["value"], dict) and p["value"].get("make", "")
        rec = {"id": RS.new_id("c"), "p": dict(p), "op": "make" if make else "set", "new": list(new), "before": None,
               "written": None, "said": "", "state": WAITING, "made": "", "users": False}
        if not make:
            _kind, ref, _in = target(scene, p["thing"], p["field"], new)
            if p["thing"] not in new or p["field"] not in LIMITS:
                rec["before"] = read(scene, p["thing"], p["field"])
                rec["users"] = _users_value(scene, rec, ref)
        recs.append(rec)
        if make == "joint":
            new.append(p["thing"])
    why = _not_movable(scene, recs)
    if why:
        raise H.Refused(why)
    return recs


def _not_movable(scene, recs: list) -> str:
    """Why the app would not let a joint move these parts (a cylinder or a mechanism moves them already, …) – its own
    words, said when the change is proposed instead of at Accept."""
    from . import helper, joints
    first = recs[0]["p"]
    if recs[0]["op"] == "make" and first["value"]["make"] == "joint":
        objs = [o for n in first["value"]["parts"] for o in helper.objects(scene, n)]
        return joints.check_members(scene, objs, joints.default_base(objs) if objs else None)
    if first["field"] == "parts":
        j = joints.find(scene, first["thing"])
        objs = [o for r in recs for o in helper.objects(scene, r["p"]["value"])]
        return joints.check_members(scene, objs, j.frame.parent if j.frame else None, j)
    return ""


def _setting(link, field):
    from ..core.review_changes import key
    return key(link, field) if link.get("id") else (link["kind"], link["name"], field)


def _users_value(scene, rec: dict, ref) -> bool:
    """The value that stands is the user's own: set by hand, not by a helper's card of this session."""
    p, f = rec["p"], rec["p"]["field"]
    now = rec["before"]
    setting = _setting(_link(scene, rec), f)
    if setting in S["kept"]:
        return True
    if RT_CORE.same(S["wrote"].get(setting), now) and now is not None:
        return False
    if f in LIMITS:
        return now is not None
    if f in ("background", "sun_elevation"):
        return scene.fresing.is_property_set(f)
    if f == "light_look":
        from . import view_colours             # (a new project's start light is the app's, task 0855a)
        s = scene.fresing
        return s.is_property_set("background") or (s.is_property_set("lighting")
                                                   and s.lighting != view_colours.START_LIGHT)
    if f == "material":
        from . import helper
        return any(o.get("fr_group_manual") for o in helper.meshes(scene, helper.objects(scene, p["thing"])))
    if f in ("built", "hide_render", "parts", "answer", "cut_camera"):
        return False
    return ref is not None and hasattr(ref, "is_property_set") and f != "to" and ref.is_property_set(f)


def _waits(scene, card: dict, level: str) -> tuple:
    makes = {r["p"]["value"]["make"] for r in card["records"] if r["op"] == "make"}
    always = "a joint or cylinder is something other things hang on" if makes & {"joint", "cylinder"} else \
        "which parts a joint moves decides what comes along" if any(r["p"]["field"] == "parts" for r in card["records"]) \
        else "a note is yours to answer" if any(r["p"]["field"] == "answer" for r in card["records"]) else ""
    asks, why = H.waits(level, checks_say_something=C.says_something(card["checks"]),
                        users_value=any(r["users"] for r in card["records"]), always_ask=bool(always))
    return asks, f"always asks: {always}" if always else why


def _body(scene, card: dict, rec: dict) -> dict:
    from . import build
    p = rec["p"]
    objs = _objects(scene, p)
    first = card["records"][0]
    limit = p["field"] in LIMITS
    choices = []
    link = _link(scene, rec)
    if "film_fix" not in card and rec["users"] and len(card["records"]) == 1 and link["id"] and p["field"] in RT_CORE.FIELDS.get(link["kind"], {}):
        choices = [dict(label="Yours", value=rec["before"]),
                   dict(label="Proposed", value=p["value"], checks=[_check_words(c) for c in card["checks"]])]
    return RS.record_body(card["run"], card["step"], p["title"], link, rec["op"], p["field"],
                          system="motion" if limit or rec["op"] == "make" and p["value"]["make"] in
                          ("joint", "cylinder") else "", unit=_unit(p["field"]), proposed=p["title"] if "world" in card else p["value"],
                          before=rec["before"], why=p["why"],
                          candidates=choices, state="choose" if choices else "proposed",
                          parts={"n": len(objs), "uids": [str(o.get(build.PROP_UID) or "") for o in objs[:5]]},
                          needs=[first["id"]] if rec is not first and first["op"] == "make" else [],
                          checks=_slim(card["checks"]) if rec is first else [])


def _slim(checks: list) -> list:
    """The checks as a line of the review folder keeps them: which, how bad, in words."""
    return [{"id": c["id"], "level": c["level"], "says": RS.clean(c["says"])} for c in checks]


# ------------------------------------------------------------------------------------------------ writing a card

def _op(op: str, /, **props) -> None:
    """One of the app's own buttons, run from here; its own words when it cannot."""
    try:
        got = getattr(bpy.ops.fresing, op)("EXEC_DEFAULT", **props)
    except RuntimeError as exc:
        raise No(str(exc).strip().removeprefix("Error: ").splitlines()[0]) from None
    if got != {"FINISHED"}:
        raise No(bpy.context.scene.fresing.last_message or "The app did not do it")


def _free_name(items, name: str, what: str) -> None:
    if items.get(name) is not None:
        raise No(f"There is a {what} called '{name}' by now: skip this card")


def _make(scene, rec: dict, notes: list, undo: list) -> str:
    """One new thing, with the app's own function for it. Returns its name; ``undo`` gets what takes it out again."""
    from . import callouts, cylinders, helper, joints
    s = scene.fresing
    p, v = rec["p"], rec["p"]["value"]
    name, make = p["thing"], v["make"]
    if make == "joint":
        _free_name(s.joints, name, "joint")
        objs = [o for n in v["parts"] for o in helper.objects(scene, n)]
        origin, d, ref = helper.joint_axis(scene, v)
        base = None
        if v["rides_on"]:
            under = joints.find(scene, v["rides_on"])
            if under is None:
                raise No(f"It rides on '{v['rides_on']}', which is not in the project: accept that card first")
            base = next(iter(joints.members(under)), None)
        def back():                                     # (known before: also a joint made half when the app failed)
            j = joints.find(scene, name)
            if j is not None:
                joints.remove(scene, j)
        undo.append(back)
        try:
            j = joints.create(scene, v["kind"], objs, origin, d, name=name, base=base, ref=ref)
        except RuntimeError as exc:
            raise No(str(exc)) from None
        return j.name
    if make == "cylinder":
        _free_name(s.cylinders, name, "cylinder")
        (b, r), pb, pr = helper.cylinder_pins(scene, v["barrel"], v["rod"], v["barrel_pin"], v["rod_pin"])
        try:
            c, said = cylinders.create(scene, b, r, pb, pr, name=name)
        except RuntimeError as exc:
            raise No(str(exc)) from None
        notes += said
        made = c.name
        undo.append(lambda: cylinders.remove(scene, s.cylinders[made]))
        return made
    if make == "camera":
        _op("camera_add", view=v["view"])
        scene.camera.name = name
        return scene.camera.name
    if make == "scene":
        _free_name(s.shots, name, "saved scene")
        _op("shot_save", name=name)
        return name
    if make == "animation":
        _free_name(s.animations, name, "animation")
        if v["from_scene"]:
            if s.shots.get(v["from_scene"]) is None:
                raise No(f"The saved scene '{v['from_scene']}' is not in the project: accept that card first")
        _op("anim_add")
        a = s.animations[s.animations_index]
        a.name, a.fps = name, v["fps"]
        if v["from_scene"]:
            a.start_shot = v["from_scene"]
        return a.name
    if make == "step":
        a = _anim(scene, v["animation"])
        j = joints.find(scene, v["joint"])
        if j is None:
            raise No(f"The joint '{v['joint']}' is not in the project (any more)")
        s.animations_index = s.animations.find(a.name)
        _op("block_add", kind="JOINT")
        b = a.blocks[len(a.blocks) - 1]
        b.joint = j.name
        if v["start"] is not None:
            b.start_rule, b.start = "AT", v["start"]
        b.duration = v["seconds"]
        if j.kind == "ROTATE":
            b.to_angle = v["to"]
        else:
            b.to_dist = v["to"]
        if v["label"]:
            b.name = v["label"]
        from . import animation
        animation.resolve_times(a)
        return name
    if make == "label":
        obs = helper.objects(scene, v["part"])
        obs = helper.meshes(scene, obs[:1])
        if not obs:
            raise No(f"The part {v['part']} is not in the project (any more)")
        callouts.add(scene, obs[0], helper.box(scene, obs[:1])[0], v["text"])
        return v["text"]
    if make == "queue_job":
        n = len(s.queue)
        if v["kind"] == "SCENE":
            _op("queue_add", kind="SHOT", name=name)
        else:
            _op("queue_add", kind="ANIMATION", name=name, when="LATER")
        if len(s.queue) == n:
            notes.append("It was waiting in the queue already")
        return name
    raise No(f"The app cannot make a {make}")


def _look(scene, thing: str, v: dict, notes: list) -> None:
    from . import build, helper, logic
    from .ops_looks_words import _group_for
    from .props import held_looks
    from ..core import look_words as LW
    s = scene.fresing
    objs = helper.meshes(scene, helper.objects(scene, thing))
    wear = v.get("wear")
    with held_looks():
        for ob in objs:
            g = s.groups.get(str(ob.get(build.PROP_GROUP, "")))
            colour = v.get("colour") or (g.color if g is not None else "")
            material, colour = LW.merge(LW.Line(thing, [], v["material"], v.get("colour", "")), "", colour)
            name = _group_for(s, material, colour)
            if wear is not None:
                base, i = f"{name}, wear {round(100 * wear)} %", 2
                name = base
                while s.groups.get(name) is not None and (s.groups[name].material != material or s.groups[name].color
                                                          != colour or abs(s.groups[name].wear - wear) > 1e-4):
                    name, i = f"{base} {i}", i + 1
            g = logic.ensure_group(s, name)
            if g.material != material:
                g.material = material
            if g.color != colour:
                g.color = colour
            if wear is not None and abs(g.wear - wear) > 1e-6:
                g.wear = wear
            ob["fr_group_manual"] = name
    logic.apply_rules(scene)


def _set(scene, rec: dict, notes: list, undo: list) -> None:
    """One value, with the app's own function for it."""
    from . import animation, helper, joints, logic, review_motions
    s = scene.fresing
    p, f, v = rec["p"], rec["p"]["field"], rec["p"]["value"]
    thing = p["thing"]
    try:
        kind, ref, _inside = target(scene, thing, f)
    except H.Refused as exc:
        raise No(str(exc)) from None
    if kind == "function":
        undo.append(_settings_back(scene))
        if f == "light_look":
            _op("light_look", look=v)
        else:
            setattr(s, f, v)
    elif f in LIMITS:
        was = (ref.use_limits, float(getattr(ref, f)), float(joints.get_value(ref)))

        def back(name=ref.name):
            j = joints.find(scene, name)
            if j is not None:
                setattr(j, f, was[1])
                j.use_limits = was[0]
                joints.apply_limits(j, joints._model_size(scene))
                joints.set_value(j, was[2], use_limits=False)       # (a new limit had pulled it inside)
        undo.append(back)
        ref.use_limits = True
        setattr(ref, f, float(v))
        joints.apply_limits(ref, joints._model_size(scene))
        review_motions.settle(scene)
    elif f == "parts":
        objs = helper.objects(scene, v)
        try:
            if joints.add_members(scene, ref, objs) == 0:
                raise No(f"{v} moves with '{thing}' already")
        except RuntimeError as exc:
            raise No(str(exc)) from None
        names = [o.name for o in objs]
        undo.append(lambda: joints.remove_members(scene, joints.find(scene, thing),
                                                  [scene.objects[n] for n in names if n in scene.objects]))
    elif f == "hide_render":
        objs = helper.objects(scene, thing)
        was = {h: [o.name for o in objs if bool(o.get("fr_hidden")) == h] for h in (True, False)}
        logic.set_hidden_many(objs, bool(v))
        if animation.has_keys(scene):              # (task 0835k: Stop puts back what Build remembered)
            note = (f"The animation '{s.anim_baked}' is built: Stop "
                    + ("shows the hidden parts again" if v else "puts the parts back as Build found them"))
            if note not in notes:
                notes.append(note)
        undo.append(lambda: [logic.set_hidden_many([scene.objects[n] for n in was[h]], h) for h in was if was[h]])
    elif f == "material":
        undo.append(_looks_back(scene, thing))
        _look(scene, thing, v, notes)
    elif f == "cut_camera":
        from . import review_ai
        old = ref.camera
        undo.append(lambda: setattr(ref, "camera", old))
        ref.camera = review_ai.camera_for(scene, v)
    elif f == "built":
        s.animations_index = s.animations.find(thing)
        _op("anim_build")
    elif f == "answer":
        from . import review_marks
        store, why = review_marks._store(scene)
        if store is None:
            raise No(why or "There is no review folder to write the answer to")
        from . import review_notes
        if review_notes.N.NOTE_ID.fullmatch(thing):
            review_notes.change(scene, thing, v["what"], who=v["who"], reason=v["reason"])
        else:
            store.append("answer", thing, dict(v))
    else:
        name = _step_field(scene, ref, f) if kind == "step" else f
        old = getattr(ref, name)
        undo.append(lambda: setattr(target(scene, thing, f)[1], name, old))
        try:
            setattr(ref, name, v)
        except (TypeError, ValueError) as exc:
            raise No(f"'{v}' cannot be written there: {exc}") from None


def _settings_back(scene):
    """Puts the scene's own settings (light, background, floor …) back as they are now."""
    s = scene.fresing
    was, there, water = {}, {o.name for o in scene.objects}, scene.get("fr_waterline_z")
    for p in s.bl_rna.properties:
        if p.type in ("BOOLEAN", "INT", "FLOAT", "STRING", "ENUM") and not p.is_readonly:
            v = getattr(s, p.identifier)
            was[p.identifier] = tuple(v) if getattr(p, "is_array", False) else v

    def back():
        from . import world
        now = {k: getattr(s, k) for k in was}
        wrong = [k for k, v in was.items() if (tuple(now[k]) if isinstance(v, tuple) else now[k]) != v]
        live, s.live_update = s.live_update, False
        try:
            for k in wrong:
                if k != "live_update":
                    setattr(s, k, was[k])
        finally:
            s.live_update = live
        if wrong:
            world.apply(scene, s)
        for ob in [o for o in scene.objects if o.name not in there and o.type == "EMPTY" and not o.children]:
            bpy.data.objects.remove(ob)                     # the root the app hangs surroundings on, empty again
        if water is None and "fr_waterline_z" in scene:
            del scene["fr_waterline_z"]
    return back


def _looks_back(scene, thing: str):
    """Puts the groups of the part ``thing``, and the list of groups, back as they are now."""
    from . import build, helper, logic
    s = scene.fresing
    was = {o.name: (o.get("fr_group_manual"), o.get(build.PROP_GROUP))
           for o in helper.meshes(scene, helper.objects(scene, thing))}
    groups = {g.name: (g.material, g.color, float(g.wear)) for g in s.groups}

    def back():
        for n, (own, _group) in was.items():
            o = scene.objects[n]
            if own is None:
                o.pop("fr_group_manual", None)
            else:
                o["fr_group_manual"] = own
        logic.apply_rules(scene)
        for i in range(len(s.groups) - 1, -1, -1):
            g = s.groups[i]
            if g.name not in groups:
                s.groups.remove(i)
            elif (g.material, g.color, float(g.wear)) != groups[g.name]:
                g.material, g.color, g.wear = groups[g.name]
    return back


def _film(scene) -> dict:
    """The built film (its name, '' = none; out of date by now?), the frame shown and the range."""
    from . import animation
    on = animation.has_keys(scene)
    return {"name": scene.fresing.anim_baked if on else "", "stale": on and animation.is_stale(scene),
            "frame": scene.frame_current, "range": (scene.frame_start, scene.frame_end),
            "camera": {o.name: o.matrix_basis.copy() for o in scene.objects if o.get("fr_anim_camera")}}


def _inventory(scene) -> tuple:
    """What a function of the app that failed half way may have left: things, and what each joint moves."""
    from . import joints
    s = scene.fresing
    return ({o.name for o in scene.objects},
            {j.name: len(joints.members(j)) for j in s.joints},
            {c.name for c in s.cylinders})


def _film_back(scene, film: dict, card: dict) -> str:
    """A refused card leaves the film as it was: built again when it came off, taken off when the card had built one.
    Returns what could not be done, in words."""
    from . import animation
    was, now = film["name"], _film(scene)
    built = any(r["p"]["field"] == "built" for r in card["records"])
    if now["name"] == was and not built:
        return ""
    said = ""

    def camera_back():                                     # the app's own film camera, moved by a Build (task 0856b)
        for name, place in film["camera"].items():
            if name in scene.objects:
                scene.objects[name].matrix_basis = place
    if not was:
        if now["name"]:
            animation.clear_keys(scene)
            camera_back()
        scene.frame_start, scene.frame_end = film["range"]
        if scene.frame_current != film["frame"]:
            scene.frame_set(film["frame"])
        return ""
    if now["name"] == was:                                 # the card built the same film again
        if film["stale"] and not now["stale"]:
            said = f". The animation '{was}' was out of date and is built new"
        scene.frame_set(film["frame"])
        return said
    a = scene.fresing.animations.get(was)
    try:
        if a is None:
            raise RuntimeError("it is no longer in the project")
        animation.clear_keys(scene)
        camera_back()                                      # (before: a film that flies it writes its own keys)
        animation.bake(scene, a)
        scene.frame_set(film["frame"])
        if film["stale"]:
            said = f". The animation '{was}' was out of date and is built new"
    except Exception as exc:  # noqa: BLE001 - said on the card
        return f". The animation '{was}' came off and could not be built again ({exc}): Build it"
    return said


def _can_be_done(scene, card: dict) -> None:
    """Everything that can be known before the first change (task 0835h): names still free, the parts, pins and the
    joint underneath still there, the parts free to move. ``No`` = the card is refused and nothing was touched, the
    built film neither."""
    from . import helper, joints
    s = scene.fresing
    for rec in card["records"]:
        p, v = rec["p"], rec["p"]["value"]
        make = v["make"] if rec["op"] == "make" else ""
        if make == "joint":
            _free_name(s.joints, p["thing"], "joint")
            under = joints.find(scene, v["rides_on"]) if v["rides_on"] else None
            if v["rides_on"] and under is None:
                raise No(f"It rides on '{v['rides_on']}', which is not in the project: accept that card first")
            helper.joint_axis(scene, v)
            objs = [o for n in v["parts"] for o in helper.objects(scene, n)]
            base = next(iter(joints.members(under)), None) if under is not None else None
            why = joints.check_members(scene, objs, base or joints.default_base(objs))
        elif make == "cylinder":
            _free_name(s.cylinders, p["thing"], "cylinder")
            helper.cylinder_pins(scene, v["barrel"], v["rod"], v["barrel_pin"], v["rod_pin"])
            continue
        elif p["field"] == "parts" and rec is card["records"][0]:
            why = _not_movable(scene, card["records"])
        else:
            continue
        if why:
            raise No(why)


def _matches(rec: dict, now) -> bool:
    """The value read back is what the card proposed."""
    f, v = rec["p"]["field"], rec["p"]["value"]
    if f == "material":
        return all(m == v["material"] for m, _c, _w in now)
    if f == "parts":
        return v in now
    if f == "answer":
        return True
    return RT_CORE.same(now, v, 1e-5)


def _gates(scene, card: dict) -> None:
    from . import review_marks, workspaces
    from . import review_things as R
    from . import review_try as RT
    if workspaces.locked(scene) or review_marks.locked(scene):
        raise No("In the Client view nothing is changed: Unlock… first")
    if not R.may_write():
        raise No("This project is open to look at only")
    if scene != bpy.context.scene or card["scene"] != scene.session_uid:
        raise No("The card belongs to another scene of this project")
    if RT.STAMP in scene or RT.blocked(scene):
        raise No(RT.blocked(scene) or "A try is open: Apply or Reset it first")
    if card["state"] != WAITING:
        raise No(f"This card is {card['state']} already")


def accept(scene, cid: str, by_itself: bool = False) -> dict:
    """Do what the card says: every value written, read back into its record and checked; one undo step. ``No`` with
    the reason when it cannot be done now (then nothing is changed)."""
    from . import animation, review_marks
    card = S["cards"].get(cid)
    if card is None:
        raise No("That card is gone")
    _gates(scene, card)
    if "film_fix" in card:
        from . import review_ai
        review_ai.check_trial(scene, card, by_itself)
    if "world" in card:
        from . import world_ai
        return world_ai.accept(scene, card, by_itself)
    moved = []
    for rec in card["records"]:                             # is it still what the card was made for?
        if rec["op"] == "set" and not (rec["p"]["thing"] in rec["new"] and rec["p"]["field"] in LIMITS):
            try:
                from ..core.review_changes import key
                original = rec["link"]
                if original["id"] and key(original) != key(_link(scene, rec)):
                    raise No("The name now belongs to another thing. Ask for a new card")
                now = read(scene, rec["p"]["thing"], rec["p"]["field"])
            except H.Refused as exc:
                raise No(str(exc)) from None
            if not RT_CORE.same(now, rec["before"], 1e-6):
                moved.append(f"{rec['p']['thing']} {rec['p']['field'].replace('_', ' ')} was "
                             f"{words(rec['p']['field'], rec['before'])} and is {words(rec['p']['field'], now)} now")
                rec["before"], rec["users"] = now, True
    if moved:
        _redraw()
        raise No("Changed since this card came: " + "; ".join(moved) + ". Accept again to write the card's value")
    try:
        _can_be_done(scene, card)
    except H.Refused as exc:
        raise No(str(exc)) from None
    notes, undo = [], []
    film, had = _film(scene), _inventory(scene)
    motion = any(r["p"]["field"] in (*LIMITS, "parts") or r["op"] == "make" and
                 r["p"]["value"]["make"] in ("joint", "cylinder") for r in card["records"])
    was_busy, review_marks.S["busy"] = review_marks.S["busy"], True
    try:
        if motion and animation.has_keys(scene):
            notes.append(f"The animation '{scene.fresing.anim_baked}' was taken off: Build it again")
            animation.clear_keys(scene)
        try:
            for rec in card["records"]:
                if rec["op"] == "make":
                    rec["made"] = _make(scene, rec, notes, undo)
                    rec["written"], rec["said"] = rec["made"], f"'{rec['made']}' made"
                else:
                    from . import review_changes
                    review_changes.before_card_write(scene, rec)
                    _set(scene, rec, notes, undo)
                    if "scope" in rec:
                        rec["scope"]["new"] = review_changes._part_state(scene, rec["p"])
                        rec["scope"] = review_changes._pack(rec["scope"])
                    bpy.context.view_layer.update()
                    now = read(scene, rec["p"]["thing"], rec["p"]["field"])
                    if not _matches(rec, now):
                        raise No(f"The app kept {words(rec['p']['field'], now)} for {rec['p']['thing']}")
                    rec["written"] = rec["p"]["value"] if rec["p"]["field"] == "answer" else now
                    rec["said"] = words(rec["p"]["field"], now) or "done"
        except Exception as exc:  # noqa: BLE001 - also a fault of the app's own function: all of it is taken back
            left = ""
            for fn in reversed(undo):
                try:
                    fn()
                except Exception as bad:  # noqa: BLE001
                    left = f" ({bad})"
            bpy.context.view_layer.update()
            left = left or (" " if _inventory(scene) != had else "")
            if left:
                left = f" – not all of it could be put back{left.rstrip()}: press Ctrl+Z once"
                from . import ops_panels
                ops_panels.undo_step("A refused change, half made")       # (Ctrl+Z then stands before the card)
            left += _film_back(scene, film, card)
            for rec in card["records"]:
                rec.update(made="", written=None, said="")
            raise No((f"Nothing was changed: {exc}" if len(card["records"]) > 1 and not left else str(exc)) + left) \
                from None
        bpy.context.view_layer.update()
        for rec in card["records"]:
            rec["state"] = DONE
        card["checks"] = _after(scene, card)
        links = {r["id"]: _link(scene, r) for r in card["records"]}
        card.update(state=DONE, notes=notes, why="", said="", by_itself=by_itself)
        for rec in card["records"]:
            if rec["op"] == "set":
                setting = _setting(links[rec["id"]], rec["p"]["field"])
                S["kept"].discard(setting)
                S["wrote"][setting] = rec["written"]
        if not _answers(card):
            _stamp(scene)
        for rec in card["records"]:
            _set_line(scene, card, rec, "applied", links[rec["id"]])
    finally:
        review_marks.S["busy"] = was_busy
    if not _answers(card):
        from . import ops_panels
        ops_panels.undo_step(f"Accept: {card['title']}"[:60])
    run = S["runs"][card["run"]]
    if run["helper"].startswith("note:") and not _answers(card):
        from . import review_notes
        try:
            review_notes.fixed_by(scene, run["helper"][5:], card["records"])
        except (RS.Refused, OSError) as exc:
            card["notes"].append(f"Change applied. Check the film note yourself: {exc}")
    if run["stop"] and not waiting(card["run"]):
        run["stop"] = ""                                    # nothing is in doubt any more: the run goes on
    review_marks.changed()
    _redraw()
    return card


def _answers(card: dict) -> bool:
    """An answer to a note is a line in the review folder, not a change of the project: Ctrl+Z has nothing to undo."""
    return all(r["p"]["field"] == "answer" for r in card["records"])


def _after(scene, card: dict) -> list:
    """The checks on what stands now (a motion's own checks, with its test move)."""
    from . import animation
    from . import review_motions as RM
    first = card["records"][0]
    p = first["p"]
    make = p["value"]["make"] if first["op"] == "make" else ""
    kind = make if make in ("joint", "cylinder") else "joint" if p["field"] in (*LIMITS, "parts") else ""
    if make == "step":
        kind = "step"
    if not kind or animation.has_keys(scene):
        return card["checks"] if not kind else []
    try:
        if kind == "step":
            a = _anim(scene, p["value"]["animation"])
            st = RM.find_step(scene, "step", "", a.name, len(a.blocks) - 1)
        else:
            st = RM.find_step(scene, kind, first["made"] or p["thing"])
        return RM.checks(scene, st)
    except Exception as exc:  # noqa: BLE001 - the change stands; that it is not checked is said
        print(f"Fresing Render (proposals): the check after Accept: {exc}")
        return [C.check("nothing_moves", C.LOOK, "The check after Accept could not run: look at the motion yourself")]


def _set_line(scene, card: dict, rec: dict, state: str, link=None) -> None:
    helper_name = S["runs"][card["run"]]["helper"]
    body = RS.set_body(rec["written"] if state == "applied" else None,
                       helper_name if state == "applied" else "", state)
    if link is not None:
        body.update(thing=link, before=rec.get("actual", rec["before"]), also=rec.get("also", []),
                    checks=_slim(card["checks"]), scope=rec.get("scope", {}))
    _keep(scene, "record.set", rec["id"], body)
    if link is not None and rec is card["records"][0] and C.says_something(card["checks"]):
        _keep(scene, "check", rec["id"], {"checks": _slim(card["checks"])})


def _stamp(scene) -> None:
    scene[ACCEPTED] = ",".join(c["id"] for c in S["cards"].values() if c["state"] == DONE and not _answers(c))


def skip(scene, cid: str) -> None:
    """The card goes; the project is not touched."""
    from . import review_marks
    card = S["cards"].get(cid)
    if card is None:
        raise No("That card is gone")
    if review_marks.locked(scene):
        raise No("In the Client view nothing is changed: Unlock… first")
    if card["state"] != WAITING:
        raise No(f"This card is {card['state']} already")
    card.update(state=SKIPPED, why="")
    for rec in card["records"]:
        rec["state"] = SKIPPED
        _set_line(scene, card, rec, "skipped")
    run = S["runs"][card["run"]]
    if run["stop"] and not waiting(card["run"]):
        run["stop"] = ""
    _redraw()


def take_down(scene, cid: str, why: str) -> None:
    """The one who proposed it does not wait for it any more (task 0781: the AI app cancelled the call, or was closed):
    a card that still waits goes, the project is not touched. Also in the Client view, where the user cannot skip."""
    card = S["cards"].get(cid)
    if card is None or card["state"] != WAITING:
        return
    card.update(state=SKIPPED, why="", said=why)
    for rec in card["records"]:
        rec["state"] = SKIPPED
        _set_line(scene, card, rec, "skipped")
    run = S["runs"][card["run"]]
    if run["stop"] and not waiting(card["run"]):
        run["stop"] = ""
    if S["open"] == cid:
        close()
    _redraw()


def waiting(run: str = "") -> list:
    """The cards that wait for the user, in their order (of one run, or all)."""
    return [S["cards"][c] for c in S["order"] if S["cards"][c]["state"] == WAITING
            and run in ("", S["cards"][c]["run"])]


def accept_all(scene, run: str, *, street="", world="") -> str:
    """The run's waiting cards one after the other, an undo step each; it stops at the first one that is in doubt.
    Returns what happened in one line."""
    n = held = 0
    for card in waiting(run):
        if world and card.get("world") != world or street and card.get("streets") != {street}:
            continue
        if "film_fix" in card:
            return "Try each film fix separately"
        if card.get("measured"):
            held += 1
            continue
        bad = [c for c in card["checks"] if c["level"] == C.PROBLEM]
        if any(r["users"] for r in card["records"]):
            S["open"] = card["id"]
            return f"{plural(n, 'card')} accepted. Choose between your value and '{card['title']}' first"
        if bad and n:
            S["open"] = card["id"]
            return f"{plural(n, 'card')} accepted. Stopped before '{card['title']}': {bad[0]['says']}"
        try:
            accept(scene, card["id"])
        except No as exc:
            S["open"] = card["id"]
            card["said"] = str(exc)
            return (f"{plural(n, 'card')} accepted. " if n else "") + f"Stopped at '{card['title']}': {exc}"
        n += 1
        bad = [c for c in card["checks"] if c["level"] == C.PROBLEM]
        if bad and waiting(run):
            S["open"] = waiting(run)[0]["id"]
            return f"{plural(n, 'card')} accepted. Stopped after '{card['title']}': {bad[0]['says']}"
    if held:
        return f"{plural(n, 'card')} accepted. Map values need a separate yes ({held})."
    return f"{plural(n, 'card')} accepted: Ctrl+Z takes them back one by one" if n else "No card waits"


# ------------------------------------------------------------------------------------------------ the open card

def current() -> dict | None:
    return S["cards"].get(S["open"]) if S["open"] else None


def open_card(scene, cid: str) -> bool:
    """The card over the 3D view, its parts lit up."""
    from . import helper, part_show, review_marks
    card = S["cards"].get(cid)
    if card is None:
        return False
    if review_marks.S["on"]:
        review_marks.close()
    S["open"] = cid
    objs: list = []
    for rec in card["records"]:
        objs += [o for o in _objects(scene, rec["p"]) if o not in objs]
    if objs:
        part_show.show(scene, objs, kind="joints", label=card["records"][0]["p"]["thing"], source=("proposal", cid),
                       still=lambda _context=None: S["open"] == cid)
    review_marks._points(scene, {"kind": "part"}, helper.meshes(scene, objs))   # the bar keeps off these parts
    review_marks.S.update(hover="", side="")
    review_marks.show_handler(True)
    _redraw()
    return True


def close() -> None:
    from . import part_show, review_marks
    if not S["open"]:
        return
    if (part_show._S.get("source") or ("",))[0] == "proposal":
        part_show.clear()
    S["open"] = ""
    if not review_marks.S["on"]:
        review_marks.show_handler(False)
    _redraw()


def after(card_id: str) -> str:
    """The next waiting card after this one (from the top again), "" when none waits."""
    ids = [c["id"] for c in waiting()]
    order = S["order"]
    at = order.index(card_id) if card_id in order else -1
    return next((c for c in order[at + 1:] + order[:at + 1] if c in ids), "")


def plain_axis(text: str) -> str:
    """A tool's axis words as a person reads them: "pin:BOOM.PIN" -> "about BOOM.PIN"."""
    for word, says in (("pin:", "about "), ("along:", "along "), ("away:", "away from ")):
        text = text.replace(word, says)
    return text


def model() -> dict | None:
    """The open card as plain data for ``core/review_bar.proposal_layout``."""
    card = current()
    if card is None:
        return None
    run = S["runs"][card["run"]]
    mine = [c for c in S["order"] if S["cards"][c]["run"] == card["run"]]
    lines = []
    for rec in card["records"]:
        p = rec["p"]
        was = ""
        if "world" in card:
            was = "now " + rec["before"] if card["state"] == WAITING else rec["said"]
        if rec["op"] == "set" and p["field"] not in ("answer", "built"):
            was = "now " + words(p["field"], rec["before"]) if card["state"] == WAITING else rec["said"]
        lines.append({"text": plain_axis(p["title"]), "was": was})
    said = card["said"] or ("; ".join(card["notes"]) if card["notes"] else "") or S["folder"]
    n = len(waiting(card["run"]))
    return {"i": mine.index(card["id"]) + 1, "n": len(mine), "by": f"by {by(run['helper'])}", "lines": lines,
            "ask": run["ask"], "why": card["records"][0]["p"]["why"], "checks": card["checks"], "said": said,
            "state": {WAITING: "waits for you", DONE: "✓ accepted", SKIPPED: "skipped"}[card["state"]],
            "waits": card["state"] == WAITING, "all": n if n > 1 else 0}


EXAMPLE = "Show the crane without its cover, name the trolley, and let it run out "


def example(scene, limit=1.5) -> str:
    """Three cards on the test crane, as a helper would propose them (the test tour, the PC check, the guide's
    pictures): the same tools, the same cards. An example that still waits is skipped first. Returns the run's id."""
    from . import helper
    for card in waiting():
        if card["scene"] == scene.session_uid and S["runs"][card["run"]].get("example"):
            skip(scene, card["id"])
    run = H.Run(f"{EXAMPLE}{limit:g} metres", helper="rules")
    ses = helper.session(scene, run)
    for tool, args in (("hide_parts", {"parts": ["COVER"]}), ("add_label", {"part": "TROLLEY", "text": "Trolley 5 t"})):
        out = helper.call(ses, tool, args)
        if "refused" in out:
            raise No(out["refused"])
    Sink(scene).propose(run, [H.proposal(f"'Trolley': furthest {limit * 1000:g} mm", "Trolley", "slide_max", limit,
                                         "asked: " + run.ask)])
    S["runs"][run.id]["example"] = True
    return run.id


def _redraw() -> None:
    from . import review_marks, ui_review_changes
    ui_review_changes.dirty()
    review_marks.redraw()


# ------------------------------------------------------------------------------------------------ undo, save, load

@persistent
def _on_undo(*_args) -> None:
    """The scene says which cards are accepted at this moment of the undo history."""
    from . import ui_review_changes
    ui_review_changes.dirty()
    scene = bpy.context.scene
    if scene is None or not S["cards"]:
        return
    from . import ui_world_ai
    ui_world_ai.clear()
    done = set(str(scene.get(ACCEPTED, "")).split(","))
    for card in S["cards"].values():
        if card["scene"] != scene.session_uid or card["state"] == SKIPPED or _answers(card):
            continue
        if (card["id"] in done) == (card["state"] == DONE):
            continue
        back = card["state"] == DONE
        card.update(state=WAITING if back else DONE, said="Taken back with Ctrl+Z: it waits again" if back else "")
        for rec in card["records"]:
            rec["state"] = card["state"]
            _set_line(scene, card, rec, "proposed" if back else "applied")
    _redraw()


@persistent
def _on_save(*_args) -> None:
    if S["held"] and bpy.context.scene is not None:
        _write_held(bpy.context.scene)


@persistent
def _on_load(*_args) -> None:
    from . import ui_review_changes
    ui_review_changes.clear()
    from . import ui_world_ai
    ui_world_ai.clear()
    _clean()


@persistent
def _warm_changes(*_args):
    from . import review_changes
    if not bpy.app.background and not bpy.app.timers.is_registered(review_changes.warm):
        bpy.app.timers.register(review_changes.warm, first_interval=0.1)


_HANDLERS = (("load_post", _warm_changes), ("undo_post", _on_undo), ("redo_post", _on_undo), ("save_post", _on_save), ("load_pre", _on_load))


def register() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    _clean()
