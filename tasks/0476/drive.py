"""Study 0476: the real app with a window – each look of ``proto_show.py`` on chosen parts: times and pictures.

    BLENDER_USER_RESOURCES=~/fr_user xvfb-run -a -s "-screen 0 2560x1440x24" blender <project.blend> -p 0 0 2560 1440 \
        --app-template fresing_render --enable-event-simulate --python tasks/0476/drive.py -- <out dir> <mode> [opts]

mode ``measure``: for the cases small (1 part), middle (the paint group nearest 500 parts) and huge (the largest paint
group) – each look: show (hold + batch), the first draw, 5 redraws of the 3D view (``wm.redraw_timer``), memory (RSS)
– and the same redraws with nothing shown. Also what getting a group's parts costs today (``logic.parts_in_group``,
a pass over every part) against an index made once. Writes ``<out>/measure_<parts>.json``.

mode ``pictures``: a picture of the whole window per case x look (``import -window root``) and a 100 % crop round
the parts. opts: ``case=<group name>`` (repeatable), ``joint=<name>``, ``looks=a,b``, ``clip=<look>`` (frames of the
pulse for a clip), ``crop=WxH``, ``panel=<FRESING_PT_x>`` (open that panel in the side panel), ``hide_side``.
"""
import importlib.util
import json
import os
import subprocess
import sys
import time
import traceback

os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")

import bpy  # noqa: E402
from bpy_extras import view3d_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(argv[0])
MODE = argv[1]
OPTS: dict = {}
for a in argv[2:]:
    k, _, v = a.partition("=")
    OPTS.setdefault(k, []).append(v)
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, f"drive_{MODE}.log"), "a")
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("proto_show", os.path.join(HERE, "proto_show.py"))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[0476]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def pkg():
    import addon_utils
    return next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


def ui():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def rss_mb() -> float:
    with open("/proc/self/statm") as f:
        return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1e6


def redraw(n=1) -> float:
    with override():
        t0 = time.perf_counter()
        bpy.ops.wm.redraw_timer(type="DRAW", iterations=n)
        return (time.perf_counter() - t0) / n


# ---------------------------------------------------------------------------------------------------------------------
# the cases
# ---------------------------------------------------------------------------------------------------------------------

def group_index(scene):
    """group -> parts, made in one pass (what a build task would keep per file state)."""
    build = mod("blender.build")
    out: dict = {}
    for ob in build.iter_parts(scene):
        g = ob.get(build.PROP_GROUP)
        if g:
            out.setdefault(g, []).append(ob)
    return out


def cases(scene):
    logic = mod("blender.logic")
    t0 = time.perf_counter()
    idx = group_index(scene)
    t_idx = time.perf_counter() - t0
    sizes = sorted(((len(v), k) for k, v in idx.items()), reverse=True)
    log("groups:", sizes[:20])
    huge = sizes[0][1]
    middle = min(sizes, key=lambda s: abs(s[0] - 500))[1]
    t0 = time.perf_counter()
    today = logic.parts_in_group(scene, huge)
    t_today = time.perf_counter() - t0
    t0 = time.perf_counter()
    logic.parts_in_group(scene, middle)
    t_today_mid = time.perf_counter() - t0
    R["group_parts"] = {"index_once_s": round(t_idx, 3), "parts_in_group_huge_s": round(t_today, 3),
                        "parts_in_group_middle_s": round(t_today_mid, 3), "huge_today_n": len(today),
                        "groups": len(idx)}
    small = [idx[middle][0]]
    out = [("small", f"{small[0].get('fr_name', small[0].name)}", small),
           ("middle", middle, idx[middle]),
           ("huge", huge, idx[huge])]
    if "sub" in OPTS:                                 # the biggest top-level subassembly as a Structure row would
        build = mod("blender.build")                  # give it (tree.row_objects: the object and all below it)
        t0 = time.perf_counter()
        t = logic.Tree(scene)
        roots = build.model_roots(scene)
        best = None
        for r in roots:
            for c in t.children(r):
                d = [o for o in t.descendants(c) if o.type == "MESH"]
                if best is None or len(d) > len(best[1]):
                    best = (c.get("fr_name", c.name), d)
        R["sub_parts_s"] = round(time.perf_counter() - t0, 3)
        out = [("sub", best[0], best[1])] if OPTS["sub"][0] == "only" else out + [("sub", best[0], best[1])]
    return out


# ---------------------------------------------------------------------------------------------------------------------
# steps
# ---------------------------------------------------------------------------------------------------------------------

CENTRE: dict = {}
R: dict = {"cases": {}, "notes": []}
STEPS: list = []


def step(fn):
    STEPS.append(fn)
    return fn


def run_steps():
    if not STEPS:
        log("done")
        LOG.close()
        bpy.ops.wm.quit_blender()
        return None
    fn = STEPS.pop(0)
    try:
        wait = fn()
    except Exception:  # noqa: BLE001
        log("STEP FAILED", fn.__name__, traceback.format_exc())
        wait = None
    return 0.3 if wait is None else wait


