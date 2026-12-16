"""Study 0749 piece C – film notes on a real scene (DESIGN.md section 7). Branch only, findings only.

Calls the app's own functions from outside. What it writes into a project: section 2's lasting ids, late (rule L1),
and nothing else – and with ``give=False`` / ``write=False`` (a project open read-only, a colleague's file being
shown) not even those.

* ``make_note``  – a note at a moment of a film by "clicking" a part, with the **proposed links**
* ``where_now``  – where the note stands now (``review.notes.where`` on the film's steps as they are now)
* ``resolve``    – a link on the scene (parts by a late id of their own: see ``part_link``)
* ``open_link``  – plain data of what the app would show for a click on a link
* ``remarks``    – the app's own remarks on a built film (C5), as proposed notes, at most the ten that matter most
* ``digest``     – a print of everything the project stores (to prove that taking notes in changes nothing)
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import things_bpy as TB  # noqa: E402
from review import notes as N  # noqa: E402
from review import things as T  # noqa: E402

PART_ID = "fr_id"                  # v2: a part's late id on its object – ``fr_uid`` is the path of CAD names, so a
#                                    renamed part gets another, and copies listed in another order swap theirs
CAD_TOL = 0.005                    # m: "the same place" when a part is found by its uid only (reimport's tolerance)

STEP_FUNCTION = {"JOINT": "animation.joint_step", "MOTOR": "animation.motor", "CAMERA": "animation.camera_path",
                 "FADE_OUT": "animation.fade", "FADE_IN": "animation.fade", "LEAD": "animation.lead_motion_step",
                 "SEQUENCE": "animation.sequence", "CAD": "animation.back_to_cad", "XVIEW": "animation.xview_step",
                 "WEATHER": "animation.weather_step", "VESSEL": "animation.vessel_step",
                 "SCREEN": "animation.screen_step"}
KIND_FUNCTION = {"joint": "joints.move", "cylinder": "machines.cylinder", "label": "animation.labels",
                 "camera": "scene.camera", "scene": "scene.save", "group": "looks.materials",
                 "part": "structure.tree", "assembly": "structure.tree", "lead": "motion.lead_motions",
                 "animation": "animation.add", "pose": "poses.pose", "step": "animation.add"}
KIND_LIST = {"joint": ("joints", "joints_index"), "cylinder": ("cylinders", "cylinders_index"),
             "mechanism": ("mechanisms", "mechanisms_index"), "lead": ("lead_motions", "lead_index"),
             "animation": ("animations", "animations_index"), "scene": ("shots", "shots_index"),
             "pose": ("poses", "poses_index"), "group": ("groups", "groups_index"),
             "label": ("callouts", "callouts_index")}


def _app():
    from fresing_render.blender import animation, build, callouts, joints
    return animation, build, callouts, joints


# ------------------------------------------------------------------------------------------------ links

def cad_place(ob) -> list:
    from fresing_render.blender import build
    return [round(float(x), 5) for x in build.cad_basis(ob).translation]


def part_link(scene, ob, give: bool = True) -> dict:
    """A link to a part or sub-assembly. Beside DESIGN's ``fr_uid`` it carries ``pid`` – a late id on the object
    itself (rule L1) – and the part's CAD place, so a uid that now names another copy is not taken for it."""
    pid = ob.get(PART_ID) if isinstance(ob.get(PART_ID), str) else ""
    if not pid and give:
        pid = T.new_id()
        ob[PART_ID] = pid
    lk = T.link("part" if ob.type == "MESH" else "assembly", ob.get(TB.PART_UID, ""), ob.get("fr_name") or ob.name)
    if pid:
        lk["pid"] = pid
    lk["cad"] = cad_place(ob)
    return lk


def link(scene, kind: str, ref, give: bool = True, inside=None) -> dict:
    """A link to the scene's thing ``ref``. ``give`` False: no id is written (a project open read-only) – the link
    then holds the id the thing already has, or only its name."""
    if kind in ("part", "assembly"):
        return part_link(scene, ref, give)
    if kind == "function":
        return T.link("function", ref.id, ref.title)
    if give:
        return TB.link_to(scene, kind, ref, inside)
    ins = None
    if kind == "step":
        if inside is None:
            inside = next(a for a in scene.fresing.animations if any(b == ref for b in a.blocks))
        ins = T.link("animation", TB.id_of("animation", inside), inside.name)
    return T.link(kind, TB.id_of(kind, ref), TB._name(kind, ref), ins)


class Look:
    """The scene's parts read once for many links (one pass over the objects, not one per link)."""

    def __init__(self, scene):
        self.by_pid, self.by_uid = {}, {}
        for o in scene.objects:
            uid = o.get(TB.PART_UID)
            if not uid:
                continue
            self.by_uid.setdefault(uid, []).append(o)
            pid = o.get(PART_ID)
            if isinstance(pid, str) and pid:
                self.by_pid.setdefault(pid, []).append(o)


def _gone(lk: dict, says: str = "") -> dict:
    word = T.KIND_WORDS.get(lk["kind"], lk["kind"])
    return {"state": T.GONE, "thing": None, "name": lk.get("name", ""), "was": "", "write_id": False, "how": "",
            "says": says or f'The {word} "{lk.get("name", "")}" is no longer in the '
                            + ("model" if lk["kind"] in ("part", "assembly") else "project")}


def _found(lk: dict, kind: str, ob, name: str, how: str = "id") -> dict:
    same = name == lk.get("name", "")
    return {"state": T.FOUND if same else T.RENAMED, "thing": T.Thing(kind, lk.get("id", ""), name, ob),
            "name": name, "was": "" if same else lk.get("name", ""), "says": "", "write_id": False, "how": how}


def says_of(r: dict) -> str:
    """The line the list shows under a note for one link's answer ('' = nothing to say)."""
    if r["thing"] is None:
        return r["says"]
    word = T.KIND_WORDS.get(r["thing"].kind, r["thing"].kind)
    if r["was"]:
        return f'The {word} "{r["was"]}" is now called "{r["name"]}"'
    if r.get("how") == "name":                             # version 2 (things.resolve's "how"): never a silent guess
        return f'The {word} "{r["name"]}" was found by its name'
    return ""


