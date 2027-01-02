"""One local, explicitly released snapshot of the active film. No persistent permission."""
import base64
import os
from pathlib import Path
import tempfile
import uuid

import bpy

from ..core import helper_tools as H, review_ai as A, review_notes as N, review_remarks, review_store
from ..core.quick_look import png_bytes
from . import ai_level, animation, build, cameras, compat, film_check, film_walk, helper, joints, quick_look
from . import review_notes as notes, review_remarks as scan, review_things, review_try, world_ai

CURRENT = {}


def available(scene):
    return bool(scene and not os.getenv("FRESING_DISABLE_FILM_AI") and not notes.locked(scene)
                and ai_level.of_project() in (H.TEXT, H.PICTURES))


def check(scene, pictures=False):
    if not available(scene) or scene != bpy.context.scene or not review_things.may_write():
        raise H.Refused("Film AI is unavailable here")
    if pictures and (ai_level.of_project() != H.PICTURES or
                     scene.fresing.world_hide_model and world_ai.available(scene)):
        raise H.Refused("Check the AI level and Hide my model before including pictures")
    if not bpy.data.filepath or not animation.active(scene):
        raise H.Refused("Save the project and choose an animation first")
    blocked = compat.blocked(scene) or review_try.blocked(scene)
    if blocked:
        raise H.Refused(blocked)
    return animation.active(scene)


def identity(scene, a):
    return helper._OPENED[0], bpy.data.filepath, scene.session_uid, a.name, a.as_pointer()


def signature(scene, a):
    return (film_check.steps_key(scene, a), tuple((ob.session_uid, ob.name) for ob in cameras.fr_cameras(scene)),
            tuple((ob.session_uid, ob.get(build.PROP_UID), ob.get(build.PROP_NAME)) for ob in build.iter_parts(scene)))


def current(scene):
    a = check(scene, bool(CURRENT.get("pictures")))
    if CURRENT.get("identity") != identity(scene, a) or CURRENT["signature"] != signature(scene, a):
        raise H.Refused("The film changed. Prepare another question")
    return CURRENT


def stills(scene, a, frames):
    job = quick_look.Job(bpy.context, a)
    size = quick_look.size_of(a)
    size = tuple(max(1, round(512 * n / max(size))) for n in size)
    before = scene.frame_current, scene.frame_subframe, scene.camera
    out = {}
    try:
        for frame in frames:
            scene.frame_set(frame)
            out[frame] = png_bytes(job._draw(size, "SOLID"))
    finally:
        scene.frame_set(before[0], subframe=before[1])
        scene.camera = before[2]
        if job._off is not None:
            job._off.free()
    return out


def sample(scene, a, windows, existing, last):
    from . import ui_review_remarks
    if not film_check.is_current(scene, a.name) or not scene.camera or not animation.shows_film_camera(scene, a):
        raise H.Refused("Build the film, pause and select its camera first")
    length = animation.length_seconds(a)
    report = review_remarks.Report(ui_review_remarks._limits())
    cuts = scan._steps(scene, a, report, length, "")
    scan._clashes(scene, a, report)
    for _ in scan._pictures(scene, a, report, length, cuts, "", []):
        pass
    cuts.update(m.frame for m in scene.timeline_markers if m.camera)
    def frame(t):
        return animation.frame_of(a, t)
    spans = [(frame(w.start), frame(w.end)) for w in windows]
    spans.extend((frame(m.t0), frame(m.t1)) for m in film_walk.walk(scene, a))
    odd = [frame(r.start) for r in report.top([])]
    odd.extend(frame(n["start"]) for n in existing if n["state"] in N.OPEN)
    return A.frames(last, cuts, spans, odd)


