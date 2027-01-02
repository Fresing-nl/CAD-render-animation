"""What an AI helper's tools read in the open project (task 0780; the tools and their rules: ``core/helper_tools.py``,
task 0774). ``Project(scene)`` answers the tool layer's questions with the app's own functions; it changes nothing: a
test move is put back before it returns, and what a helper wants to change becomes a card (``review_proposals.py``).

* Values are the app's own: radians, metres, seconds. Names are the parts' names as the CAD file gives them.
* ``session(scene, run)`` = the whole conversation's door: the project, the cards, the Client view.
* No network, no port and no model here: task 0781 calls ``session(…).call(tool, arguments)`` in Blender's own thread.
"""

from __future__ import annotations

import base64
import math
import os
import tempfile

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Vector

from ..core import helper_tools as H

NEAR = 0.15            # m: a part this close to the moving parts may belong with them (0593's rule)
TOUCH = 0.005          # m: a part the moving parts slide along touches them
PICTURE = (960, 540)   # px: the largest picture a helper gets
MOST_HIDDEN = 40

_PARTS: dict = {"key": None, "rows": None, "objs": None}
_OPENED = [0]          # how many projects were opened: a conversation belongs to the one it began in (task 0835h)
ENDED = "Another project was opened: this conversation ended with the project it was about. Start a new one."


@persistent
def _on_load(*_args) -> None:
    _OPENED[0] += 1
    _PARTS.update(key=None, rows=None, objs=None)


class Bound:
    """The scene a conversation is about, only as long as its project is open (every new project's scene is called
    "Scene"); a scene renamed meanwhile is still the same."""

    def __init__(self, scene):
        self._name, self._uid, self._opened = scene.name, scene.session_uid, _OPENED[0]

    @property
    def scene(self):
        if self._opened != _OPENED[0]:
            raise H.Refused(ENDED)
        sc = next((s for s in bpy.data.scenes if s.session_uid == self._uid), None) or bpy.data.scenes.get(self._name)
        if sc is None:
            raise H.Refused(f"The scene '{self._name}' this conversation is about is no longer in the project.")
        return sc


# ------------------------------------------------------------------------------------------------ parts by name

def _read_parts(scene) -> dict:
    """The model's parts and sub-assemblies by name, worked out once while the structure stays the same."""
    from . import build, logic
    key = (bpy.data.filepath, scene.name, logic._TREE["gen"], len(scene.objects))
    if _PARTS["key"] == key:
        return _PARTS
    tree = logic.cached_tree(scene)
    objs: dict = {}
    for ob in scene.objects:
        if ob.get(build.PROP_KIND) in build.MODEL_KINDS and ob.get(build.PROP_NAME):
            objs.setdefault(str(ob[build.PROP_NAME]), []).append(ob)
    rows = {}
    for name, obs in objs.items():
        ob = obs[0]
        up = build.logical_parent(ob)
        rows[name] = {"name": name, "copies": len(obs), "parent": str(up.get(build.PROP_NAME) or "") if up else "",
                      "kind": "part" if ob.type == "MESH" else "assembly"}
    _PARTS.update(key=key, rows=rows, objs=objs, tree=tree, sizes={})
    return _PARTS


def objects(scene, name: str) -> list:
    """Every copy of the part or sub-assembly ``name``."""
    obs = _read_parts(scene)["objs"].get(name, [])
    try:
        return [o for o in obs if o.name]
    except ReferenceError:                                 # removed since (an undo): read again
        _PARTS["key"] = None
        return list(_read_parts(scene)["objs"].get(name, []))


def meshes(scene, obs) -> list:
    """The mesh parts of these objects and of everything in them."""
    tree = _read_parts(scene)["tree"]
    out, seen = [], set()
    for ob in obs:
        for x in tree.members(ob):
            if x.type == "MESH" and x.name not in seen:
                seen.add(x.name)
                out.append(x)
    return out


def box(scene, obs) -> tuple:
    """(centre, size) of these objects' parts in the world, as they stand."""
    from . import logic
    lo, hi = Vector((math.inf,) * 3), Vector((-math.inf,) * 3)
    for x in meshes(scene, obs):
        m = logic.world(x)
        for c in x.bound_box:
            p = m @ Vector(c)
            for a in range(3):
                lo[a], hi[a] = min(lo[a], p[a]), max(hi[a], p[a])
    if lo[0] == math.inf:
        p = logic.world(obs[0]).translation if obs else Vector()
        return p.copy(), Vector()
    return (lo + hi) / 2, hi - lo


