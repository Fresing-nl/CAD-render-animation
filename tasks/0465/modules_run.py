"""Study 0465 point 7: the modular spread in the app – import one by one, update one module, a repair set-up, the
500 mm cable, a quay lift. Real Blender with the app installed (as ``run_stress.py``):

    xvfb-run -a <blender> --background --python tasks/0465/modules_run.py -- <out dir> <module dir> [repair] [nolift]

<module dir> is what ``modules_scene.py`` wrote (``ship.step``, ``M01 … .step``, ``cable_500.step``). Writes
``modules_result.json`` with every number, step by step (also when a later step fails).
"""
import importlib
import json
import math
import os
import resource
import sys
import time
import traceback

import addon_utils
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, MOD = os.path.abspath(argv[0]), os.path.abspath(argv[1])
REPAIR = "repair" in argv[2:]
NOLIFT = "nolift" in argv[2:]
os.makedirs(OUT, exist_ok=True)
mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
P = mod.__name__


def M(name):
    return importlib.import_module(f"{P}.{name}")


build, stress = M("blender.build"), M("pccheck.stress")
with open(os.path.join(MOD, "modules.json"), encoding="utf-8") as fh:
    INFO = json.load(fh)
R = {"ship_size": INFO["ship_size"], "set_up": "repair" if REPAIR else "full", "steps": []}


def save():
    with open(os.path.join(OUT, "modules_result.json"), "w", encoding="utf-8") as fh:
        json.dump(R, fh, indent=1, default=float)


def mem_mb():
    return round(stress.current_memory_mb())


def step(name, fn):
    t0 = time.time()
    row = {"step": name}
    try:
        got = fn() or {}
        row.update(got)
        row["ok"] = True
    except Exception as exc:  # noqa: BLE001 - the next steps still run
        row["ok"] = False
        row["error"] = f"{type(exc).__name__}: {exc}"
        row["trace"] = traceback.format_exc()[-1500:]
    row["seconds"] = round(time.time() - t0, 2)
    row["memory_mb"] = mem_mb()
    row["objects"] = len(bpy.data.objects)
    R["steps"].append(row)
    save()
    print("STEP", name, row.get("ok"), row["seconds"], "s", row.get("error", ""), flush=True)
    return row


def path_of(mid):
    return os.path.join(MOD, INFO["files"][mid]["file"])


def imp(path):
    res = bpy.ops.fresing.import_step(filepath=path, quality="normal")
    if res != {"FINISHED"}:
        raise RuntimeError(f"{res}: {bpy.context.scene.fresing.last_message}")
    roots = build.model_roots(bpy.context.scene)
    return {"message": bpy.context.scene.fresing.last_message,
            "root_at": [round(v, 3) for v in roots[-1].matrix_world.translation] if roots else None}


def root_named(start):
    for r in build.model_roots(bpy.context.scene):
        if str(r.get(build.PROP_NAME, r.name)).startswith(start):
            return r
    raise RuntimeError(f"no model '{start}'")


bpy.ops.wm.read_homefile(use_empty=True)
M("blender.workspaces").use_all(bpy.context.scene)
bpy.context.scene.fresing.out_folder = os.path.join(OUT, "renders")
step("ship", lambda: imp(os.path.join(MOD, "ship.step")))
mids = [m for m in INFO["names"] if (m in INFO["repair"] if REPAIR else m in INFO["full"])]
for mid in mids:
    step(f"import {mid}", lambda mid=mid: imp(path_of(mid)))
if REPAIR:                                   # the repair set-up: the same module files, other places on deck (Place)
    def place():
        n = 0
        for mid in mids:
            if mid not in INFO["full"]:
                continue
            r = root_named(f"CLV SPREAD {mid}")
            fx, fy, _ft = INFO["full"][mid]
            rx, ry, _rt = INFO["repair"][mid]
            r.location.x += (rx - fx) / 1000.0
            r.location.y += (ry - fy) / 1000.0
            n += 1
        bpy.context.view_layer.update()
        return {"moved": n}
    step("place modules (repair layout)", place)

