"""Task 0680 prototype: the SIMULATOR program – the operator panel's buttons into a (simulated) PLC, its outputs move
the model, the model's sensors go back. A stand-in for 0679's game-engine player (no player existed yet): Blender as a
Python module (the venv's ``bpy``) holds the model, a web page in a browser is the operator's panel.

  ~/venv/bin/python sim_bpy.py --model gantry|crane --logic plc|own [--url opc.tcp://127.0.0.1:4840]
                               --seconds 60 --out <dir> --libs <site-packages with asyncua + websockets>

Threads (as a game engine would have them):
* the **link thread** – one asyncio loop: the web socket of the panel (page served at http://127.0.0.1:<port>/), and
  either the OPC UA client of the PLC (``--logic plc``: subscription on "DB_SimOut".*, writes to "DB_SimIn".*) or the
  program itself (``--logic own``: ``plc_logic.Program`` every 10 ms, no PLC at all). A button goes to the PLC the
  moment it arrives – never waits for a frame. Writing passes ``safety.check`` first (report §3).
* the **main thread** – the 60 Hz frame: newest PLC outputs → the drive models (speed set-point → speed with a lag,
  brake, end stops) → positions → joints (``joints.set_value``) and the swinging load (``swing.Pendulum``) → the
  sensors (encoders, limit switches) → back to the PLC's inputs. Records every frame's cost per part.

Writes ``log.json`` (frames, presses, switch events) and, with ``--pictures``, small Cycles renders replayed from it.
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
sys.path.insert(0, HERE)
import plc_logic as L  # noqa: E402
import safety  # noqa: E402
import swing  # noqa: E402

NS_URI = "http://www.siemens.com/simatic-s7-opcua"

# the model side of each axis: joint, unit → joint unit, hardware end stops, where the limit switches sit, drive lag
MODELS = {
    "gantry": {"step": "test_gantry.step", "axes": [
        # name   joint  scale (mm|deg → m|rad)  end stops (unit)   switches (unit)   lag (s)
        ("X", "X", 0.001, (-980.0, 980.0), (-850.0, 850.0), 0.04),
        ("Y", "Y", 0.001, (-700.0, 700.0), (-650.0, 650.0), 0.04),
        ("Z", "Z", 0.001, (-450.0, 80.0), (-430.0, 60.0), 0.04)]},
    "crane": {"step": "test_crane_a.step", "axes": [
        ("Boom", "Boom", math.pi / 180, (-8.0, 40.0), (-6.0, 37.0), 0.15),
        ("Trolley", "Trolley", 0.001, (-50.0, 3500.0), (-20.0, 3450.0), 0.08),
        ("Hoist", None, 0.001, (250.0, 2400.0), (300.0, 2300.0), 0.06)]},       # rope length paid out, mm
}
START = {"gantry": [0.0, 0.0, 0.0], "crane": [0.0, 600.0, 1100.0]}


class Shared:
    """What the two threads share (under one lock)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.out: dict = {}               # newest PLC outputs
        self.out_time: dict = {}          # name → arrival time (s, epoch)
        self.inputs: dict = {"EStop_OK": True}   # what the simulator has sent (own logic: the program's inputs)
        self.presses: list = []           # one dict per panel event, filled as it travels
        self.guard = (False, "connecting")
        self.ticked = False
        self.stop = False
        self.scan_seen: dict = {}         # own logic: seq → time the program's scan saw it
        self.outlog: list = []            # (arrival time, name, value) of every output change