def long_axis(scene, ob) -> Vector:
    """The direction of the longest side of a part, by its own box (a slanted part gives its slanted direction)."""
    from . import logic
    if ob.type != "MESH":
        _c, size = box(scene, [ob])
        i = max(range(3), key=lambda k: size[k])
        return Vector([1.0 if k == i else 0.0 for k in range(3)])
    m = logic.world(ob).to_3x3()
    cs = [Vector(c) for c in ob.bound_box]
    sides = [m @ Vector([(cs[6] - cs[0])[a] if a == k else 0.0 for a in range(3)]) for k in range(3)]
    return max(sides, key=lambda v: v.length).normalized()


def pin_axis(scene, ob) -> tuple:
    """(origin, direction) of a pin or shaft: the axis of its round faces from the CAD, through its middle; a part
    without round faces: its longest side."""
    from . import logic
    centre, _size = box(scene, [ob])
    d = None
    rows = np.asarray(ob.data.get("fr_axes", []), dtype=float).reshape(-1, 7) if ob.type == "MESH" else ()
    if len(rows):
        m = logic.world(ob)
        a = rows[int(np.argmax(rows[:, 6]))]               # its largest round face
        o, d = m @ Vector(a[:3]), (m.to_3x3() @ Vector(a[3:6])).normalized()
        return o + d * (centre - o).dot(d), d
    d = long_axis(scene, ob)
    return centre, d


def nearest(scene, name: str, to: Vector):
    """The copy of ``name`` that stands nearest to a point (a pin that is in the model more than once)."""
    obs = objects(scene, name)
    return min(obs, key=lambda o: (box(scene, [o])[0] - to).length) if obs else None


