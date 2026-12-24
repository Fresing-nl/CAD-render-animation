"""Task 0834c, the independent breaker (written by an agent that did not write the code): random rows of what a user does
with machines, buildings and the ground. After every action the machine's lowest shown point is on what it stands on
(1 mm; 2 mm after a drag onto the drawn floor), a refused action changed nothing, undo and redo give the same project.

    ~/venv/bin/python -m pytest -q tests/test_places_height_break_0834c.py

The rows with real undo run in a real Blender (this file is its own child: Blender as a module has no undo history).
Longer searches: ``FRESING_BREAK_SEEDS=1000-1040 FRESING_BREAK_STEPS=30``. A test under "Faults" is a fault found on
cec042c1 with the shortest row that showed it; fixed since, the random rows hold these cases too.
"""

from __future__ import annotations

import importlib
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CHILD = __name__ == "__main__"
if CHILD:
    sys.path.insert(0, REPO)
else:
    import pytest
    pytest.importorskip("bpy")

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_presets as P  # noqa: E402
from fresing_render.core import workshop_site as S  # noqa: E402

BLENDER = os.environ.get("FRESING_TEST_BLENDER",
                         os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))
ON = 0.0011                     # on what it stands on
DRAWN = 0.0021                  # the same after a drag onto the drawn floor (1 mm over the level)


def mod(name):
    return importlib.import_module("fresing_render.blender." + name)


MF, MS, MT, MW = (mod(n) for n in ("machine_floor", "maker_site", "maker_terrain", "maker_workshop"))
MP, GD, PL, OM, OW, AN, build = (mod(n) for n in ("maker_presets", "ground_drag", "place", "ops_maker_machine",
                                                  "ops_maker_workshop", "animation", "build"))


# ---------------------------------------------------------------------------------------------------- the made-up things

def _box(sc, name, lo, hi, parent):
    v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.parent = parent
    ob[build.PROP_KIND] = "part"
    return ob


def machine(sc, kind="plain", at=(0.0, 0.0, 0.0), name="Machine"):
    """A machine of one or two boxes with its feet at ``at``: plain · deep (its feet 0.9 m under its origin) · turned ·
    tilted (lies on its side) · leg (a foot on a joint, let down 0.4 m) · arm (a high part on a joint, never its lowest) ·
    beside (its body 30 m beside its origin, as a file drawn in the place of its plant)."""
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    root[build.PROP_ROOT] = True
    dz, dx = (-0.9 if kind == "deep" else 0.0), (30.0 if kind == "beside" else 0.0)
    _box(sc, name + " body", (dx - 1.0, -1.0, dz), (dx + 1.0, 1.0, dz + 2.0), root)
    leg = _box(sc, name + " leg", (-0.3, -0.3, 0.0), (0.3, 0.3, 1.0), root) if kind == "leg" else None
    if kind == "turned":
        root.rotation_euler = (0.0, 0.0, math.radians(35.0))
    if kind == "tilted":
        root.rotation_euler = (math.radians(90.0), 0.0, math.radians(20.0))
    mod("panel_cache").drop()
    bpy.context.view_layer.update()
    if kind == "arm":
        arm = _box(sc, name + " arm", (-0.3, -0.3, 1.0), (0.3, 0.3, 1.5), root)
        bpy.context.view_layer.update()
        mod("joints").create(sc, "SLIDE", [arm], arm.matrix_world.translation, Vector((1.0, 0.0, 0.0)), name=name + " arm")
    if leg is not None:
        J = mod("joints")
        j = J.create(sc, "SLIDE", [leg], leg.matrix_world.translation, Vector((0.0, 0.0, -1.0)), name=name + " foot")
        J.set_value(j, 0.4)
        bpy.context.view_layer.update()
    root.location = Vector(at) + Vector((-dx, 0.0, root.location.z - low(root)))
    bpy.context.view_layer.update()
    return root


def new_scene(kinds=("plain",), hills=8.0):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    mod("workspaces").use_all(sc)
    MT.forget()
    MS.forget()
    GD.forget()
    mod("panel_cache").drop()
    roots = [machine(sc, k, (5.0 * i, 0.0, 0.0), f"M{i + 1}") for i, k in enumerate(kinds)]
    if hills:
        t = MT.make(sc, 160.0, 160.0, 1.0)
        t.hills(amp=hills, scale=45.0, seed=4, keep_flat=18.0, centre=(0.0, 0.0))
        MT.update(sc)
    return sc, roots


def low(root) -> float:
    bpy.context.view_layer.update()
    out = math.inf
    for o in root.children_recursive:
        if o.type == "MESH" and len(o.data.vertices):
            out = min(out, min((o.matrix_world @ v.co).z for v in o.data.vertices))
    return out


def middle(root) -> tuple:
    p = [o.matrix_world @ v.co for o in root.children_recursive if o.type == "MESH" for v in o.data.vertices]
    return tuple((min(q[i] for q in p) + max(q[i] for q in p)) / 2.0 for i in (0, 1))