def prepare(scene, pictures=False):
    CURRENT.clear()
    a = check(scene, pictures)
    s = scene.fresing
    existing = scan._existing(scene, a)
    windows, active = notes._windows(scene, a)
    last = animation.frame_of(a, animation.length_seconds(a))
    frames = sample(scene, a, windows, existing, last) if pictures else []
    if len(frames) > 160:
        raise H.Refused("Over 160 stills. Choose a shorter animation or ask with text only")
    targets = {"film": dict(name=a.name)}
    for i, cam in enumerate(cameras.fr_cameras(scene), 1):
        targets[f"camera{i}"] = dict(name=cam.name)
    for w, (i, b, _) in zip(windows, active):
        fixes = []
        if b.length_rule == "OWN" and b.duration > 0 and w.end > w.start and not animation._own_length(b):
            fixes.extend(("longer", "slower"))
        if b.start_rule == "AT":
            fixes.append("later")
        if b.kind == "CAMERA" and b.camera_mode == "CUT" and b.camera:
            fixes.append("camera")
        row = dict(name=w.name, kind=b.kind, start=w.start, end=w.end, joint=b.joint, fixes=fixes)
        if b.kind == "CAMERA":
            row.update(mode=b.camera_mode, camera=b.camera.name if b.camera else "")
        if b.kind == "JOINT" and (j := s.joints.get(b.joint)):
            row.update(target=joints.to_display(j.kind, w.target), unit=joints.unit_label(j.kind), easing=b.easing)
        targets[f"step{i+1}"] = row
    for i, j in enumerate(s.joints, 1):
        targets[f"joint{i}"] = dict(name=j.name, kind=j.kind, unit=joints.unit_label(j.kind),
                                   limits=[joints.to_display(j.kind, n) for n in joints.limits(j)] if j.use_limits else [])
    for i, row in enumerate(helper._read_parts(scene)["rows"].values(), 1):
        if row["kind"] == "part" and row["copies"] == 1:
            targets[f"part{i}"] = dict(name=row["name"], fixes=["hide"])
    opened = {f"note{i}": n for i, n in enumerate(existing, 1) if n["state"] in N.OPEN}
    data = dict(request=uuid.uuid4().hex, instructions=A.ASK, film=a.name, fps=animation.fps_of(a), last=last,
                scenes=[dict(name=x.name, camera=x.camera.name if x.camera else "") for x in s.shots],
                captions=a.fin_captions, title=a.fin_title if a.fin_title_on else "", things=targets,
                notes={k: dict(seconds=n["start"], text=n["text"]) for k, n in opened.items()},
                frames=frames, view="Solid camera stills" if frames else "Text only")
    raw = A.encode(data)
    if len(raw) > 1_000_000:
        raise H.Refused("The film description exceeds 1 MB. Choose a smaller example")
    images = stills(scene, a, frames) if frames else {}
    CURRENT.update(identity=identity(scene, a), signature=signature(scene, a), data=data, raw=raw, pictures=images,
                   notes={k: n["id"] for k, n in opened.items()}, linked=False, folder="")
    return CURRENT


def folder(scene, directory):
    q = current(scene)
    root = Path(tempfile.mkdtemp(prefix="Film-", dir=directory))
    (root / "film.json").write_bytes(q["raw"])
    for frame, png in q["pictures"].items():
        (root / f"frame_{frame:04d}.png").write_bytes(png)
    q["folder"] = str(root)
    return root


def camera_value(cam):
    return dict(name=cam.name, id=review_things.id_of("camera", cam))


def camera_for(scene, value):
    if type(value) is dict and value.get("id"):
        found = [c for c in cameras.fr_cameras(scene) if camera_value(c) == value]
        if len(found) == 1 and found[0].name in scene.objects:
            return found[0]
    raise review_store.Refused("The saved camera changed. Check the cut again")


