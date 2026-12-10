"""Study 0597 W: small trial renders while developing (<= 640 x 360, <= 16 samples, 2 threads on cores 2,3).

    taskset -c 2,3 ~/venv/bin/python tasks/0597/wake/trial.py <work> [today|round2] [tag] [view,view…] [straight|turn:<seconds>]
"""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene2 as S2  # noqa: E402
import shader2  # noqa: E402
import wake2 as W  # noqa: E402

VIEWS = {   # eye, at (m; x to the bow from the transom, z above the water), lens
    "aft": ((-150.0, -90.0, 55.0), (30.0, 0.0, 0.0), 28.0),
    "aft_far": ((230.0, -130.0, 120.0), (-260.0, 20.0, 0.0), 24.0),
    "stern": ((-70.0, -32.0, 26.0), (-8.0, 0.0, 0.0), 30.0),
    "top": ((-240.0, 0.0, 420.0), (-240.0, 0.1, 0.0), 24.0),
}


VIEWS.update({
    "drone": ((-160.0, -780.0, 430.0), (-130.0, 40.0, 0.0), 24.0),
    "drone_top": ((-130.0, 60.0, 900.0), (-130.0, 60.1, 0.0), 24.0),
})


def main(work, mode="round2", tag="", views="aft", scn="straight", w=640, h=360, samples=12, T=600.0, knots=10.0):
    import scenarios
    for k, v in json.loads(os.environ.get("W_OVERRIDE", "{}")).items():      # e.g. {"shader2.DAMP_TO": 60}
        mod, name = k.split(".")
        setattr({"shader2": shader2, "wake2": W}[mod], name, tuple(v) if isinstance(v, list) else v)
    sc = S2.open_project(os.path.join(work, "ship", os.environ.get("W_BLEND", "prepared_low.blend")))
    out = os.path.join(HERE, "trials")
    lvl = S2.waterline(sc)
    hl = S2.layout(sc)["hl"]
    S2.cycles(sc, w, h, samples, threads=2)
    notes = {}
    moving = scn.startswith("turn")
    if moving:
        T = float(scn.split(":")[1])
        tr = scenarios.turn(hl, knots)
    else:
        tr = scenarios.straight(hl, knots, T)
    m = None
    if mode == "round2":
        sx, sy = tr.stern(hl)
        m = W.passage_map(tr.t, sx, sy, tr.u, texel=1.0, extend=2 * hl)
        notes["map"] = m.info
        cfg = S2.round2_cfg(sc, m, os.path.join(work, "maps"), scn.split(":")[0], moving=moving)
        t0 = time.perf_counter()
        mat = shader2.install(sc, cfg)
        notes["install_s"] = round(time.perf_counter() - t0, 2)
        notes["nodes"] = shader2.node_counts(mat)
        shader2.set_channels(sc, snow=float(m.s_at(T)))
    elif mode == "today_moving":
        shader2.install(sc, {"mode": "today_moving"})
    if moving:
        ship = S2.Ship(sc)
        ship.set(tr, m, T)
    S2.set_time(sc, T)
    for view in views.split(","):
        eye, at, lens = VIEWS[view]
        S2.camera(sc, (eye[0], eye[1], lvl + eye[2]), (at[0], at[1], lvl + at[2]), lens=lens)
        name = f"{view}_{mode}{('_' + tag) if tag else ''}.jpg"
        notes[view + "_render_s"] = S2.render(sc, os.path.join(out, name))
    print(json.dumps(notes), flush=True)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.endswith(".py")]
    main(*a[:5])
