"""1040b – the live change list. Nothing here runs from a panel draw.
The folder is a journal, never a list of instructions. Only known settings on unambiguous ids can be written.
"""
from __future__ import annotations

import json
import os

import bpy

from ..core import review_changes as C, review_store as S, review_things as links, review_try as values
from ..core.words import plural
from . import review_marks as M, review_proposals as P, review_things as R, review_try as T

Refused = S.Refused


def pair(r, before, after):
    if r["field"] == "cut_camera":
        return tuple(v.get("name", "?") if isinstance(v, dict) else "?" for v in (before, after))
    if r["field"] in ("hide_render", "parts", "material", "sun_elevation"):
        try:
            return P.words(r["field"], before), P.words(r["field"], after)
        except (AttributeError, KeyError, TypeError, ValueError):
            return "unknown", "unknown"
    return values.pair(r["unit"], before, after)


def before_card_write(scene, rec):
    """The actual old limit (even with limits off), and the switch the helper turns on."""
    p = rec["p"]
    field = p["field"]
    if field in P.LIMITS:
        j = scene.fresing.joints[p["thing"]]
        rec["actual"] = getattr(j, field)
        if not j.use_limits:
            lk = R.link_to(scene, "joint", j)
            rec["also"] = [dict(at=dict(lk, field="use_limits"), before=False, written=True)]
    elif field in ("material", "hide_render", "parts"):
        rec["scope"] = {"old": _part_state(scene, p)}


def _part_state(scene, p):
    from . import build, helper, joints
    name, f = p["thing"], p["field"]
    if f == "parts":
        objs = joints.members(scene.fresing.joints[name])
    else:
        objs = helper.objects(scene, name)
        if f == "material":
            objs = helper.meshes(scene, objs)
    return [[o.get(build.PROP_UID, ""), o.get("fr_group_manual") if f == "material" else bool(o.get("fr_hidden"))]
            for o in objs]


def _gate(scene):
    if scene != bpy.context.scene or M.locked(scene) or not R.may_write():
        raise Refused("Open this project for editing first")
    if T.blocked(scene) or T.STAMP in scene:
        raise Refused(T.blocked(scene) or "Reset the open try first")


class Lookup:
    """One index per requested kind, shared by every run. Do not retain RNA handles across edits."""
    def __init__(self, scene):
        self.scene = scene
        self.index = {}
        self.parts = None
        self.driven = {}
        from . import cylinders
        for c in scene.fresing.cylinders:
            if c.mode == "DRIVE":
                j, _why = cylinders.arm_joint(scene, c)
                if j:
                    self.driven[j.name] = c.name

    def find(self, lk):
        kind = lk["kind"]
        if kind in links.PART_KINDS:
            if self.parts is None:
                self.parts = R.Look(self.scene)
            ans = R.resolve(self.scene, lk, write=False, look=self.parts)
            return ans["thing"] if links.writable(ans) else None
        if kind not in self.index:
            by_id = self.index[kind] = {}
            for t in R.things(self.scene, kind, sure=False):
                if t.id:
                    by_id[t.id] = t if t.id not in by_id else None
        t = self.index[kind].get(lk.get("id"))
        if t and kind in links.INSIDE:
            outer = self.find(lk["in"]) if lk.get("in") else None
            if not outer or t.inside != outer.ref:
                return None
        return t

    def live(self, r):
        lk, f, kind = r["thing"], r["field"], r["kind"]
        t = self.find(lk)
        if not t:
            r["missing"] = True
            return None
        ref = t.ref
        r["name"] = t.name
        if r["op"] == "make":
            if kind == "function":
                r["external"] = ("See Improve with AI in Real place… for this run" if lk["id"] == "scene.world_ai"
                                 else "Check the job in the PC queue")
            return t.name
        if kind == "function" and f in P.SCENE_FIELDS:
            return P.read(self.scene, "scene", f)
        if kind in links.PART_KINDS and f in ("hide_render", "material") or kind == "joint" and f == "parts":
            return P.read(self.scene, t.name, f)
        if kind == "animation" and f == "fin_captions":
            return ref.fin_captions
        if kind == "mechanism":
            ref = T._joint_of(self.scene, kind, ref)
            kind = "joint"
        if f in T.POSES or r.get("sort") in ("pose", "derived", "bookkeeping") or f == "built":
            r["derived"] = "during playback or Build"
            return None
        if kind == "step":
            if f == "cut_camera" and ref.kind == "CAMERA" and ref.camera_mode == "CUT" and ref.camera:
                from . import review_ai
                return review_ai.camera_value(ref.camera)
            if f == "start" and ref.start_rule != "AT" or f == "duration" and ref.length_rule != "OWN":
                r["derived"] = "from the step’s timing rule"
            if f == "to":
                f = T._target_field(self.scene, ref)
                r["unit"] = "deg" if f == "to_angle" else "mm"
        if kind == "joint":
            if f in (*P.LIMITS, "use_limits") and ref.name in self.driven:
                r["derived"] = "from cylinder " + self.driven[ref.name]
            if f in P.LIMITS and not ref.use_limits:
                r["remark"] = "Limits are off"
            if f in ("axis", "flip"):
                return T.read(self.scene, T._stored_at(self.scene, kind, ref, None, f))
        if f in values.STORED.get(kind, ()):
            return getattr(ref, f)
        r["missing"] = True
        return None


