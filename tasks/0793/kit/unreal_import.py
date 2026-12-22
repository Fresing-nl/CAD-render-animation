"""Study 0793: runs inside Unreal Engine's editor (Python), started by kit_run.py. Reads one test model and saves it as a
map: every mesh once (``meshes.glb``, Unreal's own glTF reader), every part an actor at its place, joints as empty movable
actors the parts hang on, the sun, the sky picture, one camera. Writes a result file after every step, so a stop shows
where it stopped. Our own data only (JSON + glTF); nothing of the app runs here.

Places: Fresing x, y, z in metres = Unreal x, -y, z in centimetres.
"""
import json
import math
import os
import time
import traceback

import unreal

JOB = json.load(open(os.environ["FR0793_JOB"], encoding="utf-8"))
MODEL, FOLDER, OUT = JOB["model"], JOB["folder"], JOB["out"]
BASE = "/Game/Fr/" + MODEL
R = {"program": "Unreal Engine", "version": unreal.SystemLibrary.get_engine_version(), "model": MODEL, "steps": {},
     "notes": [], "done": False}


def save():
    with open(OUT + ".part", "w", encoding="utf-8") as fh:
        json.dump(R, fh, indent=1, default=str)
    os.replace(OUT + ".part", OUT)


def step(name, must=True):
    def deco(fn):
        def run(*a):
            t = time.time()
            R["now"] = name
            save()
            try:
                return fn(*a)
            except Exception as exc:  # noqa: BLE001
                R["notes"].append("%s: %s" % (name, exc))
                R.setdefault("trace", []).append(traceback.format_exc()[-900:])
                if must:
                    R["error"] = "%s: %s" % (name, exc)
                    raise
            finally:
                R["steps"][name] = round(time.time() - t, 1)
                save()
        return run
    return deco


def prop(ob, name, value):
    """Sets a setting; a name this version does not know is noted, not fatal."""
    try:
        ob.set_editor_property(name, value)
        return True
    except Exception as exc:  # noqa: BLE001
        R["notes"].append("setting %s: %s" % (name, str(exc)[:120]))
        return False


def apart():
    """Import settings that keep every mesh apart (5.9 renamed the old switch), for a second try."""
    p = unreal.InterchangeGenericAssetsPipeline()
    m = p.get_editor_property("mesh_pipeline")
    if hasattr(unreal, "InterchangeCombineStaticMeshesBehavior"):
        E = unreal.InterchangeCombineStaticMeshesBehavior
        never = next((getattr(E, n) for n in dir(E) if n.isupper() and ("NOT" in n or "NEVER" in n or "NONE" in n)), None)
        if never is not None:
            prop(m, "combine_static_meshes_behavior", never)
    else:
        prop(m, "combine_static_meshes", False)
    o = unreal.InterchangePipelineStackOverride()
    o.add_pipeline(p)
    return o


def bring_in(path, where, options=None):
    t = unreal.AssetImportTask()
    if options is not None:
        t.options = options
    t.filename, t.destination_path = path, where
    t.automated = t.replace_existing = True
    t.save = False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    return [unreal.load_asset(a.split(".")[0]) for a in unreal.EditorAssetLibrary.list_assets(where, True, False)]


@step("read meshes")
def meshes(info):
    want = [m["name"] for m in info["meshes"]] + ["ground"]
    for again in (False, True):
        got = {}
        where = BASE + ("/Meshes2" if again else "/Meshes")
        for a in bring_in(os.path.join(FOLDER, "meshes.glb"), where, apart() if again else None):
            if isinstance(a, unreal.StaticMesh):
                got[a.get_name().replace("SM_", "")] = a
        lost = [n for n in want if n not in got]
        if len(lost) <= len(want) / 2:
            break
        R["notes"].append("reading the meshes gave %d of %d, first: %s" % (len(got), len(want), sorted(got)[:3]))
    R["meshes"] = len(got)
    R["meshes_missing"] = len(lost)
    if lost:
        R["notes"].append("missing meshes, first: %s; names found, first: %s" % (lost[:3], sorted(got)[:3]))
    if len(lost) > len(want) / 2:
        raise RuntimeError("the reader gave %d of %d meshes" % (len(got), len(want)))
    worst = 0.0                                        # is Unreal's x, y, z the one we expect? glTF (x, y, z) -> (x, z, y)
    for m in info["meshes"][:200]:
        if m["name"] in got:
            b = got[m["name"]].get_bounding_box()
            lo, hi = m["lo"], m["hi"]
            for a, c in ((b.min, (lo[0], lo[2], lo[1])), (b.max, (hi[0], hi[2], hi[1]))):
                worst = max(worst, abs(a.x - 100 * c[0]), abs(a.y - 100 * c[1]), abs(a.z - 100 * c[2]))
    R["mesh_size_error_mm"] = round(worst * 10, 3)
    return got