def proposal(scene, a, row, targets):
    """Only convert checked, offered choices. No field, name, address or operation comes from free text."""
    from . import review_proposals as P
    target = targets[row["thing"]]
    action, value = next(iter(row["fix"].items()))
    if action not in target.get("fixes", []):
        raise H.Refused("That fix is unavailable for this thing")
    name = target["name"]
    thing = name
    if action == "hide":
        field = "hide_render"
        if len(helper.objects(scene, name)) != 1 or P.read(scene, name, field):
            raise H.Refused("Choose one visible part")
    else:
        index = int(row["thing"][4:])-1
        b = a.blocks[index]
        # Labels such as 'Cut' and 'Raise' can repeat even within one film.
        sid = review_things.link_to(scene, "step", b, a)["id"]
        thing = "film-step:" + sid
        if action == "camera":
            if not value.startswith("camera"):
                raise H.Refused("Choose a listed camera")
            new = scene.objects.get(targets[value]["name"])
            if not new or new == b.camera:
                raise H.Refused("Choose another camera")
            for cam in (b.camera, new):
                review_things.link_to(scene, "camera", cam)
                camera_for(scene, camera_value(cam))
            field, value = "cut_camera", camera_value(new)
        else:
            field = "start" if action == "later" else "duration"
            before = getattr(b, field)
            if action == "slower":
                value *= before
            if value <= before + .00001 or (value + (b.duration if field == "start" else b.start)) * animation.fps_of(a) > 1_048_572:
                raise H.Refused("The new time must be later and fit on the time line")
    title = f"{name} · {field.replace('_', ' ')} → {P.words(field, value)}"
    return H.proposal(title, thing, field, value, row["why"])


def receive(scene, raw):
    from . import review_proposals as P
    q = current(scene)
    data = q["data"]
    targets = data["things"]
    rows = A.answer(raw, data["request"], data["last"], targets)
    a = animation.active(scene)
    existing = scan._existing(scene, a)
    opened = {n["id"]: n for n in existing if n["state"] in N.OPEN}
    if any("note" in row and q["notes"].get(row["note"]) not in opened for row in rows):
        raise H.Refused("Choose a note still open on this film")
    q["linked"] = False
    added = cards = skipped = 0
    before = scene.frame_current, scene.frame_subframe, scene.camera
    try:
        for row in rows:
            key = q["notes"].get(row.get("note"))
            name = review_store.clean(targets[row["thing"]]["name"], 200)
            f = row["frame"]
            t = (f-1)/data["fps"]
            if not key:
                if any(n["start"]-.5/data["fps"] <= t <= n["end"]+.5/data["fps"]
                       and A.same_issue(row["what"], name, n["text"]) for n in existing):
                    skipped += 1
                    continue
                part = None
                if row["thing"].startswith("part"):
                    found = helper.objects(scene, targets[row["thing"]]["name"])
                    if len(found) != 1:
                        raise H.Refused("The part changed. Prepare another question")
                    part = found[0]
                step = int(row["thing"][4:])-1 if row["thing"].startswith("step") else None
                text = f'{name} · {row["what"]} — {row["why"]}'
                scene.frame_set(f)
                key = notes.add(scene, text, start=f, source="ai:film", part=part, step=step,
                                picture=q["pictures"].get(f))
                existing.append(dict(text=text, start=t, end=t))
                added += 1
            if "fix" in row:
                run = H.Run("Film · " + row["what"], helper="note:" + key)
                if any(P.S["runs"][c["run"]]["helper"] == run.helper for c in P.waiting()):
                    skipped += 1
                    continue
                try:
                    p = proposal(scene, a, row, targets)
                    P.Sink(scene).propose(run, [p], film_fix=dict(frame=f, film=a.name))
                    cards += 1
                except (H.Refused, review_store.Refused):
                    skipped += 1
    finally:
        scene.frame_set(before[0], subframe=before[1])
        scene.camera = before[2]
        notes.refresh(scene)
    CURRENT.clear()
    return dict(added=added, proposals=cards, skipped=skipped)


