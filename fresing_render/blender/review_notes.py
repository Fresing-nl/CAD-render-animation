"""Film notes on a Blender scene. Reuse 0776 for identity, undo, folder ownership and Save As."""
from __future__ import annotations

import os
import time
from collections import Counter

import bpy

from ..core import review_notes as N
from ..core import review_store as S
from ..core import review_things as T
from . import animation, build, compat, lock, workspaces
from . import review_things as R


def locked(scene):
    return lock.ON[0] or workspaces.locked(scene)


_SCENES = {}


def scene_key(scene, give=False):
    """Reuse the late review id on the scene itself. A Full Copy starts with a copy of that id."""
    uid = scene.session_uid
    key = scene.get(R.FR_ID) or _SCENES.get(uid)
    if T.is_id(key) and any(s.session_uid < uid and s.get(R.FR_ID) == key for s in bpy.data.scenes):
        key = None
    if give:
        if not T.is_id(key):
            key = T.new_id()
        _SCENES[uid] = key
        if scene.get(R.FR_ID) != key:
            scene[R.FR_ID] = key
    return key if T.is_id(key) else ""


@bpy.app.handlers.persistent
def before_save(*_):
    if R.may_write():
        for scene in bpy.data.scenes:
            # The first page may go out after this save. An id first given at
            # export would disappear on reopening without another save.
            if not scene.library and scene.fresing.animations:
                R.give_all(scene, ("animation", "step"))
            if not scene.library and (scene.fresing.animations or scene.session_uid in _SCENES or T.is_id(scene.get(R.FR_ID))):
                scene_key(scene, give=True)


@bpy.app.handlers.persistent
def loaded(*_):
    _SCENES.clear()
    invalidate()
    # The first Save As can precede the first ordinary save with the id. Recover only
    # at load, in the project's own folder, never on creation of another scene.
    scenes = [s for s in bpy.data.scenes if not s.library and not s.get(R.FR_ID)]
    if not scenes or not bpy.data.filepath or not os.path.isdir(R.folder()) or locked(bpy.context.scene):
        return
    try:
        st = R.store(bpy.context.scene, make=False)
        if not st.exists():
            return
        lines = st.lines()
    except (OSError, S.Refused):
        return
    taken = {s.get(R.FR_ID) for s in bpy.data.scenes}
    for scene in scenes:
        ids = {n["scene"] for n in lines if n["e"] == "note" and n.get("scene_name") == scene.name
               and T.is_id(n.get("scene")) and n["id"].startswith("n-" + n["w"] + "-")}
        if len(ids) == 1 and not ids & taken:
            _SCENES[scene.session_uid] = ids.pop()
            taken.add(_SCENES[scene.session_uid])


def _writer(scene, *, shared=False):
    if locked(scene):
        raise S.Refused("Film notes are private in Client view")
    from . import project_lock, review_try
    why = compat.blocked(scene)
    if shared and why and not compat.STATE.get("newer") and project_lock.read_only_note():
        # A second desk can append to its own review file, never make a project
        # identity or change the file that the first desk is editing.
        if review_try.blocked(scene):
            raise S.Refused(review_try.blocked(scene))
        st = R.store(scene, make=False)
        if not st.exists() or st.head().get("broken") or not scene.get(R.FR_ID):
            raise S.Refused("Ask the owner to keep a first note and save this shared project")
        return st
    why = why or review_try.blocked(scene)
    if why:
        raise S.Refused(why)
    return R.store(scene)


def _windows(scene, anim, give=False):
    """Use Build's actual rounded frames, including a half-frame shared between steps."""
    if anim is None:
        return [], []
    on = [(i, b, t) for i, (b, t) in enumerate(zip(anim.blocks, animation.step_times_of(anim))) if b.enabled]
    frames = animation.frames_of(anim, [(t.start, t.duration) for _, _, t in on])
    fps = animation.fps_of(anim)
    out = []
    seen = set()
    for (_, b, _), (first, last) in zip(on, frames):
        sid = R.id_of("step", b)
        if give and (not sid or sid in seen):
            sid = R.give_id(scene, "step", b, anim)
        seen.add(sid)
        joint = scene.fresing.joints.get(b.joint)
        target = 0
        key = b.kind
        if joint is not None:
            key = R.id_of("joint", joint)
            if give and not key:
                key = R.give_id(scene, "joint", joint)
            key = key or b.joint
            target = animation._block_values(joint, b)[1] if b.kind == "JOINT" else b.speed_rpm
        elif b.kind == "CYLINDER":
            key, target = b.cylinder, b.to_stroke
        elif b.kind == "MECHANISM":
            key, target = b.mechanism, b.to_height
        elif b.kind == "CAMERA":
            key, target = R.id_of("camera", b.camera) if b.camera else b.kind, b.orbit_angle
        elif b.target_uid:
            key = b.target_uid
        out.append(N.Window(sid, b.name or animation.block_label(b, scene), (first - 1) / fps,
                            (last - 1) / fps, key, target))
    return out, on