# --- a model update of one module (the first tensioner with new pads)
if "M03" in mids:
    def upd():
        r = root_named("CLV SPREAD M03")
        res = bpy.ops.fresing.import_step(filepath=path_of("M03B"), quality="normal", update_root=r.name)
        if res != {"FINISHED"}:
            raise RuntimeError(f"{res}: {bpy.context.scene.fresing.last_message}")
        r = root_named("CLV SPREAD M03")
        return {"message": bpy.context.scene.fresing.last_message, "stats": json.loads(r.get("fr_update_stats", "{}"))}
    step("update M03 alone", upd)

t0 = time.time()
step("save", lambda: (bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "spread.blend")),
                      {"mb": round(os.path.getsize(os.path.join(OUT, "spread.blend")) / 1e6, 1)})[1])

# --- the 500 mm cable (full set-up only): first drawn as a user would (Draw cable route), then the CAD cable
if not REPAIR:
    from mathutils import Vector

    def drawn_route():
        hover, drawn, paths = M("blender.hover"), M("blender.drawn"), M("blender.paths")
        sc = bpy.context.scene
        bpy.context.view_layer.update()

        def click(x, want):
            ob, index, loc, normal = hover.cast(sc, bpy.context.evaluated_depsgraph_get(), Vector((x, 0.0, 45.0)),
                                                Vector((0.0, 0.0, -1.0)))
            name = str(ob.get(build.PROP_NAME, "")) if ob is not None else "nothing"
            if index < 0 or not name.startswith(want):
                raise RuntimeError(f"the click meant for '{want}' at x {x} m hits '{name}'")
            return drawn.spot(ob, index, loc, normal)
        start = click(46.5, "CABLE COIL")
        wheels = []
        for x, want in ((40.0, "CABLE CHUTE"), (33.5, "ROLLER RL"), (10.75 + 1.0, "ROLLER RL"), (6.34, "WHEEL RIM")):
            sp = click(x, want)
            wheels.append((sp["part"], sp["hit"], False))
        tried = {}
        item = None
        for dia in (0.5, 0.4, 0.3, 0.15):
            t0 = time.time()
            try:
                item, notes = paths.draw_cable(sc, start, wheels, None, name=f"Product cable {dia * 1000:.0f}",
                                               diameter=dia)
                tried[f"{dia * 1000:.0f} mm"] = f"drawn in {time.time() - t0:.1f} s"
                break
            except Exception as exc:  # noqa: BLE001 - the next, thinner cable
                tried[f"{dia * 1000:.0f} mm"] = f"{type(exc).__name__}: {str(exc)[:260]}"
        if item is None:
            raise RuntimeError(json.dumps(tried))
        t_draw = time.time() - t0
        return {"tried": tried, "draw_s": round(t_draw, 2), "notes": [str(n)[:300] for n in notes],
                "length_m": round(float(getattr(item, "length", 0.0)), 2),
                "contacts": [(c.kind, c.name) for c in item.contacts], "problem": str(getattr(item, "problem", ""))}
    step("draw cable route (coil, chute, rollers, wheel; Ø 500 mm)", drawn_route)

    def cable_mbr():
        paths = M("blender.paths")
        sc = bpy.context.scene
        item = paths.active(sc)
        out = {"diameter_mm": round(float(item.diameter) * 1000, 1)}
        for mbr in (0.0, 4.0, 10.0):                 # none, 8 x D, 20 x D (the app's offshore power cable)
            item.mbr = mbr
            t0 = time.perf_counter()
            paths.refresh(sc, force=True)
            out[f"mbr {mbr:.0f} m"] = {"problem": str(getattr(item, "problem", ""))[:400],
                                       "solve_ms": round((time.perf_counter() - t0) * 1000, 1)}
        item.mbr = 10.0
        return out
    step("drawn cable: bend-radius warnings", cable_mbr)

    def cable_run():
        ops_paths, paths, animation = M("blender.ops_paths"), M("blender.paths"), M("blender.animation")
        sc = bpy.context.scene
        item = paths.active(sc)
        a = sc.fresing.animations.get("Lay") or sc.fresing.animations.add()
        a.name, a.fps = "Lay", "25"
        sc.fresing.animations_index = list(sc.fresing.animations).index(a)
        ops_paths.add_motor_step(sc, item)
        t0 = time.time()
        frames = animation.bake(sc, a)["frames"]
        t_build = time.time() - t0
        t0 = time.perf_counter()
        for f in range(1, frames + 1):
            sc.frame_set(f)
        return {"build_s": round(t_build, 2), "frames": frames,
                "playback_ms": round((time.perf_counter() - t0) * 1000 / max(1, frames), 1)}
    step("drawn cable: Run motor step, Build, playback", cable_run)

    for key, fname in (("cable", "cable_500.step"), ("cable300", "cable_300.step")):
        if key not in INFO["files"]:
            continue
        step(f"import CAD cable {fname}", lambda fname=fname: imp(os.path.join(MOD, fname)))

        def cad_cable(fname=fname):
            ops_paths, paths = M("blender.ops_paths"), M("blender.paths")
            sc = bpy.context.scene
            want = "OD500" if "500" in fname else "OD300"
            part = next(o for o in build.iter_parts(sc) if str(o.get(build.PROP_NAME, "")).endswith(want))
            t0 = time.time()
            got = ops_paths.add_from(sc, part)
            item = paths.active(sc)
            return {"read_s": round(time.time() - t0, 2),
                    "notes": [str(x)[:300] for x in (got if isinstance(got, (list, tuple)) else [got])],
                    "contacts": [(c.kind, c.name) for c in item.contacts][:40],
                    "length_m": round(float(getattr(item, "length", 0.0)), 2)}
        step(f"add cable from the CAD cable {fname}", cad_cable)