def joint_axis(scene, spec: dict) -> tuple:
    """(origin, direction, the part the axis was read from) of a proposed joint, from the tool's words (``axis`` and
    ``plus``, core/helper_tools.py). The direction is the way a plus value goes."""
    from . import joints
    obs = [o for p in spec["parts"] for o in objects(scene, p)]
    if not obs:
        raise H.Refused(f"The parts {', '.join(spec['parts'])} are no longer in the project.")
    centre, _size = box(scene, obs)
    axis, plus = spec["axis"], spec["plus"]
    ref = None
    if axis.startswith(("pin:", "along:")):
        ref = nearest(scene, axis.split(":", 1)[1], centre)
        if ref is None:
            raise H.Refused(f"The part {axis.split(':', 1)[1]} is no longer in the project.")
    if axis.startswith("pin:"):
        origin, d = pin_axis(scene, ref)
    elif axis.startswith("along:"):
        origin, d = centre, long_axis(scene, ref)
    else:
        a, _, at = axis.partition("@")
        d = Vector({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[a])
        origin = centre
        if at:
            other = nearest(scene, at, centre)
            if other is None:
                raise H.Refused(f"The part {at} is no longer in the project.")
            origin = box(scene, [other])[0]
    if spec["kind"] == "ROTATE":                           # where a small plus turn takes the moving parts' middle
        arm = centre - origin
        move = d.cross(arm - d * arm.dot(d))
    else:
        move = d.copy()
    turn = False
    if plus in ("up", "down"):
        turn = move.z < -1e-9 if plus == "up" else move.z > 1e-9
    elif plus.startswith(("away:", "toward:")):
        end = nearest(scene, plus.split(":", 1)[1], centre)
        if end is not None:
            away = (centre - box(scene, [end])[0]).dot(d)
            turn = away < 0 if plus.startswith("away:") else away > 0
    elif plus == "out" and spec.get("rides_on"):
        j = joints.find(scene, spec["rides_on"])
        if j is not None and j.frame is not None:
            turn = (centre - joints.axis_world(j)[0]).dot(d) < 0
    return origin, (-d if turn else d), ref


# ------------------------------------------------------------------------------------------------ the project

class Project(Bound):
    """The open project, as ``core.helper_tools.Project`` asks for it."""

    # ---------------------------------------------------------------- what is there
    def parts(self) -> list:
        got = _read_parts(self.scene)
        return [_Row(r, self.scene, got) for r in got["rows"].values()]

    def joints(self) -> list:
        from . import build, joints
        from . import review_motions as RM
        sc = self.scene
        out = []
        for j in sc.fresing.joints:
            if j.motion is None:
                continue
            k = RM.carrier(sc, j)
            out.append({"name": j.name, "kind": j.kind,
                        "parts": list(dict.fromkeys(str(o.get(build.PROP_NAME, o.name)) for o in joints.members(j))),
                        "limits": [float(x) for x in joints.limits(j)] if j.use_limits and not joints.is_motor(j)
                        else None, "value": float(joints.get_value(j)), "rides_on": k.name if k is not None else ""})
        return out

    def summary(self) -> dict:
        from ..core import studio
        from . import animation, build, workspaces
        from . import review_motions as RM
        sc, s = self.scene, self.scene.fresing
        hidden = sorted({str(o[build.PROP_NAME]) for o in sc.objects
                         if o.get("fr_hidden") and o.get(build.PROP_NAME)})
        return {"cameras": [o.name for o in sc.objects if o.type == "CAMERA" and o.get("fr_camera")],
                "scenes": [x.name for x in s.shots],
                "animations": [{"name": a.name, "steps": [RM._step_words(sc, b) for b in a.blocks],
                                "captions": bool(a.fin_captions),
                                "built": s.anim_baked == a.name and not animation.is_stale(sc)} for a in s.animations],
                "light_look": next((k for k in studio.LOOKS if studio.look_matches(k, s)), "the user's own"),
                "surroundings": s.background, "sun_height": round(float(s.sun_elevation), 1),
                "cylinders": [c.name for c in s.cylinders], "labels": [c.text for c in s.callouts],
                "hidden": hidden[:MOST_HIDDEN], "queue": len(s.queue), "client_view_lock": bool(workspaces.locked(sc))}

    # ---------------------------------------------------------------- a test move
    def try_joint(self, joint: str, value: float) -> dict:
        """``joint`` at ``value``, measured, and every joint back where it stood."""
        from . import animation, joints, logic
        from . import review_motions as RM
        from . import review_try as RT
        sc = self.scene
        j = joints.find(sc, joint)
        said = RT.blocked(sc)
        if said:
            raise H.Refused(said)
        if animation.has_keys(sc):
            raise H.Refused(f"The animation '{sc.fresing.anim_baked}' is built and holds the model: the user takes it "
                            "off first (Stop, at the top of the left panel).")
        if j.follows:
            raise H.Refused(f"'{joint}' follows '{j.follows}': move that one.")
        from . import loops
        if loops.is_worked(j):                                 # task 0857f
            raise H.Refused(loops.why_not(sc, j) + ".")
        before = {x.name: float(joints.get_value(x)) for x in sc.fresing.joints if not x.follows and x.motion}
        with logic.awake(sc):
            geo = RM.geo_of(sc)
            try:
                joints.set_value(j, 0.0, use_limits=False)
                RM.settle(sc)
                m0 = geo.mats()
                j = joints.find(sc, joint)                      # (settling may change the joint list)
                joints.set_value(j, value, use_limits=False)
                RM.settle(sc)
                m1 = geo.mats()
            finally:
                for name, v in before.items():
                    x = joints.find(sc, name)
                    if x is not None and abs(joints.get_value(x) - v) > 0:
                        joints.set_value(x, v, use_limits=False)
                RM.settle(sc)
        j = joints.find(sc, joint)                              # (settling may change the joint list)
        return measure(sc, geo, m0, m1, np.array(joints.axis_world(j)[1]) if j.kind == "SLIDE" else None)

    def cylinder_stroke(self, barrel: str, rod: str, barrel_pin: str, rod_pin: str) -> dict | None:
        """The joint a new cylinder would drive and its values with the rod fully in / out – read from the parts, as
        Add cylinder reads them, without making it."""
        from ..core import cylinders as C
        from . import cylinders, joints
        sc = self.scene
        got = cylinder_pins(sc, barrel, rod, barrel_pin, rod_pin)
        (b_obs, r_obs), (pb, nb, _bp), (pr, _nr, rp) = got
        mover = cylinders._mover_above(rp)
        j = next((x for x in sc.fresing.joints if mover is not None and x.motion == mover), None)
        if j is None or j.follows or joints.is_motor(j):
            return None
        c, _size = box(sc, b_obs)
        pb = pb + nb * (c - pb).dot(nb)                    # the pins' centres in the barrel's middle plane
        pr = Vector(C.into_plane(tuple(pr), tuple(pb), tuple(nb)))
        if (pr - pb).length < 1e-3:
            return None
        fw = cylinders._frame_matrix(pb, pr, nb)
        t = C.estimate_travel(cylinders._triangles(meshes(sc, b_obs), fw), cylinders._triangles(meshes(sc, r_obs), fw),
                              (pr - pb).length)
        try:
            d = C.Drive(j.kind, tuple(j.frame.matrix_world.inverted() @ pb), tuple(j.motion.matrix_world.inverted() @ pr))
            lo, hi = d.values_for_range(t.closed, t.closed + t.full)
        except ValueError:
            return None
        return {"joint": j.name, "low": float(lo), "high": float(hi)}

    # ---------------------------------------------------------------- the app and its guide
    def find_function(self, words: str) -> list:
        from . import search_window
        return [{"id": r.fid, "title": r.title, "where": r.where, "guide": r.guide}
                for r in search_window.index().find(words) if r.kind == "function"]

    def guide_answer(self, question: str) -> list:
        from ..core import guide_search as GS
        from . import search_window
        idx = search_window.index()
        out = []
        for r in GS.Search(idx.sections).find(question, 3):
            e = idx.by_id.get(r.id, {})
            out.append({"section": r.title, "path": r.path, "anchor": r.id, "text": str(e.get("x") or r.line)[:1500]})
        return out

    def pc_check_line(self, line: str) -> dict | None:
        from ..core import functions as F
        from ..pccheck import checks
        ln = next((x for x in checks.LINES if line.strip().lower() in (x.id.lower(), x.title.lower())), None)
        if ln is None:
            return None
        return {"id": ln.id, "title": ln.title, "what": ln.what or " ".join((ln.fn.__doc__ or "").split())[:600],
                "functions": [{"id": f.id, "title": f.title, "guide": f.guide} for f in F.FUNCTIONS.values()
                              if ln.id in f.pccheck]}

    def go_there(self, function_id: str) -> dict | None:
        from ..core import functions as F
        from . import search_window
        f = F.FUNCTIONS.get(function_id)
        if f is None:
            return None
        if not bpy.app.background:
            why = search_window.go_there(bpy.context, function_id)
            if why:
                raise H.Refused(why)
        return {"opened": search_window.index().places.get(f.id, ""), "button": f.button or f.prop}

    # ---------------------------------------------------------------- the review
    def changes(self, state: str) -> list:
        from . import review_proposals
        return review_proposals.changes(self.scene, state)

    def _notes(self) -> list:
        from . import review_marks, review_notes
        if review_notes.locked(self.scene):
            return []
        store, _why = review_marks._store(self.scene)
        if store is None:
            return []
        lines = store.lines()
        out: dict = {}
        for ln in lines:
            if ln["e"] == "note" and "scene" not in ln:
                out[ln["id"]] = {"id": ln["id"], "text": str(ln.get("text", "")), "by": ln.get("by", ""), "state": "open"}
            elif ln["e"] == "state" and ln["id"] in out and ln.get("state"):
                out[ln["id"]]["state"] = str(ln["state"])
        for n in review_notes.current(self.scene, store, lines):
            state = "fixed" if n["state"] == "look again" else n["state"].replace(" ", "_")
            out[n["id"]] = dict(id=n["id"], text=n["text"], by=n["by"], state=state)
        return list(out.values())

    def notes(self, state: str) -> list:
        return [n for n in self._notes() if state in ("all", n["state"])]

    def note(self, note_id: str) -> dict | None:
        return next((n for n in self._notes() if n["id"] == note_id), None)

    # ---------------------------------------------------------------- pictures (only at the level that allows them)
    def picture(self, camera: str = "", animation: str = "", seconds: float | None = None) -> dict:
        """A small PNG of the 3D view, a camera's view, or the built film at a moment. The view, the active camera
        and the frame shown are put back."""
        from . import ops_setup
        from . import world_ai
        sc = self.scene
        if world_ai.available(sc) and sc.fresing.world_hide_model:
            raise H.Refused("Hide my model is on. Use world_look for the made place.")
        win, area, region = (None, None, None) if bpy.app.background else ops_setup.main_view()
        if area is None:
            raise H.Refused("There is no 3D view to take a picture of.")
        if animation and sc.fresing.anim_baked != animation:
            raise H.Refused(f"'{animation}' is not built: build_animation first.")
        r, was_cam, was_frame = sc.render, sc.camera, sc.frame_current
        im = r.image_settings
        keep = [(r, k, getattr(r, k)) for k in ("resolution_x", "resolution_y", "resolution_percentage", "filepath")]
        keep += [(im, k, getattr(im, k)) for k in ("file_format", "color_mode", "color_depth")]
        path = os.path.join(tempfile.mkdtemp(prefix="fresing_helper_"), "view.png")
        try:
            r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath = *PICTURE, 100, path
            im.file_format, im.color_mode, im.color_depth = "PNG", "RGB", "8"
            if camera:
                sc.camera = sc.objects[camera]
            if animation:
                fps = r.fps / r.fps_base
                sc.frame_set(min(sc.frame_end, max(sc.frame_start, sc.frame_start + round((seconds or 0.0) * fps))))
            with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=sc):
                bpy.ops.render.opengl(write_still=True, view_context=not (camera or animation))
            with open(path, "rb") as fh:
                data = fh.read()
        except (RuntimeError, OSError) as exc:
            print(f"Fresing Render (helper): the picture: {exc}")          # (it may name a folder: not for the helper)
            raise H.Refused("The picture could not be made.") from None
        finally:
            for ob, k, v in keep:
                setattr(ob, k, v)
            if sc.camera != was_cam:
                sc.camera = was_cam
            if sc.frame_current != was_frame:
                sc.frame_set(was_frame)
            try:
                os.remove(path)
            except OSError:
                pass
            try:
                os.rmdir(os.path.dirname(path))
            except OSError:
                pass
        return {"picture": base64.b64encode(data).decode("ascii"), "type": "image/png", "width": PICTURE[0],
                "of": camera or (f"{animation} at {seconds:g} s" if animation else "the 3D view")}