def _make(scene, t0, t1, part, step=None, *, from_page=False):
    from . import film_walk
    a = animation.active(scene)
    links = []

    def offer(kind, item, inside=None):
        if item is not None:
            lk = R.link_to(scene, kind, item, inside, give=not from_page)
            if lk not in links:
                links.append(lk)
            return lk

    parents, movers = set(), []
    if part is not None:
        if part.name not in scene.objects or part.get(build.PROP_KIND) not in T.PART_KINDS:
            raise S.Refused("Pick a part in this scene")
        offer(part[build.PROP_KIND], part)
        p = part
        while p is not None:
            parents.add(p.get(build.PROP_UID, ""))
            movers.extend(j for j in scene.fresing.joints if j.motion == p)
            p = p.parent
        if movers:
            offer("joint", movers[0])
    anim = R.link_to(scene, "animation", a) if a is not None else None
    windows, on = _windows(scene, a, give=R.may_write())
    moves = film_walk.walk(scene, a) if a is not None and movers else []
    prefer = {w.id for w, (i, _, _) in zip(windows, on) if i == step}
    for w, (i, b, _) in zip(windows, on):
        if w.end < t0 or w.start > t1:
            continue
        moved = {m.joint for m in moves if m.index == i}
        for j in movers:
            if j.name == b.joint or j.name in moved:
                prefer.add(w.id)
                offer("joint", j)
        if b.target_uid and b.target_uid in parents:
            prefer.add(w.id)
        if b.kind == "CYLINDER" and w.id in prefer:
            offer("cylinder", scene.fresing.cylinders.get(b.cylinder))
    at = dict(anim=anim, t0=t0, t1=t1, a=N.anchor(windows, t0, prefer), b=N.anchor(windows, t1, prefer))
    if scene.camera:
        at["camera"] = offer("camera", scene.camera)
    # The page asks about the visible part and its motion. A material
    # group's late id might not even exist in the saved project.
    if part is not None and not from_page:
        offer("group", scene.fresing.groups.get(part.get(build.PROP_GROUP, "")))
    primary = {at["a"].get("step"), at["b"].get("step")}
    # Keep both ends even across hundreds of steps. Prefer the selected part's own
    # steps and limit unrelated suggestions to three (0749, section 11).
    running = [(w, b) for w, (_, b, _) in zip(windows, on) if w.start <= t1 and w.end >= t0]
    extra = 0
    for w, b in sorted(running, key=lambda pair: (pair[0].id not in primary, pair[0].id not in prefer,
                                                  pair[1].kind not in ("CAMERA", "CAMERA_MOVE"))):
        if w.id not in primary and w.id not in prefer:
            if extra >= 3:
                continue
            extra += 1
        offer("step", b, a)
        if b.joint and not movers:
            offer("joint", scene.fresing.joints.get(b.joint))
    if len(links) > 64:
        # Keep the part, camera and the two anchors ahead of other links in a full row.
        links.sort(key=lambda lk: lk["kind"] not in (*T.PART_KINDS, "camera") and lk["id"] not in primary)
        at["omitted"] = len(links) - 64
        links = links[:64]
    return at, links


def picture_path(folder, key, create=False):
    if not N.NOTE_ID.fullmatch(key):
        raise S.Refused("Unknown picture")
    directory = os.path.join(folder, "pictures")
    path = os.path.join(directory, key + ".png")
    if S._is_link(directory) or S._is_link(path):
        raise S.Refused("The picture would lie outside the review folder")
    if create:
        os.makedirs(directory, exist_ok=True)
    return path