class LinkThread:
    def __init__(self, a, sh: Shared, axes_names):
        self.a, self.sh, self.axes_names = a, sh, axes_names
        self.loop = asyncio.new_event_loop()
        self.client = None
        self.nodes_in: dict = {}
        self.clients = set()
        self.app_uri, self.sim_flag = None, None
        self.thread = threading.Thread(target=self._run, name="link", daemon=True)

    # ---- the panel (web socket + the page) -------------------------------------------------------------------
    async def _serve_panel(self):
        from websockets.asyncio.server import serve
        page = open(os.path.join(HERE, "panel.html"), encoding="utf-8").read()

        def http(conn, req):
            if req.path.startswith("/ws"):
                return None
            r = conn.respond(200, page)
            r.headers["Content-Type"] = "text/html; charset=utf-8"
            return r

        async def handler(ws):
            self.clients.add(ws)
            await ws.send(json.dumps({"t": "hello", "axes": self.axes_names, "model": self.a.model,
                                      "logic": self.a.logic}))
            await self._send_guard()
            with self.sh.lock:
                await ws.send(json.dumps({"t": "out", "o": dict(self.sh.out), "text": self._text(self.sh.out)}))
            try:
                async for msg in ws:
                    await self._from_panel(json.loads(msg))
            finally:
                self.clients.discard(ws)

        self.panel_server = await serve(handler, "127.0.0.1", self.a.panel_port, process_request=http)

    def _text(self, o):
        return L.MESSAGES.get(o.get("Msg", 3), "")

    async def _broadcast(self, m):
        s = json.dumps(m)
        for c in list(self.clients):
            try:
                await c.send(s)
            except Exception:
                self.clients.discard(c)

    async def _send_guard(self):
        ok, text = self.sh.guard
        await self._broadcast({"t": "guard", "ok": ok, "text": text})

    async def _from_panel(self, m):
        t1 = time.time()
        if m["t"] == "tick":
            self.sh.ticked = bool(m["on"])
            await self._check_guard()
            return
        if m["t"] == "ack":                      # the panel's lamp has the PLC's answer to press "echo"
            with self.sh.lock:
                for p in self.sh.presses:
                    if p["seq"] == m["echo"] and "t_panel" not in p:
                        p["t_panel"] = m["t_panel"] / 1000.0
            return
        if m["t"] == "btn":
            vals = {m["b"]: bool(m["down"])}
        else:                                   # a joystick's deflection
            vals = {f"Joy{m['k']}": float(m["v"])}
        vals["Probe_Seq"] = int(m["seq"])
        rec = {"seq": m["seq"], "what": m.get("b", f"Joy{m.get('k')}"), "down": m.get("down", m.get("v")),
               "t0": m["t0"] / 1000.0, "t1": t1}
        with self.sh.lock:
            self.sh.presses.append(rec)
        ok = await self.write(vals)
        rec["t2"] = time.time()
        rec["written"] = ok

    # ---- the PLC (OPC UA) or the program itself --------------------------------------------------------------
    async def write(self, vals: dict) -> bool:
        with self.sh.lock:
            self.sh.inputs.update(vals)
        if self.a.logic == "own":
            return True
        if not self.sh.guard[0] or self.client is None:
            return False
        from asyncua import ua
        nodes, dvs = [], []
        for k, v in vals.items():
            n = self.nodes_in.get(k)
            if n is None:
                continue
            vt = (ua.VariantType.Boolean if k in L.INPUTS_BOOL else ua.VariantType.Float if k in L.INPUTS_REAL
                  else ua.VariantType.Int32)
            nodes.append(n)
            dvs.append(ua.DataValue(ua.Variant(v, vt)))
        if nodes:
            await self.client.write_values(nodes, dvs)            # ONE request for all (button + probe together)
        return True

    def write_soon(self, vals: dict):
        """From the main thread: hand the sensors to the link thread (never waits)."""
        asyncio.run_coroutine_threadsafe(self.write(vals), self.loop)

    async def _check_guard(self):
        if self.a.logic == "own":
            self.sh.guard = (True, "Own logic in the simulator – no PLC connected")
        else:
            self.sh.guard = safety.check(self.a.url, safety.default_allow(), self.sh.ticked, self.app_uri,
                                         self.sim_flag)
        await self._send_guard()

    def datachange_notification(self, node, val, data):
        name = self.names.get(node.nodeid.to_string())
        if name is None:
            return
        t = time.time()
        if name == "Simulation":
            self.sim_flag = bool(val)
            asyncio.ensure_future(self._check_guard())
            return
        self._got({name: val}, t)

    def _got(self, changed: dict, t: float):
        with self.sh.lock:
            for k, v in changed.items():
                self.sh.out[k] = v
                self.sh.out_time[k] = t
                self.sh.outlog.append((t, k, v))
            if "Probe_Echo" in changed:
                for p in self.sh.presses:
                    if p["seq"] <= changed["Probe_Echo"] and "t4" not in p:
                        p["t4"] = t
        asyncio.ensure_future(self._broadcast({"t": "out", "o": changed, "text": self._text(self.sh.out)}))

    async def _plc(self):
        from asyncua import Client
        self.client = Client(self.a.url, timeout=2)
        await self.client.connect()
        ns = await self.client.get_namespace_index(NS_URI)
        eps = await self.client.get_endpoints()      # the server's own name for itself (lock 2 of safety.py)
        self.app_uri = eps[0].Server.ApplicationUri if eps else None
        self.nodes_in = {n: self.client.get_node(f'ns={ns};s="DB_SimIn"."{n}"')
                         for n in L.INPUTS_BOOL + L.INPUTS_REAL + L.INPUTS_DINT}
        outs = L.OUTPUTS_BOOL + L.OUTPUTS_REAL + L.OUTPUTS_INT + L.OUTPUTS_DINT
        nodes = [self.client.get_node(f'ns={ns};s="DB_SimOut"."{n}"') for n in outs]
        self.names = {n.nodeid.to_string(): k for n, k in zip(nodes, outs)}
        simnode = self.client.get_node(f'ns={ns};s="DB_Sim"."Simulation"')
        try:
            self.sim_flag = bool(await simnode.read_value())
            self.names[simnode.nodeid.to_string()] = "Simulation"
            watch = nodes + [simnode]
        except Exception:
            self.sim_flag, watch = None, nodes
        await self._check_guard()
        sub = await self.client.create_subscription(self.a.publish, self)
        await sub.subscribe_data_change(watch, sampling_interval=self.a.sample)
        if self.sh.guard[0]:                   # the panel's state so far (E-stop released etc.)
            await self.write(dict(self.sh.inputs))
        while not self.sh.stop:
            await asyncio.sleep(0.5)
        await self.client.disconnect()

    async def _own(self):
        prog = L.Program.default(self.a.model)
        await self._check_guard()
        nxt = time.perf_counter()
        last = {}
        while not self.sh.stop:
            with self.sh.lock:
                inp = dict(self.sh.inputs)
            out = prog.cycle(inp, 0.01)
            seq = inp.get("Probe_Seq", 0)
            if seq and seq not in self.sh.scan_seen:
                self.sh.scan_seen[seq] = time.time()
            changed = {k: v for k, v in out.items() if last.get(k) != v}
            if changed:
                self._got(changed, time.time())
                last.update(changed)
            nxt += 0.01
            await asyncio.sleep(max(0.0, nxt - time.perf_counter()))

    async def _main(self):
        await self._serve_panel()
        try:
            await (self._own() if self.a.logic == "own" else self._plc())
        except Exception as e:                  # the link failed: the model holds still, the panel says so
            self.sh.guard = (False, f"No PLC: {type(e).__name__}: {e}")
            await self._send_guard()
            while not self.sh.stop:
                await asyncio.sleep(0.5)

    def _run(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self._main())

    def push_positions(self, text):
        asyncio.run_coroutine_threadsafe(self._broadcast({"t": "pos", "p": text}), self.loop)


