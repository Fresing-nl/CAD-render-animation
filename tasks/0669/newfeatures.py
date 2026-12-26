"""Task 0669: what came since 0.2.389, timed on a big project in the real app (window on a virtual screen).

    BLENDER_USER_RESOURCES=~/fr_user xvfb-run -a -s "-screen 0 1800x1200x24" blender <project.blend> \
        --app-template fresing_render --enable-event-simulate --python tasks/0669/newfeatures.py -- \
        <out dir> <joint sheet.json> [only=name,name] [reps=3]

Loads ``everyday.py`` (0552's driver) as a library for its helpers (timing, the draw after an action, the memory peak,
the profile of a slow action) and its first action (the sheet's joints), then runs these actions, each called the way
its button / slider / PC-check line calls it (the calls are copied from the PC check's Full lines and the tour):

  pick_levels  a click on a crane part at each pick level (Part, Sub, L1, L2, L3, Top) – ``pick.click``
  whole        Show the whole model – ``fresing.view_whole`` in the 3D view
  search       the guide's search: the index made, ten questions – ``search_window.index().find``
  lead         a lead motion of every joint of the sheet, its slider dragged live – ``lm.position``
  multicrane   two AT-100 cranes and a 12 t beam beside the model, Propose, the master slider – ``lifting_multi``
  sling        two slings round a pipe of the model, picked by rays, Put on – ``gear_window``
  screens      a monitor and a 2 x 2 video wall playing the test video; playing frames – ``screen_models``
  workshop     a hall drawn round the model (Simple page's Make), a corner moved, the eaves changed, Rebuild all,
               the machine placed – ``maker_simple.make`` / ``maker_workshop``
  terrain      terrain 200 x 200 m at 0.5 m under it, the floor taken, a ground-layer kind changed, a paint stroke
               and a raise stroke (ms a mouse point) – ``maker_terrain`` / ``ops_maker_terrain.timed_stroke``

The workshop and terrain stay in the project (as a user would have them); they run last.
"""
import importlib.util
import math
import os
import statistics
import sys
import time
import traceback

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("everyday0669", os.path.join(HERE, "everyday.py"))
ev = importlib.util.module_from_spec(spec)
sys.modules["everyday0669"] = ev
spec.loader.exec_module(ev)

mod, scene, update, draw, timed, simple, record, override, log = (ev.mod, ev.scene, ev.update, ev.draw, ev.timed,
                                                                   ev.simple, ev.record, ev.override, ev.log)
R, REPS = ev.R, ev.REPS
ev.ACTIONS[:] = [ev.a_joints_from_sheet]
action = ev.action


def bounds():
    """The model's box (world) from the roots' parts' kept bounds – one pass, untimed."""
    logic = mod("blender.logic")
    mn, mx = logic.cached_bounds(scene())
    return Vector(mn.tolist()), Vector(mx.tolist())


def crane_part():
    j = ev.joint(": Slew")
    tm = mod("blender.tree_maps").Maps()
    for m in ev._parts_of(j):
        for o in [m, *tm.children_recursive(m)]:
            if o.type == "MESH" and o.get("fr_kind") == "part":
                return o
    return None


@action
def a_pick_levels():
    """A click on a crane part at each pick level (the header row), from Part to Top: ``pick.click`` – the click's
    work once the part under the pointer is known – then the scene update and the window draw."""
    pick = mod("blender.pick")
    part = crane_part()
    if part is None:
        R["notes"].append("pick levels: no crane part")
        return
    for row in ("PART", "SUB", "L1", "L2", "L3", "TOP"):
        pick.set_row(row, create=True)
        runs = []
        for rep in range(REPS):
            bpy.ops.object.select_all(action="DESELECT")
            update()
            pick.forget()
            yield 0.1
            t = {}
            with override():
                r = timed(lambda: (pick.click(bpy.context, part, 300 + 40 * rep, 300), update()) and None)
            pick.click  # noqa: B018
            r.setdefault("extra", {})["selected"] = len(bpy.context.selected_objects)
            runs.append(r)
        record(f"click at pick level {row}", runs, f"part {part.name}", limit=0.3)
        if (statistics.median(x["s"] for x in runs)) > 0.3:
            bpy.ops.object.select_all(action="DESELECT")
            update()
            pick.forget()
            with override():
                ev.profile(f"click at pick level {row}", lambda: (pick.click(bpy.context, part, 300, 300), update()))
    pick.set_row("L1", create=True)
    bpy.ops.object.select_all(action="DESELECT")
    update()
    yield 0.2