def add(scene, text, *, end=None, part=None, source="me", picture=None, spot=None,
        start=None, subject="", step=None):
    text = S.clean(text)
    if not text:
        raise S.Refused("Write a few words first")
    if source not in ("me", "colleague") and not source.startswith(("app:", "ai:")):
        raise S.Refused("Unknown writer")
    a = animation.active(scene)
    fps = animation.fps_of(a) if a else scene.render.fps
    first = scene.frame_current if start is None else start
    last = first if end is None else end
    if not 1 <= first <= last <= 1_048_574:
        raise S.Refused("End the note at this frame or later")
    st = _writer(scene, shared=source == "me")
    key = S.new_id("n-" + st.who["id"])
    at, links = _make(scene, (first - 1) / fps, (last - 1) / fps, part, step)
    if not R.may_write() and (not scene_key(scene) or not at["anim"] or not at["anim"].get("id")
                              or any(not w.id for w in _windows(scene, a)[0])):
        raise S.Refused("Ask the owner to save this film before adding shared notes")
    body = dict(text=text, source=source, scene=scene_key(scene, R.may_write()), scene_name=scene.name, at=at, links=links, spot=spot, picture=picture is not None)
    if source.startswith("app:"):
        body["subject"] = S.clean(subject)
    if picture is not None:
        from ..core.quick_look import png_bytes
        # Film review can reuse its own already encoded Solid frame. No picture comes from a reply.
        pixels = picture if isinstance(picture, bytes) else png_bytes(picture)
        with open(picture_path(st.folder, key, True), "xb") as f:
            f.write(pixels)
    st.append("note", key, body)
    invalidate()
    return key


def current(scene, st, lines):
    """Undo leaves the folder intact. Count a recorded fix only while its changes stand."""
    from . import review_changes
    if any("fix_ids" in line for line in lines):
        standing = {r["id"] for r in review_changes.rows(scene) if r["status"] in ("stands", "being tried")}
        lines = [line for line in lines if line["e"] != "answer" or "fix_ids" not in line or (
            isinstance(line["fix_ids"], list) and line["fix_ids"]
            and all(isinstance(key, str) and key in standing for key in line["fix_ids"]))]
    return N.fold(lines, st.owner().get("id"), scene_key(scene))


def fixed_by(scene, key, records):
    """Called after accepting one complete fix card. Leave a later decision by the reviewer alone."""
    st = _writer(scene)
    note = next((n for n in current(scene, st, st.lines()) if n["id"] == key), None)
    if not note or note["state"] not in ("open", "to fix", "being fixed"):
        return
    if note["state"] == "open":
        change(scene, key, "fix")
    if note["state"] != "being fixed":
        change(scene, key, "start")
    change(scene, key, "fixed", fix_ids=[r["id"] for r in records])


def change(scene, note_id, action, *, who="", reason="", index=0, fix_ids=None):
    st = _writer(scene, shared=True)
    owner = st.owner().get("id")
    note = next((n for n in current(scene, st, st.lines()) if n["id"] == note_id), None)
    if not note:
        raise S.Refused("This note is no longer here")
    event = "links" if action in ("keep", "drop") else "answer"
    body = dict(action=action, who=S.clean(who), reason=S.clean(reason), index=index)
    if not N.apply(note, dict(body, w=st.who["id"], by=st.who["name"], e=event), owner):
        raise S.Refused("Only the writer can change the links" if event == "links" else "Check the answer and reason")
    if fix_ids:
        body["fix_ids"] = fix_ids
    st.append(event, note_id, body)
    invalidate()


def read(scene, *, film=None):
    if locked(scene):
        return []
    st = R.store(scene, make=False)
    if not st.exists() or not scene_key(scene):
        return []
    notes = current(scene, st, st.lines())
    if film is not None:
        notes = [n for n in notes if (n["at"]["anim"] or {}).get("id") == film]
    look, answers, films = None, {}, {}

    def resolve(link):
        nonlocal look
        key = repr(link)
        if key not in answers:
            if link["kind"] in T.PART_KINDS and look is None:
                look = R.Look(scene)
            answers[key] = R.resolve(scene, link, write=False, look=look)
        return answers[key]

    for n in notes:
        at = n["at"]
        warnings = []
        n.update(start=at["t0"], end=at["t1"], place="ok", names=[], available=[], film="")
        if n.get("missing_part"):
            warnings.append(f'Cannot identify “{n["missing_part"]}” for certain.')
        if n.get("original_seconds"):
            why = "The film changed" if n.get("page_film") else "Unknown film"
            warnings.append(f'{why}. Still at {at["t0"]:.2f} s. Check the suggested links.')
            n["place"] = "look"
        if type(at.get("omitted")) is int:
            warnings.append(f'Too many links. {at["omitted"]} left out. Try a shorter stretch.')
        if at["anim"]:
            answer = resolve(at["anim"])
            if not T.writable(answer):
                warnings.append(T.says(answer) or "The animation is gone.")
                n["place"] = "lost"
            else:
                anim = answer["thing"].ref
                n["film"] = R.id_of("animation", anim)
                if n["film"] not in films:
                    films[n["film"]] = _windows(scene, anim)[0], animation.length_seconds(anim)
                windows, length = films[n["film"]]
                for field, p in (("start", at["a"]), ("end", at["b"])):
                    if n.get("original_seconds"):
                        t, state, why = p["t"], "look", ""
                    else:
                        t, state, why = N.locate(p, windows)
                    n[field] = t
                    if t > length + .5 / animation.fps_of(anim):
                        warnings.append(f"After the film’s end ({t:.2f} s of {length:.2f} s).")
                        if state != "lost":
                            state = "look"
                    if why:
                        warnings.append(why)
                    levels = ("ok", "moved", "look", "lost")
                    if levels.index(state) > levels.index(n["place"]):
                        n["place"] = state
                if n["end"] < n["start"]:
                    n["end"] = n["start"]
                    n["place"] = "lost"
                    warnings.append("Its end moved before its start.")
        for lk, decision in zip(n["links"], n["decisions"]):
            ans = resolve(lk)
            n["names"].append(ans["name"])
            n["available"].append(ans["thing"] is not None)
            if decision != "dropped":
                if T.says(ans):
                    warnings.append(T.says(ans))
                if not T.writable(ans):
                    n["place"] = "lost"
        n["warning"] = " ".join(dict.fromkeys(warnings))
    return notes if film is None else [n for n in notes if n["film"] == film]


