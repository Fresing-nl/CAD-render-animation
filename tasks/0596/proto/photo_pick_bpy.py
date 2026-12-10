"""Task 0596: the photo route's colour part, measured without a model – how close does a colour read from a PHOTO of
the machine land to its real paint?

A "photo" is made the only way this session can: the test crane in its true look (the user's words of
``looks_bpy.WORDS_CALLS``) rendered outdoors (quay, sun 30° high), then given what a phone photo of a real machine
has – a warm colour cast (late afternoon, white balance off: red × 1.10, blue × 0.86) and ½ stop under. For each
painted part the pixels where the part is seen (rays from the camera) are read, then:

  raw       the middle (median) colour of the part's pixels, snapped to the nearest RAL Classic colour
  lit       the same, only the brightest third of its pixels (the side the sun lights)
  balanced  "lit" after a grey-world white balance of the whole photo (the cast taken out)

ΔE*ab (CIE76) to the true paint; "same RAL" = the snapped RAL is the true one. Which part is which in a photo is the
model's job (a vision model) and is NOT measured here: the pixels come from the 3D model itself, as if the user had
lined the view up with the photo, or clicked the part.

usage: ~/venv/bin/python photo_pick_bpy.py --out <dir> [--samples 48]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import looks_bpy as L  # noqa: E402

CAST = (1.10, 1.0, 0.86)
UNDER = 2 ** -0.5
TRUE = {"BOOM": "RAL 1003", "PEDESTAL": "RAL 1003", "BASE": "RAL 7016", "TROLLEY": "RAL 7016", "COVER": "RAL 5010",
        "HYDRAULIC CYLINDER.BARREL": "RAL 9005"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--samples", type=int, default=48)
    a = ap.parse_args()
    import bpy
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    from fresing_render.core import colour_words, ral
    sc = L.fresh(bpy, "crane")
    L.names_only(bpy, sc)
    for c in L.WORDS_CALLS["crane"]:
        L.set_look(sc, *c)
    m, centre = L.model_info(bpy, sc, "crane")
    shot = L.SR.Shot("photo", 245.0, 0.45, 0, 40, 0.8, "SUN", 330.0, 30.0, "QUAY", "", "NONE")
    cam = L.apply_shot(bpy, sc, shot, m, centre, name="Photo")
    W, H = 1280, 720
    p = os.path.join(a.out, "photo_true.png")
    secs = L.render(bpy, sc, p, a.samples, (W, H))
    # the phone's cast and exposure
    q = os.path.join(a.out, "photo_phone.png")
    img = bpy.data.images.load(p)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1, :, :3]     # top row first, sRGB 0..1
    lin = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
    lin = lin * np.array(CAST, dtype=np.float32) * UNDER
    phone = np.clip(np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.maximum(lin, 0), 1 / 2.4) - 0.055),
                    0, 1)
    out = bpy.data.images.new("phone", W, H)
    out.pixels[:] = np.concatenate([phone[::-1], np.ones((H, W, 1), np.float32)], axis=2).ravel()
    out.filepath_raw, out.file_format = q, "PNG"
    out.save()
    # grey world: the mean of the photo's linear channels made equal
    lin_p = np.where(phone <= 0.04045, phone / 12.92, ((phone + 0.055) / 1.055) ** 2.4)
    gw = lin_p.reshape(-1, 3).mean(axis=0)
    gain = gw.mean() / gw
    depsgraph = bpy.context.evaluated_depsgraph_get()
    origin = cam.matrix_world.translation
    rows = []
    for name, true in TRUE.items():
        obs = L.parts(sc, name)
        pix, at = [], []
        for o in obs:
            mw = o.matrix_world
            vs = o.data.vertices
            step = max(1, len(vs) // 3000)
            for i in range(0, len(vs), step):
                w = mw @ vs[i].co
                d = (w - origin)
                hit, loc, _n, _f, hob, _m = sc.ray_cast(depsgraph, origin, d.normalized(), distance=d.length + 1e-3)
                if not hit or hob.get("fr_name") != name or (loc - w).length > 0.01:
                    continue
                uv = world_to_camera_view(sc, cam, w)
                x, y = int(uv.x * W), int((1 - uv.y) * H)
                if 1 <= x < W - 1 and 1 <= y < H - 1:
                    pix.append(phone[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).mean(axis=0))
                    at.append((x / W, y / H))
        if not pix:
            rows.append({"part": name, "true": true, "seen_px": 0})
            continue
        pix = np.array(pix)
        lum = pix @ np.array([0.2126, 0.7152, 0.0722])
        lit = pix[lum >= np.quantile(lum, 2 / 3)]
        true_hex = ral.rgb_to_hex(ral.parse_colour(true)[1])

        def judge(rgb):
            hx = ral.rgb_to_hex(tuple(float(c) for c in rgb))
            code, _name, _de = colour_words.nearest_ral(hx)        # nearest by CIE Lab, as the app names colours
            return {"hex": hx, "de_true": round(colour_words.delta_e(hx, true_hex), 1),
                    "nearest_ral": f"RAL {code}", "same_ral": f"RAL {code}" == true}
        lit_lin = np.where(lit <= 0.04045, lit / 12.92, ((lit + 0.055) / 1.055) ** 2.4) * gain
        bal = np.median(np.clip(np.where(lit_lin <= 0.0031308, lit_lin * 12.92,
                                         1.055 * np.power(np.maximum(lit_lin, 0), 1 / 2.4) - 0.055), 0, 1), axis=0)
        rows.append({"part": name, "true": true, "seen_px": len(pix),
                     "at": [round(float(v), 3) for v in np.median(np.array(at), axis=0)], "raw": judge(np.median(pix, axis=0)),
                     "lit": judge(np.median(lit, axis=0)), "balanced": judge(bal)})
    res = {"render_s": secs, "cast": CAST, "under_stops": 0.5, "gain": [round(float(x), 3) for x in gain],
           "rows": rows}
    with open(os.path.join(a.out, "photo_pick.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    for r in rows:
        print(r["part"], r["true"], r.get("seen_px"), *[(k, r[k]["nearest_ral"], r[k]["de_true"]) for k in
                                                        ("raw", "lit", "balanced") if k in r])
    subprocess.run(["convert", q, "-resize", "960x", os.path.join(a.out, "photo_phone_960.png")], check=True)


if __name__ == "__main__":
    main()