class _Row(dict):
    """A part's row; its size is measured only when a tool shows it (100,000 parts are listed, 30 are shown)."""

    def __init__(self, row: dict, scene, got: dict):
        super().__init__(row)
        self._of = (scene.name, got)

    def get(self, key, default=None):
        if key != "size_mm":
            return super().get(key, default)
        scene, got = self._of
        name = self["name"]
        if name not in got["sizes"]:
            sc = bpy.data.scenes[scene]
            got["sizes"][name] = [round(1000 * x) for x in box(sc, got["objs"][name][:1])[1]]
        return got["sizes"][name]


def cylinder_pins(scene, barrel: str, rod: str, barrel_pin: str, rod_pin: str) -> tuple:
    """((barrel parts, rod parts), (centre, axis, part) of the barrel's pin, … of the rod's pin)."""
    b, r = objects(scene, barrel), objects(scene, rod)
    if not b or not r:
        raise H.Refused(f"{barrel if not b else rod} is no longer in the project.")
    b = b[:1]
    c = box(scene, b)[0]
    r = [min(r, key=lambda o: (box(scene, [o])[0] - c).length)]          # the rod in this barrel
    bp, rp = nearest(scene, barrel_pin, c), nearest(scene, rod_pin, box(scene, r)[0])
    if bp is None or rp is None:
        raise H.Refused(f"{barrel_pin if bp is None else rod_pin} is no longer in the project.")
    return (b, r), (*pin_axis(scene, bp), bp), (*pin_axis(scene, rp), rp)