# Only plain values cross redraw, load, scene switch or undo. Refresh outside drawing.
CACHE = {}


@bpy.app.handlers.persistent
def invalidate(*_args):
    CACHE.clear()


def cached(scene):
    if (CACHE.get("scene") == scene.session_uid and CACHE.get("file") == bpy.data.filepath
            and not locked(scene)):
        return CACHE
    return {}


def refresh(scene):
    error = ""
    try:
        notes = read(scene)
    except (OSError, S.Refused) as exc:
        error, notes = str(exc), []
    counts = Counter()
    for n in notes:
        if n["state"] in N.OPEN:
            for lk, decision in zip(n["links"], n["decisions"]):
                if decision != "dropped" and lk["id"]:
                    counts[lk["kind"], lk["id"], lk.get("in", {}).get("id", "")] += 1
    CACHE.update(scene=scene.session_uid, file=bpy.data.filepath, notes=notes, counts=counts, error=error,
                 dirty=False, read_at=time.monotonic())
    return notes


def _look_through(context, eye):
    # A local view camera must not replace the camera of the animation.
    if context.screen and eye.type == "CAMERA":
        area = next((x for x in context.screen.areas if x.type == "VIEW_3D"), None)
        if area:
            space = area.spaces.active
            space.use_local_camera = context.scene.camera != eye
            if space.use_local_camera:
                space.camera = eye
            space.region_3d.view_perspective = "CAMERA"


def jump(context, note, index=-1):
    """Navigate by freshly resolved identity, never a remembered list position."""
    from . import find_in, panels, part_show
    scene = context.scene
    if locked(scene):
        raise S.Refused("Film notes are private in Client view")
    s = scene.fresing
    a = None
    if note["film"]:
        answer = R.resolve(scene, note["at"]["anim"], write=False)
        if T.writable(answer):
            a = answer["thing"].ref
            s.animations_index = list(s.animations).index(a)
            scene.frame_set(animation.frame_of(a, note["start"]))
    if index < 0:
        index = next((i for i, lk in enumerate(note["links"]) if lk["kind"] in T.PART_KINDS
                      and note["decisions"][i] != "dropped" and note["available"][i]), -1)
        if context.screen and a and scene.camera:
            camera = note["at"].get("camera")
            result = R.resolve(scene, camera, write=False) if isinstance(camera, dict) else {}
            eye = result["thing"].ref if T.writable(result) else scene.camera
            _look_through(context, eye)
        if index < 0:
            return
    if index >= len(note["links"]):
        raise S.Refused("That link is gone")
    link = note["links"][index]
    answer = R.resolve(scene, link, write=False)
    if not T.writable(answer):
        raise S.Refused(T.says(answer))
    item = answer["thing"]
    kind, ref = item.kind, item.ref
    if kind in T.PART_KINDS:
        bpy.ops.fresing.ctx_tree(part=ref.name)
        part_show.show(scene, [ref], kind="joints", label=item.name, source=("film", note["id"]))
        return
    if kind == "camera":
        panels.open_to("FRESING_PT_camera")
        find_in.sidebar(context)
        _look_through(context, ref)
        return
    if kind == "step":
        parent = item.inside
        path = (("animations", list(s.animations).index(parent)), ("steps", list(parent.blocks).index(ref)))
    elif kind in ("joint", "group", "cylinder"):
        key = kind + "s"
        path = ((key, list(getattr(s, key)).index(ref)),)
    else:
        raise S.Refused("There is no row for this link")
    ok, why = find_in.go(context, path)
    if not ok:
        raise S.Refused(why)
