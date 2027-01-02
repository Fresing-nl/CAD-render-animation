"""Public crane work shared by the PC check and tools/long_day.py (task 1055b).

Only in a disposable Blender process. Every path belongs to this run. Never retain
a Blender pointer across undo, redo or a file change.
"""
from __future__ import annotations

import math
import random
import time
from pathlib import Path


def plan(seed, model="small", windows=True):
    """Shuffle independent edits, preserving their prerequisites and the undo history."""
    rng = random.Random(seed)
    edits = ["looks", "joint", "steps", "truck", "copies", "sea", "camera", "update"]
    if model != "place":
        edits.append("ground")
    rng.shuffle(edits)
    for name in ("joint", "steps", "update"):
        edits.remove(name)
    for name in ("joint", "steps", "update"):
        start = 0 if name == "joint" else edits.index("joint" if name == "steps" else "steps") + 1
        edits.insert(rng.randrange(start, len(edits) + 1), name)
    n = rng.randint(2, 4)
    split = rng.randint(n, len(edits))
    visits = [["client", "leave"]]
    if windows:
        visits += [["window", "close"], ["live", "solid"], ["make", "cancel"], ["click"]]
    rng.shuffle(visits)
    actions = edits[:split] + ["undo"] * n + ["redo"] * n + edits[split:]
    for pair in visits:
        # Keep non-editing visits together and outside a bunch of undo operations.
        if not rng.randrange(2) and "make" not in pair:
            actions[:0] = pair
        else:
            actions.extend(pair)
    return actions + ["save", "other", "back", "small"]


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def finished(result):
    check(result == {"FINISHED"}, f"operator returned {result}")


def state(scene, previous=None):
    """Compare actual scene membership, placement, looks and animation, not just counts."""
    from ..blender import build, joints
    s = scene.fresing
    groups = sorted((g.name, g.material, g.color) for g in s.groups)
    steps = [(a.name, [(b.kind, b.joint, b.duration, b.to_angle) for b in a.blocks]) for a in s.animations]
    motors = [(j.name, joints.is_valid(j), round(joints.get_value(j), 5)) for j in s.joints]
    copies = [(p.name, p.kind, p.source and p.source.name, [c.ob and c.ob.name for c in p.copies]) for p in s.patterns]
    result = dict(looks=groups, steps=steps, joints=motors, copies=copies, sea=(s.background, s.sea.type),
                  camera=scene.camera and scene.camera.name)
    objects = {}
    prior = previous["objects"] if previous else {}
    for ob in scene.objects:
        # Blender may not evaluate a hidden floor's matrix. Underwater helpers are
        # built lazily for cameras. Ignore only the invisible, inactive helpers.
        if ob.hide_render and ob.hide_viewport and (ob.get("fr_uw_role") or
                (ob.name == "FR Floor" and ob.get("fr_helper"))):
            continue
        mesh = ob.data if ob.type == "MESH" else None
        item = (ob.type, ob.parent and ob.parent.name, ob.get(build.PROP_GROUP),
                tuple(round(v, 4) for row in ob.matrix_world for v in row),
                (len(mesh.vertices), len(mesh.polygons)) if mesh else None,
                tuple(slot.material and slot.material.name for slot in ob.material_slots),
                ob.hide_render, ob.hide_viewport, ob.instance_collection and ob.instance_collection.name,
                round(ob.data.lens, 4) if ob.type == "CAMERA" else None)
        # Reuse the immutable Python record for an unchanged object. Keeping ten
        # complete Stress scenes in the probe would inflate the app's memory reading.
        old = prior.get(ob.name)
        objects[ob.name] = old if old == item else item
    result["objects"] = objects
    return result


def compare(expected, actual):
    problems = []
    for key in expected:
        if expected[key] == actual[key]:
            continue
        if key == "objects":
            a, b = expected[key], actual[key]
            names = sorted(n for n in a.keys() | b.keys() if a.get(n) != b.get(n))
            problems.append(f"{len(names)} objects differ {names[:8]}, first: {a.get(names[0])} -> {b.get(names[0])}")
        else:
            problems.append(f"{key}: {str(expected[key])[:120]} -> {str(actual[key])[:120]}")
    check(not problems, " | ".join(problems)[:1200])