# ------------------------------------------------------------------------------------------------ measuring a test move

def measure(scene, geo, m0, m1, slide=None) -> dict:
    """What a move did between two poses (every part's world matrix): how far the moving parts' middle went, the parts
    that were beside them and stayed (judged against how far the parts moved, so a short move finds them too), and –
    ``slide`` = the direction of a slide – whether they ran off the part they slide along."""
    from . import joints
    from . import review_motions as RM
    is_moved = np.abs(m1 - m0).max(axis=(1, 2)) > joints.MOVE_EPS
    moved = np.flatnonzero(is_moved)
    out = {"moved_mm": [0, 0, 0], "left_behind": [], "off_rail": None}
    if not len(moved):
        return out
    out["moved_mm"] = [round(1000 * float(x)) for x in RM._centre(geo, m1, moved) - RM._centre(geo, m0, moved)]
    lo0, hi0 = geo.boxes(m0, moved)
    lo1, hi1 = geo.boxes(m1, moved)
    way = float(max(np.linalg.norm(lo1 - lo0, axis=1).max(), np.linalg.norm(hi1 - hi0, axis=1).max()))
    drawn = np.array([any(md.type == "NODES" and md.name.startswith("FR ") for md in o.modifiers) for o in geo.parts],
                     dtype=bool)                           # hoses, cables: the app draws them along the move
    still = np.flatnonzero(~is_moved & geo.shown & ~drawn)
    near = min(NEAR, 0.3 * way)
    slo, shi = geo.boxes(m0, still)
    cand = still[RM._near_any(slo, shi, lo0, hi0, near)] if len(still) else still
    g0 = RM._gaps(geo, m0, moved, cand)
    close = np.array([c for c in cand if g0.get(int(c), math.inf) < near], dtype=np.int64)
    if not len(close):
        return out
    g1 = RM._gaps(geo, m1, moved, close)
    rails = []
    if slide is not None:                                  # a touching part that lies along the way: what they run on
        lo, hi = geo.boxes(m0, close)
        size = hi - lo
        along = size @ np.abs(slide)
        rails = [int(c) for c, a, s in zip(close, along, size) if g0[int(c)] < TOUCH and a > 0.6 * float(s.max())
                 and a > 0.5 * way]
        if rails and all(g1[c] > TOUCH for c in rails):
            c = min(rails, key=lambda c: g1[c])
            out["off_rail"] = {"part": geo.labels[geo.names[c]], "by_mm": round(1000 * g1[c])}
    left = [int(c) for c in close if int(c) not in rails and g1[int(c)] > 3 * g0[int(c)] + min(0.1, 0.35 * way)]
    out["left_behind"] = _named(scene, geo, left, moved)
    return out