@action
def a_whole():
    """Show the whole model (the header's magnifier, Home outside Full access)."""
    def run():
        with override():
            return sorted(bpy.ops.fresing.view_whole("EXEC_DEFAULT"))
    simple("Show the whole model (fresing.view_whole)", run, limit=0.3)
    yield 0.2


@action
def a_search():
    """The guide's search: the index made (first search of a session), then ten questions."""
    sw = mod("blender.search_window")
    runs = []
    for rep in range(REPS):
        runs.append(timed(lambda: (sw.index(fresh=True), None)[1], with_draw=False))
    record("guide search: the index made (first search of a session)", runs, f"source {sw._IDX.get('source')}")
    qs = ["turntabel", "where are my renders", "joint", "sea waves", "crane", "explode", "video", "sling",
          "workshop", "how do I make a camera path"]
    runs = []
    for rep in range(REPS):
        idx = sw.index()
        runs.append(timed(lambda: [idx.find(q) for q in qs] and None, with_draw=False))
    record("guide search: ten questions", runs, "s = all ten")
    yield 0.2


@action
def a_lead():
    """A lead motion with a row per joint of the sheet, its slider dragged: 20 steps (position + scene update), then
    5 steps drawn."""
    lead_motions = mod("blender.lead_motions")
    core = mod("core.lead_motions")
    joints = mod("blender.joints")
    sc = scene()
    mod("blender.animation").clear_keys(sc)
    rows = []
    js = [j for j in sc.fresing.joints if not j.name.startswith("0669")]
    for i, j in enumerate(js):
        lo, hi = joints.limits(j)
        if not (math.isfinite(lo) and math.isfinite(hi)) or hi - lo > 1e6:
            lo, hi = 0.0, (math.radians(30) if j.kind == "ROTATE" else 0.5)
        v0 = min(max(0.0, lo), hi)
        v1 = v0 + 0.5 * (hi - v0)
        s0 = (i * 37) % 60
        rows.append(core.Row(j.name, v0, v1, s0, s0 + 40))
    r = timed(lambda: (lead_motions.add(sc, "0669 everything", rows), update()) and None)
    record("lead motion: make it (a row per joint)", [r], f"{len(rows)} rows")
    lm = lead_motions.find(sc, "0669 everything")
    runs = []
    for rep in range(REPS):
        steps = []
        for k in range(20):
            t0 = time.perf_counter()
            lm.position = 4.0 * (k + 1) + rep
            update()
            steps.append(time.perf_counter() - t0)
        runs.append({"s": round(statistics.median(steps), 4), "extra": {"slowest": round(max(steps), 4),
                                                                         "apply ms": lead_motions.TIMING["last_ms"]}})
    row = record("lead motion: one slider step (position + scene update)", runs,
                 f"{len(rows)} joints; median of 20 steps", limit=0.3)
    runs = []
    for rep in range(REPS):
        steps = []
        for k in range(5):
            t0 = time.perf_counter()
            lm.position = 10.0 * (k + 1) + rep
            update()
            d = draw()
            steps.append((time.perf_counter() - t0, d))
        runs.append({"s": round(statistics.median(a for a, _ in steps), 4),
                     "draw s": round(statistics.median(d for _, d in steps), 4)})
    record("lead motion: one slider step drawn", runs, "s = position + update + draw")
    if (row["median s"] or 0) > 0.3:
        ev.profile("lead motion: one slider step", lambda: (setattr(lm, "position", 33.0), update()))
    lm.position = 0.0
    update()
    yield 0.2


