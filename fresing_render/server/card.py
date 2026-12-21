"""One graphics card's Blender on the server (PROTOTYPE, study 0789), started by receiver.py:

    blender --background --disable-autoexec --python card.py -- <run folder> <package> <card>

It goes through the run's jobs in order: a picture is taken by one card, a film is shared frame by frame
(queue.render_animation with ``share``). It ends when nothing is left for it."""

import importlib
import json
import os
import sys
import threading
import time
import traceback


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    run, package, card = argv[0], argv[1], int(argv[2])
    parent = os.getppid()

    def watch():                                 # the server itself was ended: never go on beside its next start
        while True:
            time.sleep(1.0)
            if os.getppid() != parent:
                os._exit(9)
    if os.name != "nt":
        threading.Thread(target=watch, daemon=True).start()
    import addon_utils
    import bpy
    if "cycles" not in bpy.context.preferences.addons:
        addon_utils.enable("cycles", default_set=False)
    pkg = importlib.import_module(package)
    if not hasattr(bpy.types.Scene, "fresing"):
        pkg.register()
    queue = importlib.import_module(package + ".blender.queue")
    link = importlib.import_module(package + ".blender.server_link")
    with open(os.path.join(run, "manifest.json"), encoding="utf-8") as fh:
        m = json.load(fh)
    claims = os.path.join(run, "claims")
    note = {"pid": os.getpid(), "jobs": {}}

    def put(path, data):
        with open(path + f".{card}.tmp", "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        os.replace(path + f".{card}.tmp", path)

    def write():
        put(os.path.join(run, f"card_{card}.json"), note)

    outside = {k: os.path.join(run, *v.split("/")) for k, v in m.get("outside", {}).items()}
    for job in m["jobs"]:
        jid = job["id"]
        done = os.path.join(claims, f"done_{jid}.json")

        def stop(jid=jid):
            return os.path.exists(os.path.join(run, "stop")) or os.path.exists(os.path.join(run, "stop_" + jid))
        if stop() or os.path.exists(done):
            continue
        share = queue.Share(claims, jid, card)
        if job["kind"] != "ANIMATION" and not share.take("job"):
            continue
        if job["kind"] == "ANIMATION" and share.all_there(os.path.join(run, "out", jid)):
            continue
        st = note["jobs"][jid] = {"status": "RUNNING", "progress": 0.0, "message": "Opening project", "output": ""}
        write()
        last = [0.0]

        def progress(pct, msg, st=st, share=share):
            st.update(progress=round(float(pct), 1), message=msg, per=share.per)
            print(f"[{jid}] {pct:.0f}% {msg}", flush=True)
            if time.time() - last[0] > 0.5:
                last[0] = time.time()
                write()
        full = dict(job, out_dir=os.path.join(run, "out", jid), also_dir="", blend=os.path.join(run, *job["blend"].split("/")),
                    finished_dir=os.path.join(run, "fin", jid) if job.get("customer") else "", share=share)
        try:
            bpy.ops.wm.open_mainfile(filepath=full["blend"], load_ui=False, use_scripts=False)
            threads = int(os.environ.get("FRESING_CARD_THREADS") or 0)
            if threads:                           # the test machine: two cards = two shares of one processor
                bpy.context.scene.render.threads_mode, bpy.context.scene.render.threads = "FIXED", threads
            queue.PATHS_BACK.clear()
            queue.PATHS_BACK.update({v: k for k, v in outside.items()})
            link.put_paths(outside)
            res = queue.run_job(bpy.context.scene, full, progress, stop)
            if res is None:                       # another card has the film's last frames (and makes the video)
                st.update(status="SHARED", message="This card is done with it")
            else:
                out, msg = res if isinstance(res, tuple) else (res, "Saved " + os.path.basename(res))
                rel = os.path.relpath(out, run).replace(os.sep, "/")
                st.update(status="DONE", progress=100.0, message=msg, output=rel)
                put(done, st)
        except queue.Stopped:
            st.update(status="STOPPED", message="Stopped (start the queue again to continue)")
        except Exception as exc:  # noqa: BLE001 - the next job goes on
            traceback.print_exc()
            st.update(status="FAILED", message=str(exc) or exc.__class__.__name__)
        write()
        share.free()
    return 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    if "--" not in sys.argv:
        sys.exit(code)
