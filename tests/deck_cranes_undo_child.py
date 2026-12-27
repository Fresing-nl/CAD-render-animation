"""Task 0858b, written by the independent tester: REAL undo and redo with cranes on a ship's deck, in a real Blender 5.2.3
(background; Blender as a Python module keeps no undo stack). Started by ``tests/test_deck_cranes_independent.py``.

    blender -b --factory-startup --python tests/deck_cranes_undo_child.py -- <repo> <work folder>

After every step: Ctrl+Z, redo, and the state is the one the step left; every object pointer the lifting plan, the joints and the
collections hold is a datablock of the file, and what the panel reads at a redraw never raises. Prints one
"CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end."""

import faulthandler
import os
import sys
import traceback

faulthandler.enable()

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO, WORK = argv[0], argv[1]
sys.path.insert(0, REPO)
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import build, deck_example as DE, lifting, lifting_deck as LDK, panel_cache  # noqa: E402
from fresing_render.blender import setup_crane as SC, workspaces  # noqa: E402

FAILED, COUNT = [], [0]


def check(name, ok, why=""):
    COUNT[0] += 1
    if not ok:
        FAILED.append(name)
        print(f"CHECK {name} FAIL {str(why)[:400]}", flush=True)
    else:
        print(f"CHECK {name} ok", flush=True)


def sc():
    return bpy.context.scene


def push(msg):
    bpy.ops.ed.undo_push(message=msg)


def whole() -> list:
    have = {o.as_pointer() for o in bpy.data.objects}
    bad = []

    def see(o, what):
        if o is not None and o.as_pointer() not in have:
            bad.append(what)
    for col in bpy.data.collections:
        for o in col.objects:
            see(o, f"{col.name}: an object")
    for o in sc().objects:
        see(o.parent, f"{o.name}: its parent")
        for c in o.constraints:
            see(getattr(c, "target", None), f"{o.name}: {c.name}")
        ad = o.animation_data
        for d in (ad.drivers if ad is not None else ()):
            for v in d.driver.variables:
                for t in v.targets:
                    if t.id is not None and isinstance(t.id, bpy.types.Object):
                        see(t.id, f"{o.name}: a driver")
    for c in lifting.plan(sc()).cranes:
        see(c.root, f"crane {c.name}: root")
        see(c.deck, f"crane {c.name}: deck")
        for r in c.rope_objects:
            see(r.obj, f"crane {c.name}: rope")
    for j in sc().fresing.joints:
        see(j.frame, f"joint {j.name}: frame")
        see(j.motion, f"joint {j.name}: motion")
    return bad


def reads() -> list:
    """What a redraw of the panel and the 3D view asks."""
    bad = []
    for c in list(lifting.plan(sc()).cranes):
        for f in (LDK.on, LDK.words, LDK.state, LDK.view, LDK.moved_ship, LDK.angle, lifting.crane_objects, lifting.values):
            try:
                f(sc(), c)
            except Exception as exc:  # noqa: BLE001
                bad.append(f"{f.__name__}({c.name}): {type(exc).__name__}: {exc}")
        try:
            if isinstance(lifting.readout(sc(), c, None), str):
                bad.append(f"readout({c.name}): {lifting.readout(sc(), c, None)}")
        except Exception as exc:  # noqa: BLE001
            bad.append(f"readout({c.name}): {exc}")
    return bad


def seen() -> tuple:
    """The state in plain numbers."""
    s, cs = sc().fresing, SC.settings(sc())
    out = [len(sc().objects), tuple((j.name, round(lifting_value(j), 4)) for j in s.joints), tuple(p.name for p in s.poses),
           tuple(x.name for x in s.cylinders), cs.name, round(cs.winch.speed, 4), cs.hold, cs.stands_on]
    for c in lifting.plan(sc()).cranes:
        out.append((c.name, c.root and c.root.name, c.deck and c.deck.name, c.in_ship, c.hold, c.areas_on, round(c.hs, 3),
                    tuple((a.name, round(a.first, 3), round(a.last, 3)) for a in c.areas),
                    tuple(round(float(x), 3) for x in lifting._hook_block_world(sc(), c)), LDK.on(sc(), c).name))
    return tuple(out)


def lifting_value(j):
    from fresing_render.blender import joints
    return joints.get_value(j)


def back(redo=False):
    (bpy.ops.ed.redo if redo else bpy.ops.ed.undo)()
    panel_cache.drop()


def trip(name):
    """The step just done (its undo step is pushed): Ctrl+Z, redo; all pointers and reads right at each."""
    bpy.context.view_layer.update()
    now = seen()
    back()
    w, r = whole(), reads()
    bpy.context.view_layer.update()
    was = seen()
    check(f"{name}_undone", not w and not r, w[:3] + r[:3])
    check(f"{name}_taken_back", was != now, "nothing changed by the undo")
    back(redo=True)
    w, r = whole(), reads()
    bpy.context.view_layer.update()
    again = seen()
    check(f"{name}_redone", not w and not r and again == now, w[:3] + r[:3] + [(a, b) for a, b in zip(now, again) if a != b][:2])


