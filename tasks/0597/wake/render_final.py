"""Study 0597 W: every final picture of the wake page, from scratch – today's app next to round 2, same camera,
same sea, same speed – and the time-lapse clip. Each render's seconds, samples, size and threads go into
results/renders_final.json.

    taskset -c 1-3 ~/venv/bin/python tasks/0597/wake/render_final.py <work folder> [--scale 1.0] [--samples 24]
        [--threads 3] [--only aft_day,top_turn,…,clip] [--clip 854x480] [--clip-samples 10] [--clip-every 1]
        [--clip-modes round2] [--results <file>] [--moire] [--recrop]

``<work folder>`` holds what is made on the way (the ship's and the boat's projects, the passage maps, lossless
renders, the clip's frames); the pictures go to tasks/0597/wake/img/ (JPEG + a 100 % crop of 640 x 360 as PNG), the
clip and its poster frame too. A trial at small size: ``--scale 0.25 --samples 12 --clip 427x240 --clip-every 25
--results <work>/trial.json``.

The pictures (2560 x 1440 at scale 1), in the order they are made:
  aft_day        the demo ship, 10 kn for 10 minutes straight on the North Sea type, clear day, seen from high off
                 the bow quarter looking aft: the trail leads away to the horizon
  top_turn       from a drone 400 m up: 150 s straight, a 90° turn to port (radius 300 m), then straight on – the moment
                 she is 200 m past the turn, still at 10 kn. "Today" = the app's own water with its wake fed the moved
                 hull's place, heading and speed (the app itself cannot move a vessel): its straight band aft
  stern_close    close over the stern: the propellers' churn (the sea's Medium detail, both sides)
  fast_day       the invented 9 m RIB at 20 kn (the app's limit) on the Sheltered fjord type, both sides
  aft_overcast   as aft_day, the sky closed
  dp_current     the ship holding her place over the ground, bow into a 0.5 m/s current, for 10 minutes: through the
                 water she sails 1 kn (today: Ahead 1 kn – the app's own way to say it; no thrusters pushing sideways)
  clip           turn.mp4: the turn, the stop and the trail ageing as a time-lapse, round 2 only (x36: a frame = 3 s
                 of the sail; from 30 s on; the last frame held 1.5 s) + turn_poster.jpg

As run for the study (10 Dec 2026): the first five pairs with --threads 3 on cores 1-3, dp_current and the clip with
--threads 4 on all four cores; then --recrop after three crop centres were moved.
"""
import argparse
import json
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
    "dp": ((-230.0, -95.0, 135.0), (-45.0, 0.0, 0.0), 28.0),
    "drone_clip": ((-190.0, -760.0, 400.0), (-170.0, -40.0, 0.0), 20.0),     # the drone, 2.5° further down: no horizon
}
PICTURES = {     # kind, scenario, moment (s), knots, weather, view, sea detail, crop centre (share of the picture)
    "aft_day": ("ship", "straight", 600.0, 10.0, "CLEAR_DAY", "aft", "LOW", (0.52, 0.50)),
    "top_turn": ("ship", "turn", 280.0, 10.0, "CLEAR_DAY", "drone", "LOW", (0.75, 0.53)),
    "stern_close": ("ship", "straight", 600.0, 10.0, "CLEAR_DAY", "stern", "MEDIUM", (0.50, 0.56)),
    "fast_day": ("rib", "fast", 150.0, 20.0, "CLEAR_DAY", "wide", "LOW", (0.49, 0.48)),
    "aft_overcast": ("ship", "straight", 600.0, 10.0, "OVERCAST", "aft", "LOW", (0.52, 0.50)),
    "dp_current": ("ship", "straight", 600.0, 1.0, "CLEAR_DAY", "dp", "LOW", (0.47, 0.50)),
}
SEA = {"ship": "North Sea", "rib": "Sheltered fjord"}
LEAD = 150.0                 # s of straight sailing before the turn (the trail begins outside the picture)
CLIP_SPEED, CLIP_FPS = 36.0, 12
CLIP_HOLD = 1.5             # s the last frame stands at the end of the clip
CLIP_FROM = 30.0            # s of the sail at the clip's first frame (she enters the picture)
CROP = (640, 360)


