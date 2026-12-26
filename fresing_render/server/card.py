"""One graphics card's Blender on the server (task 0878a), started by farm.py:

    blender --background --disable-autoexec --python card.py -- <run folder> <package> <card>

It goes through the run's jobs in order: a picture is made by one card, a film is shared frame by frame (``share.py``,
``queue._film``). It ends when nothing is left for it. What it does stands in ``card_<n>.json``: each job's words, the
frames it made, and how long it may be silent (``quiet``) – long while a project opens, is built or the video is made,
shorter once frames come – so that farm.py sees a Blender that hangs."""

import importlib
import json
import os
import sys
import threading
import time
import traceback

QUIET = float(os.environ.get("FRESING_CARD_QUIET") or 1800.0)


def _watch() -> None:
    """The server program was ended, however: never go on beside its next start."""
    try:
        while os.read(0, 1):
            pass
    except OSError:
        pass
    os._exit(9)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    run, package, card = argv[0], argv[1], int(argv[2])
    if os.environ.get("FRESING_CARD_PIPE"):
        threading.Thread(target=_watch, daemon=True).start()
    import bpy

    import addon_utils
    if "cycles" not in bpy.context.preferences.addons:
        addon_utils.enable("cycles", default_set=False)
    pkg = importlib.import_module(package)
    if not hasattr(bpy.types.Scene, "fresing"):
        pkg.register()
    queue = importlib.import_module(package + ".blender.queue")
    qw = importlib.import_module(package + ".core.queue_words")
    link = importlib.import_module(package + ".blender.server_link")
    sh = importlib.import_module(package + ".server.share")
    words = importlib.import_module(package + ".core.picture_file").words
    with open(os.path.join(run, "manifest.json"), encoding="utf-8") as fh:
        m = json.load(fh)
    link.use_folders(run, os.path.join(run, f"tmp_{card}"))
    claims = os.path.join(run, "claims")
    note = {"pid": os.getpid(), "made": 0, "failed": False, "quiet": QUIET, "jobs": {}}

    def write():
        sh.put_json(os.path.join(run, f"card_{card}.json"), note)

    for job in m["jobs"]:
        jid = job["id"]
        done, out_dir = os.path.join(claims, f"done_{jid}.json"), os.path.join(run, "out", jid)

        def stop(jid=jid):
            return os.path.exists(os.path.join(run, "stop")) or os.path.exists(os.path.join(run, "stop_" + jid))
        if stop() or os.path.exists(done):
            continue
        share = sh.Share(claims, jid, card)
        film = job["kind"] == "ANIMATION"
        if share.fell():
            continue
        if share.over_for_others(out_dir) if film else not share.take("job"):
            continue
        made0 = note["made"]
        st = note["jobs"][jid] = {"status": "RUNNING", "progress": 0.0, "message": qw.OPENING, "output": ""}
        note["quiet"] = QUIET
        write()
        last = [0.0, ""]

        def progress(pct, msg, st=st, share=share, made0=made0, last=last):
            st.update(progress=round(float(pct), 1), message=msg, per=share.per)
            note["made"] = made0 + share.made
            note["quiet"] = max(QUIET / 3.0, 10.0 * share.per) if share.per and pct < 95 else QUIET
            print(f"[{jid}] {pct:.0f}% {msg}", flush=True)
            kind = "".join(c for c in msg if not c.isdigit())
            if time.time() - last[0] > 0.5 or kind != last[1]:
                last[:] = time.time(), kind
                write()
        full = dict(job, out_dir=out_dir, also_dir="", share=share if film else None,
                    finished_dir=os.path.join(run, "fin", jid) if job.get("customer") else "")
        try:
            os.makedirs(out_dir, exist_ok=True)
            bpy.ops.wm.open_mainfile(filepath=os.path.join(run, *job["blend"].split("/")), load_ui=False,
                                     use_scripts=False)
            link.put_paths(m["outside"][job["blend"]], run)
            threads = int(os.environ.get("FRESING_CARD_THREADS") or 0)
            if threads:
                r = bpy.context.scene.render
                r.threads_mode, r.threads = "FIXED", threads
            res = queue.run_job(bpy.context.scene, full, progress, stop)
            if res is None:                       # another card has the film's last frames, or makes the video
                st.update(status="SHARED", message="This card is done with it")
            else:
                out, msg = res if isinstance(res, tuple) else (res, "Saved " + os.path.basename(res))
                st.update(status="DONE", progress=100.0, message=msg,
                          output=os.path.relpath(out, run).replace(os.sep, "/") if out else "", begun=True)
                sh.put_json(done, st)
        except queue.Stopped as exc:              # with its reason when the server's disk is full
            st.update(status="STOPPED", message=str(exc))
        except Exception as exc:  # noqa: BLE001 - the next job goes on
            traceback.print_exc()
            st.update(status="FAILED", message=f"Not finished on the server: {words(exc)}" if isinstance(exc, OSError)
                      else str(exc) or type(exc).__name__)
            note["failed"] = True
        note["made"] = made0 + share.made
        share.free()
        write()
    return 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    if "--" not in sys.argv:
        sys.exit(code)