class Drive:
    """A drive + its motor as the model sees it: the speed follows the PLC's set-point with a first-order lag, a closed
    brake stops it (0.15 s), hard end stops. The encoder is the position."""

    def __init__(self, pos, lag, stops):
        self.p, self.v, self.lag, self.stops = pos, 0.0, lag, stops

    def step(self, setpoint, brake_open, dt):
        if not brake_open:
            setpoint = 0.0
            k = min(1.0, dt / 0.15)
        else:
            k = min(1.0, dt / self.lag)
        self.v += (setpoint - self.v) * k
        if abs(self.v) < 1e-4 and setpoint == 0.0:
            self.v = 0.0
        self.p += self.v * dt
        lo, hi = self.stops
        if self.p < lo or self.p > hi:
            self.p, self.v = min(hi, max(lo, self.p)), 0.0
        return self.p


def set_up(bpy, model):
    import addon_utils
    from mathutils import Vector

    import fresing_render
    from fresing_render.blender import build, joints, tour
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    step = os.path.join(REPO, "tests", "data", MODELS[model]["step"])
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    ob = lambda n: next(o for o in sc.objects if o.get(build.PROP_NAME) == n)  # noqa: E731
    extra = {}
    if model == "gantry":
        for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
            o = ob(asm)
            joints.create(sc, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
        extra["tool"] = ob("TOOL T1 FLAT D6")
    else:
        tour._boom_joint(sc)
        tro = ob("TROLLEY.ASM")
        joints.create(sc, "SLIDE", [tro], tro.matrix_world.translation.copy(), Vector((1, 0, 0)),
                      base=ob("BOOM.ASM"), name="Trolley")
        extra["trolley"] = tro
        extra.update(hang_objects(bpy, sc))
    for j in sc.fresing.joints:
        j.use_limits = True
        if j.kind == "SLIDE":
            j.slide_min, j.slide_max = -1.0, 4.0
        else:
            j.rot_min, j.rot_max = -math.radians(30), math.radians(60)
    return sc, extra


def hang_objects(bpy, sc):
    """The hook block, the rope and a 0.8 m crate of 1.5 t – plain meshes made here (the crane model has no hook)."""
    import bmesh

    def mesh_box(name, sx, sy, sz, rgb, cyl=False):
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        if cyl:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=1.0, radius2=1.0, depth=1.0)
            bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.5))   # the rope hangs DOWN from its origin
        else:
            bmesh.ops.create_cube(bm, size=1.0)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        o.scale = (sx, sy, sz)
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*rgb, 1)
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1)
        me.materials.append(mat)
        sc.collection.objects.link(o)
        return o

    rope = mesh_box("Sim rope", 0.012, 0.012, 1.0, (0.15, 0.15, 0.15), cyl=True)
    hook = mesh_box("Sim hook", 0.18, 0.12, 0.25, (0.95, 0.75, 0.05))
    load = mesh_box("Sim crate", 0.8, 0.8, 0.8, (0.35, 0.45, 0.6))
    return {"rope": rope, "hook": hook, "load": load}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="gantry", choices=list(MODELS))
    p.add_argument("--logic", default="plc", choices=["plc", "own"])
    p.add_argument("--url", default="opc.tcp://127.0.0.1:4840")
    p.add_argument("--seconds", type=float, default=60.0)
    p.add_argument("--rate", type=float, default=60.0)
    p.add_argument("--sample", type=float, default=0.0, help="OPC UA sampling interval ms (0 = as fast as the server)")
    p.add_argument("--publish", type=float, default=10.0, help="OPC UA publishing interval ms")
    p.add_argument("--panel-port", type=int, default=8680)
    p.add_argument("--out", default="out")
    p.add_argument("--libs", default="")
    p.add_argument("--pictures", default="", help="comma list of times (s) to render afterwards")
    p.add_argument("--substeps", type=int, default=8)
    a = p.parse_args()
    if a.libs:
        sys.path.append(a.libs)
    sys.path.insert(0, REPO)
    os.makedirs(a.out, exist_ok=True)
    import bpy
    from mathutils import Matrix, Vector

    from fresing_render.blender import joints
    t_setup = time.perf_counter()
    sc, extra = set_up(bpy, a.model)
    setup_s = time.perf_counter() - t_setup
    spec = MODELS[a.model]["axes"]
    sh = Shared()
    link = LinkThread(a, sh, [s[0] for s in spec])
    link.thread.start()
    drives = [Drive(START[a.model][i], s[5], s[3]) for i, s in enumerate(spec)]
    jobs = [sc.fresing.joints.get(s[1]) if s[1] else None for s in spec]
    pend = None
    for i, s in enumerate(spec):                 # the start pose first (a jump of the trolley would swing the load)
        if jobs[i] is not None:
            joints.set_value(jobs[i], drives[i].p * s[2])
    bpy.context.view_layer.update()
    if a.model == "crane":
        sp = susp(extra["trolley"], Vector)
        pend = swing.Pendulum(tuple(sp), START["crane"][2] / 1000.0, mass=1500.0, substeps=a.substeps)
    switches_last = {}
    frames, sw_events = [], []
    period = 1.0 / a.rate
    nxt = time.perf_counter()
    t_start, cpu0 = nxt, time.process_time()
    t_end = nxt + a.seconds
    fi = 0
    while time.perf_counter() < t_end:
        tf0 = time.perf_counter()
        with sh.lock:
            out = dict(sh.out)
            presses_open = [p_ for p_ in sh.presses if "t4" in p_ and "t5" not in p_]
        # 1. drives (the PLC's set-points → positions)
        for i, d in enumerate(drives):
            d.step(float(out.get(f"Speed{i + 1}", 0.0)), bool(out.get(f"Brake{i + 1}_Open", False)), period)
        tf1 = time.perf_counter()
        # 2. the model's joints
        for i, s in enumerate(spec):
            if jobs[i] is not None:
                joints.set_value(jobs[i], drives[i].p * s[2])
        bpy.context.view_layer.update()
        tf2 = time.perf_counter()
        # 3. the swinging load (crane): suspension point from the trolley as Blender placed it
        swing_us = 0.0
        if pend is not None:
            sp = susp(extra["trolley"], Vector)
            Lr = drives[2].p / 1000.0
            ts = time.perf_counter()
            lp = pend.step(tuple(sp), Lr, period)
            swing_us = (time.perf_counter() - ts) * 1e6
            place_hang(extra, sp, Vector(lp), Vector, Matrix)
        tf3 = time.perf_counter()
        # 4. sensors back: encoders every frame, limit switches; one write
        sens = {}
        for i, s in enumerate(spec):
            k = i + 1
            sens[f"Enc{k}"] = round(drives[i].p, 3)
            lo, hi = s[4]
            for e, hit in (("Min", drives[i].p <= lo), ("Max", drives[i].p >= hi)):
                key = f"LS{k}_{e}"
                sens[key] = hit
                if hit != switches_last.get(key, False):
                    switches_last[key] = hit
                    sw_events.append({"switch": key, "hit": hit, "t": time.time(), "pos": drives[i].p,
                                      "v": drives[i].v, "frame": fi,
                                      "at": hi if e == "Max" else lo})
        link.write_soon(sens)
        tf4 = time.perf_counter()
        now = time.time()
        for p_ in presses_open:
            p_["t5"] = now                       # the first frame that set the joints from outputs with this echo
        if fi % 6 == 0:
            link.push_positions([f"{d.p:9.1f}" for d in drives])
        row = {"f": fi, "t": round(tf4 - t_start, 4), "te": now, "drives_ms": (tf1 - tf0) * 1e3, "joints_ms": (tf2 - tf1) * 1e3,
               "swing_ms": (tf3 - tf2) * 1e3, "swing_us": swing_us, "sensors_ms": (tf4 - tf3) * 1e3,
               "pos": [round(d.p, 3) for d in drives], "v": [round(d.v, 2) for d in drives]}
        if pend is not None:
            row.update(angle=round(pend.angle(tuple(sp)), 3), tension_kN=round(pend.tension / 1000, 3),
                       load=[round(c, 4) for c in pend.p], susp=[round(c, 4) for c in sp])
        frames.append(row)
        fi += 1
        nxt += period
        dl = nxt - time.perf_counter()
        if dl > 0:
            time.sleep(dl)
        else:
            nxt = time.perf_counter()
    cpu = time.process_time() - cpu0
    wall = time.perf_counter() - t_start
    sh.stop = True
    time.sleep(0.8)
    with sh.lock:
        presses = [dict(p_) for p_ in sh.presses]
        for p_ in presses:
            if p_["seq"] in sh.scan_seen:
                p_["t3"] = sh.scan_seen[p_["seq"]]
    log = {"model": a.model, "logic": a.logic, "setup_s": round(setup_s, 2), "wall_s": round(wall, 2),
           "cpu_s": round(cpu, 2), "rate": a.rate, "publish_ms": a.publish, "sample_ms": a.sample,
           "guard": sh.guard, "presses": presses, "outlog": sh.outlog, "switches": sw_events, "frames": frames}
    with open(os.path.join(a.out, "log.json"), "w") as f:
        json.dump(log, f)
    print(json.dumps({k: v for k, v in log.items() if k not in ("frames", "presses", "switches", "outlog")}), flush=True)
    if a.pictures == "auto":                     # crane: around the trolley's stop (the release of its jog button)
        rel = [p_["t0"] for p_ in presses if p_["what"] == "EStop_OK" and p_["down"] is False]
        if rel:
            t_rel = min(frames, key=lambda r: abs(r["te"] - rel[0]))["t"]
            stop = next((r["t"] for r in frames if r["t"] > t_rel and abs(r["v"][1]) < 1.0), t_rel)
            after = [r for r in frames if stop < r["t"] < stop + 3.0]
            peak = max(after, key=lambda r: r["angle"])["t"] if after else stop
            nxt_ = [r for r in frames if peak + 0.6 < r["t"] < peak + 2.4]
            back = max(nxt_, key=lambda r: r["angle"])["t"] if nxt_ else peak + 1.4
            times = [round(t_rel - 0.5, 2), round(stop, 2), round(peak, 2), round(back, 2)]
            log["pictures"] = times
            with open(os.path.join(a.out, "log.json"), "w") as f:
                json.dump(log, f)
            render_pictures(bpy, sc, extra, spec, jobs, frames, times, a.out)
    elif a.pictures:
        render_pictures(bpy, sc, extra, spec, jobs, frames, [float(x) for x in a.pictures.split(",")], a.out)
    os._exit(0)