def _ensure(work: str) -> dict:
    """The projects: made once per work folder (the ship ~1 min, the boat ~5 s)."""
    out = {}
    py = sys.executable
    ship = os.path.join(work, "ship", "ship.json")
    if not os.path.isfile(ship):
        t0 = time.time()
        subprocess.run([py, os.path.join(HERE, "make_ship.py"), os.path.join(work, "ship")], check=True,
                       stdout=subprocess.DEVNULL)
        out["make_ship_s"] = round(time.time() - t0, 1)
    with open(ship, encoding="utf-8") as fh:
        out["ship_blend"] = json.load(fh)["path"]
    if not os.path.isfile(os.path.join(work, "boat", "boat_rib.blend")):
        subprocess.run([py, os.path.join(HERE, "make_boat.py"), os.path.join(work, "boat"), "rib"], check=True,
                       stdout=subprocess.DEVNULL)
    return out


def _ship_scene(work, blend, scn, T, weather, mode, quality, knots=10.0):
    """(scene, ship or None, notes, track, map) of one ship picture."""
    import scenarios
    import scene2 as S2
    import shader2
    import wake2 as W
    sc = S2.open_project(blend)
    notes = S2.prepare(sc, weather=weather, knots=knots, quality=quality, cache=os.path.join(work, "cache"))
    hl = S2.layout(sc)["hl"]
    tr = scenarios.straight(hl, knots, T) if scn == "straight" else scenarios.turn(hl, knots, lead=LEAD)
    moving = scn != "straight"
    m = None
    if mode == "round2":
        sx, sy = tr.stern(hl)
        m = W.passage_map(tr.t, sx, sy, tr.u, texel=1.0, extend=2 * hl)
        notes["map"] = m.info
        cfg = S2.round2_cfg(sc, m, os.path.join(work, "maps"), f"{scn}_{knots:g}", moving=moving)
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


def _scene(work, blend, name, mode):
    import scene2 as S2
    kind, scn, T, knots, weather, view, quality, _crop = PICTURES[name]
    if kind == "ship":
        sc, _ship, notes, _tr, _m = _ship_scene(work, blend, scn, T, weather, mode, quality, knots)
        lvl = S2.waterline(sc)
        eye, at, lens = SHIP_VIEWS[view]
        S2.camera(sc, (eye[0], eye[1], lvl + eye[2]), (at[0], at[1], lvl + at[2]), lens=lens)
        notes["camera"] = {"eye_m": eye, "looks_at_m": at, "lens_mm": lens, "frame": "x from the transom to the bow, z above the water"}
    else:
        import fast
        sc, _ship, notes = fast.setup(work, kind, mode, weather, seconds=T)
        fast.view(sc, view)
        notes["camera"] = {"view": view, "in_hull_half_lengths": fast.VIEWS[view][:2], "lens_mm": fast.VIEWS[view][2]}
    notes.update(sea_type=SEA[kind], knots=knots, moment_s=T, weather=weather, sea_detail=quality)
    return sc, notes


def picture(work, blend, name, mode, args) -> dict:
    import bpy
    import scene2 as S2
    from PIL import Image
    crop = PICTURES[name][-1]
    w, h = int(round(2560 * args.scale)), int(round(1440 * args.scale))
    t0 = time.perf_counter()
    sc, notes = _scene(work, blend, name, mode)
    S2.cycles(sc, w, h, args.samples, threads=args.threads)
    st = sc.render.image_settings
    st.file_format, st.color_mode, st.color_depth, st.compression = "PNG", "RGB", "8", 15
    os.makedirs(os.path.join(work, "final"), exist_ok=True)
    png = os.path.join(work, "final", f"{mode}_{name}.png")
    notes["setup_s"] = round(time.perf_counter() - t0, 1)
    notes["render_s"] = S2.render(sc, png)
    im = Image.open(png).convert("RGB")
    os.makedirs(os.path.join(HERE, "img"), exist_ok=True)
    jpg = os.path.join(HERE, "img", f"{mode}_{name}.jpg")
    q = 88
    while True:
        im.save(jpg, quality=q)
        if os.path.getsize(jpg) <= 1.5e6 or q <= 70:
            break
        q -= 4
    x0, y0, cw, ch = _crop(im, crop, name, mode)
    notes.update(picture=name, mode=mode, width=w, height=h, samples=args.samples, denoise=True, threads=args.threads,
                 engine="Cycles, processor", file=f"img/{mode}_{name}.jpg", jpeg_quality=q,
                 megabytes=round(os.path.getsize(jpg) / 1e6, 2), crop=f"img/crop_{mode}_{name}.png",
                 crop_at=[x0, y0, cw, ch])
    bpy.ops.wm.read_factory_settings(use_empty=True)       # (the next picture starts from scratch)
    return notes