@action
def a_multicrane():
    """Two AT-100s and a 12 t beam beside the model (0610's tandem lift, as lifting.multi_slider), Propose, then the
    master slider: 20 steps (position + update), 5 drawn."""
    lifting = mod("blender.lifting")
    lifting_multi = mod("blender.lifting_multi")
    lifting_rig = mod("blender.lifting_rig")
    lead_motions = mod("blender.lead_motions")
    MM = mod("core.lifting_multi")
    sc = scene()
    mn, mx = bounds()
    bx, by = float(mn.x) + 15.0, float(mn.y) - 25.0          # beside the model (its -y side), on the ground
    lib = os.path.join(os.path.dirname(mod("blender.lifting").__file__), "..", "data", "lifting", "AT-100")
    lib = os.path.normpath(lib)
    lifting.forget()

    def setup():
        c1 = lifting.place(bpy.context, lib, (bx - 6.0, by - 10.0, 0.0), 0.0, "West")
        c2 = lifting.place(bpy.context, lib, (bx + 6.0, by - 10.0, 0.0), 0.0, "East")
        for c in (c1, c2):
            lifting.apply_pose(sc, c, "Set up")
        ld = lifting.new_box(sc, (9.0, 0.6, 1.0), 12.0, location=(bx, by, 0.0), name="Beam")
        lifting._update()
        for x in (-4.0, 4.0):
            lifting_rig.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0.0, 1.0))))
        for p in ld.points:
            p.length = 5.0
        it = lifting_multi.add(sc, ld, [c1, c2], "Beam in tandem")
        for r_ in it.cranes:
            r_.limit, r_.limit_by = 75.0, "0669"
        it.plumb_limit, it.plumb_by = 2.0, "0669"
        lifting_multi.hold(it, ld.points[0].name, "West")
        lifting_multi.hold(it, ld.points[1].name, "East")
        S["it"] = it.name
        S["ld"] = ld
        return None
    S = {}
    r = timed(setup)
    record("multi-crane: two cranes + the beam placed, the lift made", [r], limit=5.0)
    if r["s"] > 5.0:                          # where a crane's place goes: a third one placed and removed again
        def probe():
            c = lifting.place(bpy.context, lib, (bx, by - 30.0, 0.0), 0.0, "Probe")
            S["probe"] = c
        ev.profile("multi-crane: place one crane (AT-100 from the library)", probe)
        if os.environ.get("FR0669_PROFILE_ALL"):        # 14 Dec: where remove / Propose / Delete go
            ev.profile("multi-crane: remove one crane", lambda: (lifting.remove(sc, S["probe"]), update()))
        else:
            r2 = timed(lambda: (lifting.remove(sc, S["probe"]), update()) and None)
            record("multi-crane: remove one crane", [r2])
    it = lifting_multi.find(sc, S["it"])
    if it is None:
        R["notes"].append("multicrane: the lift item not found again")
        return

    def propose():
        lift = lifting_multi.core_lift(sc, it, with_motions=False)
        pr = lifting_multi.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
        return {"problems": list(pr.problems)[:2]}
    r = timed(propose)
    record("multi-crane: Propose", [r], limit=2.0)
    if os.environ.get("FR0669_PROFILE_ALL"):
        ev.profile("multi-crane: Propose", propose)
    master = lead_motions.find(sc, it.master)
    runs = []
    for rep in range(REPS):
        steps = []
        for k in range(20):
            t0 = time.perf_counter()
            master.position = 4.0 * (k + 1) + rep
            update()
            steps.append(time.perf_counter() - t0)
        runs.append({"s": round(statistics.median(steps), 4), "extra": {"slowest": round(max(steps), 4)}})
    row = record("multi-crane: master slider, one step (position + update)", runs, "median of 20 steps", limit=0.3)
    runs = []
    for rep in range(REPS):
        t0 = time.perf_counter()
        master.position = 30.0 + 10 * rep
        update()
        d = draw()
        runs.append({"s": round(time.perf_counter() - t0, 4), "draw s": round(d, 4)})
    record("multi-crane: master slider, one step drawn", runs, "s = position + update + draw")
    if (row["median s"] or 0) > 0.3:
        ev.profile("multi-crane: master slider step", lambda: (setattr(master, "position", 61.0), update()))
    master.position = 0.0
    update()
    if os.environ.get("FR0669_PROFILE_ALL"):
        ev.profile("multi-crane: Delete the lift", lambda: (lifting_multi.remove(sc, it), update()))
    else:
        r = timed(lambda: (lifting_multi.remove(sc, it), update()) and None)
        record("multi-crane: Delete the lift", [r])
    yield 0.2