# --- a quay lift: a crawler crane on the quay lifts the first tensioner from the quay onto its deck place
if not NOLIFT and "M03" in mids:
    lifting, lifting_path = M("blender.lifting"), M("blender.lifting_path")
    lifting.set_understood(True)
    DATA = os.path.join(os.path.dirname(mod.__file__), "data", "lifting")
    state = {}

    def crane():
        x = INFO["full"]["M03"][0] / 1000.0
        c = lifting.place(bpy.context, os.path.join(DATA, "CC-750"), (x, -32.0, 0.0), math.pi / 2)
        lifting.apply_pose(bpy.context.scene, c, "Set up")
        state["crane"] = c
        return {"crane": c.name}
    step("lift: place CC-750 on the quay", crane)

    def load():
        sc = bpy.context.scene
        r = root_named("CLV SPREAD M03")
        r.location.y -= 22.0                       # on the quay beside the ship ...
        r.location.z -= 10.0                       # ... on the ground, the deck is 10 m above it
        bpy.context.view_layer.update()
        ld = lifting.new_load(sc, [r], "Tensioner module")
        t0 = time.time()
        got = lifting.compute(sc, ld)
        return {"compute_s": round(time.time() - t0, 2), "parts": len(lifting.load_parts(ld)),
                "mass_t": round(float(got.get("mass", 0.0)) / 1000.0, 1) if isinstance(got, dict) else None,
                "open_parts": len(got.get("open", [])) if isinstance(got, dict) else None}
    step("lift: the module as the load (volume x density, CoG)", load)

    def hook():
        sc = bpy.context.scene
        L = lifting.plan(sc)
        ld = L.loads[0]
        p = lifting.above_load(sc, ld)
        a = lifting.hook_to(sc, state["crane"], p, ld)
        return {"ok": bool(a.ok), "reason": getattr(a, "reason", "")}
    step("lift: Hook to here above the load", hook)

    def path():
        sc = bpy.context.scene
        x, y, _t = INFO["full"]["M03"]
        pr = lifting_path.propose(sc, point=(x / 1000.0, y / 1000.0, 10.0))
        if not pr.ok:
            raise RuntimeError(pr.reason)
        t0 = time.time()
        out = lifting_path.check(sc)
        return {"check_s": round(time.time() - t0, 2), "search_s": out.get("seconds"),
                "build_s": out.get("build_seconds"), "evaluations": out.get("evaluations"),
                "rows": [(r.get("id"), r.get("status")) for r in out.get("rows", [])][:20]}
    step("lift: propose the path and check it (clearance against the ship)", path)
print("MODULES DONE", flush=True)