def _crop(im, centre, name, mode):
    """The 100 % crop of a picture round ``centre`` (shares of its width and height) into img/."""
    w, h = im.size
    cw, ch = min(CROP[0], w), min(CROP[1], h)
    x0 = int(min(max(centre[0] * w - cw / 2, 0), w - cw))
    y0 = int(min(max(centre[1] * h - ch / 2, 0), h - ch))
    im.crop((x0, y0, x0 + cw, y0 + ch)).save(os.path.join(HERE, "img", f"crop_{mode}_{name}.png"))
    return x0, y0, cw, ch


def recrop(work, res) -> None:
    """The crops again from the lossless renders kept in the work folder (after a crop centre in PICTURES changed)."""
    from PIL import Image
    for name in PICTURES:
        for mode in ("today", "round2"):
            png = os.path.join(work, "final", f"{mode}_{name}.png")
            if os.path.isfile(png) and f"{mode}_{name}" in res["pictures"]:
                res["pictures"][f"{mode}_{name}"]["crop_at"] = list(_crop(Image.open(png).convert("RGB"), PICTURES[name][-1],
                                                                          name, mode))


def moire(work, blend, args) -> dict:
    """One test of the fine parallel lines near the camera in stern_close (today's side): the same corner of the
    picture at full size with 24 and with 96 samples, at full size with the sea's Low detail, and at a quarter of the
    size with 12 samples – into trials/."""
    import bpy
    import scene2 as S2
    out = {}
    keep = PICTURES["stern_close"]
    for tag, scale, samples, detail in (("full_24", 1.0, 24, "MEDIUM"), ("full_96", 1.0, 96, "MEDIUM"),
                                        ("full_24_low", 1.0, 24, "LOW"), ("quarter_12", 0.25, 12, "MEDIUM")):
        PICTURES["stern_close"] = keep[:6] + (detail,) + keep[7:]
        sc, _notes = _scene(work, blend, "stern_close", "today")
        S2.cycles(sc, int(2560 * scale), int(1440 * scale), samples, threads=args.threads)
        r = sc.render
        r.use_border, r.use_crop_to_border = True, True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0.30, 0.55, 0.05, 0.30
        out[tag + "_s"] = S2.render(sc, os.path.join(HERE, "trials", f"moire_{tag}.jpg"))
        bpy.ops.wm.read_factory_settings(use_empty=True)
    PICTURES["stern_close"] = keep
    return out


