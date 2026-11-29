"""Study 0396 D: the ways of making the sea measured on the web machine (bpy module, no window, nothing else running).

    ~/venv/bin/python tasks/0396/measure_methods.py gn        # GN + scene cost per frame, nodes, memory, renders
    ~/venv/bin/python tasks/0396/measure_methods.py bake      # bake time and disk per budget and codec
    ~/venv/bin/python tasks/0396/measure_methods.py ocean     # Blender's Ocean modifier on the same rings
    ~/venv/bin/python tasks/0396/measure_methods.py driver <stress folder>   # the water's time driver on 11,228 parts

Results: results/methods_<what>.json.
"""
from __future__ import annotations

import dataclasses
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402
import presets as P  # noqa: E402
import proto_blender as B  # noqa: E402
import sea2 as S  # noqa: E402

import bpy  # noqa: E402
import numpy as np  # noqa: E402


def frame_cost(sc, n=40):
    best = 1e9
    for _ in range(2):
        sc.frame_set(1)
        t0 = time.perf_counter()
        for f in range(2, 2 + n):
            sc.frame_set(f)
        best = min(best, (time.perf_counter() - t0) / n * 1000)
    return round(best, 2)


def render_time(sc, engine, samples=48):
    sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, 100
    sc.cycles.samples = samples
    sc.render.filepath = os.path.join(B.BAKES, f"r_{engine}.png")
    sc.frame_set(73)
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return round(time.perf_counter() - t0, 1)


def gn():
    rows = []
    cases = [("sines 28 (today's way)", "sines", 28), ("sines 56", "sines", 56), ("sines 112", "sines", 112),
             ("mix: 35 sines + 2 FFT tiles", "mix", 0), ("FFT only: 3 tiles", "fft", 0)]
    for label, mode, n in cases:
        B.reset()
        spec = P.spec_of("NORTH_SEA")
        pl = B.plan(spec, mode)
        if mode == "sines":
            pl.rows = S.sines(spec, n)
        folder = B.folder_for("NORTH_SEA", mode, spec, "MEDIUM")
        B.ensure_bake(pl, folder)
        sc, cam, sea = B.scene(pl, folder, P.LOOKS["north_sea"], S.monahan_threshold(5, 1.0))
        rec = dict(case=label, rows=len(pl.rows), tiles=list(pl.sizes))
        rec.update(B.measure(sc, sea))
        # the whole frame with the camera moving (the mesh follows it)
        cam.animation_data_create()
        cam.location.x = -120
        cam.keyframe_insert("location", index=0, frame=1)
        cam.location.x = -60
        cam.keyframe_insert("location", index=0, frame=60)
        rec["frame_ms_camera_moving"] = frame_cost(sc)
        rec["cycles_960x540_48spp_s"] = render_time(sc, "CYCLES")
        try:
            rec["eevee_960x540_s"] = render_time(sc, "BLENDER_EEVEE")
        except Exception as e:  # noqa: BLE001
            rec["eevee_960x540_s"] = f"failed: {str(e)[:60]}"
        print(rec, flush=True)
        rows.append(rec)
    common.save("methods_gn", dict(sea="NORTH_SEA (Hs 2.05 m)", mesh="polar rings round the camera, 256 x 300 + far "
                                   "rings to 20 km", rows=rows,
                                   note="frame_ms: scene.frame_set of hull + sea + camera, best of 2 x 40 frames, no "
                                        "drawing; renders on the processor (no graphics card); EEVEE through software GL"))


def bake():
    rows = []
    B.reset()
    for tid in ("NORTH_SEA", "STORM"):
        spec = P.spec_of(tid)
        for mode in ("mix", "fft"):
            for budget in ("LOW", "MEDIUM", "HIGH"):
                pl = B.plan(spec, mode, budget)
                for codec in (("ZIP", "DWAA") if budget == "MEDIUM" else ("ZIP",)):
                    folder = os.path.join(B.BAKES, f"m_{tid}_{mode}_{budget}_{codec}")
                    shutil.rmtree(folder, ignore_errors=True)
                    nf = 48
                    info = B.bake(pl, folder, codec=codec, frames=nf)
                    total = int(round(pl.loop * B.FPS))
                    rec = dict(type=tid, mode=mode, budget=budget, codec=codec, n=pl.n, tiles=list(pl.sizes),
                               loop_s=pl.loop, frames_in_loop=total, per_frame_ms=info["per_frame_ms"],
                               fft_ms=round(info["fft_s"] / nf * 1000, 1), write_ms=round(info["write_s"] / nf * 1000, 1),
                               mb_per_frame=round(info["mb"] / nf, 3),
                               loop_bake_s_one_core=round(info["per_frame_ms"] * total / 1000, 0),
                               loop_mb=round(info["mb"] / nf * total, 0))
                    shutil.rmtree(folder, ignore_errors=True)
                    print(rec, flush=True)
                    rows.append(rec)
    common.save("methods_bake", dict(rows=rows, note="48 frames baked and timed, the loop extrapolated; one core "
                                                     "(NumPy FFT + Blender's EXR writer), RGBA half float"))