def _resolve_part(scene, lk: dict, write: bool, look: Look | None) -> dict:
    look = look or Look(scene)
    kind = lk["kind"]
    if lk.get("pid"):
        hit = look.by_pid.get(lk["pid"], [])
        if len(hit) == 1:
            return _found(lk, kind, hit[0], hit[0].get("fr_name") or hit[0].name)
        if len(hit) > 1:                                   # a copy carries the id too: which one was meant?
            near = [o for o in hit if o.get(TB.PART_UID) == lk.get("id")]
            if len(near) == 1:
                return _found(lk, kind, near[0], near[0].get("fr_name") or near[0].name)
            return _gone(lk, f'{len(hit)} parts carry the mark of "{lk.get("name", "")}" (copies) – the link cannot '
                             "tell which was meant")
    hit = [o for o in look.by_uid.get(lk.get("id") or "\0", []) if not lk.get("pid") or not o.get(PART_ID)]
    # (a part that carries ANOTHER late id is another part, even under the same CAD path)
    if len(hit) == 1:
        o = hit[0]
        cad = lk.get("cad")
        if cad is None or max(abs(a - b) for a, b in zip(cad, cad_place(o))) <= CAD_TOL:
            if write and lk.get("pid"):
                o[PART_ID] = lk["pid"]
                look.by_pid.setdefault(lk["pid"], []).append(o)
            return _found(lk, kind, o, o.get("fr_name") or o.name)
        return _gone(lk, f'The part "{lk.get("name", "")}" was replaced or moved in the model – the link cannot tell '
                         "whether the one there now is the one meant")
    if not lk.get("id") and not lk.get("pid"):             # a link by name only (a page without the app)
        named = [o for obs in look.by_uid.values() for o in obs
                 if (o.get("fr_name") or o.name) == lk.get("name") and (o.type == "MESH") == (kind == "part")]
        if len(named) == 1:
            return _found(lk, kind, named[0], lk["name"], "name")
        if len(named) > 1:
            return _gone(lk, f'{len(named)} parts are called "{lk.get("name", "")}" – the link cannot tell which was '
                             "meant")
    return _gone(lk)


def resolve(scene, lk: dict, write: bool = True, look: Look | None = None) -> dict:
    """Rule L2 on the scene. ``write`` False: nothing is written back (a project open read-only)."""
    kind = lk["kind"]
    if kind in ("part", "assembly"):
        return _resolve_part(scene, lk, write, look)
    if kind == "function":
        from fresing_render.core import functions
        f = functions.FUNCTIONS.get(lk.get("id"))
        if f is None:
            return _gone(lk, f'The function "{lk.get("name", "")}" is not in this version of the app')
        return _found(lk, kind, f, f.title if lk.get("name") != f.title else lk["name"])
    inside = None
    if kind == "step" and lk.get("in"):
        r = resolve(scene, lk["in"], write, look)
        if r["thing"] is None:
            return _gone(lk, r["says"])
        inside = r["thing"].ref
    r = T.resolve(TB.things(scene, kind, inside), lk)
    if write and r["write_id"] and r["thing"] is not None:
        TB.give_id(kind, r["thing"].ref, wanted=lk["id"])
    return r


def resolve_all(scene, notes, write: bool = True) -> dict:
    """Every link of every note -> {note id: [(Link, answer)]}. Run when the notes are shown – and right after a
    model update, before the next Build (see c_notes.md: a joint's id is made new by an update)."""
    look = Look(scene)
    out = {}
    for n in notes:
        out[n["id"]] = [(lk, resolve(scene, lk, write, look)) for lk in N.note_things(n, proposed=True)]
    return out


# ------------------------------------------------------------------------------------------------ the film now

def film(scene, anim, give: bool = True) -> dict:
    """The switched-on steps of ``anim`` with their times NOW (the same sums Build makes: no Build needed)."""
    A = _app()[0]
    steps = []
    for i, (b, t) in enumerate(zip(anim.blocks, A.step_times_of(anim))):
        if not b.enabled:
            continue
        f0 = A.frame_of(anim, t.start)
        f1 = max(A.frame_of(anim, t.start + t.duration), f0 + 1)
        steps.append({"link": link(scene, "step", b, give, anim), "f0": f0, "f1": f1, "block": b, "index": i,
                      "to": step_to(scene, b, give)})
    end = A.frame_of(anim, A.length_seconds(anim))
    return {"anim": anim, "link": link(scene, "animation", anim, give), "fps": A.fps_of(anim), "steps": steps,
            "end": end, "stamp": N.film_stamp([(x["link"]["name"], x["f0"], x["f1"], x["to"]) for x in steps], end)}


def step_to(scene, b, give: bool = True) -> str:
    """What a step moves and where to, as one short text (version 2, the tester's C9 / C10): the joints by their
    lasting ids (a renamed joint is the same joint), the target as the step holds it. A note keeps it with its step,
    the film's print holds it for every step."""
    joints = _app()[3]
    ids = []
    for name in step_joints(scene, b):
        j = joints.find(scene, name)
        ids.append((link(scene, "joint", j, give)["id"] or name) if j is not None else "?" + name)
    vals = [round(float(getattr(b, k, 0.0)), 4) for k in ("to_angle", "to_dist", "to_stroke", "lead_to")]
    return json.dumps([b.kind, ids, vals, getattr(b, "target_uid", "")], separators=(",", ":"))


def where_now(scene, note: dict, write: bool = True) -> dict:
    """``review.notes.where`` for the film as it is now. A step found by its name after its id was lost counts as
    its step (rule L2); a film that is gone gives "no animation any more"."""
    at = note.get("at")
    if not at:
        return N.where(note, None, 25.0)
    r = resolve(scene, at["anim"], write)
    if r["thing"] is None:
        return N.where(note, None, 25.0)
    f = film(scene, r["thing"].ref, give=False)
    win, names, tos = {}, {}, {}
    for s in f["steps"]:
        key = s["link"]["id"] or f'#{s["index"]}'
        s["key"] = key
        win[key], names[key], tos[key] = (float(s["f0"]), float(s["f1"])), s["link"]["name"], s["to"]
    note = copy.deepcopy(note)
    for lk in N.step_links(note):
        if lk.get("id") in win:
            continue
        rr = resolve(scene, lk, write)
        if rr["thing"] is not None:
            for s in f["steps"]:
                if s["block"] == rr["thing"].ref:
                    lk["id"] = s["key"]
    return N.where(note, win, float(f["fps"]), float(f["end"]), names, f["stamp"], tos)


