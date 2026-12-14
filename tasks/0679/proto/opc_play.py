"""Task 0679 prototype: the stand-in player follows 0589's OPC UA test server – reading only.

  python3 ../../0589/proto/plc_server.py --port 4840 &          (0589's server: the gantry's sequence, 10 ms cycle)
  PYTHONPATH=<pylib> python3 opc_play.py <out dir> --seconds 15 --rate 60 --pictures <dir>

The player knows nothing of the gantry but the export: the endpoint, the namespace and the tag map come from
``machine.json`` (``signals``). A helper thread holds an asyncua subscription (no write call exists in this file); the
main loop takes the newest tags ``--rate`` times a second, sets the joints by the map, works out every node's world
matrix (what an engine does before it draws), and records the delay from the PLC's source time stamp of the heartbeat
tag to the moment the new joint values are in place. With ``--pictures`` it draws two poses (two different steps of
the sequence) in software.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from player import Machine, draw  # noqa: E402


class Link:
    def __init__(self, url, ns_uri, tags, sample_ms=10, publish_ms=10):
        self.url, self.ns_uri, self.tags = url, ns_uri, tags
        self.sample_ms, self.publish_ms = sample_ms, publish_ms
        self.lock = threading.Lock()
        self.values = {}
        self.state = "connecting"
        self.n = 0
        self.stop = False
        threading.Thread(target=lambda: asyncio.run(self._main()), daemon=True).start()

    def datachange_notification(self, node, val, data):
        mi = data.monitored_item.Value
        src = mi.SourceTimestamp.timestamp() if mi.SourceTimestamp else time.time()
        with self.lock:
            self.values[self.names[node.nodeid.to_string()]] = (float(val), src, time.time())
            self.n += 1

    async def _main(self):
        from asyncua import Client
        while not self.stop:
            try:
                c = Client(self.url, timeout=2)
                await c.connect()
                try:
                    ns = await c.get_namespace_index(self.ns_uri)
                    nodes = [c.get_node(f"ns={ns};s={t}") for t in self.tags]
                    self.names = {n.nodeid.to_string(): t for n, t in zip(nodes, self.tags)}
                    sub = await c.create_subscription(self.publish_ms, self)
                    await sub.subscribe_data_change(nodes, sampling_interval=self.sample_ms)
                    self.state = "live"
                    while not self.stop:
                        await asyncio.sleep(0.5)
                        await c.check_connection()
                finally:
                    try:
                        await asyncio.wait_for(c.disconnect(), 1.0)
                    except Exception:
                        pass
            except Exception:
                self.state = "lost"
                await asyncio.sleep(1.0)

    def snapshot(self):
        with self.lock:
            return dict(self.values), self.state


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--seconds", type=float, default=15.0)
    ap.add_argument("--rate", type=float, default=60.0)
    ap.add_argument("--pictures", default="")
    a = ap.parse_args()
    t0 = time.time()
    m = Machine(a.out)
    load_s = time.time() - t0
    sig = m.doc["signals"]
    tags = [x["tag"] for x in sig["map"]]
    beat = next(x["tag"] for x in sig["map"] if x.get("heartbeat"))
    link = Link(sig["source"]["endpoint"], sig["source"]["namespace"], tags)
    t_live = time.time()
    while link.state != "live" and time.time() - t_live < 10:
        time.sleep(0.05)
    connect_s = time.time() - t_live
    delays, frame_ms, steps_seen, pics = [], [], {}, []
    end = time.time() + a.seconds
    last_beat = None
    while time.time() < end:
        tick = time.time()
        vals, state = link.snapshot()
        m.set_tags({k: v[0] for k, v in vals.items()})
        m.world()                                        # every node's matrix: the engine's work before drawing
        done = time.time()
        if beat in vals and vals[beat][1] != last_beat:
            last_beat = vals[beat][1]
            delays.append((done - vals[beat][1]) * 1000)
        frame_ms.append((done - tick) * 1000)
        step = next((v[0] for k, v in vals.items() if k.endswith('"Step"')), None)
        if (a.pictures and step is not None and int(step) in (2, 5) and int(step) not in steps_seen
                and m.joints.get("Z", {}).get("value", 0) < -0.149):      # at the bottom of the move down
            steps_seen[int(step)] = {j: round(x["value"], 4) for j, x in m.joints.items()}
            pics.append((int(step), {k: v[0] for k, v in vals.items()}))
        time.sleep(max(0.0, 1.0 / a.rate - (time.time() - tick)))
    link.stop = True
    res = {"model load s": round(load_s, 3), "connect s": round(connect_s, 2), "notifications": link.n,
           "frames": len(frame_ms), "frame work ms (median)": round(statistics.median(frame_ms), 3),
           "delay heartbeat source → joints in place ms": {
               "n": len(delays), "median": round(statistics.median(delays), 1),
               "p95": round(sorted(delays)[int(0.95 * len(delays)) - 1], 1), "max": round(max(delays), 1)},
           "poses": steps_seen, "writes to the server": 0}
    if a.pictures:
        os.makedirs(a.pictures, exist_ok=True)
        for step, tagvals in pics:
            m.set_tags(tagvals)
            draw(m, os.path.join(a.pictures, f"opc_step{step}.png"))
    print(json.dumps(res, indent=1))
    with open(os.path.join(a.out, "opc_play.json"), "w") as fh:
        json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
