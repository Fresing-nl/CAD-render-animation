"""Task 0750 prototype – a stand-in for the running app: Blender (bpy module) with the test crane, the AI link of
``app_link.py`` polled as the app's timer would, and a control socket for the tests (the clicks on the cards).

    ~/venv/bin/python app_run.py --link <folder> --ctl <unix socket> [--project crane-a]

Control (one JSON per line): {"state": 1} · {"accept": cid} · {"accept_all": 1} · {"skip": cid} · {"lock": bool} ·
{"busy": "Rendering 12 of 120"} · {"freeze": seconds} (the app's main thread is blocked) · {"focus": 1} · {"quit": 1}
"""
from __future__ import annotations

import argparse
import json
import os
import select
import socket
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROTO = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(PROTO, "..", "..", ".."))
sys.path[:0] = [HERE, PROTO, REPO]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--link", required=True)
    ap.add_argument("--ctl", required=True)
    ap.add_argument("--project", default="crane")
    a = ap.parse_args()
    import bpy
    import helper as H
    import tools_v1 as T
    import app_link
    H.use_tools(T)
    sc = H.fresh_project(bpy, "crane", client_view=False)
    h = H.Helper(bpy, sc)
    from fresing_render.blender import workspaces
    state = {"busy": ""}

    def run(name, args):
        return h.call(name, args)

    link = app_link.Link(a.link, T.TOOLS, T.SYSTEM, run, locked=lambda: workspaces.locked(sc),
                         busy=lambda: state["busy"], project=lambda: a.project + ".blend").start()
    if os.path.exists(a.ctl):
        os.unlink(a.ctl)
    ctl = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    ctl.bind(a.ctl)
    ctl.listen(4)
    print("READY", link.port, flush=True)

    def snapshot():
        js = sorted(j.name for j in sc.fresing.joints)
        return {"joints": js, "objects": len(bpy.data.objects), "cameras": len([o for o in bpy.data.objects
                                                                                  if o.type == "CAMERA"]),
                "cards": [{"id": c.id, "tool": c.tool, "title": c.title, "helper": getattr(c, "helper", "")} for c in link.cards.values()],
                "log": link.log[-20:], "locked": bool(workspaces.locked(sc)), "connections": len(link.conns)}

    while True:
        link.poll(0.05)
        r, _, _ = select.select([ctl], [], [], 0)
        if not r:
            continue
        conn, _ = ctl.accept()
        msg = json.loads(conn.makefile("rb").readline() or b"{}")
        out = {"ok": True}
        if "state" in msg:
            out = snapshot()
        elif "accept" in msg:
            out = {"ok": link.accept(msg["accept"])}
        elif "accept_all" in msg:
            link.accept_all()
        elif "skip" in msg:
            out = {"ok": link.skip(msg["skip"])}
        elif "lock" in msg:
            (workspaces.switch(sc, "client") if msg["lock"] else workspaces.use_all(sc))
            out = {"locked": bool(workspaces.locked(sc))}
        elif "busy" in msg:
            state["busy"] = msg["busy"]
        elif "focus" in msg:
            link.focus()
        conn.sendall((json.dumps(out, default=str) + "\n").encode())
        conn.close()
        if "freeze" in msg:
            time.sleep(float(msg["freeze"]))
        if "quit" in msg:
            link.stop()
            return


if __name__ == "__main__":
    main()