def ocean():
    """Blender's Ocean modifier (displace mode) on the same rings: per frame, one modifier per cascade."""
    rows = []
    for res, size, mods in ((10, 200.0, 1), (16, 200.0, 1), (10, 200.0, 3)):
        B.reset()
        me = B.rings()
        sc = bpy.context.scene
        sea = bpy.data.objects.new("sea", me)
        sc.collection.objects.link(sea)
        for i in range(mods):
            m = sea.modifiers.new(f"ocean{i}", "OCEAN")
            m.geometry_mode = "DISPLACE"
            m.resolution = res
            m.spatial_size = int(size / (5.75 ** i))
            m.wave_scale = 1.0
            m.choppiness = 1.0
            m.spectrum = "JONSWAP"
            m.wind_velocity = 9.3
            m.fetch_jonswap = 150.0
            m.time = 0.0
            fc = m.driver_add("time")
            fc.driver.expression = "frame / 24"
        rec = dict(resolution=res, spatial_size=size, modifiers=mods, vertices=len(me.vertices),
                   frame_ms=frame_cost(sc, 20))
        print(rec, flush=True)
        rows.append(rec)
    common.save("methods_ocean", dict(rows=rows, note="Ocean modifier, Displace mode on the prototype's 77k-vertex rings,"
                                                      " time by a simple-expression driver; FFT every frame in C"))


def driver(folder):
    """Today's water material gets its time from a driver on a shader Value node. On the stress model a moving sea
    cost ~22 ms a frame even with Simple detail (1,500 vertices). Try: the same time on the sea OBJECT's custom
    property, read by an Attribute node (OBJECT) – the cable-stripe trick of task 0078."""
    import addon_utils
    import fresing_render
    from fresing_render.blender import surroundings, world
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.fresing.import_step(filepath=os.path.join(folder, "stress_topside.step"), quality="draft")
    sc = bpy.context.scene
    s = sc.fresing
    s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "ROUGH"
    world.apply(sc, s)
    bpy.context.view_layer.update()
    sc.frame_end = 200
    out = dict(parts=sum(1 for o in sc.objects if o.get("fr_kind") == "part"))
    out["today_material_driver_ms"] = frame_cost(sc)
    sea = [o for o in bpy.data.objects if o.get(surroundings.TAG) == "sea"][0]
    mats = {m for o in bpy.data.objects if o.get(surroundings.TAG) for m in (o.data.materials if o.type == "MESH" else [])
            if m and m.node_tree and m.node_tree.animation_data}
    out["materials_with_a_time_driver"] = sorted(m.name for m in mats)
    for m in mats:                          # move each material's time onto its object's custom property
        nt = m.node_tree
        for fc in list(nt.animation_data.drivers):
            node_name = fc.data_path.split('"')[1]
            node = nt.nodes[node_name]
            expr = fc.driver.expression
            vars_ = [(v.name, v.type, v.targets[0].id_type, v.targets[0].id, v.targets[0].data_path)
                     for v in fc.driver.variables]
            nt.animation_data.drivers.remove(fc)
            attr = nt.nodes.new("ShaderNodeAttribute")
            attr.attribute_type = "OBJECT"
            attr.attribute_name = "fr_t_" + node_name.replace(" ", "_")
            for link in list(nt.links):
                if link.from_node == node:
                    nt.links.new(attr.outputs["Fac"], link.to_socket)
            for o in bpy.data.objects:
                if o.type == "MESH" and m.name in [x.name for x in o.data.materials if x]:
                    o[attr.attribute_name] = 0.0
                    d = o.driver_add(f'["{attr.attribute_name}"]').driver
                    d.type = "SCRIPTED"
                    for name, typ, idt, idv, path in vars_:
                        nv = d.variables.new()
                        nv.name, nv.type = name, typ
                        nv.targets[0].id_type = idt
                        nv.targets[0].id = idv
                        nv.targets[0].data_path = path
                    d.expression = expr
    bpy.context.view_layer.update()
    out["object_property_driver_ms"] = frame_cost(sc)
    s.sea_moving = False
    world.apply(sc, s)
    out["still_sea_ms"] = frame_cost(sc)
    print(out)
    common.save("methods_driver", dict(model="stress model (invented topside), Draft, Simple sea, Rough", **out))


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "driver":
        driver(sys.argv[2])
    else:
        {"gn": gn, "bake": bake, "ocean": ocean}[what]()
