"""Study 0597 W: every final picture of the wake page, from scratch – today's app next to round 2, same camera,
same sea – and the time-lapse clip. Each render's seconds, samples, size and threads go into results/renders.json.

    ~/venv/bin/python tasks/0597/wake/render_final.py <work folder> [--scale 1.0] [--samples 24] [--threads 0]
        [--only aft_day,stern_close,…,clip] [--quality LOW|MEDIUM] [--clip 960x540] [--clip-samples 12]
        [--clip-every 1]

``<work folder>`` holds what is made on the way (the ship's and the boats' projects, the passage maps, lossless
renders, the clip's frames); the pictures go to tasks/0597/wake/img/ (JPEG + a 100 % crop as PNG), the clip too.
A trial at small size: ``--scale 0.25 --samples 8 --threads 2 --clip 320x180 --clip-every 40``.

The pictures (2560 x 1440 at scale 1):
  aft_day, aft_overcast  the demo ship, 10 kn for 10 minutes straight on the North Sea type, seen from high off the
                         bow quarter looking aft: the trail leads away to the horizon
  stern_close            close over the stern: the propellers' churn
  top_turn               from a drone 400 m up: 90 s straight, a 90° turn (radius 300 m), 45 s straight, slowing to a
                         stop – the moment 18 s after she stopped. "Today" = the app's own water with its wake fed the
                         moved hull's place, heading and speed at that moment (the app itself cannot move a vessel)
  fast_day               the invented 9 m RIB: today Ahead 20 kn (the app's limit), round 2 at 25 kn
  clip (turn.mp4)        the turn as a time-lapse (x24: a frame = 2 s), today left, round 2 right
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SHIP_VIEWS = {   # eye, at (m; x from the transom to the bow, z above the water), lens
    "aft": ((230.0, -130.0, 120.0), (-260.0, 20.0, 0.0), 24.0),
    "stern": ((-70.0, -32.0, 26.0), (-8.0, 0.0, 0.0), 30.0),
    "drone": ((-190.0, -760.0, 400.0), (-170.0, 40.0, 0.0), 20.0),
}
PICTURES = {     # kind, scenario, moment (s), weather, view, crop centre (share of the picture)
    "aft_day": ("ship", "straight", 600.0, "CLEAR_DAY", "aft", (0.50, 0.45)),
    "aft_overcast": ("ship", "straight", 600.0, "OVERCAST", "aft", (0.50, 0.45)),
    "stern_close": ("ship", "straight", 600.0, "CLEAR_DAY", "stern", (0.42, 0.60)),
    "top_turn": ("ship", "turn", 290.0, "CLEAR_DAY", "drone", (0.52, 0.52)),
    "fast_day": ("rib", "fast", 150.0, "CLEAR_DAY", "wide", (0.42, 0.55)),
}
CLIP_SPEED, CLIP_FPS = 24.0, 12


def _ensure(work: str, args) -> dict:
    """The projects: made once per work folder (the ship ~1 min, a boat ~5 s)."""
    out = {}
    py = sys.executable
    ship = os.path.join(work, "ship", "ship.json")
    if not os.path.isfile(ship):
        t0 = time.time()
        subprocess.run([py, os.path.join(HERE, "make_ship.py"), os.path.join(work, "ship")], check=True,
                       stdout=subprocess.DEVNULL)
        out["make_ship_s"] = round(time.time() - t0, 1)
    with open(ship, encoding="utf-8") as fh:
        info = json.load(fh)
    out["ship_blend"] = info.get("path") or _find_blend(os.path.join(work, "ship"))
    for kind in ("rib",):
        if not os.path.isfile(os.path.join(work, "boat", f"boat_{kind}.blend")):
            subprocess.run([py, os.path.join(HERE, "make_boat.py"), os.path.join(work, "boat"), kind], check=True,
                           stdout=subprocess.DEVNULL)
    return out


def _find_blend(folder: str) -> str:
    for root, _d, files in os.walk(folder):
        for f in files:
            if f.endswith(".blend") and "prepared" not in f:
                return os.path.join(root, f)
    raise RuntimeError("no ship project in " + folder)


def _ship_scene(work, blend, scn, T, weather, mode, quality, knots=10.0):
    """(scene, ship or None, notes) of one ship picture."""
    import scenarios
    import scene2 as S2
    import shader2
    import wake2 as W
    sc = S2.open_project(blend)
    notes = S2.prepare(sc, weather=weather, knots=knots, quality=quality, cache=os.path.join(work, "cache"))
    hl = S2.layout(sc)["hl"]
    tr = scenarios.straight(hl, knots, T) if scn == "straight" else scenarios.turn(hl, knots)
    moving = scn != "straight"
    m = None
    if mode == "round2":
        sx, sy = tr.stern(hl)
        m = W.passage_map(tr.t, sx, sy, tr.u, texel=1.0, extend=2 * hl)
        notes["map"] = m.info
        cfg = S2.round2_cfg(sc, m, os.path.join(work, "maps"), scn, moving=moving)
        t0 = time.perf_counter()
        mat = shader2.install(sc, cfg)
        notes["install_s"] = round(time.perf_counter() - t0, 1)
        notes["nodes"] = shader2.node_counts(mat)
        shader2.set_channels(sc, snow=float(m.s_at(T)))
    elif moving:
        shader2.install(sc, {"mode": "today_moving"})
    ship = None
    if moving:
        ship = S2.Ship(sc)
        ship.set(tr, m, T)
    S2.set_time(sc, T)
    return sc, ship, notes, tr, m


def picture(work, blend, name, mode, args) -> dict:
    import bpy
    import scene2 as S2
    kind, scn, T, weather, view, crop = PICTURES[name]
    w, h = int(round(2560 * args.scale)), int(round(1440 * args.scale))
    t0 = time.perf_counter()
    if kind == "ship":
        sc, _ship, notes, _tr, _m = _ship_scene(work, blend, scn, T, weather, mode, args.quality)
        lvl = S2.waterline(sc)
        eye, at, lens = SHIP_VIEWS[view]
        S2.camera(sc, (eye[0], eye[1], lvl + eye[2]), (at[0], at[1], lvl + at[2]), lens=lens)
    else:
        import fast
        sc, _ship, notes = fast.setup(work, kind, mode, weather, seconds=T)
        fast.view(sc, view)
    S2.cycles(sc, w, h, args.samples, threads=args.threads)
    st = sc.render.image_settings
    st.file_format, st.color_mode, st.color_depth, st.compression = "PNG", "RGB", "8", 15
    os.makedirs(os.path.join(work, "final"), exist_ok=True)
    png = os.path.join(work, "final", f"{mode}_{name}.png")
    notes["setup_s"] = round(time.perf_counter() - t0, 1)
    notes["render_s"] = S2.render(sc, png)
    notes.update(picture=name, mode=mode, width=w, height=h, samples=args.samples, denoise=True,
                 threads=args.threads or os.cpu_count(), quality=args.quality, engine="Cycles, processor",
                 file=f"img/{mode}_{name}.jpg", crop=f"img/crop_{mode}_{name}.png")
    from PIL import Image
    im = Image.open(png).convert("RGB")
    os.makedirs(os.path.join(HERE, "img"), exist_ok=True)
    im.save(os.path.join(HERE, "img", f"{mode}_{name}.jpg"), quality=92)
    cw, ch = min(1280, w), min(720, h)
    x0 = int(min(max(crop[0] * w - cw / 2, 0), w - cw))
    y0 = int(min(max(crop[1] * h - ch / 2, 0), h - ch))
    im.crop((x0, y0, x0 + cw, y0 + ch)).save(os.path.join(HERE, "img", f"crop_{mode}_{name}.png"))
    bpy.ops.wm.read_factory_settings(use_empty=True)       # (the next picture starts from scratch)
    return notes


def clip(work, blend, args) -> dict:
    """turn.mp4: both modes rendered frame by frame (a frame = 2 s of the sail), put side by side with the elapsed
    time, then ffmpeg."""
    import scenarios
    import scene2 as S2
    from PIL import Image, ImageDraw, ImageFont
    cw, ch = (int(v) for v in args.clip.split("x"))
    step = CLIP_SPEED / CLIP_FPS
    folder = os.path.join(work, "clip")
    os.makedirs(folder, exist_ok=True)
    notes = {"width": 2 * cw, "height": ch, "each_side": [cw, ch], "samples": args.clip_samples, "fps": CLIP_FPS,
             "speed": CLIP_SPEED, "threads": args.threads or os.cpu_count(), "seconds_per_frame": {}}
    n = None
    for mode in ("today", "round2"):
        sc, ship, _notes, tr, m = _ship_scene(work, blend, "turn", 0.0, "CLEAR_DAY", mode, args.quality)
        lvl = S2.waterline(sc)
        eye, at, lens = SHIP_VIEWS["drone"]
        S2.camera(sc, (eye[0], eye[1], lvl + eye[2]), (at[0], at[1], lvl + at[2]), lens=lens)
        S2.cycles(sc, cw, ch, args.clip_samples, threads=args.threads)
        n = int(tr.t[-1] / step) + 1
        times = []
        for k in range(0, n, args.clip_every):
            t = k * step
            ship.set(tr, m, t)
            S2.set_time(sc, t)
            times.append(S2.render(sc, os.path.join(folder, f"{mode}_{k:04d}.jpg")))
        notes["seconds_per_frame"][mode] = round(sum(times) / len(times), 1)
        notes["frames_rendered"] = len(times)
    notes["frames"] = n
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", max(ch // 22, 10))
    except OSError:
        font = ImageFont.load_default()
    shown = 0
    for k in range(0, n, args.clip_every):
        a = Image.open(os.path.join(folder, f"today_{k:04d}.jpg")).convert("RGB")
        b = Image.open(os.path.join(folder, f"round2_{k:04d}.jpg")).convert("RGB")
        both = Image.new("RGB", (2 * cw, ch))
        both.paste(a, (0, 0))
        both.paste(b, (cw, 0))
        dr = ImageDraw.Draw(both)
        t = k * step
        pad = ch // 40
        for x, text in ((pad, "Today's app"), (cw + pad, "Round 2")):
            dr.text((x, pad), text, font=font, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        dr.text((pad, ch - pad - font.size - 2), f"{int(t // 60)} min {int(t % 60):02d} s   x{int(CLIP_SPEED)} speed",
                font=font, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        dr.line([(cw, 0), (cw, ch)], fill=(255, 255, 255), width=1)
        both.save(os.path.join(folder, f"both_{shown:04d}.png"))
        shown += 1
    out = os.path.join(HERE, "img", "turn.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fps = CLIP_FPS if args.clip_every == 1 else 2
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i",
                    os.path.join(folder, "both_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                    out], check=True)
    notes.update(file="img/turn.mp4", megabytes=round(os.path.getsize(out) / 1e6, 2), clip_seconds=round(shown / fps, 1))
    return notes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--only", default="")
    ap.add_argument("--quality", default="LOW")
    ap.add_argument("--clip", default="960x540")
    ap.add_argument("--clip-samples", type=int, default=12)
    ap.add_argument("--clip-every", type=int, default=1)
    ap.add_argument("--results", default=os.path.join(HERE, "results", "renders.json"))
    args = ap.parse_args([a for a in sys.argv[1:] if not a.endswith(".py")])
    work = os.path.abspath(args.work)
    import scene2 as S2
    made = _ensure(work, args)
    blend = made["ship_blend"]
    want = [s for s in args.only.split(",") if s] or list(PICTURES) + ["clip"]
    res = {}
    if os.path.isfile(args.results):
        with open(args.results, encoding="utf-8") as fh:
            res = json.load(fh)
    res.setdefault("pictures", {})
    res["machine"] = {"cores": os.cpu_count(), "note": "Claude Code web machine, no graphics card"}
    res.update({k: v for k, v in made.items() if k.endswith("_s")})
    for name in want:
        if name == "clip":
            res["clip"] = clip(work, blend, args)
        else:
            for mode in ("today", "round2"):
                res["pictures"][f"{mode}_{name}"] = picture(work, blend, name, mode, args)
                print(name, mode, res["pictures"][f"{mode}_{name}"]["render_s"], "s", flush=True)
        S2.save_json(args.results, res)
    print("done:", args.results)


if __name__ == "__main__":
    main()