def main():
    bpy.context.preferences.edit.undo_steps = 256         # (the factory's 32 are fewer than the set-up's steps)
    workspaces.use_all(sc())
    sc().fresing.out_folder = WORK
    assert bpy.ops.fresing.import_step(filepath=DE.WORKBOAT, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    push("Start")
    push("Ready")
    # the set-up, step by step (its functions keep the scene, so it is walked back and forth afterwards)
    plain, states = DE.press, [("ready", seen())]

    def press(op, **kw):
        res = plain(op, **kw)
        name = f"setup{len(states):02d}_{op.idname_py().split('.')[-1]}_{kw.get('role') or kw.get('kind') or ''}"
        push(name)                           # (the property changes since the last step too)
        bpy.context.view_layer.update()
        states.append((name, seen()))
        return res
    DE.press = press
    lib = os.path.join(WORK, "library")
    os.makedirs(lib, exist_ok=True)
    DE.set_up_aframe(sc(), DE.IN_SHIP["A"])
    DE.adopt(sc(), lib)
    push("Adopted")
    bpy.context.view_layer.update()
    states[-1] = (states[-1][0], seen())
    check("adopted", len(lifting.plan(sc()).cranes) == 1)
    hist, seen_now = [], None
    for _k in range(200):                    # back to the plain import
        w, r = whole(), reads()
        bpy.context.view_layer.update()
        seen_now = seen()
        hist.append(seen_now)
        if w or r:
            check(f"setup_back_{_k}", False, w[:3] + r[:3])
        if seen_now == states[0][1] or not bpy.ops.ed.undo.poll():
            break
        back()
    missing = [n for n, x in states if x not in hist]
    check("setup_back", seen_now == states[0][1] and not missing, missing)
    forth = [seen_now]
    for _k in range(len(hist) - 1):
        back(redo=True)
        w, r = whole(), reads()
        bpy.context.view_layer.update()
        forth.append(seen())
        if w or r:
            check(f"setup_forth_{_k}", False, w[:3] + r[:3])
    check("setup_forth", forth == hist[::-1], [i for i, (x, y) in enumerate(zip(forth, hist[::-1])) if x != y])
    DE.press = plain
    c = lifting.plan(sc()).cranes[0]
    c.hold = False
    push("Hold off")
    trip("hold")
    # a second crane, placed on her deck
    hull = next(o.name for o in sc().objects if o.type == "MESH" and o.get(build.PROP_NAME, "") == "HULL")
    r = bpy.ops.fresing.lifting_place("EXEC_DEFAULT", True, path=DE.item("pedestal"), location=(2.0, -3.6, 0.0),
                                      heading=-1.5707963, on=hull)
    check("placed", r == {"FINISHED"} and LDK.on(sc(), lifting.plan(sc()).cranes[1]).name == "TEST WORKBOAT", r)
    trip("place")
    lifting.plan(sc()).crane_index = 1
    push("Picked")
    for op, kw in (("lifting_areas_propose", {}), ("lifting_area_add", {}), ("lifting_area_remove", {"index": 0})):
        check(op, getattr(bpy.ops.fresing, op)("EXEC_DEFAULT", True, **kw) == {"FINISHED"})
        trip(op)
    LDK.stand_on(sc(), lifting.plan(sc()).cranes[1], None)
    push("Off the ship")
    trip("off_the_ship")
    lifting.plan(sc()).cranes[1].hs = 1.2
    push("Waves")
    trip("hs")
    lifting.plan(sc()).crane_index = 0
    push("Picked")
    check("remove_adopted", bpy.ops.fresing.lifting_remove("EXEC_DEFAULT", True) == {"FINISHED"})
    trip("remove_adopted")
    check("remove_placed", bpy.ops.fresing.lifting_remove("EXEC_DEFAULT", True) == {"FINISHED"})
    trip("remove_placed")
    # all the way back and forth
    steps, bad = 0, []
    while bpy.ops.ed.undo.poll() and steps < 60:
        try:
            back()
        except RuntimeError:
            break
        steps += 1
        bad += whole() + reads()
    k = 0
    while bpy.ops.ed.redo.poll() and k < 60:
        try:
            back(redo=True)
        except RuntimeError:
            break
        k += 1
        bad += whole() + reads()
    check("all_the_way", steps > 10 and not bad and not len(lifting.plan(sc()).cranes), (steps, k, bad[:4]))


try:
    main()
except Exception:  # noqa: BLE001
    traceback.print_exc()
    FAILED.append("stopped")
print(f"DONE {len(FAILED)}", flush=True)
