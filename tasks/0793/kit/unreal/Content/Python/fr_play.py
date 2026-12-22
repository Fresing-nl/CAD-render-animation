"""Study 0793: in Unreal's editor, its picture filling the window. Python, called once per picture. (Unreal's Python runs
only in the editor, not in a game window - Epic's own page, read 22 Dec 2026 - so the editor's view is what is measured;
a finished program would be a little faster.)

measure: waits until the shaders are made and the pictures come steadily, turns the camera round the model (300 pictures),
moves a joint (200), takes a still, then the same still with Unreal's path tracer; writes the result and closes.
import: runs the reading script (unreal_import.py) once the editor stands.
live: listens on this PC only (127.0.0.1) for joint values / hidden parts / other looks, puts them on the model and
answers each message once it is on the picture, so the sender knows the delay.
"""
import glob
import json
import math
import os
import shutil
import socket
import struct
import time
import traceback

import unreal

JOB = json.load(open(os.environ["FR0793_JOB"], encoding="utf-8"))
MODE = os.environ["FR0793_MODE"]
R = {"program": "Unreal Engine", "version": unreal.SystemLibrary.get_engine_version(), "model": JOB["model"],
     "notes": [], "done": False}
S = {"run": None, "handle": None, "t": time.perf_counter(), "world": None}


def save():
    with open(JOB["out"] + ".part", "w", encoding="utf-8") as fh:
        json.dump(R, fh, indent=1, default=str)
    os.replace(JOB["out"] + ".part", JOB["out"])


def cmd(text):
    unreal.SystemLibrary.execute_console_command(S["world"], text)


