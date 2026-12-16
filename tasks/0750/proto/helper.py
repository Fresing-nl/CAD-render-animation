"""Task 0593: the AI helper's app side, run for real on the test crane and the test gantry (bpy module, branch only).

The MODEL is not called: this session has no API key. Each request's model answer is a recorded stand-in written by
the study's worker (``plans.py``) – the tool calls a model would make, turn by turn. Everything the app does with those
calls runs here for real: the tool layer (``tools.py``), the checks before a step runs (the lock, the tool list, the
arguments against their schema), the step itself through the app's own operators and lesson helpers, and a check of
the project afterwards. Token counts are estimates (characters / 3.0 – see ``cost.py``).

usage: ~/venv/bin/python helper_bpy.py --out <dir> [--only 1,2] [--pictures]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, REPO)

import tools_v1 as T  # noqa: E402 - use_tools() swaps it


def use_tools(mod):
    global T
    T = mod


def v2() -> bool:
    """Task 0750 part 2: the tool list's second round (tools_v2) also changes what some tools do and say."""
    return getattr(T, "VERSION", 1) >= 2


FASTENER_WORDS = {   # a word the user says -> the families core/fasteners.parse gives (task 0750 v2)
    "bolt": ("screw",), "bolts": ("screw",), "screw": ("screw",), "screws": ("screw",), "bout": ("screw",),
    "bouten": ("screw",), "schroef": ("screw",), "schroeven": ("screw",), "schraube": ("screw",),
    "schrauben": ("screw",), "nut": ("nut",), "nuts": ("nut",), "moer": ("nut",), "moeren": ("nut",),
    "mutter": ("nut",), "muttern": ("nut",), "washer": ("washer",), "washers": ("washer",), "ring": ("washer",),
    "fastener": ("screw", "nut", "washer", "pin", "rivet"), "fasteners": ("screw", "nut", "washer", "pin", "rivet"),
}

GUIDE_INDEX = os.path.join(REPO, "dist", "guide", "guide_index.json")   # tools/build_guide.py writes it


class Refused(Exception):
    """The app refuses the step before it runs (said to the model as an error result, and shown to the user)."""


def _schema_ok(tool: dict, args: dict) -> str:
    """'' when the arguments fit the tool's schema (the API's strict mode guarantees this; checked again here)."""
    sch = tool["input_schema"]
    for k in sch["required"]:
        if k not in args:
            return f"missing '{k}'"
    for k, v in args.items():
        p = sch["properties"].get(k)
        if p is None:
            return f"unknown argument '{k}'"
        if "enum" in p and v not in p["enum"]:
            return f"'{k}' must be one of {p['enum']}"
    return ""