def ground(sc, x, y) -> float:
    """The drawn ground's height (nearest point of the tiles' meshes)."""
    best = (math.inf, 0.0)
    for ob in MT.collection(sc).all_objects:
        if ob.type != "MESH" or not len(ob.data.vertices):
            continue
        co = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", co)
        q = co.reshape(-1, 3) + np.array(ob.matrix_world.translation, np.float32)
        d = np.hypot(q[:, 0] - x, q[:, 1] - y)
        i = int(d.argmin())
        best = min(best, (float(d[i]), float(q[i, 2])))
    return best[1]


def said(sc) -> list:
    """The page's problems."""
    return MS.problems(sc)


def edge(b, x, y) -> float:
    """How far (x, y) is from the building's nearest wall."""
    out = math.inf
    for q in b.polys:
        for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]):
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            out = min(out, math.hypot(ax + t * dx - x, ay + t * dy - y))
    return out


def drag(sc, root, x, y, turn=None):
    GD.forget()
    d = GD.Drag(sc, [root])
    d.put(x, y, turn)
    d.release()
    bpy.context.view_layer.update()
    return d


def holder(sc, root):
    """The building the machine stands in, as the app sees it."""
    x, y = next(p for q, p in MS._machine_points(sc) if q == root)
    return next((b for b in MS.buildings(sc) if any(W._point_in(p, x, y) for p in b.polys)), None)


NUMBER = [0]


def hall(w=20.0, d=16.0, level=0.0, name="", yard=False):
    NUMBER[0] += 1
    name = name or f"Saved {NUMBER[0]}."
    ws = W.rectangle(w, d, eaves=6.0, name=name)
    ws.rooms[0].level = level
    if yard:
        y = S.add_yard(ws, [(0.0, -12.0), (w, -12.0), (w, -2.0), (0.0, -2.0)], "concrete")
        S.set_yard(ws, y, plane=(level, 0.0, 0.0))
    return P.Saved("workshop", name, ws)


# --------------------------------------------------------------------------------------------------------- a random row

class Fault(AssertionError):
    pass