def _named(scene, geo, left: list, moved) -> list:
    """The parts left behind as a person names them: a sub-assembly that stayed whole by its own name; a cylinder's
    barrel or rod by theirs."""
    from . import build
    got = _read_parts(scene)
    rows, tree = got["rows"], got["tree"]
    went = {geo.names[int(i)] for i in moved}
    names = []
    for i in left:
        ob = geo.parts[i]
        name = str(ob.get(build.PROP_NAME) or ob.name)
        if H.part_kind(rows.get(name, {"name": name}), rows) != "cylinder":
            up = build.logical_parent(ob)
            while up is not None and build.logical_parent(up) is not None \
                    and not any(x.name in went for x in tree.members(up)):
                name = str(up.get(build.PROP_NAME) or up.name)
                up = build.logical_parent(up)
        names.append(name)
    return sorted(set(names))


def register() -> None:
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister() -> None:
    while _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)


# ------------------------------------------------------------------------------------------------ the door

def session(scene, run: H.Run, ai_level: str = H.TEXT) -> H.Session:
    """One helper's conversation with the open project (task 0781 keeps one per client). The Client view is read at
    every call: ``call`` below."""
    from . import review_proposals, workspaces
    return H.Session(Project(scene), review_proposals.Sink(scene), run, ai_level=ai_level,
                     client_view=bool(workspaces.locked(scene)))


def call(ses: H.Session, name: str, args: dict | None = None) -> dict:
    """One tool call: the gate looks at the project as it is now (a lock set since the last call counts). A fault of a
    tool is said in words, never raised into the caller. Main thread only."""
    from . import workspaces
    try:
        ses.client_view = bool(workspaces.locked(ses.project.scene))
        from ..core import review_ai, world_tools
        if name in review_ai.TOOLS:
            from . import review_ai as film
            return film.call(ses, name, args or {})
        if name in world_tools.BY_NAME:
            from . import world_ai
            return world_ai.call(ses, name, args)
        return ses.call(name, args)
    except H.Refused as exc:
        return {"refused": str(exc)}
    except Exception as exc:  # noqa: BLE001 - said to the helper, the project stays as it is
        print(f"Fresing Render (helper): {name}: {exc}")
        return {"refused": f"{name} could not be done: a fault in the app. The project stays as it is."}

