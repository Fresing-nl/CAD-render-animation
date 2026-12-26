"""Task 0678: build test-tour projects that hold the features since 0.2.389, export each one's 3D page, and list what
of the shown scene did not reach the page (by kind of object).

    ~/venv/bin/python tasks/0678/export_sets.py <out folder> [set ...]     (sets: tour set ids, or "multi", "screens")

Writes <out>/<set>/page.html (+ .glb) and <out>/<set>/report.json. Blender as a Python module, no graphics card.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import bpy  # noqa: E402  (bpy first: it brings addon_utils)
import addon_utils  # noqa: E402

import fresing_render
from fresing_render.blender import build, tour, web3d
from fresing_render.core import web3d_env as env

OUT = os.path.abspath(sys.argv[1])
WANT = sys.argv[2:] or ["crane", "maker", "maker_doors", "workshop_crane", "lifting_wrap", "operator", "outdoor",
                        "fine_sea", "vessel", "sequence", "lifting", "multi"]


def category(ob) -> str:
    """What the object is, in the words of the feature that made it."""
    k = ob.get(build.PROP_KIND)
    for key, word in (("fr_ws_part", "workshop"), ("fr_screen", "screen"), ("fr_sling", "sling"),
                      ("fr_trail", "trail"), ("fr_gear", "gear"), ("fr_lift", "lifting")):
        if any(p.startswith(key) for p in ob.keys()):
            return word
    cols = ",".join(c.name for c in ob.users_collection)
    if k:
        return f"kind={k}"
    return f"untagged [{cols[:40]}]"


def scene_objects(scene) -> list:
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for ob in scene.objects:
        if ob.type not in {"MESH", "CURVE", "CURVES", "POINTCLOUD", "VOLUME", "FONT", "GREASEPENCIL"}:
            continue
        try:
            if not ob.visible_get():
                continue
        except RuntimeError:
            continue
        tri = 0
        try:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            if me is not None:
                me.calc_loop_triangles()
                tri = len(me.loop_triangles)
            ev.to_mesh_clear()
        except Exception:
            tri = -1
        if tri == 0 and ob.type != "POINTCLOUD":
            continue
        mods = [m.type for m in getattr(ob, "modifiers", [])]
        out.append({"name": ob.name, "page_name": str(ob.get(build.PROP_NAME) or ob.name), "type": ob.type,
                    "cat": category(ob), "tri": tri, "mods": mods, "keys": [k for k in ob.keys() if k.startswith("fr")][:8]})
    return out


def multi_scene(work):
    from fresing_render.pccheck.lines import lifting as L

    class Ctx:
        pass
    c = Ctx()
    c.work = work
    scene, ld, it, _t = L._tandem_beam(c)
    return scene


def screens_scene():
    from fresing_render.blender import screens, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    tour._fresh  # noqa
    return None


def study_patch():
    """STUDY ONLY (never in the app): a material without a Principled BSDF makes ``web3d.Look`` return before it sets
    ``file_image`` / ``finish`` / ``extra``, and the export stops with AttributeError (finding F1). Give them their
    defaults so the rest of the page can be measured."""
    orig = web3d.Look.__init__

    def init(self, mat, decal=False):
        orig(self, mat, decal)
        for k, v in (("file_image", None), ("finish", ""), ("extra", {"coat": 0.0, "coat_rough": 0.03,
                     "transmission": 0.0, "ior": 1.5, "emission_strength": 0.0, "emission": (0, 0, 0)})):
            if not hasattr(self, k):
                setattr(self, k, v)
    web3d.Look.__init__ = init


def main():
    if os.environ.get("FR0678_PATCH"):
        study_patch()
    project = bool(os.environ.get("FR0678_PROJECT"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    folder = os.path.join(OUT, "_tour")
    for sid in WANT:
        d = os.path.join(OUT, sid + ("_project" if project else ""))
        os.makedirs(d, exist_ok=True)
        rep = {"set": sid}
        t0 = time.time()
        try:
            if sid == "multi":
                scene = multi_scene(d)
            else:
                res = tour.build_all(folder, "9.9.9", only=(sid,))
                if res["errors"]:
                    raise RuntimeError(res["errors"])
                tour.open_set(folder, "9.9.9", sid)
                scene = bpy.context.scene
            rep["build_s"] = round(time.time() - t0, 1)
            # the animation built (the page plays the built keys)
            from fresing_render.blender import animation
            anims = list(scene.fresing.animations)
            if anims and not animation.has_keys(scene):
                try:
                    animation.bake(scene, anims[0])
                except Exception as exc:          # noqa: BLE001
                    rep["bake_error"] = str(exc)
            rep["animations"] = [a.name for a in anims]
            rep["lead_motions"] = [m.name for m in scene.fresing.lead_motions]
            rep["scene"] = scene_objects(scene)
            t1 = time.time()
            sur = None
            if project:                       # the fold "As in the project" with its ticks from the project
                from fresing_render.blender import web3d_env
                scene.fresing.web3d.env_mode = "PROJECT"
                sur = web3d_env.choice(scene)
                rep["surroundings"] = sur
            out = web3d.export(scene, os.path.join(d, "page.glb"), size=int(os.environ.get("FR0678_SIZE", "256")),
                               hide_names=False, animation=True, lead_motions=True, page=True, surroundings=sur)
            rep["export_s"] = round(time.time() - t1, 1)
            rep["result"] = {k: v for k, v in out.items() if isinstance(v, (int, float, str, bool))}
            html = open(out["html"], encoding="utf-8").read()
            st = env.page_settings(html)
            rep["settings_keys"] = sorted(st.keys())
            rep["units"] = st.get("units")
            rep["lead"] = None if not st.get("lead") else {k: (len(v) if isinstance(v, list) else v)
                                                           for k, v in st["lead"].items() if k != "c"}
            gl = json.loads(_glb_json(env.page_glb(html)))
            rep["page_nodes"] = sorted({n.get("name", "") for n in gl.get("nodes", [])})
            rep["page_animations"] = len(gl.get("animations", []))
            on = set(rep["page_nodes"])
            rep["missing"] = [o for o in rep["scene"] if o["page_name"] not in on]
        except Exception as exc:                 # noqa: BLE001
            import traceback
            rep["error"] = f"{type(exc).__name__}: {exc}"
            rep["trace"] = traceback.format_exc()[-3000:]
        with open(os.path.join(d, "report.json"), "w") as fh:
            json.dump(rep, fh, indent=1, default=str)
        miss = rep.get("missing", [])
        cats = {}
        for o in miss:
            cats.setdefault(o["cat"], [0, 0])
            cats[o["cat"]][0] += 1
            cats[o["cat"]][1] += max(o["tri"], 0)
        print(f"== {sid}: build {rep.get('build_s')} s, export {rep.get('export_s')} s, "
              f"page {rep.get('result', {}).get('page_bytes')} B, missing {len(miss)} {cats} {rep.get('error', '')}",
              flush=True)


def _glb_json(glb: bytes) -> str:
    import struct
    n = struct.unpack_from("<I", glb, 12)[0]
    return glb[20:20 + n].decode("utf-8")


main()