# ------------------------------------------------------------------------------------------------ proposed links

def joint_chain(scene, ob) -> list:
    """The joints that move ``ob``, the nearest first (the joint it is a member of, then the ones that one rides on)."""
    _A, build, _C, joints = _app()
    out, seen = [], set()
    p = ob
    while p is not None and p.name not in seen:
        seen.add(p.name)
        if p.get(build.PROP_KIND) == "joint":
            j = joints.joint_for_empty(scene, p)
            if j is not None and all(j.name != x.name for x in out):
                out.append(j)
        p = p.parent
    return out


def sub_assembly(ob):
    """The sub-assembly a part belongs to in the CAD tree (None for a part right under the model)."""
    from fresing_render.blender import build
    p = build.logical_parent(ob)
    if p is not None and p.get(build.PROP_KIND) == "assembly" and not p.get("fr_root"):
        return p
    return None


def _cyl_objs(c) -> list:
    return [r.obj for coll in (c.barrel, c.rod, c.stages) for r in coll if getattr(r, "obj", None) is not None]


def cylinder_joints(scene, c) -> list:
    """The joints a cylinder works on: the ones that move what its two pins sit on."""
    out = []
    for e in (c.pin, c.frame):
        if e is not None and e.parent is not None:
            for j in joint_chain(scene, e.parent):
                if all(j.name != x.name for x in out):
                    out.append(j)
    return out


def step_joints(scene, b) -> list:
    """The names of the joints a step moves (a Move joint / Run motor step: its joint; a Lead motion step: its
    rows'; a cylinder step: the joints its cylinder works on)."""
    s = scene.fresing
    if b.kind in ("JOINT", "MOTOR") and b.joint:
        return [b.joint]
    if b.kind == "LEAD" and b.lead:
        m = s.lead_motions.get(b.lead)
        return [r.joint for r in m.rows if r.joint] if m is not None else []
    if b.kind == "CYLINDER" and b.cylinder:
        c = s.cylinders.get(b.cylinder)
        return [j.name for j in cylinder_joints(scene, c)] if c is not None else []
    return []


def step_function(b):
    from fresing_render.core import functions
    return functions.FUNCTIONS.get(STEP_FUNCTION.get(b.kind, "animation.add"))


def propose(scene, f: dict | None, t0: float | None, t1: float | None, part, give: bool = True) -> tuple:
    """The links the app proposes for a note made by clicking ``part`` (or nothing) at ``t0`` … ``t1`` of the film
    ``f``. -> ([{"link", "state": "kept" for the ones ticked from the start / "proposed", "why"}], first step ids).

    Ticked from the start: the part, the joint that moves it and the joints under it that move at that moment, a
    cylinder the part belongs to, the step(s) that move it then (every running step when no part was clicked).
    Offered, not ticked: its sub-assembly, a cylinder on that joint, other steps running then, the camera in use,
    its material group, a label on it, a lead motion that moves the joint, the function where it is usually changed."""
    A, build, _C, joints = _app()
    s = scene.fresing
    out, seen = [], set()

    def add(kind, ref, why, on, inside=None):
        lk = link(scene, kind, ref, give, inside)
        key = N.link_key(lk) if kind not in ("part", "assembly") else (kind, lk.get("pid") or lk["id"])
        if key in seen:
            return
        seen.add(key)
        out.append({"link": lk, "state": "kept" if on else "proposed", "why": why})

    running = []
    if f is not None and t0 is not None:
        frs = [N.frame_at(t0, f["fps"])] + ([N.frame_at(t1, f["fps"])] if t1 is not None and t1 > t0 else [])
        running = [x for x in f["steps"] if any(x["f0"] - 1e-6 <= fr <= x["f1"] + 1e-6 for fr in frs)]
    moving = {}
    for x in running:
        for name in step_joints(scene, x["block"]):
            moving.setdefault(name, []).append(x)
    chain, cyl_of = [], None
    if part is not None:
        add("part" if part.type == "MESH" else "assembly", part, "the part you clicked", True)
        asm = sub_assembly(part)
        if asm is not None:
            add("assembly", asm, "the sub-assembly it belongs to", False)
        cyl_of = next((c for c in s.cylinders if any(o == part for o in _cyl_objs(c))), None)
        chain = joint_chain(scene, part)
        if cyl_of is not None:
            add("cylinder", cyl_of, "the part belongs to this cylinder", True)
            chain = chain + [j for j in cylinder_joints(scene, cyl_of) if all(j.name != x.name for x in chain)]
        for i, j in enumerate(chain):
            if i == 0 and cyl_of is None:
                add("joint", j, "the joint that moves it", True)
            elif j.name in moving:
                add("joint", j, "it rides on this joint, which moves at that moment" if cyl_of is None
                    else "the joint this cylinder follows, moving at that moment", True)
        names = {j.name for j in chain}
        for c in s.cylinders:
            if cyl_of is None and any(j.name in names for j in cylinder_joints(scene, c)):
                add("cylinder", c, "a cylinder on that joint", False)
        try:
            from fresing_render.blender import linkages
            for j in chain:
                m = linkages.drives(scene, j)
                if m is not None:
                    add("mechanism", m, "a mechanism this joint drives", False)
        except Exception:                                  # (the mechanism module must never stop a note)
            pass
    names = {j.name for j in chain}
    first = []
    for x in running:
        tuid = x["block"].target_uid if x["block"].kind in ("FADE_OUT", "FADE_IN", "SHOW", "HIDE") else ""
        puid = part.get(TB.PART_UID, "") if part is not None else ""
        mine = (part is None or any(n in names for n in step_joints(scene, x["block"]))
                or bool(tuid) and (puid == tuid or puid.startswith(tuid + "/")))
        if mine:
            first.append(x["link"]["id"])
        add("step", x["block"], "running at that moment" + (" and moving this part" if part is not None and mine
                                                            else ""), mine, f["anim"])
    cam = scene.camera
    if cam is not None and cam.get("fr_camera") and f is not None:
        add("camera", cam, "the camera in use", False)
    if part is not None:
        g = s.groups.get(part.get(build.PROP_GROUP, "")) if part.get(build.PROP_GROUP) else None
        if g is not None:
            add("group", g, "its material", False)
        for c in s.callouts:
            if c.part == part or (c.part is not None and c.part == sub_assembly(part)):
                add("label", c, "a label on it", False)
    for m in s.lead_motions:
        if any(r.joint in names and r.joint for r in m.rows) and (names & set(moving) or f is None):
            add("lead", m, "a lead motion that moves this joint", False)
    fn = None
    kept_steps = [x for x in running if x["link"]["id"] in first]
    if kept_steps:
        fn = step_function(kept_steps[0]["block"])
    elif chain:
        from fresing_render.core import functions
        fn = functions.FUNCTIONS.get(KIND_FUNCTION["cylinder" if cyl_of is not None else "joint"])
    if fn is not None:
        add("function", fn, "where this is usually changed", False)
    return out, first