@step("Nanite", must=False)
def nanite(got):
    """Unreal's own way of drawing many triangles; on for every mesh of 300 triangles and more."""
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    n = 0
    for name, a in got.items():
        s = a.get_editor_property("nanite_settings")
        want = a.get_num_triangles(0) >= 300
        if s.enabled != want:
            s.enabled = want
            sub.set_nanite_settings(a, s, True)
        n += want
    R["nanite_meshes"] = n


def place(row):
    """(location cm, rotation, scale) in Unreal of a Fresing 3 x 4 matrix (F W F, F = diag(1, -1, 1))."""
    a = row
    c = [[a[0], -a[4], a[8]], [-a[1], a[5], -a[9]], [a[2], -a[6], a[10]]]        # images of Unreal's x, y, z
    s = [math.sqrt(sum(v * v for v in x)) or 1.0 for x in c]
    det = (c[0][0] * (c[1][1] * c[2][2] - c[1][2] * c[2][1]) - c[0][1] * (c[1][0] * c[2][2] - c[1][2] * c[2][0])
           + c[0][2] * (c[1][0] * c[2][1] - c[1][1] * c[2][0]))
    if det < 0:
        s[0] = -s[0]
    v = [unreal.Vector(*[x / s[k] for x in c[k]]) for k in range(3)]
    return (unreal.Vector(100 * a[3], -100 * a[7], 100 * a[11]), unreal.MathLibrary.make_rotation_from_axes(*v),
            unreal.Vector(*s))


@step("place parts")
def parts(info, got):
    act = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    rel, world = unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_WORLD
    joints = {}
    for k, j in enumerate(info["joints"]):
        o = j["origin"]
        e = act.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(100 * o[0], -100 * o[1], 100 * o[2]))
        e.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        e.set_editor_property("tags", [unreal.Name("J%d" % k)])
        joints[j["id"]] = e
    for j in info["joints"]:
        if j["rides_on"]:
            joints[j["id"]].attach_to_actor(joints[j["rides_on"]], unreal.Name(""), world, world, world, False)
    n = 0
    t = time.time()
    with unreal.ScopedSlowTask(len(info["rows"]), "Placing the parts of " + MODEL) as task:
        for k, r in enumerate(info["rows"]):
            if k % 500 == 0:
                task.enter_progress_frame(500, "%d parts" % k)
            mesh = got.get(info["meshes"][r["mesh"]]["name"])
            if mesh is None:
                continue
            loc, rot, scale = place(r["m"])
            a = act.spawn_actor_from_class(unreal.StaticMeshActor, loc, rot)
            c = a.static_mesh_component
            if r["joint"]:
                c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_static_mesh(mesh)
            if any(abs(v - 1) > 1e-5 for v in (scale.x, scale.y, scale.z)):
                a.set_actor_scale3d(scale)
            a.set_editor_property("tags", [unreal.Name("P%d" % k)])
            if r["joint"]:
                a.attach_to_actor(joints[r["joint"]], unreal.Name(""), world, world, world, False)
            n += 1
    if got.get("ground"):
        g = info["ground"]
        a = act.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(100 * g[0], -100 * g[1], 100 * g[2]))
        a.static_mesh_component.set_static_mesh(got["ground"])
    R["parts"] = n
    R["ms_per_part"] = round((time.time() - t) * 1000 / max(n, 1), 2)