def clip(work, blend, args) -> dict:
    """turn.mp4: frame by frame (a frame = CLIP_SPEED / CLIP_FPS seconds of the sail), the elapsed time and the
    speed-up drawn in, then ffmpeg; with two modes they stand side by side."""
    import scene2 as S2
    from PIL import Image, ImageDraw, ImageFont
    cw, ch = (int(v) for v in args.clip.split("x"))
    modes = args.clip_modes.split(",")
    step = CLIP_SPEED / CLIP_FPS
    folder = os.path.join(work, "clip")
    os.makedirs(folder, exist_ok=True)
    notes = {"width": len(modes) * cw, "height": ch, "modes": modes, "samples": args.clip_samples, "denoise": True,
             "fps": CLIP_FPS, "speed": CLIP_SPEED, "threads": args.threads, "seconds_per_frame": {}, "render_s": {}}
    n = None
    for mode in modes:
        sc, ship, _notes, tr, m = _ship_scene(work, blend, "turn", 0.0, "CLEAR_DAY", mode, "LOW")
        lvl = S2.waterline(sc)
        eye, at, lens = SHIP_VIEWS["drone_clip"]
        S2.camera(sc, (eye[0], eye[1], lvl + eye[2]), (at[0], at[1], lvl + at[2]), lens=lens)
        S2.cycles(sc, cw, ch, args.clip_samples, threads=args.threads)
        n = int((tr.t[-1] - CLIP_FROM) / step) + 1
        times = []
        for k in range(0, n, args.clip_every):
            t = CLIP_FROM + k * step
            ship.set(tr, m, t)
            S2.set_time(sc, t)
            times.append(S2.render(sc, os.path.join(folder, f"{mode}_{k:04d}.jpg")))
        notes["seconds_per_frame"][mode] = round(sum(times) / len(times), 1)
        notes["render_s"][mode] = round(sum(times), 1)
        notes["frames_rendered"] = len(times)
    notes["frames"] = n
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", max(ch // 20, 10))
    except OSError:
        font = ImageFont.load_default()
    names = {"today": "Today's app", "round2": "Round 2"}
    for f in os.listdir(folder):                           # (frames of an earlier, other run)
        if f.startswith("both_"):
            os.remove(os.path.join(folder, f))
    shown, poster = 0, None
    for k in range(0, n, args.clip_every):
        both = Image.new("RGB", (len(modes) * cw, ch))
        for i, mode in enumerate(modes):
            both.paste(Image.open(os.path.join(folder, f"{mode}_{k:04d}.jpg")).convert("RGB"), (i * cw, 0))
        dr = ImageDraw.Draw(both)
        t = CLIP_FROM + k * step
        el = k * step
        pad = ch // 36
        if len(modes) > 1:
            for i, mode in enumerate(modes):
                dr.text((i * cw + pad, pad), names[mode], font=font, fill=(255, 255, 255), stroke_width=2,
                        stroke_fill=(0, 0, 0))
        what = "sailing 10 kn" if t < 137 + LEAD else ("slowing down" if t < 182 + LEAD else "lying still")
        dr.text((pad, ch - pad - font.size - 2), f"{int(el // 60)} min {int(el % 60):02d} s   x{int(CLIP_SPEED)} speed   {what}",
                font=font, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        both.save(os.path.join(folder, f"both_{shown:04d}.png"))
        if poster is None and t >= 150.0 + LEAD:
            poster = both.copy()
        shown += 1
    out = os.path.join(HERE, "img", "turn.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fps = CLIP_FPS if args.clip_every == 1 else 2
    for crf in (20, 23, 26, 29):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i",
                        os.path.join(folder, "both_%04d.png"), "-vf", "crop=trunc(iw/2)*2:trunc(ih/2)*2,tpad=stop_mode=clone:stop_duration=%g" % CLIP_HOLD, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", str(crf),
                        "-movflags", "+faststart", out], check=True)
        if os.path.getsize(out) < 6e6:
            break
    (poster or both).save(os.path.join(HERE, "img", "turn_poster.jpg"), quality=88)
    notes.update(file="img/turn.mp4", poster="img/turn_poster.jpg", crf=crf, megabytes=round(os.path.getsize(out) / 1e6, 2),
                 clip_seconds=round(shown / fps + CLIP_HOLD, 1), last_frame_held_s=CLIP_HOLD, sea_type="North Sea", knots=10.0,
                 starts_at_s=CLIP_FROM, lead_s=LEAD,
                 camera={"eye_m": SHIP_VIEWS["drone_clip"][0], "looks_at_m": SHIP_VIEWS["drone_clip"][1],
                         "lens_mm": SHIP_VIEWS["drone_clip"][2]})
    return notes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--clip", default="854x480")
    ap.add_argument("--clip-samples", type=int, default=10)
    ap.add_argument("--clip-every", type=int, default=1)
    ap.add_argument("--clip-modes", default="round2")
    ap.add_argument("--moire", action="store_true")
    ap.add_argument("--recrop", action="store_true")
    ap.add_argument("--results", default=os.path.join(HERE, "results", "renders_final.json"))
    args = ap.parse_args([a for a in sys.argv[1:] if not a.endswith(".py")])
    work = os.path.abspath(args.work)
    import scene2 as S2
    made = _ensure(work)
    blend = made["ship_blend"]
    res = {}
    if os.path.isfile(args.results):
        with open(args.results, encoding="utf-8") as fh:
            res = json.load(fh)
    res.setdefault("pictures", {})
    res["machine"] = {"cores": os.cpu_count(), "note": "Claude Code web machine, no graphics card; other work ran on "
                                                       "the cores this run was not pinned to"}
    if args.moire:
        res["moire_test"] = moire(work, blend, args)
        S2.save_json(args.results, res)
        return
    if args.recrop:
        recrop(work, res)
        S2.save_json(args.results, res)
        return
    want = [s for s in args.only.split(",") if s] or list(PICTURES) + ["clip"]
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
