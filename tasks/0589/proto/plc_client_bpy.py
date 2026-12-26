"""Task 0589 prototype: the app side – the gantry test model follows a (simulated) PLC's OPC UA tags.

Runs in Blender as a Python module (the venv's ``bpy``), with the Fresing Render package of this repository:

  ~/venv/bin/python plc_client_bpy.py --url opc.tcp://127.0.0.1:4840 --seconds 20 --rate 60 --out <dir>

What it does, as the app would:
* imports tests/data/test_gantry.step (draft) and makes its joints: Y, X, Z (slides) and Carousel (turn);
* a **helper thread** runs its own asyncio loop with an OPC UA client: one subscription (sampling ``--sample`` ms,
  publishing ``--publish`` ms) on the tags of the mapping table; every change goes into one small dict under a lock
  (value, the PLC's source time stamp, the time it arrived). The thread checks the link every 0.5 s and reconnects
  every 1 s after a drop. It never writes to the server (no write call exists in this file);
* the **main thread** (in the app: a ``bpy.app.timers`` function) takes the newest values ``--rate`` times a second,
  turns them into joint values by the mapping (scale, offset, sign; mm → m, deg → rad) and sets them with
  ``joints.set_value`` (limits on), then lets Blender update (the app's redraw does that);
* it records per step: the values, the PLC's time stamp, when the joints were set, the link state, and checks the tool's
  place against the tags; writes ``log.json`` and, with ``--pictures``, a few small Cycles renders.

Needs ``asyncua`` importable (``--libs <site-packages>`` adds a folder to sys.path).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
GANTRY = os.path.join(REPO, "tests", "data", "test_gantry.step")
NS_URI = "http://www.siemens.com/simatic-s7-opcua"

# The mapping table the user would fill in (saved in the project): tag → joint, unit, scale, offset, sign.
MAPPING = [
    # tag                 joint        unit   scale (tag unit → joint unit)  offset (tag unit)  sign
    ('"DB_Axes"."X_Act"', "X", "mm", 0.001, 0.0, +1),
    ('"DB_Axes"."Y_Act"', "Y", "mm", 0.001, 0.0, +1),
    ('"DB_Axes"."Z_Act"', "Z", "mm", 0.001, 0.0, +1),
    ('"DB_Axes"."Carousel_Act"', "Carousel", "deg", math.pi / 180.0, 0.0, +1),
]
EXTRA = ['"DB_Axes"."Step"', '"DB_Axes"."Cycle"', '"DB_Axes"."Clock_ms"']
CLOCK = '"DB_Axes"."Clock_ms"'      # the heartbeat: new every PLC cycle, so its age is the link's delay


class Link:
    """The helper thread's side: newest value per tag + the link's state. Read by the main thread."""

    def __init__(self, url, sample_ms, publish_ms):
        self.url, self.sample_ms, self.publish_ms = url, sample_ms, publish_ms
        self.lock = threading.Lock()
        self.values: dict[str, tuple[float, float, float]] = {}    # tag → (value, source time, arrival time)
        self.state, self.state_since, self.events = "connecting", time.time(), []
        self.notifications = 0
        self.stop = False
        self.thread = threading.Thread(target=self._run, name="plc-link", daemon=True)

    def _set_state(self, s, note=""):
        with self.lock:
            if s != self.state:
                self.state, self.state_since = s, time.time()
                self.events.append((time.time(), s, note))

    # asyncua calls this on its loop (helper thread)
    def datachange_notification(self, node, val, data):
        mi = data.monitored_item.Value
        src = mi.SourceTimestamp.timestamp() if mi.SourceTimestamp else time.time()
        with self.lock:
            self.values[self.names[node.nodeid.to_string()]] = (float(val), src, time.time())
            self.notifications += 1

    def status_change_notification(self, status):
        self._set_state("lost", f"status {status}")

    def _run(self):
        asyncio.run(self._main())

    async def _main(self):
        from asyncua import Client
        while not self.stop:
            try:
                client = Client(self.url, timeout=2)
                client.session_timeout = 10000
                await client.connect()
                try:
                    ns = await client.get_namespace_index(NS_URI)
                    tags = [m[0] for m in MAPPING] + EXTRA
                    nodes = [client.get_node(f"ns={ns};s={t}") for t in tags]
                    self.names = {n.nodeid.to_string(): t for n, t in zip(nodes, tags)}
                    sub = await client.create_subscription(self.publish_ms, self)
                    await sub.subscribe_data_change(nodes, sampling_interval=self.sample_ms)
                    self._set_state("live")
                    while not self.stop:
                        await asyncio.sleep(0.5)
                        await client.check_connection()     # raises once the link is gone
                finally:
                    try:
                        await asyncio.wait_for(client.disconnect(), 1.0)
                    except Exception:
                        pass
            except Exception as e:                           # refused, timed out, closed: try again in 1 s
                self._set_state("lost", type(e).__name__)
                await asyncio.sleep(1.0)
                self._set_state("connecting")

    def snapshot(self):
        with self.lock:
            return dict(self.values), self.state, self.state_since


def set_up_model(bpy, quality="draft"):
    import addon_utils
    from mathutils import Vector

    import fresing_render
    from fresing_render.blender import build, joints
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=GANTRY, quality=quality) == {"FINISHED"}
    ob = lambda n: next(o for o in sc.objects if o.get(build.PROP_NAME) == n)  # noqa: E731
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = ob(asm)
        joints.create(sc, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    joints.create(sc, "ROTATE", [ob("CAROUSEL.ASM")], Vector((1.25, 0.0, 0.0)), Vector((0, 0, 1)), name="Carousel")
    for j in sc.fresing.joints:
        j.use_limits = True
        if j.kind == "SLIDE":
            j.slide_min, j.slide_max = -1.0, 1.0
        else:
            j.rot_min, j.rot_max = -math.radians(720), math.radians(720)
    return sc, ob


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="opc.tcp://127.0.0.1:4840")
    p.add_argument("--seconds", type=float, default=20.0)
    p.add_argument("--rate", type=float, default=60.0, help="joint updates per second (0 = as fast as it goes)")
    p.add_argument("--sample", type=float, default=10.0)
    p.add_argument("--publish", type=float, default=20.0)
    p.add_argument("--out", default="out")
    p.add_argument("--libs", default="")
    p.add_argument("--pictures", type=int, default=0, help="render this many small pictures along the run")
    p.add_argument("--quality", default="draft")
    a = p.parse_args()
    if a.libs:
        sys.path.append(a.libs)
    sys.path.insert(0, REPO)
    os.makedirs(a.out, exist_ok=True)
    import bpy

    from fresing_render.blender import joints
    t_setup = time.perf_counter()
    sc, ob = set_up_model(bpy, a.quality)
    setup_s = time.perf_counter() - t_setup
    nparts = sum(1 for o in sc.objects if o.type == "MESH")
    jmap = {j.name: j.name for j in sc.fresing.joints}
    tool = ob("TOOL T1 FLAT D6")
    bpy.context.view_layer.update()
    tool0 = tool.matrix_world.translation.copy()

    link = Link(a.url, a.sample, a.publish)
    link.thread.start()
    cpu0, wall0 = time.process_time(), time.perf_counter()
    rows, pics, last_pic = [], [], -1.0
    period = 1.0 / a.rate if a.rate > 0 else 0.0
    nxt = time.perf_counter()
    t_end = nxt + a.seconds
    while time.perf_counter() < t_end:
        vals, state, since = link.snapshot()
        t0 = time.perf_counter()
        src_newest = 0.0
        applied = {}
        for tag, jname, unit, scale, off, sign in MAPPING:
            if tag not in vals:
                continue
            v, src, arr = vals[tag]
            j = sc.fresing.joints.get(jmap[jname])
            applied[jname] = joints.set_value(j, sign * (v + off) * scale)
        if CLOCK in vals:
            src_newest = vals[CLOCK][1]
        bpy.context.view_layer.update()              # in the app: the 3D view's redraw evaluates it
        t1 = time.perf_counter()
        now = time.time()
        tp = tool.matrix_world.translation
        row = {"t": round(t1 - wall0, 4), "set_ms": round((t1 - t0) * 1000, 3), "state": state,
               "age_ms": round((now - src_newest) * 1000, 2) if src_newest else None,
               "tags": {t: round(vals[t][0], 3) for t in vals}, "joints": {k: round(v, 6) for k, v in applied.items()},
               "tool_dx_mm": round((tp.x - tool0.x) * 1000, 3), "tool_dy_mm": round((tp.y - tool0.y) * 1000, 3),
               "tool_dz_mm": round((tp.z - tool0.z) * 1000, 3)}
        rows.append(row)
        if a.pictures and state == "live" and (t1 - wall0) - last_pic >= a.seconds / (a.pictures + 1) and \
                len(pics) < a.pictures:
            last_pic = t1 - wall0
            pics.append(render(bpy, sc, a.out, len(pics), row))
            nxt = time.perf_counter()
        if period:
            nxt += period
            d = nxt - time.perf_counter()
            if d > 0:
                time.sleep(d)
            else:
                nxt = time.perf_counter()
    cpu = time.process_time() - cpu0
    wall = time.perf_counter() - wall0
    link.stop = True
    link.thread.join(timeout=3)
    log = {"setup_s": round(setup_s, 2), "mesh_parts": nparts, "rate_asked": a.rate, "sample_ms": a.sample,
           "publish_ms": a.publish, "wall_s": round(wall, 2), "cpu_s": round(cpu, 2),
           "notifications": link.notifications, "events": [(round(t - (time.time() - wall), 2), s, n)
                                                           for t, s, n in link.events],
           "pictures": pics, "rows": rows}
    with open(os.path.join(a.out, "log.json"), "w") as f:
        json.dump(log, f)
    print(json.dumps({k: v for k, v in log.items() if k != "rows"}, indent=1))
    os._exit(0)


def render(bpy, sc, out, i, row):
    """A small Cycles picture of the model as it stands, the tags written under it by the caller."""
    from mathutils import Vector
    if "PLC cam" not in bpy.data.objects:
        cam = bpy.data.objects.new("PLC cam", bpy.data.cameras.new("PLC cam"))
        sc.collection.objects.link(cam)
        cam.location = Vector((3.2, -3.4, 2.4))
        d = Vector((0.25, 0.0, 0.0)) - cam.location
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 30
        sc.camera = cam
        sun = bpy.data.objects.new("PLC sun", bpy.data.lights.new("PLC sun", "SUN"))
        sun.data.energy = 3.0
        sun.rotation_euler = (0.7, 0.2, 0.6)
        sc.collection.objects.link(sun)
        if sc.world is None:
            sc.world = bpy.data.worlds.new("PLC world")
        sc.world.use_nodes = True
        sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.82, 0.85, 1)
        sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 8
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 640, 400, 100
    path = os.path.join(out, f"pic_{i}.png")
    sc.render.filepath = path
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return {"file": os.path.basename(path), "render_s": round(time.perf_counter() - t, 2), "tags": row["tags"],
            "t": row["t"]}


if __name__ == "__main__":
    main()