def make_note(scene, who: dict, text: str, anim=None, t0: float | None = None, t1: float | None = None, part=None,
              point=None, origin: str = "me", give: bool = True, check: dict | None = None) -> dict:
    """A note at ``t0`` (… ``t1``) seconds of the film ``anim`` by clicking ``part`` at the world point ``point`` –
    any of them may be left out (a note on the model: no film; a note on a moment: no part). With the film built the
    scene is put at that moment first, as the user would have it in front of him."""
    from mathutils import Vector
    f = None
    if anim is not None and t0 is not None:
        f = film(scene, anim, give)
        if scene.fresing.anim_baked == anim.name:
            scene.frame_set(int(round(N.frame_at(t0, f["fps"]))))
    links, first = propose(scene, f, t0, t1, part, give)
    at = None
    if f is not None:
        cam = next((x["link"] for x in links if x["link"]["kind"] == "camera"), None)
        at = N.make_at(f["link"], t0, t1, [{"link": x["link"], "f0": x["f0"], "f1": x["f1"], "to": x["to"]} for x in f["steps"]],
                       f["fps"], f["end"], first, cam)
    spot = None
    if part is not None:
        if point is None:
            point = part.matrix_world @ (sum((Vector(c) for c in part.bound_box), Vector()) / 8.0)
        local = part.matrix_world.inverted() @ Vector(point)
        spot = {"part": part_link(scene, part, give), "local": [round(float(x), 5) for x in local]}
    return N.new_note(who, text, at, spot, links, origin, check)


def keep(note: dict, kind: str, name: str, on: bool = True) -> bool:
    """One click on a proposed link: keep it (or drop it)."""
    for x in note["links"]:
        if x["link"]["kind"] == kind and x["link"]["name"] == name:
            x["state"] = "kept" if on else "dropped"
            return True
    return False


def add_link(scene, note: dict, kind: str, ref, give: bool = True) -> dict:
    """A link the user adds himself (any thing of the project, or a function of the app)."""
    lk = link(scene, kind, ref, give)
    note["links"].append({"link": lk, "state": "kept", "why": "added by hand"})
    return lk


# ------------------------------------------------------------------------------------------------ opening a link

def place_of(fn) -> str:
    """Where a function lives, in the app's own words."""
    from fresing_render.core import functions, places
    try:
        return places.where(fn.panel)
    except KeyError:
        return functions.MENUS.get(fn.panel, fn.panel)


def _meshes(obs) -> list:
    out = []
    for o in obs:
        out += [x for x in [o] + list(o.children_recursive) if x.type == "MESH"]
    return out


def open_link(scene, note: dict, lk: dict, write: bool = False) -> dict:
    """What a click on a link of ``note`` shows – plain data, nothing is changed: the frame the time line stands at,
    the thing, what the 3D view frames, and the side panel's place with the row picked."""
    A, build, _C, joints = _app()
    from fresing_render.core import functions
    s = scene.fresing
    r = resolve(scene, lk, write)
    w = where_now(scene, note, write) if note.get("at") else None
    out = {"kind": T.KIND_WORDS.get(lk["kind"], lk["kind"]), "name": r["name"], "state": r["state"],
           "says": r["says"] or (f'was called "{r["was"]}"' if r["was"] else ""),
           "frame": int(round(w["f0"])) if w and w["f0"] is not None else None,
           "seconds": w["t0"] if w else None, "moment": w["says"] if w else "a note on the model",
           "show": [], "function": "", "place": "", "row": None}
    if r["thing"] is None:
        return out
    ref, kind = r["thing"].ref, lk["kind"]
    if kind == "function":
        fn = ref
    elif kind == "step":
        fn = step_function(ref)
    elif kind == "mechanism":
        fn = next((f for f in functions.FUNCTIONS.values() if f.panel == "FRESING_PT_mechanisms"), None)
    else:
        fn = functions.FUNCTIONS.get(KIND_FUNCTION.get(kind, ""))
    if fn is not None:
        out["function"], out["place"] = fn.id, place_of(fn)
        if fn.fold:
            out["fold"] = fn.fold
    if kind in KIND_LIST:
        coll, idx = KIND_LIST[kind]
        i = next((i for i, x in enumerate(getattr(s, coll)) if x == ref), -1)
        out["row"] = {"list": coll, "index": i, "pick": idx}
    elif kind == "step":
        a = r["thing"].inside
        out["row"] = {"list": "animations", "index": next(i for i, x in enumerate(s.animations) if x == a),
                      "pick": "animations_index", "then": {"list": "blocks", "pick": "blocks_index",
                                                           "index": next(i for i, b in enumerate(a.blocks)
                                                                         if b == ref)}}
    if kind == "joint":
        out["show"] = [o.name for o in joints.moved_objects(scene, ref)]
    elif kind == "step":
        for name in step_joints(scene, ref):
            j = joints.find(scene, name)
            if j is not None:
                out["show"] += [o.name for o in joints.moved_objects(scene, j)]
    elif kind in ("part", "assembly", "camera"):
        out["show"] = [ref.name]
    elif kind == "cylinder":
        out["show"] = [o.name for o in _cyl_objs(ref)]
    elif kind == "label" and ref.part is not None:
        out["show"] = [ref.part.name]
    elif kind == "lead":
        for row in ref.rows:
            j = joints.find(scene, row.joint) if row.joint else None
            if j is not None:
                out["show"] += [o.name for o in joints.moved_objects(scene, j)]
    elif kind == "group":
        out["show"] = [o.name for o in scene.objects if o.get(build.PROP_GROUP) == ref.name][:20]
    return out