# Decode the journal once after opening the project. Changing a file invalidates the
# index. A write always reads again. No scene values or Blender handles live here.
_cache = {}


def prepare(scene, force=False):
    store, why = M._store(scene)
    signature = None
    if store and not P.S["held"]:
        files, left = store.files()
        try:
            signature = (store.folder, left, [(p, os.stat(p).st_mtime_ns, os.path.getsize(p)) for p, *_ in files])
        except OSError:
            pass
    if not force and signature and signature == _cache.get("signature"):
        return _cache["result"]
    got = store.read() if store else S.Read([], [])
    lines = got.lines + [dict(b, e=e, id=i) for e, i, b in P.S["held"]]
    result = C.records(lines), got.says() or why, C.notes(lines)
    _cache.update(signature=signature, result=result)
    return result


def warm():
    scene = bpy.context.scene
    if scene and not M.locked(scene):
        prepare(scene)


def read(scene, force=False):
    raw, why, notes = prepare(scene, force)
    from . import review_notes
    scene_id = review_notes.scene_key(scene)
    titles = {n["id"]: n["text"] for n in notes if scene_id and n.get("scene") == scene_id
              and isinstance(n.get("text"), str) and isinstance(n.get("id"), str)}
    items = [r.copy() for r in raw]
    cards = {r["id"]: (c, r) for c in P.S["cards"].values() for r in c["records"]}
    lookup, stamp = Lookup(scene), T.read_try(scene)
    for r in items:
        r.update(now=None, missing=False, trying="", derived="", card="", users=False)
        if r["id"] in cards:
            card, rec = cards[r["id"]]
            r["card"], r["users"] = card["id"], rec["users"]
            if card["state"] == P.WAITING:
                r.update(state="proposed", before=rec["before"])
        if stamp:
            r["trying"] = values.on(stamp, r["kind"], r["thing"].get("id", ""), r["name"], r["field"])
        if r["state"] not in ("proposed", "skipped"):
            try:
                r["now"] = lookup.live(r)
            except (KeyError, AttributeError, TypeError, ValueError):
                r["missing"] = True
        helper = r["helper"]
        r["who"] = P.by(helper) if helper else "you"
        if helper.startswith("note:"):
            r["note"] = titles.get(helper[5:], "Note no longer available")
        if helper.startswith(("model:", "mcp:", "ai:")):
            r["who"] = "AI · " + r["who"]
        if r["state"] in ("proposed", "choose") and not r["card"] and not r.get("candidates"):
            r["external"] = "Previous proposal · ask again to get a new card"
    return C.compare(items), why, notes


def rows(scene):
    return read(scene)[0]


def _find(scene, lk):
    ans = R.resolve(scene, lk, write=False)
    if not links.writable(ans):
        raise Refused(f"Cannot identify {lk['name']} safely. A name alone is not enough")
    return ans["thing"]


def _check_type(now, v):
    if isinstance(now, bool):
        ok = isinstance(v, bool)
    elif isinstance(now, str):
        ok = isinstance(v, str)
    elif isinstance(now, list):
        ok = isinstance(v, list) and len(now) == len(v) == 16 and all(type(x) in (float, int) for x in v)
    else:
        ok = type(v) in (float, int) and type(now) in (float, int)
    if not ok or not values.finite(v):
        raise Refused("The recorded value does not fit this setting")


def _address(scene, r):
    lk, f = r["thing"], r["field"]
    t = _find(scene, lk)
    if f not in values.FIELDS.get(lk["kind"], {}) or f in T.POSES:
        raise Refused("There is no setting to put back here")
    if not T._offered(scene, lk["kind"], t.ref, f):
        raise Refused(T._why_not(scene, lk["kind"], t.ref, f))
    return T._stored_at(scene, lk["kind"], t.ref, t.inside, f)