def _pipe():
    """A long straight pipe spool of the model lying along x or y, the highest one (a deck pipe), for the slings."""
    best = None
    for o in scene().objects:
        if o.type != "MESH" or o.get("fr_kind") != "part" or not ("PIPE" in o.name.upper() or "SPOOL" in o.name.upper()):
            continue
        bb = np.array([o.matrix_world @ Vector(c) for c in o.bound_box])
        size = bb.max(0) - bb.min(0)
        if max(size[0], size[1]) < 3.0 or min(size[0], size[1]) > 0.8 or size[2] > 0.8:
            continue
        top = bb[:, 2].max()
        if best is None or top > best[0]:
            best = (top, o, bb)
    return best


@action
def a_sling():
    """Two slings round a pipe of the model (the card '2 slings round a part'), each spot picked by a ray from above,
    then Put on – as the tour set lifting_wrap."""
    lifting = mod("blender.lifting")
    GW = mod("blender.gear_window")
    GN = mod("blender.gear_nodes")
    sc = scene()
    found = _pipe()
    if found is None:
        R["notes"].append("sling: no long pipe along x in the model")
        return
    _top, pipe, bb = found
    S = {}

    def load():
        ld = lifting.new_load(sc, [pipe], "0669 pipe")
        ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 1.0, "ESTIMATE"
        GW.set_load(ld)
        with override():
            ok = bpy.ops.fresing.gear_card(card="2 round part")
        S["ok"] = sorted(ok)
        ld = GW.the_load(sc)
        g = GW.graph(ld)
        for n in g.nodes:
            if n["kind"] == "round_sling":
                n["length"] = 5.0
        GN.set_graph(ld, g, "numbers")
        GN.select_node(None)
        update()
        return None
    if os.environ.get("FR0669_PROFILE_ALL"):        # 14 Dec: the load step profiled instead of timed
        ev.profile("sling: the part made a load + the card", load)
    else:
        r = timed(load)
        record("sling: the part made a load + the card '2 slings round a part'", [r], f"pipe {pipe.name}; {S.get('ok')}")
    lo, hi = bb.min(0), bb.max(0)
    ax = 0 if hi[0] - lo[0] >= hi[1] - lo[1] else 1
    mid = (lo + hi) / 2
    z = float(hi[2]) + 0.5
    runs = []
    tried = []
    for f in (0.25, 0.75, 0.5, 0.15, 0.85, 0.35, 0.65, 0.05, 0.95):
        if sum(1 for r_ in runs if r_["extra"]["got"][0] in ("A", "B")) >= 2:
            break
        p = mid.copy()
        p[ax] = lo[ax] + f * (hi[ax] - lo[ax])
        o = (float(p[0]), float(p[1]), z)
        with override():
            rr = timed(lambda o=o: {"got": list(map(str, GW.pick_ray(bpy.context, o, (0.0, 0.0, -1.0))))})
        tried.append(f)
        runs.append(rr)
    record("sling: one spot picked by a ray (a click on the part)", runs, f"spots tried along the pipe: {tried} (a ray that hits another part first is refused, as a click would be)")
    with override():
        r = timed(lambda: (lambda p: {"blocked": bool(p.blocked), "objects": len(getattr(p, "objects", []) or []),
                                      "words": [w for w, s in p.words][:3]})(GW.put_on(bpy.context, GW.the_load(sc))))
    record("sling: Put on the load", [r], limit=1.0)
    if r["s"] > 1.0:
        with override():
            ev.profile("sling: Put on the load", lambda: GW.put_on(bpy.context, GW.the_load(sc)))
    yield 0.2