def call(session, name, args):
    scene = session.project.scene
    gate = H.allowed(A.TOOLS[name], session.ai_level, session.client_view)
    if not gate.ok:
        raise H.Refused(gate.why)
    q = current(scene)
    if not q["linked"] or q["pictures"] and session.ai_level != H.PICTURES:
        raise H.Refused("Allow the linked app to read this film first")
    if name == "review_film" and not args:
        return q["data"]
    if name == "review_frame" and type(args.get("frame")) is int and args["frame"] in q["pictures"]:
        return dict(picture=base64.b64encode(q["pictures"][args["frame"]]).decode(), type="image/png")
    if name == "review_reply" and type(args.get("answer")) is str:
        return receive(scene, args["answer"].encode())
    raise H.Refused("Use the prepared film and its listed frames")


def _trial_target(scene, card):
    from . import review_proposals as P
    from ..core import review_changes
    a = check(scene)
    P._gates(scene, card)
    rec = card["records"][0]
    p = rec["p"]
    if (card["film_fix"]["film"] != a.name or not rec["link"]["id"]
            or review_changes.key(rec["link"]) != review_changes.key(P._link(scene, rec))
            or rec["before"] != P.read(scene, p["thing"], p["field"])):
        raise H.Refused("The target changed. Ask again")
    key = P.S["runs"][card["run"]]["helper"][5:]
    if not any(n["id"] == key and n["state"] in N.OPEN for n in scan._existing(scene, a)):
        raise H.Refused("This film note is no longer open")
    if p["field"] == "hide_render":
        if len(helper.objects(scene, p["thing"])) != 1:
            raise H.Refused("The part is no longer unique")
    elif p["field"] == "cut_camera":
        camera_for(scene, rec["before"])
        camera_for(scene, p["value"])
    return a, p


def check_trial(scene, card, by_itself):
    from . import review_proposals as P
    try:
        a, p = _trial_target(scene, card)
        if by_itself or card.get("tried") != signature(scene, a):
            raise P.No("Try this fix in Review > Changes first")
        if p["field"] == "hide_render" and animation.has_keys(scene):
            raise P.No("Stop the built film first so the part stays hidden")
    except (review_store.Refused, H.Refused) as exc:
        raise P.No(str(exc)) from None


def trial(scene, card, picture):
    """Run the real timing rules on a copy or show the two camera views. Restore before returning."""
    from ..core import step_times
    from . import review_proposals as P
    card.pop("tried", None)
    a, p = _trial_target(scene, card)
    field, v = p["field"], p["value"]
    images = []
    if field in ("duration", "start"):
        _, ref, owner = P.target(scene, p["thing"], field)
        if owner != a:
            raise H.Refused("Select the film this step belongs to")
        i = list(a.blocks).index(ref)
        rules = animation.rules_of(a, True)
        before = step_times.work_out(rules, animation.fps_of(a))
        setattr(rules[i], field, v)
        after = step_times.work_out(rules, animation.fps_of(a))
        if after[i].problem or before[i] == after[i]:
            raise H.Refused(after[i].problem or "This time follows another setting")
        def span(times):
            return f"{times[i].start:g}–{times[i].end:g} s"
        changed = sum(x != y for x, y in zip(before, after))-1
        line = f"Step {i+1} · {span(before)} → {span(after)}. Other times affected: {changed}"
    else:
        f, sub, cam = scene.frame_current, scene.frame_subframe, scene.camera
        ob = None
        try:
            scene.frame_set(card["film_fix"]["frame"])
            if field == "cut_camera":
                scene.camera = camera_for(scene, card["records"][0]["before"])
            images.append(picture())
            if field == "cut_camera":
                scene.camera = camera_for(scene, v)
            else:
                part = helper.objects(scene, p["thing"])[0]
                if not part.visible_get():
                    raise H.Refused("Show the part in the view to compare it")
                selected = part.select_get()
                ob = part
                ob.hide_set(True)
                bpy.context.view_layer.update()
            images.append(picture())
            if any(x is None for x in images):
                raise H.Refused("Open a camera view to try this fix")
        finally:
            if ob is not None:
                ob.hide_set(False)
                if selected:
                    ob.select_set(True)
            scene.frame_set(f, subframe=sub)
            scene.camera = cam
        line = "Current view and proposed view"
    card["tried"] = signature(scene, a)
    card["trial_line"] = line
    return images