def setup():
    scene = bpy.context.scene
    mod("blender.workspaces").use_all(scene)
    prefs = bpy.context.preferences
    prefs.system.use_region_overlap = False
    win, area, region = ui()
    sp = area.spaces[0]
    sp.shading.type = "SOLID"
    if "hide_side" in OPTS:
        sp.show_region_ui = False
    for g in OPTS.get("green", []):                   # paint a group RAL 6018 yellow green: the look on green parts
        grp = scene.fresing.groups.get(g)
        if grp is not None:
            grp.color = "#57A639"
            mod("blender.logic").refresh_group_materials(scene)
    for p in OPTS.get("panel", []):
        mod("blender.panels").open_to(p)
    # hide=<subassembly>: the subassembly and everything below it hidden for the pictures (0465's ship: its cable-lay
    # spread must never be in a picture – CLAUDE.md section 6); rename_root=<name>: the model root's name in memory only
    # (the 2 Structure / 1 Import headers show it). Nothing is saved.
    for name in OPTS.get("hide", []):
        tops = [o for o in bpy.data.objects if o.name == name or o.name.startswith(name + ".")
                or o.name.startswith(name + " ")]
        n = 0
        for top in tops:                              # the app's own Hide (keeps its "fr_hidden" flag: a plain
            mod("blender.logic").set_hidden(top, True)  # hide_set came back at the next case – seen in a picture)
            n += 1 + len(top.children_recursive)
        log("hidden", name, len(tops), "tops", n, "objects")
    for name in OPTS.get("rename_root", []):
        for r in mod("blender.build").model_roots(scene):
            r.name = name
    with override():
        parts = [o for o in mod("blender.build").iter_parts(scene) if o.visible_get()]
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in parts:
            o.select_set(True)
        bpy.ops.view3d.view_selected(use_all_regions=False)
        for o in parts:
            o.select_set(False)
        bpy.context.view_layer.objects.active = None
        if "zoom" in OPTS:
            region = ui()[2]
            region.data.view_distance *= float(OPTS["zoom"][0])
        if "view" in OPTS:
            v = OPTS["view"][0]
            bpy.ops.view3d.view_axis(type=v.upper()) if v.upper() in ("FRONT", "RIGHT", "TOP") else None
    return 1.0


def measure_plan():
    scene = bpy.context.scene
    cs = cases(scene)
    nparts = sum(1 for _ in mod("blender.build").iter_parts(scene))
    R["parts"] = nparts
    R["objects"] = len(bpy.data.objects)
    looks = OPTS.get("looks", [",".join(P.LOOKS)])[0].split(",")

    def base():
        redraw(1)
        R["baseline_redraw_s"] = round(redraw(3), 4)
        R["rss_base_mb"] = round(rss_mb())
        log("baseline", R["baseline_redraw_s"], R["rss_base_mb"])
    STEPS.append(base)
    for cid, label, obs in cs:
        for look in looks:
            def one(cid=cid, label=label, obs=obs, look=look):
                P.clear()
                bpy.context.view_layer.objects.active = None
                for o in bpy.context.selected_objects:
                    o.select_set(False)
                redraw(1)
                t_base = redraw(3)
                m0 = rss_mb()
                st = P.show(obs, look=look, label=label, pulse=False)
                t_first = redraw(1)
                t_red = redraw(3)
                m1 = rss_mb()
                rec = {"parts": len(obs), "label": label, "show_s": round(st["show_s"], 4),
                       "make_s": round(st["make_s"], 4), "first_redraw_s": round(t_first, 4), "base_redraw_s": round(t_base, 4),
                       "redraw_s": round(t_red, 4), "handler_s": round(P.STATS["draw_s"] / max(1, P.STATS["redraws"]), 4),
                       "rss_mb": round(m1 - m0), "tris": P.S["tris"], "lines": P.S.get("lines", 0), "fallback": P.STATS.get("fallback", "")}
                P.clear()
                rec["clear_s"] = round(redraw(1), 4)
                R["cases"].setdefault(cid, {})[look] = rec
                log(cid, look, rec)
            STEPS.append(one)

    def drag():
        # a held part moves (the batch is made again at the next draw): one move of the middle group's first part
        obs = cs[1][2]
        P.show(obs, look="tint", label="x", pulse=False)
        redraw(1)
        t0 = time.perf_counter()
        obs[0].location.x += 0.001
        bpy.context.view_layer.update()
        t = redraw(1)
        R["moved_part_redraw_s"] = round(time.perf_counter() - t0, 4)
        R["moved_part_redraw_only_s"] = round(t, 4)
        obs[0].location.x -= 0.001
        P.clear()
    STEPS.append(drag)

    def write():
        path = os.path.join(OUT, f"measure_{R['parts']}.json")
        with open(path, "w") as f:
            json.dump(R, f, indent=1)
        log("wrote", path)
    STEPS.append(write)