# ------------------------------------------------------------------------------------------------ the project's print

def _plain(v, depth: int = 0):
    import bpy
    if isinstance(v, (str, int, bool)) or v is None:
        return v
    if isinstance(v, float):
        return round(v, 6)
    if isinstance(v, bpy.types.ID):
        return "ID:" + v.name
    if hasattr(v, "to_dict"):
        return _plain(v.to_dict(), depth)
    if hasattr(v, "to_list"):
        return _plain(v.to_list(), depth)
    if isinstance(v, dict):
        return {str(k): _plain(x, depth + 1) for k, x in sorted(v.items(), key=lambda kv: str(kv[0]))}
    if isinstance(v, (list, tuple)) or hasattr(v, "__len__") and hasattr(v, "__getitem__"):
        try:
            return [_plain(x, depth + 1) for x in v]
        except Exception:
            return repr(v)
    return repr(v)


def _group(g, depth: int = 0):
    import bpy
    out = {}
    for p in g.bl_rna.properties:
        k = p.identifier
        if k == "rna_type":
            continue
        try:
            v = getattr(g, k)
        except Exception:
            continue
        if p.type == "COLLECTION":
            out[k] = [_group(x, depth + 1) for x in v] if depth < 6 else len(v)
        elif p.type == "POINTER":
            out[k] = ("ID:" + v.name) if isinstance(v, bpy.types.ID) else None if v is None else \
                (_group(v, depth + 1) if depth < 6 else "…")
        else:
            out[k] = _plain(v)
    try:
        for k in g.keys():
            if k not in out:
                out["#" + k] = _plain(g[k])
    except Exception:
        pass
    return out


