"""0430: does a real click in the 3D view count as a selection only (``web3d._SELECTS``), not a change (``_CHANGES``)?
Real Blender with a window, the app registered from this checkout, the small demo open; clicks a part, an empty spot and
a second part, and prints what the depsgraph handler saw and both counters.

    xvfb-run -a -s "-screen 0 1600x1000x24" ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 1600 1000 \
        --enable-event-simulate --python tasks/0430/p1_real_click.py -- <demo folder>
"""
import glob
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
folder = sys.argv[sys.argv.index("--") + 1]
blend = sorted(glob.glob(os.path.join(folder, "**", "*.blend"), recursive=True), key=os.path.getsize)[-1]
import fresing_render  # noqa: E402
fresing_render.register()
from fresing_render.blender import build, web3d  # noqa: E402
from bpy_extras import view3d_utils  # noqa: E402

LOG = []


def seen(scene, dg):
    LOG.append([(type(u.id).__name__, u.is_updated_transform, u.is_updated_geometry, u.is_updated_shading)
                for u in dg.updates])


STEPS = []


def ui():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def click_at(x, y):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)


def part_pixel(ob):
    win, area, region = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, ob.matrix_world.translation)
    return (int(region.x + co.x), int(region.y + co.y)) if co is not None else None


def run():
    sc = bpy.context.scene
    win, area, region = ui()
    for ob in sc.objects:                     # the sea and the quay cover the parts: show the parts only
        if ob.get(build.PROP_KIND) != "part" and ob.visible_get():
            ob.hide_set(True)
    with bpy.context.temp_override(window=win, area=area, region=region):
        bpy.ops.view3d.view_all()
    yield 0.5
    dg = bpy.context.evaluated_depsgraph_get()
    spots, hit = [], set()
    for i in range(10, 95, 12):
        for j in range(10, 95, 12):
            px, py = region.width * i / 100, region.height * j / 100
            o = view3d_utils.region_2d_to_origin_3d(region, region.data, (px, py))
            d = view3d_utils.region_2d_to_vector_3d(region, region.data, (px, py))
            ok, _loc, _n, _i, ob, _m = sc.ray_cast(dg, o, d)
            if ok and ob.get(build.PROP_KIND) == "part" and ob.name not in hit:
                hit.add(ob.name)
                spots.append((int(region.x + px), int(region.y + py)))
                if len(spots) >= 4:
                    break
        if len(spots) >= 4:
            break
    print(f"[click] {len(spots)} parts under a grid of pixels; region {region.width} x {region.height}; "
          f"{sum(1 for o in sc.objects if o.visible_get())} shown; view {region.data.view_perspective} "
          f"{tuple(round(v, 1) for v in region.data.view_location)} dist {region.data.view_distance:.1f}", flush=True)
    if not spots:
        px, py = region.width / 2, region.height / 2
        o = view3d_utils.region_2d_to_origin_3d(region, region.data, (px, py))
        d = view3d_utils.region_2d_to_vector_3d(region, region.data, (px, py))
        print("[click] middle ray", tuple(o), tuple(d), sc.ray_cast(dg, o, d)[:1], sc.ray_cast(dg, o, d)[4], flush=True)
        spots = [(int(region.x + px), int(region.y + py))]
    if len(spots) < 3:                        # the park is km wide: a ray may miss, a click still picks the nearest
        mx, my = region.x + region.width // 2, region.y + region.height // 2
        spots = [(mx, my), (mx + 40, my + 25), (mx - 60, my - 20)]
    spots = spots[:4] + [spots[0], (region.x + 3, region.y + 3), spots[1]]
    yield 3.0                                 # let the first redraws after the load settle
    for x, y in spots:
        LOG.clear()
        c, s = web3d._CHANGES[0], web3d._SELECTS[0]
        sel0 = {o.name for o in bpy.context.selected_objects}
        click_at(x, y)
        yield 1.5
        sel1 = {o.name for o in bpy.context.selected_objects}
        print(f"[click] at {x},{y}: selection changed {sel0 != sel1} ({len(sel1)} selected); "
              f"changes +{web3d._CHANGES[0] - c}, selects +{web3d._SELECTS[0] - s}; updates {[sorted(set(u)) for u in LOG]}", flush=True)
    bpy.ops.wm.quit_blender()


def start():
    bpy.ops.wm.open_mainfile(filepath=blend)
    bpy.app.timers.register(later, first_interval=2.0)


GEN = []


def later():
    if not GEN:
        bpy.app.handlers.depsgraph_update_post.append(seen)
        GEN.append(run())
    try:
        return next(GEN[0])
    except StopIteration:
        return None


bpy.app.timers.register(start, first_interval=1.0)