def numbers(ms):
    s = sorted(ms)
    mean = sum(s) / len(s)
    slow = s[int(len(s) * 0.9):]
    return {"n": len(s), "mean_ms": round(mean, 2), "median_ms": round(s[len(s) // 2], 2),
            "slowest10_ms": round(sum(slow) / len(slow), 2), "pictures_per_s": round(1000 / mean, 1)}


def tagged(tag):
    a = unreal.GameplayStatics.get_all_actors_with_tag(S["world"], unreal.Name(tag))
    return a[0] if a else None


class Model:
    def __init__(self):
        with open(os.path.join(JOB["folder"], "model.json"), encoding="utf-8") as fh:
            self.info = json.load(fh)
        self.cam = tagged("CAM")
        self.joints = {j["id"]: (j, tagged("J%d" % k)) for k, j in enumerate(self.info["joints"])}
        self.rest = {n: a.static_mesh_component.get_editor_property("relative_location").copy()
                     for n, (_j, a) in self.joints.items() if a}
        self.by_tag = None
        c = self.info["camera"]
        self.eye, self.target = [unreal.Vector(100 * v[0], -100 * v[1], 100 * v[2]) for v in (c["eye"], c["target"])]

    def turn_camera(self, deg):
        d = self.eye - self.target
        a = math.radians(deg)
        p = unreal.Vector(self.target.x + d.x * math.cos(a) - d.y * math.sin(a),
                          self.target.y + d.x * math.sin(a) + d.y * math.cos(a), self.eye.z)
        self.cam.set_actor_location_and_rotation(p, unreal.MathLibrary.find_look_at_rotation(p, self.target), False,
                                                 True)

    def set_joint(self, name, v):
        """The joint's empty actor from its place at 0. Fresing's axis (x, y, z) is Unreal's (x, -y, z); a right-hand turn
        in Fresing is a turn by -v about that axis in Unreal's left-handed world."""
        j, a = self.joints[name]
        if a is None:
            return
        ax = unreal.Vector(j["axis"][0], -j["axis"][1], j["axis"][2])
        p = self.rest[name]                            # (the empty actors have no turn of their own)
        if j["kind"] == "slide":
            a.set_actor_relative_location(
                unreal.Vector(p.x + 100 * v * ax.x, p.y + 100 * v * ax.y, p.z + 100 * v * ax.z), False, True)
        else:
            a.set_actor_relative_rotation(unreal.MathLibrary.rotator_from_axis_and_angle(ax, -math.degrees(v)), False,
                                          True)

    def part(self, k):
        if self.by_tag is None:
            self.by_tag = {}
            for a in unreal.GameplayStatics.get_all_actors_of_class(S["world"], unreal.StaticMeshActor):
                for t in a.get_editor_property("tags"):
                    self.by_tag[str(t)] = a
        return self.by_tag.get("P%d" % k)


def shots():
    d = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
    return {f: os.path.getmtime(f) for f in glob.glob(os.path.join(d, "Screenshots", "**", "*.png"), recursive=True)}


def note(what, fn, *a):
    """Calls something a version may not have; noted, not fatal."""
    try:
        return fn(*a)
    except Exception as exc:  # noqa: BLE001
        R["notes"].append("%s: %s" % (what, str(exc)[:200]))
        return None


def png_size(path):
    with open(path, "rb") as fh:
        return list(struct.unpack(">II", fh.read(24)[16:24]))


def wait_file(find, seconds):
    """A generator: waits for a picture file that no longer grows; gives its path or None."""
    t, last = time.perf_counter(), None
    while time.perf_counter() - t < seconds:
        yield
        f = find()
        if f:
            now = (f, os.path.getsize(f))
            if now[1] and now == last:
                return f
            last = now
            time.sleep(0.3)
    return None


def newer(old):
    new = [f for f, t in shots().items() if old.get(f) != t]
    return sorted(new)[-1] if new else None


def take(cam, name, pictures, seconds):
    """A picture of the job's size through the camera, after ``pictures`` pictures of that size."""
    os.makedirs(JOB["pics"], exist_ok=True)
    out = os.path.join(JOB["pics"], name)
    if os.path.isfile(out):
        os.remove(out)
    old = shots()
    cmd("r.HighResScreenshotDelay %d" % pictures)
    w, h = JOB["size"]
    note(name, unreal.AutomationLibrary.take_high_res_screenshot, w, h, out, cam)
    f = yield from wait_file(lambda: out if os.path.isfile(out) else newer(old), seconds)
    if f is None:
        R["notes"].append("no picture file for " + name)
    elif os.path.abspath(f) != os.path.abspath(out):
        shutil.copy(f, out)


def look_through(cam):
    """The editor's view: only the picture, through the study's camera, drawn all the time, at full speed."""
    lev = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    note("full speed", lambda: unreal.get_default_object(unreal.EditorPerformanceSettings).set_editor_property(
        "throttle_cpu_when_not_foreground", False))
    unreal.get_editor_subsystem(unreal.EditorActorSubsystem).set_selected_level_actors([])
    lev.pilot_level_actor(cam)
    lev.set_exact_camera_view(True)
    lev.editor_set_game_view(True)
    lev.editor_set_viewport_realtime(True)
    for c in ("r.VSync 0", "r.VSyncEditor 0", "t.MaxFPS 0", "r.ScreenPercentage 100", "DisableAllScreenMessages"):
        cmd(c)
    return lev


def measuring():
    R["world_s"] = round(time.perf_counter() - S["t"], 1)
    M = Model()
    lev = look_through(M.cam)
    R["now"] = "making shaders"
    save()
    yield
    t0, last = time.perf_counter(), []
    note("waiting for shaders", unreal.AutomationLibrary.finish_loading_before_screenshot)
    R["shaders_s"] = round(time.perf_counter() - t0, 1)
    # steady: 120 pictures in a row whose slowest is under 2.5 x their middle; at most 6 minutes
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 360:
        last = (last + [(yield)])[-120:]
        if time.perf_counter() - t0 > 20 and len(last) == 120 and max(last) < 2.5 * sorted(last)[60] + 4:
            break
    R["steady_after_s"] = round(time.perf_counter() - t0, 1)
    R["still"] = numbers(last)
    R["now"] = "measuring"
    save()
    old = shots()
    cmd("HighResShot 1")                               # the view as it is: its size
    f = yield from wait_file(lambda: newer(old), 40)
    R["view"] = png_size(f) if f else None
    ms = []
    for k in range(300):
        M.turn_camera(1.2 * (k + 1))
        ms.append((yield))
    R["turning"] = numbers(ms[5:])
    M.turn_camera(0)
    v = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_level_viewport_camera_info()
    if v:                                              # does the view really follow the camera?
        R["view_off_cm"] = round((v[0] - M.cam.get_actor_location()).length(), 2)
    save()
    names = [n for w in ("Slew", "Carousel") for n in M.joints if n.endswith(w)] or list(M.joints)
    if names:
        ms = []
        for k in range(200):
            M.set_joint(names[0], math.radians(0.5) * (k + 1))
            ms.append((yield))
        M.set_joint(names[0], 0.0)
        R["joint"] = dict(numbers(ms[5:]), joint=names[0])
    save()
    got = []                                           # where parts land at given joint values (kit_run.py compares)
    for c in JOB.get("check") or []:
        for n, x in c["joints"].items():
            M.set_joint(n, x)
        p = M.part(c["part"])
        q = p.get_actor_location() if p else None
        got.append([q.x / 100, -q.y / 100, q.z / 100] if q else [1e6, 0, 0])
        for n in c["joints"]:
            M.set_joint(n, 0.0)
    R["check"] = got
    R["now"] = "still"
    save()
    for _ in range(60):
        yield
    yield from take(M.cam, "live.png", 120, 180)
    R["now"] = "path tracer"
    save()
    cmd("r.PathTracing.SamplesPerPixel 256")
    t0 = time.perf_counter()
    note("path tracer", unreal.AutomationLibrary.set_editor_active_viewport_view_mode, unreal.ViewModeIndex.VMI_PATH_TRACING)
    for _ in range(10):
        yield
    yield from take(M.cam, "path_tracer.png", 270, 400)
    R["path_tracer_s"] = round(time.perf_counter() - t0, 1)
    lev.eject_pilot_level_actor()
    R["done"] = True


def living():
    M = Model()
    look_through(M.cam)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", int(JOB.get("port", 47930))))
    s.setblocking(False)
    mats = {}
    R["listening"] = True
    save()
    while True:
        answers = []
        while True:
            try:
                data, who = s.recvfrom(65000)
            except (BlockingIOError, ConnectionResetError):
                break
            m = json.loads(data)
            for n, v in (m.get("joints") or {}).items():
                if n in M.joints:
                    M.set_joint(n, v)
            for k, hide in (m.get("hide") or {}).items():
                a = M.part(int(k))
                if a:
                    a.set_is_temporarily_hidden_in_editor(bool(hide))
            for k, rgb in (m.get("look") or {}).items():
                a = M.part(int(k))
                if a:
                    key = tuple(rgb)
                    c = a.static_mesh_component
                    if key not in mats:
                        base = unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
                        mats[key] = c.create_dynamic_material_instance(0, base)
                        mats[key].set_vector_parameter_value("Color", unreal.LinearColor(*rgb, 1))
                    for i in range(c.get_num_materials()):
                        c.set_material(i, mats[key])
            answers.append((m.get("id"), who))
            if m.get("close"):
                return
        yield                                          # the picture with the new values is being made
        for i, who in answers:
            s.sendto(json.dumps({"id": i}).encode(), who)


def tick(delta):
    if S.get("busy"):                                  # waiting for shaders or a map draws windows, which calls this again
        return
    S["busy"] = True
    try:
        if S["run"] is None:
            if time.perf_counter() - S["t"] < 5:       # let the editor finish its own start
                return
            if MODE == "import":                       # reads the model, writes its own result and closes Unreal
                unreal.unregister_slate_post_tick_callback(S["handle"])
                path = os.environ["FR0793_IMPORT"]
                with open(path, encoding="utf-8") as fh:
                    exec(compile(fh.read(), path, "exec"), {"__name__": "__main__", "__file__": path})
                return
            if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Fr/%s/Map" % JOB["model"]):
                raise RuntimeError("the map did not open")
            S["world"] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            S["run"] = measuring() if MODE == "measure" else living()
            next(S["run"])
        else:
            S["run"].send(delta * 1000.0)
    except StopIteration:
        close()
    except Exception as exc:  # noqa: BLE001
        R["error"] = "%s: %s" % (type(exc).__name__, exc)
        R["trace"] = traceback.format_exc()[-1500:]
        close()
    finally:
        S["busy"] = False


def close():
    save()
    unreal.unregister_slate_post_tick_callback(S["handle"])
    unreal.SystemLibrary.quit_editor()


def start():
    if MODE != "import":
        save()
    S["handle"] = unreal.register_slate_post_tick_callback(tick)