def preview(scene, rid):
    _gate(scene)
    r = next((r for r in rows(scene) if r["id"] == rid), None)
    if not r or r["missing"] or r["derived"] or r["status"] in ("waiting", "skipped"):
        raise Refused("This row has no setting to try")
    t = _find(scene, r["thing"])
    value = r["written"] if r["status"] == "taken back" else r["before"]
    _check_type(r["now"], value)
    if r["field"] == "flip":
        value = True
    elif r["field"] == "axis":
        from . import build
        from mathutils import Vector
        frame = t.ref.frame
        world = build.list_to_mat(value)
        if frame.parent:
            world = frame.parent.matrix_world @ frame.matrix_parent_inverse @ world
        value = dict(origin=list(world.translation), direction=list(world.to_3x3() @ Vector((0, 0, 1))))
    return T.open_try(scene, r["kind"], t.ref, r["field"], value, inside=t.inside)


def choose(scene, rid, index, try_only=False):
    """Apply one of two recorded alternatives through 0777. Keep both in the original record."""
    _gate(scene)
    r = next((r for r in read(scene, force=True)[0] if r["id"] == rid), None)
    if not r or r["state"] != "choose" or not r.get("candidates") or r["missing"] or r["derived"]:
        raise Refused("This choice is no longer available")
    if not values.same(r["now"], r["before"]):
        raise Refused("You changed the setting since. Ask for new choices first")
    candidate = r["candidates"][index]
    value = candidate["value"]
    _check_type(r["now"], value)
    _address(scene, r)
    if values.same(value, r["now"]):
        if not try_only:
            P._keep(scene, "record.set", rid, S.set_body(value, "you", "skipped"))
        return
    t = _find(scene, r["thing"])
    T.open_try(scene, r["kind"], t.ref, r["field"], value, inside=t.inside)
    if try_only:
        return

    class Choice:
        # Apply normally creates a second record. Here it finishes the existing choice.
        who = {"name": "you"}

        def append(self, event, new_id, body):
            if event == "record.set":
                checks = [c for c in candidate.get("checks", []) if isinstance(c, dict)] or r["checks"]
                P._keep(scene, event, rid, dict(body, state="changed", checks=checks))

    T.apply_try(scene, store=Choice())
    M.changed()


def _settings(scene, r, put, notes):
    """Preflight. Refuse an unavailable field, never replay a field name supplied by a helper."""
    f, now = r["field"], r["now"]
    v = r["written"] if put else r["before"]
    if r["kind"] == "function" and f in P.SCENE_FIELDS:
        _check_type(now, v)
        if f == "light_look" and not v:
            raise Refused("The previous light was custom. Its settings are not in this record")
        return [("scene", f, now, v)]
    if r["kind"] == "step" and f == "cut_camera":
        from . import review_ai
        review_ai.camera_for(scene, v)
        review_ai.camera_for(scene, now)
        return [("cut_camera", r["thing"], now, v)]
    if f in ("hide_render", "material", "parts"):
        return [_parts_change(scene, r, put)]
    if r["kind"] == "animation" and f == "fin_captions":
        _check_type(now, v)
        return [("captions", r["thing"], now, v)]
    at = _address(scene, r)
    _check_type(now, v)
    edits = [("set", at, now, v)]
    if not isinstance(r.get("also", []), list):
        raise Refused("The list of side changes is damaged")
    for a in r.get("also", []):
        if not isinstance(a, dict) or not values._is_address(a.get("at")) or not a["at"]["id"] or not (
                "before" in a and "written" in a):
            raise Refused("A side change has no safe address")
        side = a["at"]
        if side["field"] in T.POSES:
            continue
        try:
            actual = T.read(scene, side)
        except KeyError:
            notes.append(f"{side['name']} is gone")
            continue
        before, written = a["before"], a["written"]
        old, new = (before, written) if put else (written, before)
        if not values.same(actual, old):
            notes.append(f"Keep the later edit to {side['name']} {side['field']}")
        else:
            _check_type(actual, new)
            notes.append(f"Also change {side['name']} {side['field'].replace('_', ' ')}")
            edits.append(("set", side, actual, new))
    return edits


def _parts_change(scene, r, put):
    p = dict(thing=r["name"], field=r["field"])
    if not r.get("scope"):
        raise Refused("This older card did not keep the individual parts")
    scope = _unpack(r["scope"])
    if not scope.get("new"):
        raise Refused("This older card did not keep the individual parts")
    was, to = (scope["old"], scope["new"]) if put else (scope["new"], scope["old"])
    actual = _part_state(scene, p)
    if sorted(actual) != sorted(was):
        raise Refused("The parts or their settings changed. Check them in Structure first")
    ids = {x[0] for x in was + to}
    if not ids or not ids <= set(_by_uid(scene)):
        raise Refused("A part is gone or no longer unique")
    return (p["field"], r["thing"], was, to)


