"""Task 0589 prototype: an OPC UA test server standing in for a Siemens PLC (no Siemens software).

It publishes a data block "DB_Axes" with four actual positions, the way an S7-1500's own OPC UA server names a DB's
tags (namespace "http://www.siemens.com/simatic-s7-opcua", string node ids such as "DB_Axes"."X_Act"):

  X_Act, Y_Act, Z_Act   REAL, mm     the gantry's three axes
  Carousel_Act          REAL, deg    the tool carousel
  Step                  INT          the step of the simulated sequence (1 … 6)
  Cycle                 DINT         a counter, +1 per sequence cycle
  Clock_ms              DINT         the PLC's own millisecond clock, new every PLC cycle (a heartbeat: the delay is
                                     measured on it, as the axes stand still between moves)

The values move like a small pick-and-place sequence with trapezoid moves (speed and acceleration limits), worked out
every ``--cycle`` ms (default 10 ms, a PLC's cyclic interrupt). Every write carries its source time stamp, so a client
on the same PC can measure the delay. ``--stop-after S`` ends the server after S seconds (a dropped link);
``--pause`` keeps the values still.

usage: python plc_server.py [--port 4840] [--cycle 10] [--stop-after S]
Needs ``asyncua`` (LGPL-3.0-or-later; FreeOpcUa/opcua-asyncio). Stays on the task branch.
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import logging
import math
import time

from asyncua import Server, ua

NS_URI = "http://www.siemens.com/simatic-s7-opcua"

# The sequence: (step, target X, Y, Z mm, carousel deg); each axis moves with its own speed / acceleration.
SEQ = [
    (1, -500.0, -300.0, 0.0, 0.0),      # over the pick place
    (2, -500.0, -300.0, -150.0, 0.0),   # down
    (3, -500.0, -300.0, 0.0, 0.0),      # up
    (4, 400.0, 250.0, 0.0, 120.0),      # across, the carousel indexes one pocket
    (5, 400.0, 250.0, -150.0, 120.0),   # down
    (6, 400.0, 250.0, 0.0, 240.0),      # up, the carousel indexes again
]
VMAX = {"X": 600.0, "Y": 500.0, "Z": 300.0, "C": 180.0}     # mm/s, deg/s
AMAX = {"X": 2000.0, "Y": 1500.0, "Z": 2000.0, "C": 600.0}  # mm/s², deg/s²
DWELL = 0.2                                                 # s between steps


class Axis:
    """A trapezoid move towards a target, stepped by the PLC cycle."""

    def __init__(self, v, a):
        self.p, self.v, self.vmax, self.amax, self.target = 0.0, 0.0, v, a, 0.0

    def step(self, dt_s: float) -> bool:
        d = self.target - self.p
        if abs(d) < 1e-6 and abs(self.v) < 1e-6:
            self.p, self.v = self.target, 0.0
            return True
        stop = self.v * self.v / (2 * self.amax)                 # braking distance
        want = math.copysign(self.vmax, d)
        if abs(d) <= stop + abs(self.v) * dt_s and self.v * d > 0:
            want = 0.0
        dv = max(-self.amax * dt_s, min(self.amax * dt_s, want - self.v))
        self.v += dv
        self.p += self.v * dt_s
        if (self.target - self.p) * d <= 0 and abs(self.v) <= self.amax * dt_s * 2:
            self.p, self.v = self.target, 0.0
            return True
        return False


async def main(args):
    logging.basicConfig(level=logging.WARNING)
    server = Server()
    await server.init()
    server.set_endpoint(f"opc.tcp://127.0.0.1:{args.port}")
    server.set_server_name("Test PLC (task 0589)")
    server.set_security_policy([ua.SecurityPolicyType.NoSecurity])
    ns = await server.register_namespace(NS_URI)
    db = await server.nodes.objects.add_object(ua.NodeId("DB_Axes", ns), ua.QualifiedName("DB_Axes", ns))
    tags = {}
    for name, vt in (("X_Act", ua.VariantType.Float), ("Y_Act", ua.VariantType.Float), ("Z_Act", ua.VariantType.Float),
                     ("Carousel_Act", ua.VariantType.Float), ("Step", ua.VariantType.Int16),
                     ("Cycle", ua.VariantType.Int32),
                     ("Clock_ms", ua.VariantType.Int32)):
        nid = ua.NodeId(f'"DB_Axes"."{name}"', ns)
        tags[name] = (await db.add_variable(nid, ua.QualifiedName(name, ns), ua.Variant(0, vt)), vt)

    axes = {k: Axis(VMAX[k], AMAX[k]) for k in "XYZC"}
    i, wait, cycle = 0, 0.0, 0
    dt_s = args.cycle / 1000.0
    t0 = time.perf_counter()
    nxt = t0
    async with server:
        print(f"PLC test server on opc.tcp://127.0.0.1:{args.port}, ns={ns}, cycle {args.cycle} ms", flush=True)
        while True:
            now = time.perf_counter()
            if args.stop_after and now - t0 > args.stop_after:
                print("stopping (simulated drop)", flush=True)
                break
            step, x, y, z, c = SEQ[i]
            for k, v in zip("XYZC", (x, y, z, c)):
                axes[k].target = v
            if not args.pause:
                done = [axes[k].step(dt_s) for k in "XYZC"]
                if all(done):
                    wait += dt_s
                    if wait >= DWELL:
                        wait, i = 0.0, (i + 1) % len(SEQ)
                        cycle += i == 0
            stamp = dt.datetime.now(dt.timezone.utc)
            vals = {"X_Act": axes["X"].p, "Y_Act": axes["Y"].p, "Z_Act": axes["Z"].p, "Carousel_Act": axes["C"].p,
                    "Step": step, "Cycle": cycle,
                    "Clock_ms": int((now - t0) * 1000) % 2_000_000_000}
            for name, (node, vt) in tags.items():
                await node.write_value(ua.DataValue(ua.Variant(vals[name], vt), SourceTimestamp=stamp,
                                                    ServerTimestamp=stamp))
            nxt += dt_s
            await asyncio.sleep(max(0.0, nxt - time.perf_counter()))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=4840)
    p.add_argument("--cycle", type=float, default=10.0)
    p.add_argument("--stop-after", type=float, default=0.0)
    p.add_argument("--pause", action="store_true")
    asyncio.run(main(p.parse_args()))