class Row:
    """One project and what is known of it: how each machine stands."""

    def __init__(self, seed: int, undo: bool = False, folder: str = ""):
        self.r = random.Random(seed)
        self.seed, self.undo, self.folder, self.log = seed, undo, folder, []
        kinds = [self.r.choice(("plain", "deep", "turned", "tilted", "leg", "arm", "arm")) for _ in range(self.r.choice((1, 1, 2)))]
        self.sc, roots = new_scene(kinds, self.r.choice((8.0, 8.0, 14.0)))
        self.names = [q.name for q in roots]
        self.film_ok = "leg" in kinds or "arm" in kinds
        self.leg = "leg" in kinds                                  # (its film is looked at in its first frame's pose)
        self.stand = {n: "pad" for n in self.names}      # pad · floor · thing (a roof) · lifted · air (nothing promised)
        self.log.append(f"machines {kinds}")
        self.steps, self.at, self.pushed = [], -1, False
        self.counts: dict = {}
        self.push("start")

    # ---- what is there
    def root(self, n):
        return bpy.data.objects[n]

    def state(self) -> dict:
        sc = bpy.context.scene
        bpy.context.view_layer.update()
        t = MT.current(sc)
        pts = [(x, y) for x in range(-60, 61, 15) for y in range(-60, 61, 15)]
        return {"machines": {n: [round(v, 4) for q in self.root(n).matrix_world for v in q] + [round(low(self.root(n)), 4)]
                             for n in self.names},
                "buildings": {b.id: (b.name, round(b.level, 4), *(round(v, 3) for v in b.middle)) for b in MS.buildings(sc)},
                "floors": {n: round(min(v.co.z for v in o.data.vertices) + o.matrix_world.translation.z, 4)
                           for n, o in sorted(MW.objects(sc).items()) if n.startswith("floor") and len(o.data.vertices)},
                "pad": {k: (tuple(round(q, 3) for q in v) if isinstance(v, tuple) else v)
                        for k, v in MT.pad_settings(sc).items()},
                "stamps": sorted(s.id for s in t.stamps),
                "ground": [round(float(t.height(x, y)), 3) for x, y in pts],
                "drawn": [round(ground(sc, *p), 3) for p in pts[::9]],
                "film": AN.has_keys(sc)}

    def same(self, a, b, tol=2.5e-3) -> str:
        for k in a:
            x, y = json.dumps(a[k]), json.dumps(b[k])
            if x == y:
                continue
            fx, fy = (np.array([float(v) for v in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", s)]) for s in (x, y))
            if len(fx) != len(fy) or np.abs(fx - fy).max() > tol:
                d = np.flatnonzero(np.abs(fx - fy) > tol)[:4] if len(fx) == len(fy) else []
                return f"{k}: {[(int(i), fx[i], fy[i]) for i in d]} {x[:200]} -> {y[:200]}"
        return ""

    def fail(self, words):
        raise Fault(f"seed {self.seed}: {words}\n  " + "\n  ".join(self.log[-14:]))

    # ---- undo history
    def push(self, name):
        if self.undo:
            if not self.pushed:
                bpy.ops.ed.undo_push(message=name)
            self.pushed = False
            del self.steps[self.at + 1:]
            self.steps.append((self.state(), dict(self.stand), name))
            self.at += 1

    def a_undo(self):
        if not self.undo or self.at < 1:
            return None
        n = self.r.randint(1, min(3, self.at))
        for go, by in ((bpy.ops.ed.undo, -n), (bpy.ops.ed.redo, self.r.randint(0, n))):
            for _ in range(abs(by)):
                go()
            self.at += by
            self.sc = bpy.context.scene
            why = self.same(self.steps[self.at][0], self.state())
            if why:
                self.fail(f"after {'undo' if by < 0 else 'redo'} x{abs(by)} (to '{self.steps[self.at][2]}') {why}")
        self.stand = dict(self.steps[self.at][1])
        self.no_push = True
        return f"undo {n}, now at step {self.at}"

    def a_save_open(self):
        if self.r.random() < 0.6 or AN.has_keys(self.sc):
            return None
        was = self.state()
        f = os.path.join(self.folder, f"row_{self.seed}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=f, check_existing=False)
        why = self.same(was, self.state())
        if why:
            self.fail("a save changed " + why)
        bpy.ops.wm.open_mainfile(filepath=f)
        self.sc = bpy.context.scene
        why = self.same(was, self.state())
        if why:
            self.fail("open is not what was saved: " + why)
        self.steps, self.at = [], -1
        return "save and open"

    # ---- the actions: words, or None = not possible now
    def spot(self):
        return self.r.uniform(-55, 55), self.r.uniform(-55, 55)

    def a_building(self):
        bs = MS.buildings(self.sc)
        return self.r.choice(bs) if bs else None

    def a_drag(self):
        n = self.r.choice(self.names)
        b = self.a_building()
        x, y = self.spot()
        if b is not None and self.r.random() < 0.6:
            x, y = b.middle[0] + self.r.uniform(-1.5, 1.5), b.middle[1] + self.r.uniform(-1, 1)
        if any(math.hypot(x - middle(self.root(o))[0], y - middle(self.root(o))[1]) < 4.0 for o in self.names if o != n):
            return None
        d = drag(self.sc, self.root(n), x, y, self.r.choice((None, 0.0, 40.0)))
        h, z = holder(self.sc, self.root(n)), low(self.root(n))
        if h is not None:
            self.stand[n] = "floor" if abs(z - h.level) < DRAWN else "thing"
            # near a wall it stands on what the wall has there
            meet = any(f"{h.name} stands on" in q or f"stands on the {h.name}" in q for q in said(self.sc))   # (said already)
            if self.stand[n] == "thing" and z < h.level + 1.0 and not meet and edge(h, *middle(self.root(n))) > 2.2:
                self.fail(f"dragged into {h.name} (level {h.level:.4f}) {n} stands at {z:.4f} on {d.on}")
        else:
            self.stand[n] = "ground"
        return f"drag {n} to {x:.2f}, {y:.2f}: on {d.on} at {z:.4f} ({self.stand[n]})"

    def moved(self, b, call, D, what):
        inside = [n for n in self.names if self.root(n) in MS.machines_in(self.sc, b)]
        was = {n: self.root(n).matrix_world.copy() for n in inside}
        had = [self.stand[n] for n in inside]
        call()
        for n in inside:
            if np.abs(np.array(D @ was[n]) - np.array(self.root(n).matrix_world)).max() > 2e-3:
                self.fail(f"{what}: {n} did not go with {b.name}")
        now = MS.building(self.sc, b.id)
        if now is None:                          # (two halls in one, equally big: which one's name it has can change)
            self.fail(f"{what}: {b.name} is gone")
        if "floor" in had and abs(now.level - b.level) > 1e-6:
            self.fail(f"{what}: {b.name}'s floor went from {b.level:.4f} to {now.level:.4f} under a machine that stood on it")
        return f"{what} -> level {now.level:.4f} with {inside}"

    def a_move(self):
        b = self.a_building()
        if b is None:
            return None
        x, y = self.spot()
        dx, dy = (x - b.middle[0], y - b.middle[1]) if self.r.random() < 0.6 else (self.r.uniform(-4, 4), self.r.uniform(-4, 4))
        turn = self.r.choice((0.0, 0.0, 15.0, 90.0, -40.0))
        return self.moved(b, lambda: MS.move(self.sc, b.id, dx, dy, turn), MS._turned_move(b.middle, dx, dy, turn),
                          f"move {b.name} by {dx:.2f}, {dy:.2f}, {turn:.0f} deg")

    def a_fit(self):
        b = self.a_building()
        if b is None:
            return None
        off = MF.off_floor(self.sc, b)
        words = MS.fit(self.sc, b.id)
        if off:
            for n in self.names:
                if self.root(n) in MS.machines_in(self.sc, b) and self.stand[n] == "lifted" and \
                        abs(low(self.root(n)) - MS.building(self.sc, b.id).level) < ON:
                    self.stand[n] = "floor"
            if MF.off_floor(self.sc, MS.building(self.sc, b.id)):
                self.fail(f"Fit to the ground on {b.name} left the machine off by {off:.4f}")
        return f"fit {b.name}: {words}"

    def a_level(self):
        b = self.a_building()
        if b is None:
            return None
        z = self.r.choice((0.0, 1.25, -0.8, 3.0))
        MS.set_level(self.sc, b.id, z)
        if abs(MS.building(self.sc, b.id).level - z) > 1e-6:
            self.fail(f"set level {z} gave {MS.building(self.sc, b.id).level}")
        return f"level of {b.name} = {z}"

    def came(self):
        """A building came or grew: a machine it took in stands on its floor now."""
        for n in self.names:
            h = holder(self.sc, self.root(n))
            if h is None:
                if self.stand[n] in ("floor", "thing"):
                    self.stand[n] = "air"
            elif self.stand[n] not in ("thing", "lifted"):
                here = [low(self.root(m)) for m in self.names if holder(self.sc, self.root(m)) is not None
                        and holder(self.sc, self.root(m)).id == h.id]
                there = {m: holder(self.sc, self.root(m)) for m in self.names}
                off = any(q is not None and q.id == h.id and self.stand[m] == "thing" for m, q in there.items())
                if min(abs(z - h.level) for z in here) > DRAWN and not off:       # (one that was off it before: said)
                    self.fail(f"{h.name} (level {h.level:.4f}) holds machines at {here}")
                if abs(low(self.root(n)) - h.level) <= DRAWN:
                    self.stand[n] = "floor"
                else:
                    self.stand[n] = "lifted"                 # a second one at another height

    def a_add(self):
        if len(MS.buildings(self.sc)) >= 4:
            return None
        n = len(MS.buildings(self.sc))
        x, y = self.spot()
        if self.r.random() < 0.5:
            m = middle(self.root(self.r.choice(self.names)))
            x, y = m[0] + self.r.uniform(-1, 1), m[1] + self.r.uniform(-1, 1)
        kind = self.r.choice(("store", "hall", "office", "shed"))
        bid = MS.add(self.sc, kind, x, y, self.r.choice((0.0, 30.0)))
        if len(MS.buildings(self.sc)) != n + 1 or MS.building(self.sc, bid) is None:
            self.fail(f"add {kind} at {x:.2f}, {y:.2f}: {n} buildings became {len(MS.buildings(self.sc))}")
        self.came()
        return f"add {kind} at {x:.2f}, {y:.2f}: level {MS.building(self.sc, bid).level:.4f}"

    def a_remove(self):
        b = self.a_building()
        if b is None or self.r.random() < 0.5:
            return None
        n = len(MS.buildings(self.sc))
        MS.remove(self.sc, b.id)
        if len(MS.buildings(self.sc)) != n - 1:
            self.fail(f"remove {b.name}: {n} became {len(MS.buildings(self.sc))}")
        self.came()
        return f"remove {b.name}"

    def a_preset(self):
        lvl, how = self.r.choice((0.0, 2.5, -1.5)), self.r.choice(("replace", "replace", "add"))
        where = "beside" if how == "add" else "model"
        if len(MS.buildings(self.sc)) >= 4:
            return None
        there = {b.name: b.level for b in MS.buildings(self.sc)} if how == "add" else {}
        MP.use(self.sc, hall(self.r.choice((12.0, 26.0)), 16.0, lvl, yard=self.r.random() < 0.5), how=how, where=where)
        now = {b.name: b.level for b in MS.buildings(self.sc)}
        if any(min(abs(v - z) for v in now.values()) > 1e-6 for z in there.values()):    # (names: two halls in one)
            self.fail(f"adding a hall moved the floors that were there: {there} -> {now}")
        for n in self.names:
            if how == "replace" and self.stand[n] in ("lifted", "thing"):
                self.stand[n] = "air"
        self.came()
        return f"{how} {where} a saved hall at {lvl}: levels {[round(b.level, 4) for b in MS.buildings(self.sc)]}"

    def a_place(self):
        roots = [self.root(n) for n in self.names]
        was = [q.matrix_world.copy() for q in roots]
        c = sum((m.translation for m in was), Vector()) / len(was)
        b = self.a_building()
        x, y = b.middle if b is not None and self.r.random() < 0.6 else self.spot()
        OM.put(roots, was, c, x + 1.0, y, 30.0)                       # (the mouse was somewhere else before the click)
        OM.put_down(self.sc, roots, was, c, x, y, 45.0)
        words = MS.machine_placed(self.sc, roots)
        for n in self.names:
            self.stand[n] = "air"
        self.came()
        return f"place the machine at {x:.2f}, {y:.2f}: {words}"

    def a_pad(self):
        if not MT.fit_pad(self.sc):
            return None
        if MT.pad_off(self.sc):
            self.fail("the machine is off its pad right after Fit the pad")
        out = [n for n in self.names if holder(self.sc, self.root(n)) is None        # (no wall runs through it)
               and all(edge(b, *middle(self.root(n))) > 2.5 for b in MS.buildings(self.sc))]
        x0, y0, x1, y1 = MT.pad_settings(self.sc)["rect"]
        for n in out:                                             # one on its hillside, the pad under the other one:
            x, y = middle(self.root(n))                           # it stands there as it was dragged
            if not (x0 <= x <= x1 and y0 <= y <= y1):
                self.stand[n] = "ground"
        out = [n for n in out if x0 <= middle(self.root(n))[0] <= x1 and y0 <= middle(self.root(n))[1] <= y1]
        if out:
            offs = {n: low(self.root(n)) - ground(self.sc, *middle(self.root(n))) for n in out}
            if min(abs(v) for v in offs.values()) > ON:
                self.fail(f"after Fit the pad the machines are off the ground by {offs}")
            for n, v in offs.items():
                self.stand[n] = "pad" if abs(v) <= ON else self.stand[n]
        return f"fit the pad: z {MT.pad_settings(self.sc)['z']:.4f}"

    def a_by(self):
        n = self.r.choice(self.names)
        dz = self.r.choice((1.0, -0.4))
        if self.stand[n] == "thing":
            return None
        PL.move(self.sc, [self.root(n)], Matrix.Translation((0.0, 0.0, dz)))
        self.stand[n] = "lifted" if holder(self.sc, self.root(n)) is not None else "air"
        return f"move {n} by {dz} m up"

    def a_floor(self):
        n = self.r.choice(self.names)
        PL.put_on_floor(self.sc, [self.root(n)])
        h = holder(self.sc, self.root(n))
        if h is not None:
            if abs(low(self.root(n)) - h.level) > ON:
                self.fail(f"Put on the floor: {n} at {low(self.root(n)):.4f}, {h.name}'s floor {h.level:.4f}")
            self.stand[n] = "floor"
        else:
            z, g = low(self.root(n)), ground(self.sc, *middle(self.root(n)))
            if not -0.05 < z - g < 3.0:
                self.fail(f"Put on the floor: {n} at {z:.4f}, the ground {g:.4f}")
            self.stand[n] = "ground"
        return f"put {n} on the floor: {low(self.root(n)):.4f}"

    def a_corner(self):
        b = self.a_building()
        if b is None:
            return None
        ws = MW.get(self.sc)
        ids = sorted(k for k, p in ws.nodes.items() if any(math.hypot(p[0] - q[0], p[1] - q[1]) < 1e-3
                                                           for poly in b.polys for q in poly))
        if not ids:
            return None
        nid = self.r.choice(ids)
        x, y = ws.nodes[nid]
        k, was = self.r.choice((0.3, 0.6, -0.15)), self.state()
        d = OW._Drag(self.sc, nid)
        for f in (0.5, 1.0):
            d.move((x + (x - b.middle[0]) * k * f, y + (y - b.middle[1]) * k * f), 0.0, snap=False)
        if self.r.random() < 0.25:
            d.cancel()
            if self.undo and OW.TIMES.get("put_back_step"):       # (parts came and went: a step of its own, task 0700)
                self.pushed = True
            now = self.state()
            why = self.same(was, now)
            if why:
                self.fail(f"a cancelled corner drag changed {why}")
            return f"corner {nid} dragged and cancelled"
        if d.commit() and self.undo:                          # (it pushes its undo step itself)
            self.pushed = True
        self.came()
        return f"corner {nid} of {b.name} x{k}: levels {[round(q.level, 4) for q in MS.buildings(self.sc)]}"

    def a_film(self):
        if not self.film_ok or AN.has_keys(self.sc):
            return None
        a = self.sc.fresing.animations.add()
        a.name = f"Film {len(self.sc.fresing.animations)}"
        k = a.blocks.add()
        k.kind, k.joint, k.start, k.duration, k.to_value = "JOINT", self.sc.fresing.joints[0].name, 0.0, 1.0, 0.9
        AN.bake(self.sc, a)
        self.sc.frame_set(1 if self.leg else self.r.choice((1, 12, 25)))
        bpy.context.view_layer.update()
        return f"build an animation, frame {self.sc.frame_current}"

    ACTIONS = (("a_drag", 5), ("a_move", 5), ("a_fit", 2), ("a_level", 2), ("a_add", 4), ("a_remove", 1), ("a_preset", 2),
               ("a_place", 2), ("a_pad", 2), ("a_by", 1), ("a_floor", 2), ("a_corner", 3), ("a_film", 2),
               ("a_save_open", 1), ("a_undo", 4))

    def step(self) -> bool:
        name = self.r.choices([a for a, _w in self.ACTIONS], [w for _a, w in self.ACTIONS])[0]
        if name == "a_undo" and not self.undo:
            return False
        was = self.state()
        self.no_push = False
        try:
            if name in ("a_undo", "a_save_open"):                   # (another scene comes)
                words = getattr(self, name)()
            else:
                with MF.film(self.sc) as film:
                    words = getattr(self, name)()
        except MS.ERRORS as exc:
            words = f"{name} REFUSED: {exc}"
            why = self.same(was, self.state())
            if why:
                self.log.append(words)
                self.fail(f"a refused action changed {why}")
        except Fault:
            raise
        except Exception:
            self.fail(f"{name} raised\n{traceback.format_exc(limit=-6)}")
        if words is None:
            return False
        self.log.append(words)
        self.counts[name] = self.counts.get(name, 0) + 1
        self.sc = bpy.context.scene
        if name not in ("a_undo", "a_save_open") and was["film"] and not AN.has_keys(self.sc) and film.words != MF.FILM_OFF:
            self.fail(f"{name} took the animation off without a word")
        self.check(name, was)
        if not self.no_push:
            self.push(words)
        return True

    # ---- the promise
    def check(self, name, was):
        sc = self.sc
        if AN.has_keys(sc):
            return                                                  # (a frame of the film is not where it stands)
        told = said(sc)
        for b in MS.buildings(sc):
            here = [n for n in self.names if (holder(sc, self.root(n)) or b).id == b.id
                    and holder(sc, self.root(n)) is not None and self.stand[n] != "thing"]
            offs = {n: low(self.root(n)) - b.level for n in here}
            for n, v in offs.items():
                if self.stand[n] == "floor" and abs(v) > DRAWN:
                    self.fail(f"after {name}: {n} stands {v * 1000:.1f} mm off {b.name}'s floor ({b.level:.4f})")
            words = any(b.name + "'s floor" in p and ("hangs" in p or "deep" in p) for p in told)
            lone = {n: v for n, v in offs.items() if not (v > 0 and any(       # (one over another machine is meant so)
                abs(middle(self.root(n))[0] - middle(self.root(o))[0]) < 2.5
                and abs(middle(self.root(n))[1] - middle(self.root(o))[1]) < 2.5 for o in self.names if o != n))}
            if lone and max(abs(v) for v in lone.values()) > 0.003 and not words:
                self.fail(f"after {name}: {offs} off {b.name}'s floor and nothing says so: {told}")
            if words and offs and max(abs(v) for v in offs.values()) < 0.002:
                self.fail(f"after {name}: said off the floor, but {offs}: {told}")
            z = [o for n, o in MW.objects(sc).items() if n in {f"floor {r}" for r in b.rooms}]
            for o in z:
                top = max(v.co.z for v in o.data.vertices) + o.matrix_world.translation.z
                if abs(top - 0.001 - b.level) > 1e-3:
                    self.fail(f"after {name}: {b.name}'s drawn floor lies at {top:.4f}, its level is {b.level:.4f}")
        for n in self.names:
            if self.stand[n] == "pad" and holder(sc, self.root(n)) is None:
                if any(float(S.poly_dist(*(np.array([v]) for v in middle(self.root(n))), b.polys)[0]) < 2.5
                       for b in MS.buildings(sc)):
                    self.stand[n] = "air"                           # (a wall runs through it: the building's own ground)
                    continue
                g = ground(sc, *middle(self.root(n)))
                if abs(low(self.root(n)) - g) > ON:
                    self.fail(f"after {name}: {n} on its pad stands {1000 * (low(self.root(n)) - g):.1f} mm off the ground")
        t = MT.current(sc)
        want = {b.stamp_id for b in MS.buildings(sc)}
        have = {s.id for s in t.stamps if s.KIND == "building"}
        if want != have:
            self.fail(f"after {name}: the ground has {have}, the workshop {want}")

    def run(self, steps):
        done = tries = 0
        while done < steps and tries < 6 * steps:
            tries += 1
            done += self.step()
        return done


def rows(seeds, steps, undo=False) -> list:
    """Every row run; [(seed, fault)] (a fault ends its row)."""
    bad, n, counts = [], 0, {}
    with tempfile.TemporaryDirectory() as folder:
        for s in seeds:
            row = None
            try:
                row = Row(s, undo, folder)
                row.run(steps)
            except Fault as exc:
                bad.append((s, str(exc)))
            for k, v in (row.counts if row else {}).items():
                counts[k] = counts.get(k, 0) + v
                n += v
    print(f"ROWS {len(seeds)} actions {n} {counts}")
    return bad


def _seeds(default):
    a, _, b = os.environ.get("FRESING_BREAK_SEEDS", "").partition("-")
    return list(range(int(a), int(b) + 1)) if a and b else default


STEPS = int(os.environ.get("FRESING_BREAK_STEPS", "14"))

if CHILD:
    fresing_render.register()
    try:
        _bad = rows(_seeds([1, 2]), STEPS, undo=True)
    except Exception:  # noqa: BLE001
        _bad = [(-1, traceback.format_exc())]
    for _s, _w in _bad:
        print("FAULT " + _w, flush=True)
    print(f"DONE {len(_bad)}", flush=True)
    sys.stdout.flush()
    os._exit(0)


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.mark.parametrize("seed", _seeds([11, 12, 13, 14]))
def test_a_random_row(seed):
    bad = rows([seed], STEPS)
    assert not bad, bad[0][1]


def test_random_rows_with_real_undo():
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.abspath(__file__)],
                       capture_output=True, text=True, timeout=300)
    out = r.stdout + r.stderr
    assert re.search(r"^DONE 0", out, re.M), out[-4000:]


# ---------------------------------------------------------------------------------------------------------------- Faults
# Found on cec042c1 (23 Dec 2026) and fixed in the same task: what each comment tells is how it was.

def film(sc, frame, to=0.9):
    """A film of the first joint, built, shown at ``frame``."""
    a = sc.fresing.animations.add()
    a.name = "Film"
    k = a.blocks.add()
    k.kind, k.joint, k.start, k.duration, k.to_value = "JOINT", sc.fresing.joints[0].name, 0.0, 1.0, to
    AN.bake(sc, a)
    sc.frame_set(frame)
    bpy.context.view_layer.update()


@pytest.mark.parametrize("how", ["building", "pad"])
def test_f1_posed_machine_with_a_film(how):
    # FAULT F1: a machine posed on its foot (0.4 m down), dragged, Build & play, then a building round it / Fit the pad:
    # the floor (the pad) comes 0.400 m over its feet, nothing says so. machine_floor._measure takes the CAD pose when a
    # film stands and nothing is kept (after a drag, Place, or another project opened); the pose before Build is meant.
    sc, (m,) = new_scene(("leg",))
    drag(sc, m, 40.0, 20.0)
    film(sc, 1)
    if how == "building":
        level = MS.building(sc, MS.add(sc, "store", 40.0, 20.0)).level
    else:
        MT.fit_pad(sc)
        level = ground(sc, 40.0, 20.0)
    AN.clear_keys(sc)
    assert abs(low(m) - level) <= ON, f"feet {low(m):.4f}, {how} {level:.4f}, said {said(sc)}"


@pytest.mark.parametrize("level", [1.0, 6.0])
def test_f2_an_old_pad_in_a_building(level):
    # FAULT F2: Fit the pad on the hill, drag the machine away, a store on that place: the pad's stamp stays on top of the
    # store's (BuildingStamp.over_pad False, order 80 < the pad's 90) – with the floor at 1.0 the ground stands 2.66 m
    # through it, at 6.0 it lies 2.3 m under it. The machine dragged in stands on that ground (2.66 m over / 2.34 m under
    # the floor), and nothing says so. over_pad is also only worked out at the next change of the workshop, not at a drag.
    sc, (m,) = new_scene()
    drag(sc, m, 40.0, 0.0)
    MT.fit_pad(sc)
    drag(sc, m, 0.0, 0.0)
    bid = MS.add(sc, "store", 40.0, 0.0)
    MS.set_level(sc, bid, level)
    g = ground(sc, 40.0, 0.0)
    d = drag(sc, m, 40.0, 0.0)
    assert g <= level and abs(low(m) - level) <= DRAWN, \
        f"ground {g:.3f}, floor {level}, machine {low(m):.3f} on {d.on}, said {said(sc)}"


def test_f2_the_pad_a_building_took_along():
    # FAULT F2, the everyday way: a store round the machine, moved (the pad goes along), the machine dragged out, the
    # store's floor set 1 m lower: the ground stands 1 m through the floor.
    sc, (m,) = new_scene()
    bid = MS.add(sc, "store", 0.0, 0.0)
    MS.move(sc, bid, 40.0, 0.0)
    drag(sc, m, 0.0, 0.0)
    MS.set_level(sc, bid, -1.0)
    assert ground(sc, 40.0, 0.0) <= -1.0, f"ground {ground(sc, 40.0, 0.0):.3f} over the floor at -1.0"


def test_f3_a_machine_a_little_off_its_floor():
    # FAULT F3: 2–100 mm off its floor: maker_site._off_words calls units.mm, which core/units.py does not have:
    # AttributeError from problems() and held_words() = the Buildings page stops drawing.
    sc, (m,) = new_scene(hills=0)
    bid = MS.add(sc, "hall", 0.0, 0.0)
    PL.move(sc, [m], Matrix.Translation((0.0, 0.0, 0.05)))
    assert any("hangs" in w for w in MS.problems(sc))
    assert "hangs" in MS.held_words(sc, MS.building(sc, bid))


def test_f4_fit_the_pad_with_a_machine_in_a_building_and_one_outside():
    # FAULT F4: A in a store up the hill, B on the level ground, the store moved 5 m, Fit the pad: one pad over both at
    # the store's floor (maker_terrain._pad_z takes held[0]'s level for all) – B is buried 3.66 m deep, nothing says so.
    sc, (b, a) = new_scene(("plain", "plain"))
    drag(sc, a, 40.0, 0.0)
    bid = MS.add(sc, "store", 40.0, 0.0)
    MS.move(sc, bid, 5.0, 0.0)
    MT.fit_pad(sc)
    off = low(b) - ground(sc, *middle(b))
    assert abs(off) <= ON or MT.pad_off(sc), f"B stands {off:.3f} m off the ground after Fit the pad"


@pytest.mark.parametrize("frame, off", [(12, 0.041), (25, 0.100)])
def test_f5_put_on_the_floor_with_a_film_at_another_frame(frame, off):
    # FAULT F5: posed on its foot, a film built, the time line at frame 12 / 25: Put on the floor measures the frame's
    # pose, then the film goes off and the pose changes: 41 / 100 mm over the floor. place.put_on_floor takes the film
    # off after it measured (ground_drag.release does it in the right order).
    sc, (m,) = new_scene(("leg",))
    bid = MS.add(sc, "hall", 0.0, 0.0)
    film(sc, frame)
    PL.put_on_floor(sc, [m])
    AN.clear_keys(sc)                                  # (it stood there already: then the film stays, a frame is no pose)
    z = low(m) - MS.building(sc, bid).level
    assert abs(z) <= ON, f"{1000 * z:.1f} mm over the floor (was {off})"


@pytest.mark.parametrize("how", ["roof", "add beside"])
def test_f6_a_floor_that_climbs_to_a_machine_that_hangs(how):
    # FAULT F6: a floor goes up to a machine that does not stand on it. "roof": the machine dragged onto a shed's roof,
    # the shed moved 20 m: its floor goes from 4.52 to 7.44 (the roof's height). "add beside": the machine moved 1 m up
    # on purpose, a ready-made hall added beside: the FIRST hall's floor goes from 0 to 1.0 without a word.
    # machine_floor.settle: "had" is empty when the machine was carried already (maker_site.move) or ``was`` is None
    # (maker_workshop.new_from), and it does not ask ground_drag.stands_there.
    sc, (m,) = new_scene(hills=16.0)
    if how == "roof":
        drag(sc, m, -20.0, 40.0)
        bid = MS.add(sc, "shed", -30.0, 30.0)
        was = MS.building(sc, bid).level
        drag(sc, m, *MS.building(sc, bid).middle)
        assert low(m) > was + 2.0
        MS.move(sc, bid, 20.0, 0.0)
        assert MS.building(sc, bid).level < was + 2.0, f"the floor went from {was:.2f} to {MS.building(sc, bid).level:.2f}"
    else:
        bid = MS.add(sc, "hall", 0.0, 0.0)
        PL.move(sc, [m], Matrix.Translation((0.0, 0.0, 1.0)))
        MP.use(sc, hall(10.0, 8.0), how="add", where="beside")
        assert abs(MS.building(sc, bid).level) < 1e-6, f"the first hall's floor went to {MS.building(sc, bid).level:.2f}"


@pytest.mark.parametrize("how", ["moved up", "a wall dragged"])
def test_f7_a_second_machine_off_the_floor_is_said(how):
    # FAULT F7: one machine on the floor, another in the same building off it (1.0 m by Place > Move by; 1.14 m when the
    # hall's corners are dragged out past a machine on the hill): machine_floor.off_floor takes the nearest one (min of
    # abs), so problems() is empty and Fit to the ground refuses.
    sc, (a, b) = new_scene(("plain", "plain"))
    bid = MS.add(sc, "hall", 0.0, 0.0)
    if how == "moved up":
        PL.move(sc, [b], Matrix.Translation((0.0, 0.0, 1.0)))
    else:
        drag(sc, b, 30.0, 0.0)
        for n, y in (("n3", 10.0), ("n2", -10.0)):
            d = OW._Drag(sc, n)
            d.move((50.0, y), 0.0, snap=False)
            d.commit()
    assert b in MS.machines_in(sc, MS.building(sc, bid))
    assert abs(low(b) - MS.building(sc, bid).level) <= ON or said(sc), f"{low(b):.3f} m over the floor, nothing said"


def test_f8_a_shed_round_one_of_two_machines_on_a_pad():
    # FAULT F8 (or a question): two machines 5 m apart on one pad, a shed round the first: its stamp lies over the pad
    # (over_pad), so the ground under the second one's middle goes 0.129 m down (0.15 beside the shed). pad_off says False
    # and Fit the pad changes nothing.
    sc, (_a, b) = new_scene(("plain", "plain"))
    MS.add(sc, "shed", 0.0, 0.0)
    MT.fit_pad(sc)
    off = low(b) - ground(sc, 5.0, 0.0)
    assert abs(off) <= ON or MT.pad_off(sc), f"the second machine hangs {off:.3f} m over the ground"


def test_f9_a_machine_on_its_side_stands_where_its_middle_is():
    # FAULT F9: a machine whose root is tilted (a file drawn on its side): maker_site._machine_points puts the box' middle
    # at height 0 of the root's own frame, 1 m beside the machine's real middle: a machine inside near a wall counts as
    # outside, and the building's move leaves it behind.
    sc, (m,) = new_scene(("tilted",), hills=0)
    bid = MS.add(sc, "store", 0.0, 0.0)
    drag(sc, m, 3.0, 3.2)
    b, (x, y) = MS.building(sc, bid), middle(m)
    assert any(W._point_in(p, x, y) for p in b.polys)
    MS.move(sc, bid, 20.0, 0.0)
    assert abs(middle(m)[0] - x - 20.0) < 1e-3, f"the store went 20 m, the machine in it {middle(m)[0] - x:.2f} m"