def _write(scene, edit):
    from . import joints, logic
    kind, at, old, v = edit
    if kind == "set":
        if not T.put(scene, at, v) or not values.same(T.read(scene, at), v, 1e-6):
            raise Refused(f"The app could not keep that value on {at['name']}")
    elif kind == "scene":
        P._set(scene, {"p": dict(thing="scene", field=at, value=v)}, [], [])
    elif kind == "cut_camera":
        from . import review_ai
        _find(scene, at).ref.camera = review_ai.camera_for(scene, v)
    elif kind == "captions":
        _find(scene, at).ref.fin_captions = v
    else:
        by_uid = _by_uid(scene)
        if kind == "parts":
            j = _find(scene, at).ref
            add = set(dict(v)) - set(dict(old))
            drop = set(dict(old)) - set(dict(v))
            if drop:
                joints.remove_members(scene, j, [by_uid[i] for i in drop])
            if add:
                joints.add_members(scene, j, [by_uid[i] for i in add])
        elif kind == "hide_render":
            for on in (True, False):
                logic.set_hidden_many([by_uid[i] for i, b in v if b is on], on)
        elif kind == "material":
            for i, group in v:
                ob = by_uid[i]
                if group is None:
                    if "fr_group_manual" in ob:
                        del ob["fr_group_manual"]
                else:
                    ob["fr_group_manual"] = group
            logic.apply_rules(scene)


# Made things. Capture the user's additions when taking back, not when the finder ran.
# Only the data for the things that leave is kept. No pose is replayed.
def _by_uid(scene):
    out = {}
    for ob in scene.objects:
        uid = ob.get(R.PART_UID)
        if uid:
            out[uid] = ob if uid not in out else None
    return {k: v for k, v in out.items() if v is not None}


ROW_FIELDS = {
    "step": ("kind", "name", "joint", "enabled", "use_from", "from_angle", "from_dist", "to_angle", "to_dist",
             "easing", "machine_ramp", "start_rule", "length_rule", "start", "duration"),
    "lead_row": ("joint", "v0", "v1", "start", "end", "easing", "stage"),
    "pose": ("joint", "value"),
    "scene": ("name", "scheme", "pose", "visibility", "world", "output", "cuts", "xview", "xview_shown"),
    "label": ("text", "enabled", "step", "local"),
    "animation": ("name", "fps", "start_shot", "tail", "fin_captions"),
}
COLLECTIONS = {"step": "blocks", "pose": "joints", "lead_row": "rows", "label": "callouts", "animation": "animations", "scene": "shots"}


def _row(kind, item, i, owner=None):
    data = {k: getattr(item, k) for k in ROW_FIELDS[kind]}
    if kind == "label":
        data["local"] = list(item.local)
        if not item.part or not item.part.get(R.PART_UID):
            raise Refused("The label has lost its part")
    return dict(kind=kind, index=i, data=data, id=R.id_of(kind, item) if kind != "pose" else "",
                part=item.part.get(R.PART_UID) if kind == "label" else "",
                owner=owner.name if owner else "", parent=R.id_of("animation" if kind == "step" else "lead", owner)
                if owner and kind != "pose" else "")


CAMERA_FIELDS = ("type", "lens", "sensor_width", "sensor_height", "sensor_fit", "ortho_scale",
                 "clip_start", "clip_end", "shift_x", "shift_y", "display_size")


def _camera(scene, ob, notes):
    from . import cameras, build
    if (ob.parent or ob.constraints or cameras.focus_marker(ob) or ob.animation_data or ob.data.animation_data
            or len(ob.users_scene) > 1 or ob.data.users != 1):
        raise Refused("This camera has other links or keys. Keep it until they are removed")
    if any(b.camera == ob for a in scene.fresing.animations for b in a.blocks):
        raise Refused("An animation step uses this camera. Change its camera first")
    shots = [x.name for x in scene.fresing.shots if x.camera == ob]
    if shots:
        notes.append(f"Camera {ob.name} comes off " + ", ".join(shots))
    return dict(name=ob.name, id=R.id_of("camera", ob), active=scene.camera == ob, shots=shots,
                matrix=build.mat_to_list(ob.matrix_world), data={f: getattr(ob.data, f) for f in CAMERA_FIELDS})


def _shot(shot):
    return dict(camera=R.id_of("camera", shot.camera) if shot.camera else "",
                looks=[[x.group, x.material, x.color, x.key] for x in shot.own_scheme.looks],
                joints=[[x.joint, x.value] for x in shot.own_pose.joints],
                places=[[x.uid, list(x.matrix)] for x in shot.own_pose.places],
                hidden=[x.uid for x in shot.own_visibility.hidden])