class Day:
    def __init__(self, work, model="small"):
        self.work = Path(work).resolve()
        self.model = model
        self.small = self.work / "Crane.blend"
        self.base = self.work / "Start.blend"
        self.saved = {}
        self.history = []
        self.position = 0

    def snapshot(self):
        import bpy
        bpy.context.view_layer.update()
        previous = self.history[self.position] if self.history else self.saved.get(self.base)
        return state(bpy.context.scene, previous)

    def store(self, path, save=None):
        import bpy
        from ..blender import compat
        check(not compat.blocked(), "project is read only")
        before = self.snapshot()
        finished(save() if save else bpy.ops.wm.save_as_mainfile(filepath=str(path)))
        check(Path(bpy.data.filepath) == path and path.is_file(), "wrong file saved")
        self.saved[path] = before

    def load(self, path):
        import bpy
        self.history.clear()
        self.position = 0
        finished(bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False))
        compare(self.saved[path], self.snapshot())

    def import_step(self, action):
        """Cold reads in the app are modal. Yield until Blender has handled the last timer event."""
        import bpy
        from ..blender import joints, ops_import, workspaces
        from . import checks
        scene = bpy.context.scene
        if action == "import":
            workspaces.use_all(scene)
            scene.fresing.out_folder = str(self.work)
        paths = {"import": checks.CRANE_A, "stress": str(self.work / "Stress.step"), "update": checks.CRANE_B}
        result = bpy.ops.fresing.import_step(filepath=paths[action], quality="draft",
                                             update_root="TEST.CRANE" if action == "update" else "")
        if result == {"RUNNING_MODAL"}:
            job = ops_import._ACTIVE_JOB
            yield from wait_import(job)
        else:
            finished(result)
        if action == "import":
            checks._ob(scene, "BOOM")
            self.store(self.small)
        elif action == "stress":
            check(len(scene.objects) > 11000, "Stress model missing")
        else:
            s = scene.fresing
            checks._ob(scene, "BOOM.LAMP")
            j = s.joints.get("Boom")
            check(j and joints.is_valid(j) and abs(joints.get_value(j) - math.radians(20)) < 1e-5, "lost boom joint")
            check(s.animations["Lift"].blocks[0].joint == j.name, "lost step")
            self.checkpoint(action)

    def prepare(self, action):
        import bpy
        from ..blender import maker_terrain as ground, maker_workshop
        from . import estate
        scene = bpy.context.scene
        if action == "place":
            t = ground.make(scene, 1000, 1000, 2.0)
            t.hills(amp=4, scale=120, seed=4, keep_flat=40, centre=ground._middle(t))
            ground.update(scene)
            maker_workshop.new_from(scene, estate.workshop(48, ground._middle(t), t))
        elif action == "base":
            self.store(self.base)
        else:
            raise ValueError(action)

    def edit(self, action):
        import bpy
        from ..blender import build, joints, logic, maker_terrain, pattern, vehicles
        from . import checks
        from .lines.animation import _short_animation
        scene = bpy.context.scene
        s = scene.fresing
        if action == "joint":
            j = checks._boom_joint(scene)
            joints.set_value(j, math.radians(20))
        elif action == "steps":
            _short_animation(scene, "Lift", "Boom")
        elif action == "looks":
            g = s.groups[checks._ob(scene, "BOOM")[build.PROP_GROUP]]
            g.material, g.color = "paint_satin", "RAL 5015"
            logic.apply_rules(scene)
        elif action == "camera":
            finished(bpy.ops.fresing.camera_add(view="HIGH"))
        elif action == "truck":
            vehicles.add(scene, vehicles.SP.new("truck", body="tractor"), (-16, 8, 0), name="Tractor")
        elif action == "copies":
            pattern.make(scene, scene.objects["TEST.CRANE"], dict(layout="LINE", count=3, measure="TOTAL",
                         line=((0, 30, 0), (60, 30, 0), (60, 90, 0))), "LIGHT")
        elif action == "ground":
            maker_terrain.make(scene, 120, 120, 1.0)
        elif action == "sea":
            from ..blender import world
            s.background, s.sea.type = "SEA", "NORTH_SEA"
            world.apply(scene, s)
        else:
            raise ValueError(action)

    def action(self, name):
        import bpy
        from ..blender import lock, workspaces
        if name in ("import", "stress", "update"):
            # PC check runs in background and the import returns synchronously.
            for _ in self.import_step(name):
                raise RuntimeError("an interactive import needs the window driver")
        elif name in ("base", "place"):
            self.prepare(name)
        elif name == "start":
            self.load(self.base)
        elif name == "save_as":
            self.project = self.work / "Shift.blend"
            self.store(self.project, lambda: bpy.ops.fresing.save_as(name="Shift", folder=str(self.work)))
        elif name == "reopen":
            self.load(self.project)
        elif name == "save":
            self.store(self.project, bpy.ops.fresing.save)
        elif name == "other":
            self.load(self.small)
        elif name == "back":
            self.load(self.project)
        elif name == "small":
            self.load(self.small)
            # Only our disposable Save As file, after the return to the small project.
            self.project.unlink()
            self.saved.pop(self.project)
        elif name in ("client", "leave"):
            scene = bpy.context.scene
            if name == "client":
                self.workspace = workspaces.name_of(scene)
                finished(bpy.ops.fresing.workspace_pick(name="Client view"))
            else:
                finished(bpy.ops.fresing.client_unlock())
                check(workspaces.name_of(scene) == self.workspace, "wrong workspace after Client view")
            check(lock.ON[0] == workspaces.locked(scene) == (name == "client"), "Client view did not switch")
        elif name in ("undo", "redo"):
            target = self.position + (-1 if name == "undo" else 1)
            check(0 <= target < len(self.history), "action outside the recorded history")
            finished(getattr(bpy.ops.ed, name)())
            self.position = target
            compare(self.history[self.position], self.snapshot())
        else:
            if not self.history:
                finished(bpy.ops.ed.undo_push(message="Start shift"))
                self.history.append(self.snapshot())
                self.position = 0
            self.edit(name)
            self.checkpoint(name)

    def checkpoint(self, name):
        import bpy
        snap = self.snapshot()
        check(snap != self.history[-1], f"{name} changed nothing")
        finished(bpy.ops.ed.undo_push(message=name))
        self.history.append(snap)
        self.position += 1