@step("light")
def light(info):
    act = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    L = info["light"]
    e = L["sun_irradiance"]
    top = max(e)
    d = L["sun_from"]
    sun = act.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 0),
                                     unreal.MathLibrary.make_rot_from_x(unreal.Vector(-d[0], d[1], -d[2])))
    c = sun.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    prop(c, "intensity", top)
    lin = unreal.LinearColor(e[0] / top, e[1] / top, e[2] / top, 1)
    try:
        c.set_light_color(lin, True)                   # linear colour -> the light's stored (screen) colour
    except TypeError:
        c.set_light_color(lin)
    prop(c, "light_source_angle", 0.545)
    v = act.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    prop(v, "unbound", True)
    s = v.get_editor_property("settings")
    for k, x in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL),
                 ("auto_exposure_apply_physical_camera_exposure", False), ("auto_exposure_bias", L["exposure_ev"]),
                 ("motion_blur_amount", 0.0), ("vignette_intensity", 0.0), ("bloom_intensity", 0.0)):
        prop(s, "override_" + k, True)
        prop(s, k, x)
    v.set_editor_property("settings", s)
    cube = next((a for a in bring_in(os.path.join(FOLDER, L["sky"]), BASE + "/Sky")
                 if isinstance(a, unreal.TextureCube)), None)
    sky = act.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 0))
    c = sky.get_component_by_class(unreal.SkyLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    prop(c, "lower_hemisphere_is_black", False)
    prop(c, "intensity", 1.0)
    if cube is None:
        R["notes"].append("the sky picture did not come in as a cube")
        return
    prop(c, "source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
    prop(c, "cubemap", cube)
    backdrop(act, cube, info)


@step("sky behind the model", must=False)
def backdrop(act, cube, info):
    """A big ball that shows the sky picture without being lit."""
    E = unreal.MaterialEditingLibrary
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Sky", BASE + "/Sky", unreal.Material,
                                                                unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    prop(m, "is_sky", True)
    tex = E.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameterCube, -400, 0)
    tex.set_editor_property("texture", cube)
    cam = E.create_material_expression(m, unreal.MaterialExpressionCameraVectorWS, -900, 0)
    neg = E.create_material_expression(m, unreal.MaterialExpressionMultiply, -650, 0)
    neg.set_editor_property("const_b", -1.0)
    E.connect_material_expressions(cam, "", neg, "A")
    R["sky_link"] = [E.connect_material_expressions(neg, "", tex, n) for n in ("Coordinates", "UVs")]
    E.connect_material_property(tex, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    E.recompile_material(m)
    ball = act.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    ball.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Sphere"))
    ball.static_mesh_component.set_material(0, m)
    ball.static_mesh_component.set_editor_property("cast_shadow", False)
    far = info["camera"]["far"]
    ball.set_actor_scale3d(unreal.Vector(far, far, far))        # the ball is 1 m across


@step("camera")
def camera(info):
    act = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    c = info["camera"]
    e, t = [unreal.Vector(100 * v[0], -100 * v[1], 100 * v[2]) for v in (c["eye"], c["target"])]
    a = act.spawn_actor_from_class(unreal.CameraActor, e, unreal.MathLibrary.find_look_at_rotation(e, t))
    a.set_editor_property("tags", [unreal.Name("CAM")])
    a.camera_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    a.camera_component.set_editor_property("field_of_view", c["fov_x_deg"])
    a.camera_component.set_editor_property("constrain_aspect_ratio", False)


@step("Unreal reads the STEP itself", must=False)
def datasmith(path):
    """Unreal's own STEP reader (Datasmith), once, beside our export: what it gives and how long it takes."""
    if not hasattr(unreal, "DatasmithSceneElement"):
        R["step"] = "this Unreal has no Datasmith STEP reader switched on"
        return
    t = time.time()
    sc = unreal.DatasmithSceneElement.construct_datasmith_scene_from_file(path)
    if sc is None:
        R["step"] = "Datasmith did not open the STEP file"
        return
    res = sc.import_scene("/Game/Fr/step")
    sc.destroy_scene()
    R["step"] = {"ok": bool(res.import_succeed), "s": round(time.time() - t, 1), "actors": len(res.imported_actors),
                 "names": [a.get_actor_label() for a in res.imported_actors][:12]}


def main():
    with open(os.path.join(FOLDER, "model.json"), encoding="utf-8") as fh:
        info = json.load(fh)
    lev = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_directory_exist(BASE):
        unreal.EditorAssetLibrary.delete_directory(BASE)
    if not lev.new_level(BASE + "/Map"):
        raise RuntimeError("no new map")
    got = meshes(info)
    nanite(got)
    parts(info, got)
    light(info)
    camera(info)
    R["now"] = "saving"
    save()
    t = time.time()
    unreal.EditorAssetLibrary.save_directory(BASE, False, True)
    if not lev.save_current_level():
        raise RuntimeError("the map was not saved")
    R["steps"]["save"] = round(time.time() - t, 1)
    if JOB.get("step"):
        lev.new_level("/Game/Fr/step/Map")
        datasmith(JOB["step"])


try:
    main()
    R["done"] = True
except Exception as exc:  # noqa: BLE001
    R.setdefault("error", str(exc))
    R.setdefault("trace", []).append(traceback.format_exc()[-900:])
save()
unreal.SystemLibrary.quit_editor()