@action
def a_screens():
    """A monitor and a 2 x 2 video wall beside the model playing the test video; playing: ms a frame (frame_set)
    and drawn – compared with 0552's 'playing: one frame' rows (nothing else animated)."""
    SM = mod("blender.screen_models")
    screens = mod("blender.screens")
    core = mod("core.screen_models")
    S_ = mod("core.screens")
    sc = scene()
    mn, mx = bounds()
    cx, back, z0 = float((mn.x + mx.x) / 2), float(mn.y) - 6.0, 0.0
    made = []

    def add():
        hmi = SM.add(sc, core.Choices(what=core.MONITOR, style=S_.HMI, diagonal_in=15.6, mount=core.FLAT),
                     SM.placement((cx + 0.9, back, z0 + 1.3), (0.0, 1.0, 0.0))[0])
        wall = SM.add(sc, core.Choices(what=core.WALL, style=S_.TV, diagonal_in=32.0, mount=core.FLAT, cols=2, rows=2),
                      SM.placement((cx - 2.0, back, z0 + 2.0), (0.0, 1.0, 0.0))[0])
        for ob in (hmi, wall):
            made.append(ob)
            for it in ob.fresing_screens:
                screens.set_video(it, screens.test_video())
        update()
        return None
    if os.environ.get("FR0669_PROFILE_ALL"):        # 14 Dec: the add profiled instead of timed
        ev.profile("screens: a monitor + a 2x2 video wall added", add)
        r = {"s": 0.0}
    else:
        r = timed(add)
    record("screens: a monitor + a 2x2 video wall added, video set", [r], limit=1.0)
    if r["s"] > 1.0:
        R["notes"].append("screens add over 1 s (no profile: the objects would be made twice)")
    runs = []
    for rep in range(REPS):
        sc.frame_set(1)
        t0 = time.perf_counter()
        for f in range(2, 52):
            sc.frame_set(f)
        runs.append({"s": round((time.perf_counter() - t0) / 50, 5)})
    record("screens: playing, one frame (frame_set, no draw)", runs, "50 frames per run")
    if os.environ.get("FR0669_PROFILE_ALL"):        # 14 Dec: where a frame with screens goes, in the window
        ev.profile("screens: 20 frames played", lambda: [sc.frame_set(f) for f in range(60, 80)])
        for ob in made:
            ob.hide_viewport = True
        update()
        runs2 = []
        for rep in range(REPS):
            sc.frame_set(1)
            t0 = time.perf_counter()
            for f in range(2, 52):
                sc.frame_set(f)
            runs2.append({"s": round((time.perf_counter() - t0) / 50, 5)})
        record("screens: playing, one frame, the screens hidden", runs2, "50 frames per run")
        for ob in made:
            ob.hide_viewport = False
        update()
    runs = []
    for rep in range(REPS):
        sc.frame_set(1)
        t0 = time.perf_counter()
        for f in range(2, 22):
            sc.frame_set(f)
            draw()
        runs.append({"s": round((time.perf_counter() - t0) / 20, 5)})
    record("screens: playing, one frame drawn", runs, "20 frames per run (Solid view: the screens' video is "
           "drawn in Material / Rendered view only)")
    sc.frame_set(1)
    yield 0.2


