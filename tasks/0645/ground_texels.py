"""Task 0645: how sharp can the photo's ground be? Geometry only (no Blender).

A 360° photo of W pixels across sees the flat ground round it at h metres up. One pixel of the photo covers, on the
ground at r metres from the photo's point,
    across (round the photo's point):  r · 2π/W
    along  (away from the photo's point): (r² + h²) / h · 2π/W      (the grazing view stretches it)
The render's camera (D metres away, Hc up, lens f mm on 36 mm, N pixels across) sees one of its pixels on that ground
as about  s·a  across and  s·a / sin(g)  along its view (s = distance, a = pixel angle, g = grazing angle).
"Blur" = photo pixel / render pixel: ≤ 1 sharp, 1–2 soft but fine, 2–4 visibly soft, > 4 smeared.

    python3 tasks/0645/ground_texels.py        # prints the tables as JSON + text
"""
from __future__ import annotations

import json
import math

SIZES = {"1k": 1024, "2k": 2048, "4k": 4096, "8k": 8192, "16k": 16384}


def photo_pixel(r: float, h: float, w: int) -> tuple[float, float]:
    a = 2 * math.pi / w
    return r * a, (r * r + h * h) / h * a


def render_pixel(p, cam, lens_mm: float, n_px: int) -> tuple[float, float, float]:
    """(across, along, grazing degrees) of one render pixel on the ground at p (x, y, 0)."""
    dx, dy, dz = p[0] - cam[0], p[1] - cam[1], -cam[2]
    s = math.sqrt(dx * dx + dy * dy + dz * dz)
    a = 2 * math.atan(18.0 / lens_mm) / n_px
    g = math.asin(abs(dz) / s) if s > 0 else math.pi / 2
    return s * a, s * a / max(math.sin(g), 1e-3), math.degrees(g)


def blur(r_feet: float, cam_d: float, cam_h: float, h: float, w: int, lens: float, n_px: int) -> float:
    """Worst blur at the ground point r_feet m from the photo's point, on the camera's side."""
    p = (r_feet, 0.0)
    cam = (cam_d, 0.0, cam_h)
    pa, pr = photo_pixel(r_feet, h, w)          # across = sideways for this camera, along = towards the camera
    ra, rl, _g = render_pixel(p, cam, lens, n_px)
    return max(pa / ra, pr / rl)


CASES = [   # name, the feet at r m from the photo's point (camera side), camera distance, camera height, lens
    ("test mill (2.4 m), camera 5.6 m away at 1.7 m", 1.2, 5.6, 1.7, 35),
    ("test crane (8 m), camera 12 m away at 1.7 m", 4.0, 12.0, 1.7, 35),
    ("test crane (8 m), camera 12 m away at 5 m", 4.0, 12.0, 5.0, 35),
    ("AT-100 (36 m tall, 22 m long), camera 45 m away at 1.7 m", 11.0, 45.0, 1.7, 20),
    ("AT-100, camera 45 m away at 20 m (drone)", 11.0, 45.0, 20.0, 20),
    ("a 60 m machine (feet 30 m out), camera 90 m away at 10 m", 30.0, 90.0, 10.0, 24),
]


def main() -> None:
    rows = []
    for name, rf, d, hc, lens in CASES:
        for n_px in (1280, 1920):
            row = {"case": name, "render_px": n_px}
            for k, w in SIZES.items():
                row[k] = round(blur(rf, d, hc, 1.7, w, lens, n_px), 1)
                # the ground in the picture's foreground: 80 % of the way from the photo's point to the camera
                row["fg_" + k] = round(blur(0.8 * d, d, hc, 1.7, w, lens, n_px), 1)
            rows.append(row)
    # the ground straight from the photo: one photo pixel along, at r m, photo taken at 1.7 m
    reach = []
    for r in (2, 5, 10, 20, 40):
        reach.append({"r_m": r, **{k: round(photo_pixel(r, 1.7, w)[1] * 100, 1) for k, w in SIZES.items()}})
    print(json.dumps({"blur": rows, "photo_pixel_along_cm": reach}, indent=1))
    print()
    print("blur at the feet (photo pixel / render pixel; >2 visibly soft, >4 smeared)")
    print(f"{'case':62s} {'px':>5s} " + " ".join(f"{k:>5s}" for k in SIZES))
    for r in rows:
        print(f"{r['case']:62s} {r['render_px']:5d} " + " ".join(f"{r[k]:5.1f}" for k in SIZES))
    print("\nblur in the foreground (the ground 80 % of the way out to the camera)")
    for r in rows:
        print(f"{r['case']:62s} {r['render_px']:5d} " + " ".join(f"{r['fg_' + k]:5.1f}" for k in SIZES))
    print("\none photo pixel along the ground (cm), photo taken at 1.7 m")
    for r in reach:
        print(f"r = {r['r_m']:3d} m: " + " ".join(f"{k} {r[k]:7.1f}" for k in SIZES))


if __name__ == "__main__":
    main()