def susp(trolley, Vector):
    """The rope's top: under the middle of the trolley (its body is 750 x 750 mm from its corner)."""
    return trolley.matrix_world @ Vector((0.375, 0.375, 0.0))


def place_hang(extra, sp, lp, Vector, Matrix):
    d = lp - sp
    L_ = d.length
    q = Vector((0, 0, -1)).rotation_difference(d.normalized())
    rope, hook, load = extra["rope"], extra["hook"], extra["load"]
    rope.matrix_world = Matrix.LocRotScale(sp, q, Vector((0.012, 0.012, max(0.01, L_ - 0.12))))
    hook.matrix_world = Matrix.LocRotScale(lp + d.normalized() * -0.12, q, Vector((0.18, 0.12, 0.25)))
    load.matrix_world = Matrix.LocRotScale(lp + d.normalized() * 0.4, q, Vector((0.8, 0.8, 0.8)))


def render_pictures(bpy, sc, extra, spec, jobs, frames, times, out):
    from mathutils import Vector

    from fresing_render.blender import joints
    cam = bpy.data.objects.new("Sim cam", bpy.data.cameras.new("Sim cam"))
    sc.collection.objects.link(cam)
    if extra.get("load") is not None:
        cam.location, target, lens = Vector((4.6, -6.2, 2.4)), Vector((4.2, 1.5, 1.6)), 30
    else:
        cam.location, target, lens = Vector((3.2, -3.4, 2.4)), Vector((0.25, 0.0, 0.0)), 30
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.camera = cam
    sun = bpy.data.objects.new("Sim sun", bpy.data.lights.new("Sim sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (0.7, 0.2, 0.6)
    sc.collection.objects.link(sun)
    sc.world = sc.world or bpy.data.worlds.new("Sim world")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.82, 0.85, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 12
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 560, 340, 100
    for t in times:
        row = min(frames, key=lambda r: abs(r["t"] - t))
        for i, s in enumerate(spec):
            if jobs[i] is not None:
                joints.set_value(jobs[i], row["pos"][i] * s[2])
        bpy.context.view_layer.update()
        if "load" in row:
            place_hang(extra, Vector(row["susp"]), Vector(row["load"]), Vector, __import__("mathutils").Matrix)
            bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(out, f"pic_{t:05.1f}.png")
        bpy.ops.render.render(write_still=True)
        print("picture", t, row.get("angle"), flush=True)


if __name__ == "__main__":
    main()
