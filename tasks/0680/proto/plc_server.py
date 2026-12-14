"""Task 0680 prototype: an OPC UA test server with WRITABLE inputs that runs the tiny PLC program (``plc_logic.py``).

It stands in for S7-PLCSIM Advanced holding the company's real program (no Siemens software here). Tags are named the
way an S7-1500's OPC UA server names a DB's tags (namespace "http://www.siemens.com/simatic-s7-opcua", string ids such
as "DB_SimIn"."Start"):

  "DB_SimIn".*    the inputs (writable by a client): buttons, joysticks, encoders, limit switches, Probe_Seq
  "DB_SimOut".*   the outputs (read only): lamps, speeds, brakes, Msg, Probe_Echo
  "DB_Sim"."Simulation"  BOOL, TRUE: the program says it runs on a simulated CPU (see the safety design, report §3)

The pattern is the usual virtual-commissioning one: the PLC program reads its inputs from "DB_SimIn" ONLY while it runs
simulated; on a real machine the same program reads %I and ignores the DB. ``--real`` plays a server that looks like a
real machine's PLC (no "DB_Sim", another application URI) – the simulator must refuse to write to it.

Every scan (``--cycle`` ms, default 10) reads the inputs, runs the program, writes the outputs with a source time
stamp. Each change of Probe_Seq is logged with the time the scan saw it (``--log``), for the latency measurement.

usage: python plc_server.py [--port 4840] [--cycle 10] [--model gantry|crane] [--real] [--log file.jsonl]
Needs ``asyncua`` (LGPL-3.0-or-later; FreeOpcUa/opcua-asyncio). Stays on the task branch.
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import logging
import os
import sys
import time

from asyncua import Server, ua

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plc_logic as L  # noqa: E402

NS_URI = "http://www.siemens.com/simatic-s7-opcua"
VT = {"bool": ua.VariantType.Boolean, "real": ua.VariantType.Float, "int": ua.VariantType.Int16,
      "dint": ua.VariantType.Int32}


async def main(a):
    logging.basicConfig(level=logging.WARNING)
    server = Server()
    await server.init()
    server.set_endpoint(f"opc.tcp://127.0.0.1:{a.port}")
    if a.real:
        server.set_server_name("Machine PLC (looks real)")
        await server.set_application_uri("urn:machine:plc:line3")
    else:
        server.set_server_name("Simulated PLC (task 0680)")
        await server.set_application_uri("urn:fresing:test:simulated-plc")
    server.set_security_policy([ua.SecurityPolicyType.NoSecurity])
    ns = await server.register_namespace(NS_URI)
    objs = server.nodes.objects

    async def db(name):
        return await objs.add_object(ua.NodeId(f'"{name}"', ns), ua.QualifiedName(name, ns))

    din, dout = await db("DB_SimIn"), await db("DB_SimOut")
    inputs, outputs = {}, {}
    for names, kind in ((L.INPUTS_BOOL, "bool"), (L.INPUTS_REAL, "real"), (L.INPUTS_DINT, "dint")):
        for n in names:
            init = True if n == "EStop_OK" else (False if kind == "bool" else 0)
            v = await din.add_variable(ua.NodeId(f'"DB_SimIn"."{n}"', ns), ua.QualifiedName(n, ns),
                                       ua.Variant(init, VT[kind]))
            await v.set_writable()
            inputs[n] = v
    for names, kind in ((L.OUTPUTS_BOOL, "bool"), (L.OUTPUTS_REAL, "real"), (L.OUTPUTS_INT, "int"),
                        (L.OUTPUTS_DINT, "dint")):
        for n in names:
            outputs[n] = (await dout.add_variable(ua.NodeId(f'"DB_SimOut"."{n}"', ns), ua.QualifiedName(n, ns),
                                                  ua.Variant(False if kind == "bool" else 0, VT[kind])), VT[kind])
    if not a.real:
        dsim = await db("DB_Sim")
        await dsim.add_variable(ua.NodeId('"DB_Sim"."Simulation"', ns), ua.QualifiedName("Simulation", ns),
                                ua.Variant(True, ua.VariantType.Boolean))

    prog = L.Program.default(a.model)
    dt_s = a.cycle / 1000.0
    log = open(a.log, "w") if a.log else None
    last_seq, last = 0, {}
    scan_ms = []
    nxt = time.perf_counter()
    async with server:
        print(f"PLC test server on opc.tcp://127.0.0.1:{a.port} ns={ns} model={a.model} real={a.real}", flush=True)
        while True:
            t0 = time.perf_counter()
            # the server's own address space: reading it costs no network (as the CPU reads its process image)
            vals = {n: await v.read_value() for n, v in inputs.items()}
            out = prog.cycle(vals, dt_s)
            stamp = dt.datetime.now(dt.timezone.utc)
            for n, (node, vt) in outputs.items():
                if last.get(n) != out[n]:                                   # write only what changed (as a PLC's
                    await node.write_value(ua.DataValue(ua.Variant(out[n], vt), SourceTimestamp=stamp,  # OPC UA
                                                        ServerTimestamp=stamp))     # server reports changes only)
                    last[n] = out[n]
            seq = int(vals.get("Probe_Seq", 0))
            if seq != last_seq and log:
                log.write(json.dumps({"seq": seq, "plc_seen": time.time(), "speeds": [out[f"Speed{k}"] for k in L.AXES],
                                      "running": out["Running"]}) + "\n")
                log.flush()
            last_seq = seq
            scan_ms.append((time.perf_counter() - t0) * 1000)
            if len(scan_ms) == 1000:
                scan_ms.sort()
                print(f"scan median {scan_ms[500]:.2f} ms, 95 % {scan_ms[950]:.2f} ms", flush=True)
                scan_ms = []
            nxt += dt_s
            await asyncio.sleep(max(0.0, nxt - time.perf_counter()))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=4840)
    p.add_argument("--cycle", type=float, default=10.0)
    p.add_argument("--model", default="gantry")
    p.add_argument("--real", action="store_true")
    p.add_argument("--log", default="")
    asyncio.run(main(p.parse_args()))