def digest(scene, with_frame: bool = True) -> str:
    """A print of everything the project stores: every setting of the Fresing scene settings (all lists, every
    item's own properties), the scene's and every object's custom properties, parents and places."""
    import json
    d = {"scene": {k: _plain(scene[k]) for k in sorted(scene.keys())}, "fresing": _group(scene.fresing),
         "camera": scene.camera.name if scene.camera else "", "objects": {}}
    if with_frame:
        d["frame"] = [scene.frame_current, scene.frame_start, scene.frame_end]
    for o in scene.objects:
        d["objects"][o.name] = {"parent": o.parent.name if o.parent else "", "basis": _plain(o.matrix_basis),
                                "hide": [bool(o.hide_viewport), bool(o.hide_render)],
                                "props": {k: _plain(o[k]) for k in sorted(o.keys())}}
    return hashlib.sha256(json.dumps(d, sort_keys=True, default=repr).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------------------------------------ the app's remarks

READ_CHARS_PER_S = 15.0            # reading speed taken for a label or caption (general subtitle practice)
READ_MIN_S = 1.5                   # … and the least time any text needs (the app's own CAPTION_MIN_SECONDS)
WEIGHT = {"clash": 100, "left_behind": 95, "limits": 90, "against": 85, "end_pose_in_picture": 80, "A2": 70,
          "text_time": 60, "A3": 50, "A1": 40, "S8": 35, "A4": 30, "A5": 20}
RULE_WORDS = {"clash": "the clash check", "left_behind": "left behind (0593)", "limits": "a step beyond its joint's "
              "limits", "against": "two steps on one joint at once", "end_pose_in_picture": "the machine in the "
              "picture", "A2": "0596 A2: speed", "text_time": "text long enough to read", "A3": "0596 A3: one motion "
              "at a time", "A1": "0596 A1: holds", "S8": "0596 S8: framing", "A4": "0596 A4: camera moves",
              "A5": "0596 A5: cut length"}


def _model_meshes(scene) -> list:
    return [o for o in scene.objects if o.type == "MESH" and o.get(TB.PART_UID) and not o.hide_render]


def _corners(obs):
    import numpy as np
    out = np.empty((len(obs), 8, 3))
    for i, o in enumerate(obs):
        m = np.array(o.matrix_world)
        bb = np.array([list(c) + [1.0] for c in o.bound_box])
        out[i] = (bb @ m.T)[:, :3]
    return out


def _gaps(moved, others) -> dict:
    """0593's measure: {object name: its nearest distance (m) to the ``moved`` meshes}, world places now."""
    from mathutils.bvhtree import BVHTree
    verts, polys = [], []
    for x in moved:
        m, n = x.matrix_world, len(verts)
        verts += [m @ v.co for v in x.data.vertices]
        polys += [[n + i for i in p.vertices] for p in x.data.polygons]
    if not polys:
        return {}
    tree = BVHTree.FromPolygons(verts, polys)
    out = {}
    for x in others:
        m, vs = x.matrix_world, x.data.vertices
        step = max(1, len(vs) // 400)
        out[x.name] = min(tree.find_nearest(m @ vs[i].co)[3] for i in range(0, len(vs), step))
    return out


def _disp(j, v: float) -> str:
    return f"{math.degrees(v):.0f}°" if j.kind == "ROTATE" else f"{v * 1000:.0f} mm"


def remarks(scene, anim, who: dict, limit: int = 10, clash: bool = True, size=(640, 360)) -> tuple:
    """The app's own remarks on the film ``anim`` – no AI: study 0596's motion and framing rules, the clash check,
    0593's "left behind", text too short to read, a step beyond its joint's limits, two steps on one joint at once.
    Builds the film when it is not built. -> (proposed notes, the ``limit`` that matter most first; {"all": how many
    remarks there were, "seconds": the time it took, "frames": frames looked at})."""
    import numpy as np
    A, build, C, joints = _app()
    from fresing_render.core import brand
    s = scene.fresing
    t_start = time.perf_counter()
    if s.anim_baked != anim.name:
        s.animations_index = next(i for i, a in enumerate(s.animations) if a == anim)
        A.bake(scene, anim)
    f = film(scene, anim)
    fps, end = float(f["fps"]), int(f["end"])
    frame_was = scene.frame_current
    found = []

    def say(rule, level, text, t0, t1, things=(), numbers=None, weight=0.0):
        found.append({"rule": rule, "level": level, "says": text, "t0": max(0.0, t0), "t1": max(t0, t1),
                      "things": list(things), "numbers": numbers or {}, "w": WEIGHT[rule] + weight})

    def lk_step(x):
        return x["link"]

    def lk_joint(name):
        j = joints.find(scene, name)
        return link(scene, "joint", j) if j is not None else None

    motion = [x for x in f["steps"] if x["block"].kind in A.MOTION_KINDS]
    # ---- one pass through the frames: every part's box, the camera
    parts = _model_meshes(scene)
    stride = max(1, (end - 1) // 240)
    frames = sorted(set(range(1, end + 1, stride)) | {end} | {x["f0"] for x in f["steps"]}
                    | {x["f1"] for x in f["steps"] if x["f1"] <= end})
    P, cams, mats, V = [], [], [], []
    import bpy
    for fr in frames:
        scene.frame_set(fr)
        bpy.context.view_layer.update()
        P.append(_corners(parts))
        V.append({j.name: joints.get_value(j) for j in s.joints})
        cams.append(scene.camera.name if scene.camera else "")
        mats.append(C.camera_matrix(scene, size))
    P = np.array(P)                                        # (frames, parts, 8, 3)
    fidx = {fr: i for i, fr in enumerate(frames)}
    index_of = {o.name: i for i, o in enumerate(parts)}

    # ---- A2 speed · limits · left behind, per Move joint step
    rest = {}

    def rest_gap(moved, o) -> float:
        """How near ``o`` is to the moved parts in the pose the film starts from: parts that belong together are
        near there too (after a clash a part is "near" what ran into it – that is not being left behind)."""
        key = tuple(sorted(m.name for m in moved))
        if key not in rest:
            was = scene.frame_current
            scene.frame_set(1)
            bpy.context.view_layer.update()
            rest[key] = _gaps(moved, [p for p in parts if p.name not in key])
            scene.frame_set(was)
            bpy.context.view_layer.update()
        return rest[key].get(o.name, 9.0)

    for x in motion:
        b = x["block"]
        if b.kind != "JOINT":
            continue
        j = joints.find(scene, b.joint)
        if j is None:
            continue
        t0, t1 = N.seconds_at(x["f0"], fps), N.seconds_at(x["f1"], fps)
        name = A.block_label(b)
        target = b.to_angle if j.kind == "ROTATE" else b.to_dist
        if joints.outside_limits(j, target):
            lo, hi = joints.limits(j)
            say("limits", "problem",
                f"'{name}' asks the joint '{j.name}' for {_disp(j, target)} – its limits are {_disp(j, lo)} to "
                f"{_disp(j, hi)}: Build holds it at the limit", t0, t1, [lk_step(x), lk_joint(j.name)],
                {"asked": round(target, 5), "min": round(lo, 5), "max": round(hi, 5)})
        moved = [o for o in _meshes(joints.moved_objects(scene, j)) if o.name in index_of]
        if not moved:
            continue
        ids = [index_of[o.name] for o in moved]
        fs = [i for i, fr in enumerate(frames) if x["f0"] <= fr <= x["f1"]]
        scene.frame_set(x["f0"])
        bpy.context.view_layer.update()
        if len(fs) >= 2:
            # the joint's own speed (not the speed of what carries it): its value frame by frame, and for a turning
            # joint the far end's distance from the axis
            vs = np.array([V[i][j.name] for i in fs])
            dt = np.diff(np.array([frames[i] for i in fs])) / fps
            box = _corners(moved).reshape(-1, 3)
            lever = 1.0
            if j.kind == "ROTATE":
                o, d = (np.array(v) for v in joints.axis_world(j))
                rel = box - o
                lever = float(np.linalg.norm(rel - np.outer(rel @ d, d), axis=1).max())
            travel = float(np.abs(np.diff(vs)).sum() * lever)
            peak = float((np.abs(np.diff(vs)) / dt).max() * lever)
            part_size = float((box.max(axis=0) - box.min(axis=0)).max())
            rule = 0.6 if part_size >= 1.0 else 0.25
            secs = t1 - t0
            needs = max(1.5, travel / rule * 1.6)
            if peak > rule * 1.15 or secs < 1.5 - 1e-6:
                say("A2", "look",
                    f"Too fast: the far end of what '{name}' moves does {peak:.1f} m/s – the rule is at most "
                    f"{rule:g} m/s" + (" for a part under 1 m" if rule < 0.5 else "")
                    + f". About {needs:.0f} s instead of {secs:.1f} s would look right", t0, t1,
                    [lk_step(x), lk_joint(j.name)],
                    {"peak_m_s": round(peak, 2), "rule_m_s": rule, "travel_m": round(travel, 2),
                     "seconds": round(secs, 2), "seconds_by_rule": round(needs, 1), "part_size_m": round(part_size, 2)},
                    weight=min(20.0, 4.0 * peak / rule))
        mset = {o.name for o in moved}
        others = [o for o in parts if o.name not in mset]
        g0 = _gaps(moved, others)
        here = {o.name: o.matrix_world.copy() for o in others}
        near = [o for o in others if g0.get(o.name, 9.0) < 0.15 and rest_gap(moved, o) < 0.15]
        if near:
            scene.frame_set(min(x["f1"], end))
            bpy.context.view_layer.update()
            g1 = _gaps(moved, near)
            # 0593's rule – and the part itself stood still (a cylinder's barrel that swings along is not "left")
            left = [o for o in near if g1[o.name] > 3 * g0[o.name] + 0.1
                    and max(abs(a - b) for ra, rb in zip(o.matrix_world, here[o.name]) for a, b in zip(ra, rb)) < 1e-5]
            if left:
                nm = sorted({o.get("fr_name") or o.name for o in left})
                worst = max(left, key=lambda o: g1[o.name])
                say("left_behind", "problem",
                    f"Left behind: {', '.join(nm)} {'stays' if len(left) == 1 else 'stay'} where "
                    f"{'it was' if len(left) == 1 else 'they were'} when '{name}' moves "
                    f"({g0[worst.name] * 1000:.0f} mm apart before, {g1[worst.name] * 1000:.0f} mm after)", t0, t1,
                    [lk_step(x), lk_joint(j.name)] + [part_link(scene, o) for o in left[:4]],
                    {"gap_before_mm": round(g0[worst.name] * 1000), "gap_after_mm": round(g1[worst.name] * 1000),
                     "parts": len(left)})

    # ---- A1 holds
    if motion:
        first = min(N.seconds_at(x["f0"], fps) for x in motion)
        last = max(N.seconds_at(x["f1"], fps) for x in motion)
        total = N.seconds_at(end, fps)
        if first < 0.8 - 1e-6:
            say("A1", "look", f"The first motion starts after {first:.1f} s – hold the first picture 0.8 to 1.2 s",
                0.0, first, [lk_step(min(motion, key=lambda x: x["f0"]))], {"hold_before_s": round(first, 2)})
        if total - last < 1.0 - 1e-6:
            say("A1", "look", f"The film ends {total - last:.1f} s after the last motion – hold the end 1.0 to 1.5 s",
                last, total, [lk_step(max(motion, key=lambda x: x["f1"]))], {"hold_after_s": round(total - last, 2)})
    # ---- two steps on one joint at once · A3 one motion at a time
    for i, x in enumerate(motion):
        for y in motion[i + 1:]:
            a, b = sorted((x, y), key=lambda z: z["f0"])
            over = min(a["f1"], b["f1"]) - b["f0"]
            if over <= 0:
                continue
            t0, t1 = N.seconds_at(b["f0"], fps), N.seconds_at(min(a["f1"], b["f1"]), fps)
            same = set(step_joints(scene, a["block"])) & set(step_joints(scene, b["block"]))
            na, nb = A.block_label(a["block"]), A.block_label(b["block"])
            if same:
                jn = sorted(same)[0]
                say("against", "problem", f"'{na}' and '{nb}' both move the joint '{jn}' for {over / fps:.1f} s at "
                    "the same time – the later one wins", t0, t1, [lk_step(a), lk_step(b), lk_joint(jn)],
                    {"overlap_s": round(over / fps, 2)})
            elif over / max(1, a["f1"] - a["f0"]) > 0.25:
                say("A3", "look", f"Two motions at once: '{na}' and '{nb}' run together for {over / fps:.1f} s – one "
                    "at a time reads better (the next may start in the last fifth of the one before)", t0, t1,
                    [lk_step(a), lk_step(b)], {"overlap_s": round(over / fps, 2),
                                                "share_of_first": round(over / max(1, a["f1"] - a["f0"]), 2)})
    # ---- the machine in the picture: cut off at the end pose, cut off on the way, how much of the width it fills
    W, H = size
    out_share, widths, cut_parts = [], [], []
    for i, fr in enumerate(frames):
        if mats[i] is None:
            out_share.append(0.0)
            widths.append(None)
            cut_parts.append([])
            continue
        px, front = C.project(mats[i], size, P[i].reshape(-1, 3))
        px, front = px.reshape(len(parts), 8, 2), front.reshape(len(parts), 8)
        outside = (~front) | (px[..., 0] < -0.02 * W) | (px[..., 0] > 1.02 * W) | (px[..., 1] < -0.02 * H) \
            | (px[..., 1] > 1.02 * H)
        cut = [parts[k] for k in range(len(parts)) if outside[k].sum() >= 4]
        cut_parts.append(cut)
        ok = px[front]
        x0, x1, y0, y1 = ok[:, 0].min(), ok[:, 0].max(), ok[:, 1].min(), ok[:, 1].max()
        span = max(1e-9, (x1 - x0) * (y1 - y0))
        inside = max(0.0, min(x1, W) - max(x0, 0)) * max(0.0, min(y1, H) - max(y0, 0))
        out_share.append(1.0 - inside / span)
        widths.append(((min(x1, W) - max(x0, 0)) / W, x0, x1))
    if frames and any(cut_parts):
        iend = fidx[end]
        worst = max(range(len(frames)), key=lambda i: (len(cut_parts[i]), out_share[i]))
        if cut_parts[iend]:
            nm = sorted({o.get("fr_name") or o.name for o in cut_parts[iend]})
            say("end_pose_in_picture", "problem",
                f"At the end the camera cuts the machine off: {nm[0]}"
                + (f" and {N.plural(len(nm) - 1, 'other part')}" if len(nm) > 1 else "")
                + f" {'is' if len(nm) == 1 else 'are'} partly outside the picture "
                f"({out_share[iend] * 100:.0f} % of the machine's outline)", N.seconds_at(end, fps) - 1.0,
                N.seconds_at(end, fps),
                [part_link(scene, o) for o in cut_parts[iend][:3]]
                + ([link(scene, "camera", scene.objects[cams[iend]])] if cams[iend] in scene.objects
                   and scene.objects[cams[iend]].get("fr_camera") else []),
                {"outside_share": round(float(out_share[iend]), 3), "parts_cut": len(cut_parts[iend])})
        elif cut_parts[worst]:
            nm = sorted({o.get("fr_name") or o.name for o in cut_parts[worst]})
            t = N.seconds_at(frames[worst], fps)
            say("end_pose_in_picture", "look",
                f"On the way the camera cuts the machine off: at {t:.1f} s {nm[0]}"
                + (f" and {N.plural(len(nm) - 1, 'other part')}" if len(nm) > 1 else "")
                + " is partly outside the picture", t, t, [part_link(scene, o) for o in cut_parts[worst][:3]],
                {"outside_share": round(float(out_share[worst]), 3), "parts_cut": len(cut_parts[worst])})
    ws = [w for w in widths if w is not None]
    if ws and not any(cut_parts):
        lo, hi = min(w[1] for w in ws), max(w[2] for w in ws)
        fill = (min(hi, W) - max(lo, 0)) / W
        if fill < 0.55:
            say("S8", "look", f"The whole motion fills {fill * 100:.0f} % of the picture's width – the rule is 70 to "
                "85 %: the machine looks small", 0.0, N.seconds_at(end, fps), [], {"fill": round(float(fill), 2)})
    # ---- A4 camera orbit · A5 cuts
    centre = P[0].reshape(-1, 3).mean(axis=0)
    # (the camera's place per frame needs the frame set again: read it in a light second pass only when it moves)
    cam_obs = {c for c in cams if c}
    moving_cam = False
    for cname in cam_obs:
        o = scene.objects.get(cname)
        if o is not None and (o.animation_data is not None or o.parent is not None or o.constraints):
            moving_cam = True
    if moving_cam:
        pos = []
        for fr in frames:
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            c = scene.camera
            pos.append(np.array(c.matrix_world.translation) if c is not None else None)
        worst_rate, worst_t = 0.0, 0.0
        for i in range(1, len(frames)):
            if pos[i] is None or pos[i - 1] is None or cams[i] != cams[i - 1]:
                continue
            a0 = math.atan2(pos[i - 1][1] - centre[1], pos[i - 1][0] - centre[0])
            a1 = math.atan2(pos[i][1] - centre[1], pos[i][0] - centre[0])
            dd = abs((math.degrees(a1 - a0) + 180.0) % 360.0 - 180.0)
            rate = dd / ((frames[i] - frames[i - 1]) / fps)
            if rate > worst_rate:
                worst_rate, worst_t = rate, N.seconds_at(frames[i], fps)
        if worst_rate > 8.0 * 1.15:
            say("A4", "look", f"The camera goes round the machine at {worst_rate:.0f}° a second at {worst_t:.1f} s – "
                "the rule is at most 8° a second", worst_t, worst_t, [], {"deg_per_s": round(worst_rate, 1)})
    cuts = [frames[i] for i in range(1, len(frames)) if cams[i] != cams[i - 1]]
    edges = [1] + cuts + [end]
    for a, b in zip(edges, edges[1:]):
        if cuts and (b - a) / fps < 2.0 - 1e-6:
            say("A5", "look", f"A cut of {(b - a) / fps:.1f} s at {N.seconds_at(a, fps):.1f} s – shorter than 2 s is "
                "hard to follow", N.seconds_at(a, fps), N.seconds_at(b, fps), [], {"cut_s": round((b - a) / fps, 2)})
    # ---- text long enough to read: labels tied to a step, captions
    for c in s.callouts:
        if not C.usable(c) or not s.callouts_on:
            continue
        win = C.window_for(anim, c)
        if win is None:
            continue
        text = C.label_text(scene, c).replace("\n", " ")
        on = win[1] - win[0]
        need = max(READ_MIN_S, len(text) / READ_CHARS_PER_S)
        if on < need - 1e-6:
            step = next((x for x in f["steps"] if x["block"].name.strip() == c.step.strip()), None)
            say("text_time", "look",
                f"The label '{text[:40]}{'…' if len(text) > 40 else ''}' is on screen for {on:.1f} s – reading it "
                f"takes about {need:.1f} s", win[0], win[1],
                [link(scene, "label", c)] + ([lk_step(step)] if step else []),
                {"on_screen_s": round(on, 2), "needs_s": round(need, 2), "characters": len(text)},
                weight=min(15.0, 3.0 * need / max(0.1, on)))
    if anim.fin_captions:
        labelled = [(x["block"].name, N.seconds_at(x["f0"], fps), N.seconds_at(x["f1"], fps), x)
                    for x in f["steps"] if x["block"].name.strip()]
        caps = brand.caption_list([(n, a, b) for n, a, b, _x in labelled], int(fps), 0, end)
        for cap in caps:
            on = (cap.end - cap.start + 1) / fps
            need = max(READ_MIN_S, len(cap.text) / READ_CHARS_PER_S)
            if on < need - 1e-6:
                x = next((x for n, _a, _b, x in labelled if n.strip() == cap.text), None)
                say("text_time", "look", f"The caption '{cap.text[:40]}' is on screen for {on:.1f} s – reading it "
                    f"takes about {need:.1f} s", N.seconds_at(cap.start, fps), N.seconds_at(cap.end, fps),
                    [lk_step(x)] if x else [], {"on_screen_s": round(on, 2), "needs_s": round(need, 2),
                                                "characters": len(cap.text)})
    # ---- the clash check on the built film
    if clash:
        from fresing_render.blender import clash as clash_mod
        try:
            run = clash_mod.check(scene, store=False)
            rows = [r for r in run.rows if r.kind == "CLASH"]
        except Exception as exc:                           # (a film the check cannot read is said, never hidden)
            rows = []
            say("clash", "look", f"The clash check could not run: {exc}", 0.0, 0.0, [], {})
        for r in sorted(rows, key=lambda r: -r.depth)[:3]:
            t = N.seconds_at(r.t_deep, fps)
            obs = [scene.objects.get(n) for n in (r.names or ())]
            run_then = [x for x in f["steps"] if x["f0"] <= r.t_deep <= x["f1"]]
            say("clash", "problem",
                f"{r.a} runs into {r.b} at {t:.1f} s ({r.depth * 1000:.0f} mm deep)",
                N.seconds_at(r.frame_from, fps), N.seconds_at(r.frame_to, fps),
                [part_link(scene, o) for o in obs if o is not None and o.get(TB.PART_UID)]
                + [lk_step(x) for x in run_then if x["block"].kind in A.MOTION_KINDS],
                {"depth_mm": round(float(r.depth) * 1000, 1), "at_s": round(float(t), 2)}, weight=min(20.0, r.depth * 100))
    scene.frame_set(frame_was)
    found.sort(key=lambda r: -r["w"])
    notes = []
    for r in found[:limit]:
        things = [lk for lk in r["things"] if lk]
        at = N.make_at(f["link"], r["t0"], r["t1"],
                       [{"link": x["link"], "f0": x["f0"], "f1": x["f1"], "to": x["to"]} for x in f["steps"]], fps, end,
                       [lk["id"] for lk in things if lk["kind"] == "step"])
        check = {"id": r["rule"], "level": r["level"], "says": r["says"], "things": things, "numbers": r["numbers"],
                 "rule": RULE_WORDS[r["rule"]]}
        spot = None
        part = next((lk for lk in things if lk["kind"] == "part"), None)
        if part is not None:
            spot = {"part": part, "local": [0.0, 0.0, 0.0]}
        notes.append(N.new_note(who, r["says"], at, spot, [{"link": lk, "state": "kept", "why": "named by the check"}
                                                           for lk in things if lk is not part],
                                f"app:{r['rule']}", check))
    return notes, {"all": len(found), "seconds": round(time.perf_counter() - t_start, 2), "frames": len(frames),
                   "rules": sorted({r["rule"] for r in found})}