def _fill_shot(scene, shot, saved):
    if saved["camera"]:
        shot.camera = _find(scene, dict(kind="camera", id=saved["camera"], name="")).ref
    for data in saved["looks"]:
        x = shot.own_scheme.looks.add()
        x.group, x.material, x.color, x.key = data
    for name, value in saved["joints"]:
        x = shot.own_pose.joints.add()
        x.joint, x.value = name, value
    for uid, matrix in saved["places"]:
        x = shot.own_pose.places.add()
        x.uid, x.matrix = uid, matrix
    for uid in saved["hidden"]:
        shot.own_visibility.hidden.add().uid = uid


def _capture(scene, made, notes, linked):
    from . import cylinders, joints, linkages
    s = scene.fresing
    targets = {(r["kind"], r["thing"]["id"]) for r in made}
    names = {r["name"] for r in made if r["kind"] == "joint"}
    mechs, cyls, followers, riders, rows, cameras = [], [], [], [], [], []
    for r in made:
        if r["kind"] not in ("joint", "cylinder", "mechanism", "step", "label", "animation", "scene", "camera"):
            raise Refused(f"Take back of a {r['kind']} is not available here")
        ref = _find(scene, r["thing"]).ref
        if r["kind"] == "camera":
            cameras.append(_camera(scene, ref, notes))
        if r["kind"] in ("scene", "camera", "animation", "label"):
            notes.append(f"Remove {r['kind']} {r['name']}")
        if r["kind"] == "scene":
            for a in s.animations:
                if a.start_shot == ref.name and ("animation", R.id_of("animation", a)) not in targets:
                    raise Refused(f"{a.name} starts from {ref.name}. Change its start scene first")
    for m in s.mechanisms:
        j = linkages.input_joint(scene, m)
        if ("mechanism", R.id_of("mechanism", m)) in targets or j and j.name in names:
            mechs.append(linkages.to_spec(scene, m))
            if j and m.own_joint:
                names.add(j.name)
            notes.append(f"Remove mechanism {m.name}")
    for c in s.cylinders:
        j, _ = cylinders.arm_joint(scene, c)
        if ("cylinder", R.id_of("cylinder", c)) in targets or j and j.name in names:
            cyls.append(cylinders.to_spec(c))
            notes.append(f"Remove cylinder {c.name}")
    for j in s.joints:
        if j.name in names:
            notes.append(f"Remove {j.name} with its current limits and {plural(len(joints.members(j)), 'part')} set free")
            continue
        if j.follows in names:
            if j.couple_table or joints.more_of(j):
                raise Refused(f"Unlink the special coupling on {j.name} first")
            followers.append([j.name, R.id_of("joint", j), j.follows, j.couple_ratio,
                              j.couple_offset_angle if j.kind == "ROTATE" else j.couple_offset_dist])
            notes.append(f"{j.name} stops following {j.follows}")
        under = joints.rides_on(scene, j)
        if under and under.name in names:
            riders.append([j.name, R.id_of("joint", j), under.name])
            notes.append(f"{j.name} stays and moves down one level")
    for a in s.animations:
        whole = ("animation", R.id_of("animation", a)) in targets
        for i, b in enumerate(a.blocks):
            if whole or ("step", R.id_of("step", b)) in targets or b.kind == "JOINT" and b.joint in names:
                if b.kind != "JOINT":
                    raise Refused(f"Keep {a.name} until its other steps have been moved")
                rows.append(_row("step", b, i, a))
                notes.append(f"Remove step {i + 1} of {a.name} ({b.joint}). Later steps may move")
    for lm in s.lead_motions:
        for i, b in enumerate(lm.rows):
            if b.kind == "JOINT" and b.joint in names:
                rows.append(_row("lead_row", b, i, lm))
                notes.append(f"Remove {b.joint} from lead motion {lm.name}")
    for pose in s.poses:
        for i, b in enumerate(pose.joints):
            if b.joint in names:
                rows.append(_row("pose", b, i, pose))
                notes.append(f"Remove {b.joint} from pose {pose.name}")
    for kind in ("animation", "label", "scene"):
        for i, x in enumerate(getattr(s, COLLECTIONS[kind])):
            if (kind, R.id_of(kind, x)) in targets:
                rows.append(_row(kind, x, i))
                if kind == "scene":
                    rows[-1]["shot"] = _shot(x)
                elif kind == "animation" and (x.cards or x.music_on):
                    raise Refused("Move the picture cards and music before taking this animation back")
    for note in linked:
        if any(r["thing"]["id"] in json.dumps(note.get("links", [])) for r in made):
            notes.append("A note keeps its words but loses its link")
    specs = joints.to_specs(scene, only=names)
    if len(specs) != len(names):
        raise Refused("A broken joint cannot be put back safely")
    for sp in specs:
        sp["value"] = 0.0
        if sp["base_joint"] and sp["base_joint"] not in names:
            sp["seat_id"] = R.id_of("joint", s.joints[sp["base_joint"]])
            sp["base"] = "@seat:" + sp["base_joint"]
            sp["base_joint"] = None
    return dict(cameras=cameras, joints=specs, cylinders=cyls, mechanisms=mechs, followers=followers, riders=riders, rows=rows)


