"""1017d. Use tasks/1019/a/paint.cpp compiled as paint.so in REVIEW_DIR.
PYTHONPATH=.:tasks/1019/a ~/venv/bin/python tasks/1017/d/pictures_d.py
"""

from pathlib import Path

from pictures import INK, F, Image, ImageDraw, V, font

DEST = Path(__file__).parent
CASES = {
    "long_round": {},
    "site": {"axles": "8x4", "body": "tipper"},
    "electric": {"engine": "electric_axle", "axles": "4x2"},
    "town": {"body": "box", "rear": ["tail_lift", "lamps"]},
    "long_square": {"left": ["gas"], "right": ["gas"]},
    "old_bonnet": {},
    "loader": {"axles": "6x4", "body": "flat", "crane": "loader", "crane_size": "m", "crane_tool": "winch"},
}


def example(name):
    sp = V.new("truck", design="truck_" + ("site" if name == "loader" else name), seed=3, quality="full")
    return F.FRAME.layout(V.change(sp, **CASES[name]) if CASES[name] else sp)


def diagram():
    from fresing_render.core.vehicles.frame_room import clips

    im = Image.new("RGB", (1480, 900), "#f4f6f7")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1480, 88), fill=INK)
    d.text((40, 21), "Inside the left rail     /     Front axle at zero", font=font(34, True), fill="white")
    for j, (name, label) in enumerate(
        [("long_round", "Road tractor   4 × 2"), ("loader", "Loader crane   6 × 4"), ("site", "Site tipper   8 × 4")]
    ):
        lay = example(name)
        r = next(p.v for p in lay.full_pieces() if p.kind == "rails")
        info = r.installation
        run = info["runs"][0]

        def x(a):
            return round(115 - a * 158)

        y = 172 + 240 * j
        d.text((40, y - 63), label, font=font(28, True), fill=INK)
        d.rectangle((x(0.37), y, x(-r.length), y + 105), fill="#dbe4e9")
        for part, lo, hi in info["boxes"]:
            a, b = x(hi[0]), x(lo[0])
            if part.startswith("axle"):
                d.ellipse(((a + b) // 2 - 17, y + 113, (a + b) // 2 + 17, y + 147), fill=INK)
                d.text(((a + b) // 2, y + 130), part[-1], anchor="mm", font=font(20, True), fill="white")
            elif lo[1] <= 0.38 <= hi[1] and lo[2] < 0 and hi[2] > -0.22 and lo[2] >= -0.23:
                d.rectangle((a, y, b, y - lo[2] * 380), fill="#d79145" if part == "leg foot" else "#8296a3")
            elif lo[1] == 0.425 and b - a > 35 and part not in ("skirts", "side_guard"):
                d.text(((a + b) // 2, y - 14), part.upper(), anchor="ms", font=font(17, True), fill=INK)
        d.line([(x(a), y - h * 380) for a, h in run], fill="#007976", width=6)
        for a, h in clips(run):
            d.rectangle((x(a) - 3, y - h * 380 - 7, x(a) + 3, y - h * 380 + 7), fill=INK)
    d.text(
        (40, 841),
        "Teal   service route       Grey   fixings and crossmembers       Amber   crane legs       Numbers   axles",
        font=font(23),
        fill=INK,
    )
    im.save(DEST / "map.jpg", quality=89)


def draw(name, parts, eye, title, caption, target=None, span=None, height=800):
    from pictures import mesh, render

    w = 1560
    im, _ = render({"frame": mesh(parts)}, eye, (w * 2, height * 2), target, span)
    page = Image.new("RGB", (w, height + 92), INK)
    page.paste(im.resize((w, height), Image.Resampling.LANCZOS), (0, 92))
    d = ImageDraw.Draw(page)
    d.text((40, 26), title, font=font(34, True), fill="white")
    d.text((w - 42, 31), caption, anchor="ra", font=font(26), fill="#a5d7db")
    for quality in range(92, 59, -4):
        path = DEST / (name + ".jpg")
        page.save(path, quality=quality, optimize=True)
        if path.stat().st_size < 295000:
            break


def service():
    from pictures import M

    lay = example("long_round")
    frame = [p for p in lay.full_pieces() if p.kind in ("engine", "gearbox", "cooling", "shafts", "rails", "body")]
    model = M.joined(frame, [], "full", True, F.BUDGET)
    draw(
        "motor",
        model.parts,
        (0.57, -1, 0.49),
        "Road tractor   /   Diesel",
        "Fan, turbo, exhaust and clutch housing",
        (-0.48, 0, 0.98),
        3.12,
        1020,
    )
    draw(
        "air",
        model.parts,
        (-0.57, 0.79, -0.56),
        "Air and wiring",
        "Reservoirs, cartridges and rail clips",
        (-2.20, 0, 0.70),
        1.85,
        940,
    )
    draw("route", model.parts, (-0.55, -0.9, 0.8), "Open frame   /   4 × 2", "Side equipment removed", height=860)


def installed(name):
    """Assemble from the application's Full pieces, including all cab slots."""
    import pickle
    from time import perf_counter

    from pictures import OUT, M, kit

    lay = example(name)
    started = perf_counter()
    whole, chassis, moving, doors = [], [], [], {}
    for p in M.pieces_at(lay, "full"):
        model = M.spun(M.model_of(p, "full", True, F.BUDGET), p)
        whole.extend(model.parts)
        if p.kind in ("axle", "wheel", "rails", "engine", "gearbox", "cooling", "shafts", "exhaust", "thing"):
            chassis.extend(model.parts)
            doors.update(model.doors)
            if p.kind in ("axle", "wheel", "rails", "shafts"):
                moving.extend(model.parts)
    n = kit.triangles(whole)
    print(name, n, round(perf_counter() - started, 2), flush=True)
    assert n < 1500000
    with (OUT / ("split-" + name + ".pkl")).open("wb") as file:
        pickle.dump((chassis, moving, doors), file)
    titles = {
        "long_round": "Road tractor",
        "site": "Site tipper",
        "electric": "Electric axle",
        "town": "Town delivery",
        "old_bonnet": "Bonnet tractor",
        "long_square": "Gas tractor",
        "loader": "Loader crane",
    }
    title = titles[name] + "   /   " + lay.axles.id.replace("x", " × ")
    draw(name, whole, (0, -0.082, -1), title, "Looking up from below", height=800 if lay.tractor else 635)
    if name in ("site", "electric", "long_square"):
        open_frame(name, title)
    if name == "loader":
        # Keep the cab and the crane. Show the frame without the flatbed.
        # The exact same placed chassis is used in the suspension views.
        bare = M.joined([p for p in M.pieces_at(lay, "full") if p.kind != "body"], [], "full", True, F.BUDGET)
        draw("bare", bare.parts, (-0.82, 1, 0.54), title, "Flatbed removed", height=910)


def open_frame(name, title):
    # A cab-mounted beacon comes off with its roof.
    chassis = [p for p in loaded(name)[0] if p.node != "cab"]
    draw(name + "-open", chassis, (-0.53, 0.81, 0.76), title, "Open chassis", height=760)


def loaded(name):
    import pickle

    from pictures import OUT

    with (OUT / ("split-" + name + ".pkl")).open("rb") as file:
        return pickle.load(file)


def brake_detail():
    lay = example("site")
    _, moving, _ = loaded("site")
    x = lay.xs[1][0]
    z = lay.wheel_z(1)
    # Strip the rim and tyre. The actual brake disc and sensor ring stay on their hub.
    brake = [
        p
        for p in moving
        if p.node.startswith("axle2.knuckle.L")
        or p.node == "axle2.track_rod"
        or p.node == lay.axle_list()[1].wheels["L"]
        and p.name in ("BRAKE DISC", "BRAKE HUB", "PULSE RING", "ENCODER TOOTH", "HUB", "HUB BOLTS")
    ]
    draw(
        "brake",
        brake,
        (-0.65, -1, 0.44),
        "Air disc   /   Wheel removed",
        "Carrier, adjuster, sensor and chamber",
        (x - 0.012, 0.853, z + 0.018),
        0.73,
        1080,
    )


def details():
    chassis, _, _ = loaded("site")
    draw(
        "steer",
        chassis,
        (0.18, -0.21, -1),
        "Twin steer   /   From below",
        "Drag link and second axle servo",
        (-0.938, 0, 0.54),
        3.84,
        1100,
    )
    draw(
        "tandem",
        chassis,
        (-0.36, 0.41, -1),
        "Driven tandem",
        "Shaft, joints and spring chambers",
        (-5.58, 0, 0.55),
        3.88,
        1080,
    )


def electric_detail():
    core = [p for p in loaded("electric")[0] if not p.name.startswith("MUDGUARD")]
    draw("electric-drive", core, (-0.65, 0.3, -1), "Electric axle", "Motors and phase cables", (-5.05, 0, 0.56), 2.36, 990)


def short_tractor():
    from pictures import M

    designs = ["truck_" + c.id for c in F.modules("cab")]
    lay = F.FRAME.layout({**V.random_spec(299, {"design": designs}), "quality": "full"})
    assert lay.axles.id == "6x2_pusher"
    data = [p for p in lay.full_pieces() if p.kind in ("axle", "rails", "shafts", "gearbox", "engine")]
    model = M.joined(data, [], "full", True, F.BUDGET)
    draw(
        "pusher",
        model.parts,
        (-0.27, -0.28, -1),
        "Short tractor   /   6 × 2",
        "Compact reservoirs behind the drive axle",
        (-4.09, 0, 0.60),
        2.28,
        985,
    )


def movie():
    """Repose the actual split meshes, rebuilding only fixed-length loops."""
    import subprocess
    from collections import defaultdict
    from math import cos, sin, tau

    from pictures import OUT, T, lines, mesh, render

    from fresing_render.core import vehicle_rig

    w, h = 1024, 672
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        "20",
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "19",
        "-movflags",
        "+faststart",
        "-pix_fmt",
        "yuv420p",
        str(OUT / "suspension.mp4"),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pipe:
        for name, idx, title in [
            ("site", 0, "Steering box and drag link"),
            ("site", 1, "Second steering axle"),
            ("electric", 1, "Electric drive and brake hoses"),
        ]:
            print(title, flush=True)
            lay = example(name)
            ps, _, doors = loaded(name)
            spec, plan = T.running_gear(lay, {p.node for p in ps}, doors)
            net = lines.truck(lay)
            flex = {q.shape for q in net.lines.values() if q.loop}
            x = lay.xs[idx][0]
            groups = defaultdict(list)
            for p in ps:
                if p.name not in flex and p.V[:, 0].min() < x + 2.6 and p.V[:, 0].max() > x - 2.6:
                    groups[p.node].append(p)
            batch = {key: mesh(parts) for key, parts in groups.items()}
            lock = vehicle_rig.largest_steer(spec)
            for i in range(72):
                phase = tau * i / 71
                steer = lock * sin(phase)
                turns = T.drive(lay, (1 - cos(phase)) * 0.57, gear=1.5, steer=steer)
                travel = []
                for j, a in enumerate(spec["axles"]):
                    lo, hi = a["travel"]
                    u = sin(phase * 2 + tau * 0.25 * (j - idx))
                    travel.append([hi * max(0, s) - lo * min(0, s) for s in (u, -u)])
                pose = T.pose(spec, plan, turns, travel, steer=steer)
                batch["flex"] = mesh(T.moving_lines(net, pose))
                im, _ = render(batch, (0.37, -0.31, -1.0), (w, h), (x, 0, 0.60), 3.48, pose)
                d = ImageDraw.Draw(im)
                d.rectangle((0, 0, w, 55), fill=INK)
                d.text((24, 12), title, font=font(25, True), fill="white")
                left, right = travel[idx]
                d.text(
                    (w - 24, 15),
                    f"Left {1000 * left:+.0f} mm     Right {1000 * right:+.0f} mm",
                    anchor="ra",
                    font=font(21),
                    fill="#a5d7db",
                )
                pipe.stdin.write(im.tobytes())
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError("Movie encoding failed")


if __name__ == "__main__":
    diagram()
    service()
    for name in CASES:
        installed(name)
    brake_detail()
    details()
    electric_detail()
    short_tractor()
    movie()