def wait_import(job, timeout=600):
    # Do not call poll() here. The app's own modal operator must poll the
    # reader and finish building the objects before we take the snapshot.
    until = time.monotonic() + timeout
    while not job.done:
        check(time.monotonic() < until, "STEP reader did not finish")
        yield
    check(not job.error, job.error)
    yield


def short(ctx):
    """The background PC check uses the same edits and comparisons without window events."""
    import tempfile
    import time
    import bpy
    from .stress import current_memory_mb

    names = ("import", "base", "save_as", "looks", "joint", "steps", "camera", "copies",
             "undo", "undo", "redo", "redo", "update", "client", "leave", "save", "other", "back", "small")
    with tempfile.TemporaryDirectory(dir=ctx.work) as work:
        bpy.ops.wm.read_homefile(use_empty=True)
        day = Day(work)
        ctx.loaded = ("", "")
        longest, slow = 0, ""
        for name in names:
            start = time.monotonic()
            day.action(name)
            elapsed = time.monotonic() - start
            if elapsed > longest:
                longest, slow = elapsed, name
            if name == "import":
                initial = current_memory_mb()
        diff = current_memory_mb() - initial
        ctx.metric("slowest action", longest, "s")
        ctx.metric("memory change", diff, "MB")
        # Release the test file and its lock before Windows removes the folder.
        bpy.ops.wm.read_homefile(use_empty=True)
    return f"{len(names)} actions, slowest {slow} {longest:.2f} s, back at the crane {diff:+.0f} MB"