def _collection(scene, row):
    s = scene.fresing
    kind = row["kind"]
    parent = {"step": s.animations, "lead_row": s.lead_motions, "pose": s.poses}.get(kind)
    owner = parent.get(row["owner"]) if parent is not None else s
    if owner is None or row["parent"] and R.id_of("animation" if kind == "step" else "lead", owner) != row["parent"]:
        raise Refused(f"The owner of the {kind} changed")
    return getattr(owner, COLLECTIONS[kind])


def _remove(scene, bundle):
    from . import animation, cylinders, joints, linkages
    s = scene.fresing
    # Steps first, then their animations. Remove high indices first within a list.
    for outer in (False, True):
        for row in reversed(bundle["rows"]):
            if (row["kind"] == "animation") == outer:
                _collection(scene, row).remove(row["index"])
    for cam in bundle["cameras"]:
        from . import cameras
        cameras.remove_camera(scene.objects[cam["name"]])
    for sp in reversed(bundle["cylinders"]):
        cylinders.remove(scene, s.cylinders[sp["name"]])
    for sp in reversed(bundle["mechanisms"]):
        linkages.remove(scene, s.mechanisms[sp["name"]])
    for sp in reversed(bundle["joints"]):
        if sp["name"] in s.joints:
            joints.remove(scene, s.joints[sp["name"]])
    for a in s.animations:
        if any(r["owner"] == a.name and r["kind"] == "step" for r in bundle["rows"]):
            animation.resolve_times(a)


def _parts_for(scene, bundle, putting):
    by_uid = _by_uid(scene)
    s = scene.fresing
    required = []
    for kind in ("joints", "cylinders", "mechanisms"):
        for sp in bundle[kind]:
            if putting and sp["name"] in getattr(s, kind):
                raise Refused(f"Another thing is now called {sp['name']}")
            for k in ("members", "barrel", "rod", "stages"):
                required.extend(sp.get(k, []))
            for link in sp.get("links", []):
                required.extend(link)
            for k in ("base", "barrel_carrier", "rod_carrier"):
                uid = sp.get(k)
                if uid:
                    if uid.startswith("@seat:") and uid[6:] in s.joints:
                        if putting and (not sp.get("seat_id") or sp["seat_id"] != R.id_of("joint", s.joints[uid[6:]])):
                            raise Refused("The joint it sat on changed")
                        by_uid[uid] = s.joints[uid[6:]].motion
                    required.append(uid)
    if putting:
        for cam in bundle["cameras"]:
            if cam["name"] in bpy.data.objects:
                raise Refused("This camera name is now in use")
            for name in cam["shots"]:
                shot = s.shots.get(name)
                if shot and shot.camera:
                    raise Refused(f"{name} now has another camera")
    animations = {r["data"]["name"] for r in bundle["rows"] if r["kind"] == "animation"}
    for row in bundle["rows"]:
        if putting and not (row["kind"] == "step" and row["owner"] in animations):
            _collection(scene, row)
        if row["part"]:
            required.append(row["part"])
        if putting and row["kind"] == "scene":
            if row["data"]["name"] in s.shots:
                raise Refused("This scene name is now in use")
            cid = row["shot"]["camera"]
            if cid and not any(cam["id"] == cid for cam in bundle["cameras"]):
                _find(scene, dict(kind="camera", id=cid, name=""))
        if putting and row["kind"] == "animation" and row["data"]["name"] in s.animations:
            raise Refused("That animation name is in use")
    if any(uid not in by_uid for uid in required):
        raise Refused("A part needed to put this back is missing or no longer unique")
    if putting:
        for name, tid, *_ in bundle["followers"] + bundle["riders"]:
            j = s.joints.get(name)
            if not j or not tid or tid != R.id_of("joint", j) or j.follows and any(x[0] == name for x in bundle["followers"]):
                raise Refused(f"{name} changed. Its link cannot safely be put back")
    return by_uid


