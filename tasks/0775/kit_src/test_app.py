"""Task 0775 test stand-in for the running app: Blender 5.2.3 as a module with the app, the crane as the Learning hub
builds it (its lesson's joints), and the M0 add-on (m0_link.py) loaded and switched on, its link polled as the add-on's
timer does. A control socket lets the tests click the card (as 0750's app_run.py).

    ~/venv/bin/python test_app.py --link <folder> --ctl <unix socket>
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
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, REPO]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--link", required=True)
    ap.add_argument("--ctl", required=True)
    a = ap.parse_args()
    os.environ["FRESING_M0_LINK_DIR"] = a.link
    import bpy
    import addon_utils
    import fresing_render
    from fresing_render.blender import lesson, tour, workspaces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    path = next(m for m in tour.SETS["crane"].models if m.lower().endswith((".step", ".stp")))
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    workspaces.use_all(sc)
    lesson.run(sc, "crane")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.link, "..", "m0 test crané.blend"))
    import m0_link
    m0_link.register()
    m0_link.switch(True)
    lk = m0_link.link()
    if os.path.exists(a.ctl):
        os.unlink(a.ctl)
    ctl = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    ctl.bind(a.ctl)
    ctl.listen(4)
    print("READY", lk.port, flush=True)

    def joint(name):
        j = next((j for j in sc.fresing.joints if j.name == name), None)
        return None if j is None else {"use": j.use_limits, "rot": [round(j.rot_min, 5), round(j.rot_max, 5)],
                                        "slide": [round(j.slide_min, 5), round(j.slide_max, 5)], "kind": j.kind}

    while True:
        if m0_link.link():
            m0_link.link().poll(0.05)
        else:
            time.sleep(0.05)
        r, _, _ = select.select([ctl], [], [], 0)
        if not r:
            continue
        conn, _ = ctl.accept()
        msg = json.loads(conn.makefile("rb").readline() or b"{}")
        lk = m0_link.link()
        out = {"ok": True}
        if "state" in msg:
            out = {"joints": [j.name for j in sc.fresing.joints], "cards": [
                {"id": c.id, "tool": c.tool, "title": c.title, "client": c.client} for c in (lk.cards.values() if lk else [])],
                "log": lk.log[-30:] if lk else [], "counts": lk.counts if lk else {}}
        elif "joint" in msg:
            out = {"joint": joint(msg["joint"])}
        elif "accept" in msg:
            out = {"ok": lk.accept(msg["accept"])}
        elif "skip" in msg:
            out = {"ok": lk.skip(msg["skip"])}
        elif "lock" in msg:
            (workspaces.switch(sc, "client") if msg["lock"] else workspaces.use_all(sc))
            out = {"locked": m0_link.client_view_locked()}
        elif "off" in msg:
            m0_link.switch(False)
        elif "report" in msg:
            out = {"text": m0_link.report_text()}
        conn.sendall((json.dumps(out, default=str) + "\n").encode())
        conn.close()
        if "quit" in msg:
            m0_link.switch(False)
            return


if __name__ == "__main__":
    main()