# ---------------------------------------------------------------------------------------------------------------------
# pictures
# ---------------------------------------------------------------------------------------------------------------------

def grab(name, crop_at=None):
    win, area, region = ui()
    with override():                                  # the screen must show THIS state: on the 100k ship one redraw
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)   # takes 3-4 s, longer than a step's wait
    full = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", full], check=False)
    if crop_at is not None:
        cw, ch = (int(v) for v in OPTS.get("crop", ["1100x620"])[0].split("x"))
        H = win.height
        x = int(region.x + crop_at[0] - cw / 2)
        y = int(H - (region.y + crop_at[1]) - ch / 2)
        x = max(region.x, min(x, region.x + region.width - cw))
        y = max(H - region.y - region.height, min(y, H - region.y - ch))
        subprocess.run(["convert", full, "-crop", f"{cw}x{ch}+{x}+{y}", "+repage",
                        os.path.join(OUT, name + "_crop.png")], check=False)
    subprocess.run(["convert", full, "-quality", "88", os.path.join(OUT, name + ".jpg")], check=False)
    os.remove(full)


def screen_centre(obs):
    win, area, region = ui()
    pts = []
    for o in obs[:400]:
        if not o.visible_get():
            continue
        co = view3d_utils.location_3d_to_region_2d(region, region.data, o.matrix_world.translation)
        if co is not None and 0 <= co.x < region.width and 0 <= co.y < region.height:
            pts.append(co)
    if not pts:
        return (region.width / 2, region.height / 2)
    pts.sort(key=lambda c: c.x)
    mx = pts[len(pts) // 2].x
    pts.sort(key=lambda c: c.y)
    my = pts[len(pts) // 2].y
    return (mx, my)


def pictures_plan():
    scene = bpy.context.scene
    s = scene.fresing
    looks = OPTS.get("looks", [",".join(P.LOOKS)])[0].split(",")
    targets = []
    idx = group_index(scene)
    for g in OPTS.get("case", []):
        if g in idx:
            targets.append((g, g, idx[g]))
            gi = next((i for i, x in enumerate(s.groups) if x.name == g), None)
        else:
            log("no group", g, sorted(idx))
    for jn in OPTS.get("joint", []):
        js = mod("blender.joint_show")
        j = s.joints.get(jn)
        if j is not None:
            main, riders = js.joint_parts(scene, j)
            targets.append((jn, jn, main))
    for tag, label, obs in targets:
        def none(tag=tag, label=label, obs=obs):
            P.clear()
            gi = next((i for i, x in enumerate(s.groups) if x.name == label), None)
            if gi is not None:
                s.groups_index = gi
            return 0.8
        STEPS.append(none)

        def g0(tag=tag, obs=obs):
            CENTRE[tag] = screen_centre(obs)
            grab(f"{slug(tag)}__none", CENTRE[tag])
        STEPS.append(g0)
        for look in looks:
            def sh(look=look, label=label, obs=obs):
                P.show(obs, look=look, label=label, pulse=False)
                return 1.0
            STEPS.append(sh)

            def g(look=look, tag=tag, obs=obs):
                grab(f"{slug(tag)}__{look}", CENTRE[tag])
            STEPS.append(g)
        for look in OPTS.get("clip", []):
            clip_steps(tag, label, obs, look)
    STEPS.append(lambda: P.clear())


def clip_steps(tag, label, obs, look, frames=50, fps=25):
    """The pulse as a clip: the look's clock set per frame (software drawing is too slow for real time)."""
    folder = os.path.join(OUT, f"clip_{slug(tag)}_{look}")
    os.makedirs(folder, exist_ok=True)
    centre = {}

    def start():
        P.show(obs, look=look, label=label, pulse=True)
        centre["c"] = CENTRE.get(tag) or screen_centre(obs)
    STEPS.append(start)
    for i in range(frames):
        def fr(i=i):
            P.S["t0"] = time.perf_counter() - i / fps
            P.S["timer"] = True                     # no timer: the frames set the clock
            for w in bpy.context.window_manager.windows:
                for a in w.screen.areas:
                    a.tag_redraw()
            return 0.25
        STEPS.append(fr)

        def gr(i=i):
            grab(os.path.join(os.path.basename(folder), f"f{i:03d}"), centre["c"])
        STEPS.append(gr)

    def enc():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i",
                        os.path.join(folder, "f%03d_crop.png"), "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        os.path.join(OUT, f"{slug(tag)}__{look}_pulse.mp4")], check=False)
        P.clear()
    STEPS.append(enc)


def slug(t):
    return "".join(c if c.isalnum() else "_" for c in t).strip("_").lower()[:40]


def start():
    STEPS.append(setup)
    if MODE == "measure":
        STEPS.append(measure_plan)
    else:
        STEPS.append(pictures_plan)
    bpy.app.timers.register(run_steps, first_interval=3.0)


start()