def _restore(scene, bundle):
    from . import animation, cylinders, joints, lead_motions, linkages
    s = scene.fresing
    by_uid = _parts_for(scene, bundle, True)
    for kind, module in (("joints", joints), ("mechanisms", linkages), ("cylinders", cylinders)):
        if bundle[kind]:
            warnings = module.rebuild_from_specs(scene, bundle[kind], by_uid)
            if warnings:
                raise Refused(" ".join(warnings))
    for name, _, seat in bundle["riders"]:
        joints.set_base(scene, s.joints[name], s.joints[seat].motion)
    for name, _, leader, ratio, offset in bundle["followers"]:
        joints.set_follows(scene, s.joints[name], leader, ratio, offset)
    for data in bundle["cameras"]:
        from . import cameras, build
        previous = scene.camera
        cam = cameras.add_camera(scene, name=data["name"])
        cam[R.FR_ID] = data["id"]
        cam.matrix_world = build.list_to_mat(data["matrix"])
        for field in CAMERA_FIELDS:
            setattr(cam.data, field, data["data"][field])
        if not data["active"] or previous:
            scene.camera = previous
        for name in data["shots"]:
            if name in s.shots:
                s.shots[name].camera = cam
    for outer in (True, False):
        for row in bundle["rows"]:
            kind = row["kind"]
            if (kind == "animation") != outer:
                continue
            items = _collection(scene, row)
            item = items.add()
            with lead_motions.quiet():
                for field in ROW_FIELDS[kind]:
                    setattr(item, field, row["data"][field])
            if kind == "scene":
                _fill_shot(scene, item, row["shot"])
            if row["part"]:
                item.part = by_uid[row["part"]]
            if row["id"]:
                item[R.STEP_ID if kind == "step" else R.FR_ID] = row["id"]
            items.move(len(items) - 1, min(row["index"], len(items) - 1))
    for name in {r["owner"] for r in bundle["rows"] if r["kind"] == "step"}:
        animation.resolve_times(s.animations[name])


def _pack(bundle):
    # The folder limits text length, list length and nesting. ASCII JSON chunks survive its whitespace cleaning.
    text = json.dumps(bundle, ensure_ascii=True, separators=(",", ":"), allow_nan=False).replace(" ", "\\u0020")
    return S.plain([text[i:i + 1800] for i in range(0, len(text), 1800)], "the changes to put back")


def _unpack(chunks):
    try:
        bundle = json.loads("".join(chunks))
        if not isinstance(bundle, dict) or not values.finite(bundle):
            raise ValueError
        return bundle
    except (TypeError, ValueError, RecursionError):
        raise Refused("The description for Put back is damaged") from None


def plan(scene, ids, put=False):
    try:
        return _plan(scene, ids, put)
    except Refused:
        raise
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, RecursionError, OverflowError) as exc:
        raise Refused("A change is damaged or no longer fits this project") from exc


def _plan(scene, ids, put):
    """Prepare a question, including what stays but changes. No Blender references escape."""
    from . import animation, compat
    _gate(scene)
    if compat.blocked(scene):
        raise Refused(compat.blocked(scene))
    all_rows, _, linked = read(scene, force=True)
    chosen = set(ids)
    if not chosen or not chosen <= {r["id"] for r in all_rows}:
        raise Refused("Pick a change that is still in the list")
    notes, edits, made, bundle = [], [], [], None
    if animation.has_keys(scene):
        notes.append("The built animation comes off. Build it again afterwards")
    for r in all_rows:
        if r["id"] not in chosen or r["op"] != "make":
            continue
        if r["state"] in ("proposed", "skipped", "choose"):
            raise Refused("That card has not been applied")
        if put:
            if not r["missing"] or not r.get("restore"):
                raise Refused("There is no removed item to put back here")
            saved = _unpack(r["restore"])
            if r["id"] not in saved["ids"] or not any(
                    x["id"] == r["thing"]["id"] for k in ("joints", "cylinders", "mechanisms", "rows", "cameras")
                    for x in saved[k]):
                raise Refused("The saved description is for another change")
            if bundle and bundle != saved:
                raise Refused("Put these groups back separately")
            bundle = saved
            chosen.update(bundle["ids"])
            notes.append(f"Put back {r['name']} and its links")
        elif r["missing"]:
            raise Refused(f"{r['name']} is no longer in the project")
        made.append(r)
    if made and not put:
        bundle = _capture(scene, made, notes, linked)
        removed = {x["id"] for k in ("joints", "cylinders", "mechanisms", "rows", "cameras") for x in bundle[k] if x["id"]}
        chosen.update(r["id"] for r in all_rows if r["thing"].get("id") in removed
                      and r["state"] in ("applied", "changed", "stands"))
        bundle["ids"] = sorted(chosen & {r["id"] for r in all_rows if r["thing"].get("id") in removed})
        _pack(bundle)
    if bundle:
        _parts_for(scene, bundle, put)
    included = set(bundle["ids"]) if bundle else set()
    for r in all_rows:
        # Find joints lists what a joint rides on. A rider stays, one level down.
        if r["op"] == "make" and r["helper"].startswith("app:find"):
            continue
        if not put and chosen.intersection(r["needs"]) and r["state"] in ("applied", "changed", "stands"):
            if r["id"] not in chosen:
                notes.append(f"Also take back {r['title']}")
                chosen.add(r["id"])
    selected = [r for r in all_rows if r["id"] in chosen]
    for r in selected if put else reversed(selected):
        if r["id"] in included:
            if not put and r["status"] == "chosen by you":
                notes.append(f"Your edit to {r['name']} ({values.show(r['unit'], r['now'])}) goes with it")
            if put and not r["missing"]:
                raise Refused(f"{r['name']} is already in the project")
            continue
        if r["op"] != "set" or r["missing"] or r["derived"] or r["status"] in ("waiting", "skipped"):
            raise Refused(f"{r['title']}: {r['status']}")
        if r.get("newer") and r["newer"] not in chosen:
            raise Refused("Take the newer change back first")
        if put and r["status"] != "taken back" and r["state"] != "taken_back":
            raise Refused("Take this value back before putting it back")
        if not put and r["status"] == "taken back":
            raise Refused("That value is already back")
        if put and not values.same(r["now"], r["before"]):
            if any(other["key"] == r["key"] and other["status"] == "taken back" and other["id"] not in chosen
                   and values.same(other["written"], r["before"]) for other in all_rows):
                raise Refused("Put the earlier change back first")
            notes.append(f"Replace the current value of {r['name']} ({values.show(r['unit'], r['now'])})?")
        if r["status"] == "chosen by you":
            notes.append(f"You changed {r['name']} since. Replace {values.show(r['unit'], r['now'])}?")
        _, target = pair(r, r["now"], r["written"] if put else r["before"])
        notes.append(f"{r['name']} {r['field'].replace('_', ' ')} → {target}")
        edits.extend(_settings(scene, r, put, notes))
    return dict(scene=scene.session_uid, ids=list(ids), put=put, notes=notes, edits=edits, bundle=bundle,
                selected=[(r["id"], r["written"], r.get("written_by", ""), r["op"]) for r in selected])


