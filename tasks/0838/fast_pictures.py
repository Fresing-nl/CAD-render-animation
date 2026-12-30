"""Task 0838d: the pictures and measurements of the fast boat – the invented RIB and crew boat of ``tasks/0597/wake/make_boat.py``.

    ~/venv/bin/python tasks/0838/fast_pictures.py <work> <rib|crew> <knots> <side|behind|…> <day|overcast> <out.jpg> [width] [samples]

``<work>/boat/boat_<kind>.blend`` first: ``make_boat.py <work>/boat <kind>``. The app does all of it: only its own settings.
"""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "0597", "wake"))
import scene2 as S2  # noqa: E402

# eye, at: x half lengths / half beams-free metres of the boat's size (hl), z up; the bow to +x, x = 0 the middle
VIEWS = {
    "side": ((-0.9, -4.6, 0.62), (-0.9, 0.0, 0.05), 40.0),
    "behind": ((-6.2, -1.7, 1.55), (-1.4, 0.0, 0.0), 35.0),
    "quarter": ((-5.0, -3.6, 1.5), (-1.3, 0.0, 0.0), 35.0),
    "bow": ((4.2, -3.0, 0.9), (0.0, 0.0, 0.05), 40.0),
    "close": ((-3.3, -1.5, 1.0), (-1.3, 0.0, 0.0), 32.0),
    "high": ((-9.0, -3.0, 9.0), (-5.0, 0.0, 0.0), 30.0),
    # round 2
    "top": ((-5.0, -0.4, 13.0), (-5.0, 0.0, 0.0), 28.0),               # straight down: about eight lengths
    "trail": ((5.0, -8.0, 6.0), (-11.0, 1.0, 0.0), 26.0),               # along the whole wake
    "deck": ((-0.55, 0.0, 0.42), (-12.0, 0.0, -0.6), 26.0),             # standing at the stern, looking back
    "shiptop": ((-1.6, -0.3, 6.4), (-1.6, 0.0, 0.0), 28.0),
    "shipbow": ((2.6, -2.3, 1.1), (0.45, 0.0, 0.0), 40.0),
    "shipaft": ((-6.0, -3.2, 2.4), (-1.0, 0.0, 0.0), 32.0),
}


def scene(work, kind, knots, light="day", sea=os.environ.get("SEA", "FJORD"), frame=241):
    sc = S2.open_project(os.path.join(work, "boat", f"boat_{kind}.blend"))
    with open(os.path.join(work, "boat", f"boat_{kind}.json"), encoding="utf-8") as fh:
        sc.fresing.water_level = -float(json.load(fh)["low"])      # (the study's maker left it at 0: why its boats stood
    #                                                                 on their outboards)
    S2.prepare(sc, sea_type=sea, knots=float(knots), weather="OVERCAST" if light == "overcast" else "CLEAR_DAY",
               quality=os.environ.get("SEA_QUALITY", "LOW"), cache=os.path.join(work, "cache"), overrides={"bow": "POS_X"})
    sc.render.fps, sc.render.fps_base = 24, 1.0
    sc.frame_set(frame)
    return sc


def look(sc, view):
    from fresing_render.blender import cameras
    lay = S2.layout(sc)
    hl = float(lay["hl"])
    lvl = S2.waterline(sc)
    sea = S2.shader2.sea_object(sc).matrix_world.translation
    mx, my = sea.x + lay["mid"][0], sea.y + lay["mid"][1]
    eye, at, lens = VIEWS[view]
    cam = S2.camera(sc, (mx + eye[0] * hl, my + eye[1] * hl, lvl + eye[2] * hl),
                    (mx + at[0] * hl, my + at[1] * hl, lvl + at[2] * hl), lens=lens)
    if hasattr(cameras, "update_pixel_angle"):
        cameras.update_pixel_angle(sc)
    return cam


def main(work, kind, knots, views, light, out, width=960, samples=24):
    t0 = time.time()
    sc = scene(work, kind, knots, light)
    notes = {"set_up_s": round(time.time() - t0, 1)}
    try:
        from fresing_render.blender import wake_fast
        b = wake_fast.boat(sc)
        notes["boat"] = b and wake_fast.core.to_dict(b)
        p = wake_fast.now(sc)
        notes["pose"] = [round(math.degrees(p.trim), 2), round(p.rise, 3), round(p.depth, 3)]
        notes["words"] = wake_fast.words(sc)
    except ImportError:
        pass
    S2.cycles(sc, int(width), int(width) * 9 // 16, int(samples))
    for v in views.split(","):
        look(sc, v)
        path = out.replace("%", v)
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        notes[v] = S2.render(sc, path)
    print(json.dumps(notes, indent=1), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