class Helper:
    def __init__(self, bpy, scene):
        self.bpy, self.sc, self.s = bpy, scene, scene.fresing
        self.steps = []           # what the user would see: one card per step, in order
        self.log = []             # every call (task 0750): tool, args, the answer's error if any

    # ------------------------------------------------------------------ helpers
    def parts(self, name):
        from fresing_render.blender import build
        return [o for o in self.sc.objects if o.get(build.PROP_NAME) == name]

    def part(self, name):
        obs = self.parts(name)
        if not obs:
            raise Refused(f"No part named '{name}' – use find_parts first")
        return obs[0]

    def bounds(self, obs):
        """(centre, size) of the parts' meshes in the world (a subassembly: every mesh under it)."""
        from mathutils import Vector
        pts = []
        for o in obs:
            for x in [o] + list(o.children_recursive):
                if x.type == "MESH":
                    pts += [x.matrix_world @ Vector(c) for c in x.bound_box]
        if not pts:
            pts = [o.matrix_world.translation for o in obs]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        return (lo + hi) / 2, hi - lo

    def locked(self):
        from fresing_render.blender import workspaces
        return bool(workspaces.locked(self.sc))

    def joint(self, name):
        from fresing_render.blender import joints
        j = joints.find(self.sc, name)
        if j is None:
            raise Refused(f"No joint named '{name}' – model_summary lists them")
        return j

    def anim(self, name):
        a = self.s.animations.get(name)
        if a is None:
            raise Refused(f"No animation named '{name}'")
        return a

    # ------------------------------------------------------------------ the one way in
    def call(self, name: str, args: dict) -> dict:
        out = self._call(name, args)
        self.log.append({"tool": name, "args": args, "error": out.get("error", "")})
        return out

    def _call(self, name: str, args: dict) -> dict:
        tool = T.BY_NAME.get(name)
        if tool is None:
            return {"error": f"'{name}' is not a tool of this app", "refused": True}
        bad = _schema_ok(tool, args)
        if bad:
            return {"error": bad, "refused": True}
        if tool["kind"] == T.STEP and self.locked():
            return {"error": "The Client view's lock is on: the helper only answers and points; it changes nothing.",
                    "refused": True}
        t0 = time.perf_counter()
        try:
            out = getattr(self, "t_" + name)(**args)
        except Refused as e:
            return {"error": str(e), "refused": True}
        except Exception as e:  # noqa: BLE001 - a failing step is said, never hidden
            return {"error": f"The step failed: {e}"}
        ms = 1000.0 * (time.perf_counter() - t0)
        if tool["kind"] == T.STEP:
            # the real app: bpy.ops.ed.undo_push(message=<card title>) here – one undo step per accepted step
            self.steps.append({"tool": name, "args": args, "said": out.get("did", ""), "ms": round(ms, 1), "result": out})
        out["ms"] = round(ms, 1)
        return out

    # ------------------------------------------------------------------ read
    def t_model_summary(self):
        from fresing_render.blender import build, joints
        s = self.s
        top = sorted({o.get(build.PROP_NAME) for o in self.sc.objects
                      if o.get(build.PROP_NAME) and o.parent is not None and o.parent.get(build.PROP_NAME) is None
                      or (o.get(build.PROP_NAME) or "").endswith(".ASM")})
        js = []
        for j in s.joints:
            v = joints.get_value(j)
            js.append({"name": j.name, "kind": j.kind, "value": round(math.degrees(v), 1) if j.kind == "ROTATE"
                       else round(1000 * v, 1), "unit": "deg" if j.kind == "ROTATE" else "mm",
                       "parts": [m.obj.get("fr_name") for m in j.members if m.obj is not None][:6]})
            if v2():
                js[-1]["limits"] = self._limits(j) or "none"
        return {"parts": s.model_count and len({o.get(build.PROP_NAME) for o in self.sc.objects if o.get(build.PROP_NAME)}),
                "assemblies": top[:40], "joints": js,
                "cameras": [o.name for o in self.sc.objects if o.get("fr_camera")],
                "scenes": [x.name for x in s.shots],
                "animations": [{"name": a.name, "steps": [{"label": b.name, "kind": b.kind, "joint": b.joint}
                                                          for b in a.blocks], "captions": a.fin_captions}
                               for a in s.animations],
                "background": s.background, "labels": [c.text for c in s.callouts], "queue": len(s.queue),
                "client_view_lock": self.locked()}

    def _limits(self, j):
        if not j.use_limits:
            return None
        if j.kind == "ROTATE":
            return [round(math.degrees(j.rot_min), 1), round(math.degrees(j.rot_max), 1), "deg"]
        return [round(1000 * j.slide_min, 1), round(1000 * j.slide_max, 1), "mm"]

    def t_find_parts(self, words):
        from fresing_render.blender import build
        ws = [w.lower() for w in words.replace(",", " ").split() if w]
        names: dict = {}
        fams = set()
        if v2():
            from fresing_render.core import fasteners
            for w in ws:
                fams |= set(FASTENER_WORDS.get(w, ()))
        for o in self.sc.objects:
            n = o.get(build.PROP_NAME)
            if n and any(w in n.lower() or (w.rstrip("s") and w.rstrip("s") in n.lower()) for w in ws):
                names[n] = names.get(n, 0) + 1
            elif n and fams:
                info = fasteners.parse(n)
                if info is not None and info.family in fams:
                    names[n] = names.get(n, 0) + 1
        out = []
        for n, c in sorted(names.items()):
            ctr, size = self.bounds(self.parts(n)[:1])
            out.append({"name": n, "copies": c, "size_m": [round(x, 2) for x in size]})
        return {"parts": out[:30], "found": len(out)}

    def _index(self):
        from fresing_render.blender import search_window
        if search_window._IDX["idx"] is None and os.path.isfile(GUIDE_INDEX):
            # a developer checkout ships no guide inside the package: read the built one (the installed app has it)
            search_window.guide_folder = lambda: os.path.dirname(GUIDE_INDEX)
        return search_window.index()

    def t_find_function(self, words):
        rows = [r for r in self._index().find(words) if r.kind == "function"][:6]
        return {"functions": [{"id": r.fid, "title": r.title, "where": r.where, "guide": r.guide} for r in rows]}

    def t_guide_answer(self, question):
        # the guide's own search (task 0537a), over every section – the same rules the guide page and Search… use
        from fresing_render.core import guide_search as GS
        idx = self._index()
        out = []
        for r in GS.Search(idx.sections).find(question, 3):
            e = idx.by_id.get(r.id, {})
            out.append({"section": r.title, "path": r.path, "anchor": r.id, "text": (e.get("x") or r.line)[:1500]})
        return {"sections": out}

    def t_explain_pc_check_line(self, line):
        from fresing_render.core import functions as F
        from fresing_render.pccheck import checks
        ln = next((x for x in checks.LINES if x.id == line or x.title.lower() == line.lower()), None)
        if ln is None:
            raise Refused(f"No PC-check line '{line}'")
        fns = [f for f in F.FUNCTIONS.values() if ln.id in f.pccheck]
        return {"id": ln.id, "title": ln.title, "what": ln.what or (ln.fn.__doc__ or "").strip()[:600],
                "functions": [{"id": f.id, "title": f.title, "guide": f.guide} for f in fns]}

    def t_go_there(self, function_id):
        from fresing_render.core import functions as F
        f = F.FUNCTIONS.get(function_id)
        if f is None:
            raise Refused(f"No function '{function_id}'")
        # the real app: search_window.go_there(context, fid) – opens the section and points at the button
        return {"opened": self._index().places.get(f.id, ""), "button": f.button or f.prop}

    # ------------------------------------------------------------------ steps
    def t_add_joint(self, name, kind, parts, axis, plus, rides_on="", low=None, high=None):
        from mathutils import Vector
        from fresing_render.blender import joints
        obs = [self.part(p) for p in parts]
        centre, _size = self.bounds(obs)
        if axis.startswith("pin:"):
            pin = self.part(axis[4:])
            c, size = self.bounds([pin])
            dims = [abs(x) for x in size]
            i = dims.index(max(dims))
            d = Vector((0, 0, 0)); d[i] = 1.0
            origin, direction = c, d
            ref = pin
        elif axis.startswith("along:"):
            c, size = self.bounds([self.part(axis[6:])])
            dims = [abs(x) for x in size]
            i = dims.index(max(dims))
            direction = Vector((0, 0, 0)); direction[i] = 1.0
            origin, ref = centre, None
        elif axis in ("x", "y", "z") or "@" in axis:
            a, _, at = axis.partition("@")
            direction = Vector({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[a])
            origin = self.bounds([self.part(at)])[0] if at else centre
            ref = None
        else:
            raise Refused(f"axis '{axis}' is not one of pin:<part>, along:<part>, x, y, z, z@<part>")
        # which way is plus: judged on the moving parts' far end, as the crane lesson's lift() does
        far = centre
        if kind == "ROTATE":
            arm = far - origin
            arm -= direction * arm.dot(direction)
            move = direction.cross(arm)                  # where a small plus turn moves the far end
        else:
            move = direction.copy()
            if v2() and plus.startswith("toward:"):
                target = self.bounds([self.part(plus[7:])])[0]
                if (target - far).dot(direction) < 0:
                    direction = -direction
                plus = "toward"
                move = direction.copy()
            elif v2() and plus == "out" and not rides_on:
                held = self._held_by(axis[6:]) if axis.startswith("along:") else None
                if held is None:
                    raise Refused("plus 'out' needs to know where the part it runs along is held: give rides_on (the "
                                  "joint that carries it), or say the end with plus 'toward:<part at that end>'")
                rides_on = held.name
            if plus == "out":
                # away from the joint it rides on (a trolley: away from the boom's pin, towards the tip); without
                # one, away from the middle of the part it runs along
                if rides_on:
                    base_c = joints.axis_world(self.joint(rides_on))[0]
                else:
                    base_c = self.bounds([self.part(axis[6:])])[0] if axis.startswith("along:") else origin
                if (far - base_c).dot(direction) < 0:
                    move = -move
        flip = plus != "toward" and ((plus == "up" and move.z < 0) or (plus == "down" and move.z > 0) or
                                     (plus == "out" and kind == "SLIDE" and move.dot(direction) < 0))
        if flip:
            direction = -direction
        base = None
        if rides_on:
            rj = self.joint(rides_on)
            base = next((m.obj for m in rj.members if m.obj is not None), None)
        j = joints.create(self.sc, kind, obs, origin, direction, name=name, base=base, ref=ref)
        if low is not None and high is not None:
            j.use_limits = True
            if kind == "ROTATE":
                j.rot_min, j.rot_max = math.radians(low), math.radians(high)
            else:
                j.slide_min, j.slide_max = low / 1000.0, high / 1000.0
        return {"did": f"{'Rotate' if kind == 'ROTATE' else 'Slide'} joint '{j.name}' on {', '.join(parts)}"
                       + (", riding on " + rides_on if rides_on else ""),
                "plus_moves": plus, "axis_from": axis}

    def _held_by(self, part_name):
        """The ROTATE joint that moves this part (a boom's own joint), or None."""
        obs = set(self.parts(part_name))
        for k in self.s.joints:
            if k.kind == "ROTATE" and any(m.obj is not None and (m.obj in obs or any(o in m.obj.children_recursive
                                                                                     for o in obs))
                                          for m in k.members):
                return k
        return None

    def _meshes(self, obs):
        out = []
        for o in obs:
            out += [x for x in [o] + list(o.children_recursive) if x.type == "MESH"]
        return out

    def _gaps(self, moved, others):
        """{mesh name: its nearest distance (m) to the ``moved`` meshes}, world places now (400 points a mesh at most)."""
        from mathutils.bvhtree import BVHTree
        verts, polys = [], []
        for x in moved:
            m, n = x.matrix_world, len(verts)
            verts += [m @ v.co for v in x.data.vertices]
            polys += [[n + i for i in p.vertices] for p in x.data.polygons]
        tree = BVHTree.FromPolygons(verts, polys)
        out = {}
        for x in others:
            m, vs = x.matrix_world, x.data.vertices
            step = max(1, len(vs) // 400)
            out[x.name] = min(tree.find_nearest(m @ vs[i].co)[3] for i in range(0, len(vs), step))
        return out

    def t_set_joint(self, joint, value):
        from fresing_render.blender import build, joints
        j = self.joint(joint)
        obs = [m.obj for m in j.members if m.obj is not None]
        moved = self._meshes(obs)
        mset = {x.name for x in moved}
        others = [x for x in self.sc.objects if x.type == "MESH" and x.name not in mset and x.get(build.PROP_NAME)]
        before = self.bounds(obs)[0].copy()
        NEAR = 0.15                       # m: a part this close to the moved parts is taken to belong with them
        gap0 = self._gaps(moved, others)
        near = [x for x in others if gap0[x.name] < NEAR]
        asked = value
        lim = self._limits(j) if v2() else None
        if lim and not (lim[0] - 1e-6 <= value <= lim[1] + 1e-6):
            value = min(max(value, lim[0]), lim[1])
        joints.set_value(j, math.radians(value) if j.kind == "ROTATE" else value / 1000.0)
        self.bpy.context.view_layer.update()
        self.bpy.context.view_layer.update()
        after = self.bounds(obs)[0]
        d = after - before
        out = {"did": f"'{joint}' to {value:g} {'°' if j.kind == 'ROTATE' else 'mm'}",
               "parts_centre_moved_mm": [round(1000 * x) for x in d]}
        carrier = self._carrier(j)
        if carrier is not None:           # plain words for "which way": nearer to or farther from what carries it
            p = joints.axis_world(carrier)[0]
            out[f"distance_to_{carrier.name}_axis_mm"] = [round(1000 * (before - p).length),
                                                          round(1000 * (after - p).length)]
        if abs(value) > 1e-9:
            # a part that touched the moved parts and now stands apart from them was left behind (the trolley in the
            # air, a cylinder's rod off its pin): said to the model, which makes it ride or adds a cylinder
            gap1 = self._gaps(self._meshes(obs), near) if near else {}
            gone = [n for n, g in gap1.items() if g > 3 * gap0[n] + 0.1]
            names = sorted({self.sc.objects[n].get(build.PROP_NAME) for n in gone})
            out["left_behind"] = names
            if v2() and names:
                out["fix"] = (f"{', '.join(names)} touched the moving parts and are now left behind: if they belong "
                              f"with them, add them with add_parts_to_joint (joint '{joint}'), or add a cylinder / a "
                              "riding joint for them. Then check again.")
        if v2() and lim and asked != value:
            out["limited"] = (f"{asked:g} is beyond the joint's limits {lim[0]:g} … {lim[1]:g} {lim[2]}: it stopped at "
                              f"{value:g}. Tell the user; do not animate past it.")
        return out

    def _carrier(self, j):
        """The joint whose parts carry joint ``j``'s (a trolley's slide rides on the boom's turn), or None."""
        if j.base is None:
            return None
        for k in self.s.joints:
            if k != j and any(m.obj is not None and (m.obj == j.base or j.base in m.obj.children_recursive)
                              for m in k.members):
                return k
        return None

    def t_add_cylinder(self, name, barrel, rod, barrel_pin, rod_pin):
        from mathutils import Vector
        from fresing_render.blender import cylinders, joints

        def pin(pname):
            ob = self.part(pname)
            c, size = self.bounds([ob])
            dims = [abs(x) for x in size]
            d = Vector((0, 0, 0)); d[dims.index(max(dims))] = 1.0
            return c, d, ob
        if any(abs(joints.get_value(j)) > 1e-6 for j in self.s.joints):
            raise Refused("Put every joint back to 0 first (set_joint …, 0): a cylinder is made in the CAD pose")
        try:
            c, _notes = cylinders.create(self.sc, [self.part(barrel)], [self.part(rod)], pin(barrel_pin), pin(rod_pin),
                                         name=name)
        except RuntimeError as exc:
            raise Refused(str(exc))
        self.bpy.context.view_layer.update()
        j, _reason = cylinders.arm_joint(self.sc, c)
        lim = ""
        if j is not None:                     # the arm stops where the cylinder does (as the tour's crane)
            lo, hi = cylinders.drive(self.sc, c, j).values_for_range(c.closed_length, c.closed_length + c.full_stroke)
            j.rot_min, j.rot_max = min(lo, hi), max(lo, hi)
            j.use_limits = True
            joints.apply_limits(j, joints._model_size(self.sc))
            lim = f"; '{j.name}' now stops at {math.degrees(j.rot_min):.1f}° … {math.degrees(j.rot_max):.1f}° " \
                  "(where the rod is fully in / out)"
        return {"did": f"Cylinder '{c.name}': {barrel} turns on {barrel_pin}, {rod} stays on {rod_pin}" + lim}

    def t_light_look(self, look):
        bg, sun = self.s.background, self.s.sun_elevation
        assert self.bpy.ops.fresing.light_look(look=look) == {"FINISHED"}
        out = {"did": f"Light look: {look.title()}"}
        if v2():
            ch = []
            if self.s.background != bg:
                ch.append(f"surroundings {bg.title()} -> {self.s.background.title()}")
            if abs(self.s.sun_elevation - sun) > 0.01:
                ch.append(f"sun height {sun:g}° -> {self.s.sun_elevation:g}°")
            out["also_changed"] = ch or "nothing else"
            if ch:
                out["note"] = "A light look sets surroundings and sun too: call surroundings after it to put yours back."
        return out

    def t_surroundings(self, where, sun_height=None):
        self.s.background = where
        if sun_height is not None:
            self.s.sun_elevation = float(sun_height)
        return {"did": f"Surroundings: {where.title()}" + (f", sun {sun_height:g}° high" if sun_height is not None else "")}

    def t_add_camera(self, view):
        assert self.bpy.ops.fresing.camera_add(view=view) == {"FINISHED"}
        return {"did": f"Camera '{self.sc.camera.name}'", "camera": self.sc.camera.name}

    def t_save_scene(self, name):
        assert self.bpy.ops.fresing.shot_save(name=name) == {"FINISHED"}
        return {"did": f"Saved scene '{name}'"}

    def t_new_animation(self, name, from_scene="", fps="25"):
        if from_scene:
            if self.s.shots.get(from_scene) is None:
                raise Refused(f"No saved scene '{from_scene}'")
            self.s.active_shot = from_scene
        assert self.bpy.ops.fresing.anim_add() == {"FINISHED"}
        a = self.s.animations[self.s.animations_index]
        a.name, a.tail, a.fps = name, 0.0, fps
        a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
        return {"did": f"Animation '{a.name}'" + (f" from '{from_scene}'" if from_scene else "")}

    def t_add_joint_step(self, animation, joint, to, seconds, start=None, label=""):
        a = self.anim(animation)
        j = self.joint(joint)
        s = self.s
        lim = self._limits(j) if v2() else None
        if lim and not (lim[0] - 1e-6 <= to <= lim[1] + 1e-6):
            raise Refused(f"'{joint}' can only go from {lim[0]:g} to {lim[1]:g} {lim[2]} (its limits"
                          + (", set by the cylinder's stroke" if any(c for c in getattr(s, "cylinders", [])) else "")
                          + f"): {to:g} is beyond them. Ask the user, or use the limit and say so.")
        s.animations_index = list(s.animations).index(a)
        s.joints_index = list(s.joints).index(j)
        assert self.bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
        b = a.blocks[len(a.blocks) - 1]
        b.joint = j.name
        if start is not None:
            b.start_rule, b.start = "AT", float(start)
        b.duration, b.easing, b.use_from = float(seconds), "SMOOTH", True
        if j.kind == "ROTATE":
            b.to_angle = math.radians(to)
        else:
            b.to_dist = to / 1000.0
        if label:
            b.name = label
        return {"did": f"Step '{b.name or joint}': {joint} to {to:g} {'°' if j.kind == 'ROTATE' else 'mm'} in "
                       f"{seconds:g} s"}

    def t_captions(self, animation, on):
        self.anim(animation).fin_captions = bool(on)
        return {"did": f"Captions {'on' if on else 'off'} in '{animation}'"}

    def t_build_animation(self, animation):
        a = self.anim(animation)
        self.s.animations_index = list(self.s.animations).index(a)
        assert self.bpy.ops.fresing.anim_build() == {"FINISHED"}
        return {"did": f"Built '{animation}': {self.sc.frame_end - self.sc.frame_start + 1} frames"}

    def t_add_label(self, part, text):
        from fresing_render.blender import callouts
        ob = self.part(part)
        callouts.add(self.sc, ob, self.bounds([ob])[0], text)
        return {"did": f"Label '{text}' on {part}"}

    def t_hide_parts(self, parts):
        from fresing_render.blender import logic
        n = 0
        tree = logic.Tree(self.sc)
        for p in parts:
            for o in self.parts(p):
                logic.set_hidden(o, True, tree)
                n += 1
        return {"did": f"Hid {n} parts ({', '.join(parts)})"}

    def t_set_look(self, parts, material, colour="", wear=None):
        from fresing_render.blender import build, logic
        obs = [self.part(p) for p in parts]
        name = f"{material.replace('_', ' ').capitalize()}{' ' + colour if colour else ''}"
        g = logic.ensure_group(self.s, name)
        g.material = material
        if colour:
            g.color = colour
        if wear is not None:
            g.wear = max(0.0, min(1.0, float(wear)))
        tree = logic.Tree(self.sc)
        n = 0
        for ob in obs:
            for t in [ob] + tree.descendants(ob):
                if t.get(build.PROP_KIND) == "part" and t.type == "MESH":
                    t["fr_group_manual"] = name
                    n += 1
        logic.apply_rules(self.sc)
        return {"did": f"{n} parts in the material group '{name}'"}

    def t_queue_render(self, kind, name):
        s = self.s
        if kind == "SCENE":
            if s.shots.get(name) is None:
                raise Refused(f"No saved scene '{name}'")
            s.shots_index = s.shots.find(name)
            assert self.bpy.ops.fresing.queue_add(kind="SHOT") == {"FINISHED"}
        else:
            a = self.anim(name)
            s.animations_index = list(s.animations).index(a)
            built = ""
            if v2() and s.anim_baked != name:
                if not a.blocks:
                    raise Refused(f"'{name}' has no steps yet: add_joint_step first")
                self.t_build_animation(name)
                built = " – built it first"
            assert self.bpy.ops.fresing.queue_add(kind="ANIMATION", name=name, when="LATER") == {"FINISHED"}
            return {"did": f"In the render queue: {name} (not started){built}"}
        return {"did": f"In the render queue: {name} (not started)"}

    def t_add_parts_to_joint(self, joint, parts):
        from fresing_render.blender import joints
        j = self.joint(joint)
        if abs(joints.get_value(j)) > 1e-9:
            raise Refused(f"Put '{joint}' back to 0 first (set_joint …, 0)")
        try:
            n = joints.add_members(self.sc, j, [self.part(p) for p in parts])
        except RuntimeError as e:
            raise Refused(str(e))
        return {"did": f"{', '.join(parts)} now move with '{joint}'", "added": n}


# ---------------------------------------------------------------------------------------------- running a request
def fresh_project(bpy, model: str, client_view: bool = False):
    import addon_utils
    import fresing_render
    from fresing_render.blender import tour, workspaces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if not getattr(fresh_project, "registered", False):
        fresing_render.register()
        fresh_project.registered = True
    sc = bpy.context.scene
    path = next(m for m in tour.SETS[model].models if m.lower().endswith((".step", ".stp")))
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    workspaces.use_all(sc)
    if client_view:
        workspaces.switch(sc, "client")
        assert workspaces.locked(sc), "the Client view's lock did not come on"
    return sc


def run(req: dict, bpy) -> dict:
    sc = fresh_project(bpy, req["model"], req.get("client_view", False))
    h = Helper(bpy, sc)
    transcript, t0 = [], time.perf_counter()
    for turn in req["turns"]:
        results = []
        stopped = False
        for name, args in turn.get("calls", []):
            if stopped:      # the app stops the turn at the first failed step and tells the model
                results.append({"tool": name, "args": args, "result": {"skipped": "an earlier step of this turn failed"}})
                continue
            res = h.call(name, args)
            results.append({"tool": name, "args": args, "result": res})
            stopped = "error" in res and T.BY_NAME.get(name, {}).get("kind") == T.STEP
        transcript.append({"text": turn.get("text", ""), "calls": results})
    ok, note = req["check"](sc, h)
    return {"id": req["id"], "model": req["model"], "ask": req["ask"], "expected": req["expected"],
            "transcript": transcript, "answer": req["answer"], "steps": h.steps,
            "refused_calls": sum(1 for t in transcript for c in t["calls"] if c["result"].get("refused")),
            "check_ok": ok, "check_note": note, "seconds": round(time.perf_counter() - t0, 1),
            "summary_after": h.t_model_summary()}


def picture(bpy, sc, path, size=(960, 540)):
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 24, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = size[0], size[1], 100
    r.filepath = path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return round(time.perf_counter() - t0, 1)


def check_view(bpy, sc, path, size=(960, 540)):
    """A wide look at the whole machine as it stands now, from a temporary camera (not the user's) – what a helper
    could show beside its last step card so the user sees the end pose whole. The camera is removed again."""
    from mathutils import Vector
    pts = []
    for o in sc.objects:
        if o.type == "MESH" and o.get("fr_name") is not None and o.visible_get():
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c, r = (lo + hi) / 2, (hi - lo).length / 2
    cam = bpy.data.cameras.new("FR check view")
    cam.lens = 35
    ob = bpy.data.objects.new("FR check view", cam)
    sc.collection.objects.link(ob)
    d = Vector((1.0, -1.6, 0.8)).normalized()
    ob.location = c + d * (r * 2.3)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = (-d).to_track_quat("-Z", "Y")
    was = sc.camera
    sc.camera = ob
    try:
        return picture(bpy, sc, path, size)
    finally:
        sc.camera = was
        bpy.data.objects.remove(ob)
        bpy.data.cameras.remove(cam)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--pictures", action="store_true")
    a = ap.parse_args()
    import bpy
    import plans
    os.makedirs(a.out, exist_ok=True)
    only = {int(x) for x in a.only.split(",") if x}
    results = []
    for req in plans.REQUESTS:
        if only and req["id"] not in only:
            continue
        r = run(req, bpy)
        if a.pictures and req.get("picture"):
            frame = req["picture"]
            sc = bpy.context.scene
            if frame == "end":
                sc.frame_set(sc.frame_end)
            r["picture"] = f"req{req['id']}.png"
            r["render_s"] = picture(bpy, sc, os.path.join(a.out, r["picture"]))
            if frame == "end":
                r["check_picture"] = f"req{req['id']}_check.png"
                check_view(bpy, sc, os.path.join(a.out, r["check_picture"]))
        results.append(r)
        print(f"[{r['id']}] ok={r['check_ok']} steps={len(r['steps'])} refused={r['refused_calls']} "
              f"{r['seconds']} s – {r['check_note']}", flush=True)
    json.dump(results, open(os.path.join(a.out, "runs.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