def apply(scene, question):
    """Rebuild the question at confirmation. Use only the freshly read plan, never the UI's copy."""
    from . import animation
    fresh = plan(scene, question["ids"], question["put"])
    if fresh != question:
        raise Refused("Something changed since the question. Check the list again")
    put, bundle = fresh["put"], fresh["bundle"]
    if bundle and not put:
        R.give_all(scene, (*T.ID_KINDS, "camera", "scene"))
        from . import joints
        with joints.cad_pose(scene):
            saved = _capture(scene, [r for r in rows(scene) if r["id"] in fresh["ids"] and r["op"] == "make"], [], [])
        saved["ids"] = bundle["ids"]
        bundle = saved
    packed = _pack(bundle) if bundle and not put else None
    updates = []
    for rid, written, who, op in fresh["selected"]:
        body = S.set_body(written, who, "stands" if put else "taken_back")
        if packed and op == "make":
            body["restore"] = packed
        updates.append(("record.set", rid, body))
    done = []
    try:
        if animation.has_keys(scene):
            animation.clear_keys(scene)
        if put and bundle:
            _restore(scene, bundle)
        for edit in fresh["edits"]:
            done.append(edit)
            _write(scene, edit)
        if bundle and not put:
            _remove(scene, bundle)
        T.settle(scene)
    except Exception as exc:
        try:
            for kind, at, before, after in reversed(done):
                _write(scene, (kind, at, after, before))
        finally:
            T._undo_step("Unfinished change")
        raise Refused(f"Could not finish: {exc}. Use Ctrl+Z to undo this operation") from None
    P.S["held"].extend(updates)
    P._write_held(scene)
    from . import review_notes
    review_notes.invalidate()
    M.changed()
    return plural(len(fresh["selected"]), "change") + (" put back" if put else " taken back")


def keep(scene, cid):
    """Picking the current value is a decision, even when it equals the last helper write."""
    _gate(scene)
    card = P.S["cards"][cid]
    P._gates(scene, card)
    for rec in card["records"]:
        p = rec["p"]
        if rec["op"] != "set" or not rec["users"]:
            continue
        if C.key(P._link(scene, rec)) != C.key(rec["link"]):
            raise Refused("The name belongs to another thing now")
        now = P.read(scene, p["thing"], p["field"])
        if not values.same(now, rec["before"]):
            rec["before"] = now
            raise Refused("The setting changed again. Check both values first")
        setting = P._setting(rec["link"], p["field"])
        P.S["wrote"].pop(setting, None)
        P.S["kept"].add(setting)
    P.skip(scene, cid)
    for rec in card["records"]:
        if rec["users"]:
            P._keep(scene, "record.set", rec["id"], S.set_body(rec["before"], "you", "skipped"))