@action
def a_workshop():
    """A hall drawn round the model with the Simple page's Make, then a corner moved, the eaves changed, Rebuild all
    and Place the machine."""
    MS = mod("blender.maker_simple")
    MW = mod("blender.maker_workshop")
    sc = scene()
    mn, mx = bounds()
    w = math.ceil(float(mx.x - mn.x) + 20.0)
    d = math.ceil(float(mx.y - mn.y) + 20.0)
    eaves = max(12.0, math.ceil(float(mx.z - mn.z) + 4.0))
    S = {}

    def make():
        S["line"] = MS.make(sc, float(w), float(d), float(eaves))
        update()
        return dict(MW.TIMES)
    r = timed(make)
    record("workshop: Make (Simple page, round the model)", [r], f"{w} x {d} m, eaves {eaves} m; {S.get('line', '')}",
           limit=2.0)
    ws = MW.get(sc)
    R["notes"].append(f"workshop objects: {sum(1 for o in sc.objects if o.get('fr_ws_part'))}")
    nid = sorted(ws.nodes)[0]
    runs = []
    for rep in range(REPS):
        x, y = MW.get(sc).nodes[nid]
        runs.append(timed(lambda x=x, y=y: (MW.move_corner(sc, nid, x - 0.5, y - 0.5), update(), dict(MW.TIMES))[2]))
    row = record("workshop: move a corner (rebuild what it touches)", runs, limit=0.5)
    if (row["median s"] or 0) > 0.5:
        x, y = MW.get(sc).nodes[nid]
        ev.profile("workshop: move a corner", lambda: (MW.move_corner(sc, nid, x - 0.5, y - 0.5), update()))
    rid = MW.get(sc).rooms[0].id
    runs = []
    for rep in range(REPS):
        runs.append(timed(lambda rep=rep: (MW.set_room(sc, rid, eaves=eaves + 1.0 + rep), update(),
                                           dict(MW.TIMES))[2]))
    row = record("workshop: change the eaves (room setting)", runs, limit=0.5)
    if (row["median s"] or 0) > 0.5:
        ev.profile("workshop: change the eaves", lambda: (MW.set_room(sc, rid, eaves=eaves + 5.0), update()))
    row = simple("workshop: Rebuild all", lambda: (MW.build(sc), update(), dict(MW.TIMES))[2], limit=2.0)
    was = "FULL" if MW.state(sc).get("detail", 0) == list(MW.DETAIL).index("FULL") else "SHELL"
    for det in [d for d in ("FULL", "SHELL") if d != was] + [was]:
        r = timed(lambda det=det: (MW.set_detail(sc, det), update(), dict(MW.TIMES))[2])
        record(f"workshop: detail {det}", [r], limit=2.0)
    x, y = MW.room_middle(sc)
    runs = []
    for rep in range(REPS):
        runs.append(timed(lambda rep=rep: {"moved": MW.place_machine(sc, x + 0.1 * rep, y, None)} if not update()
                          else None))
    row = record("workshop: Place the machine (in the room's middle)", runs, limit=0.5)
    if (row["median s"] or 0) > 0.5:
        ev.profile("workshop: Place the machine", lambda: (MW.place_machine(sc, x, y, None), update()))
    yield 0.2


@action
def a_terrain():
    """Terrain 200 x 200 m at 0.5 m under the model and the workshop, the floor taken, a layer's kind changed, then a
    paint stroke and a raise stroke (ms a mouse point: dabs + the changed tiles + the scene update)."""
    M = mod("blender.maker_terrain")
    O = mod("blender.ops_maker_terrain")
    sc = scene()
    mn, mx = bounds()
    size = max(200.0, math.ceil(max(float(mx.x - mn.x), float(mx.y - mn.y)) + 60.0))
    S = {}

    def make():
        t = M.make(sc, size, size, 0.5)
        M.take_the_floor(sc)
        update()
        S["t"] = t
        return None
    r = timed(make)
    record("terrain: make (round the model, 0.5 m)", [r], f"{size:.0f} x {size:.0f} m", limit=2.0)
    if r["s"] > 2.0:
        ev.profile("terrain: make", make)
    r = timed(lambda: (M.set_kind(sc, 1, "gravel"), update()) and None)
    record("terrain: a ground layer's kind changed", [r], limit=0.5)
    cx, cy = float((mn.x + mx.x) / 2), float(mn.y) - 15.0
    path = [(cx - 30.0 + 2.0 * k, cy) for k in range(30)]
    for brush in ("PAINT", "RAISE"):
        runs = []
        for rep in range(REPS):
            t0 = time.perf_counter()
            r = O.timed_stroke(sc, [(x, y - 3.0 * rep) for x, y in path], brush=brush, radius=5.0, strength=0.6,
                               live=True)                                   # (task 0732: as 0669 measured it)
            runs.append({"s": round((time.perf_counter() - t0) / len(path), 4),
                         "extra": {"dabs": r.dabs, "ms a point": r.point, "worst ms": r.worst}})
        record(f"terrain: {brush.lower()} stroke, one mouse point", runs, "30 points per stroke; s = a point", limit=0.1)
    if R["actions"]["terrain: paint stroke, one mouse point"]["median s"] > 0.1:
        ev.profile("terrain: paint stroke", lambda: O.timed_stroke(sc, path, brush="PAINT", radius=5.0, strength=0.6))
    runs = []
    for rep in range(REPS):
        runs.append(timed(lambda: None))
    record("terrain: the window drawn with terrain + workshop", runs, "s = nothing; draw s = the redraw")
    yield 0.2


if __name__ == "__main__":
    ev.GEN = ev.start()
    bpy.app.timers.register(ev.runner, first_interval=4.0)
