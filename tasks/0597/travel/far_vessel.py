"""T: a vessel far from the scene camera. Since tasks 0404 / 0405 the sea's geometry is drawn round the scene camera:
every wave of length lam fades out between 5 lam and 8 lam from the camera when 5 lam < 1.6 near, and the whole
geometry fades out between near and 1.6 near (``blender/surroundings._surface_sum``; near = max(40, 5 x machine size),
``_make_sea``). A vessel moves on the whole sea, so far away it rises on waves that are no longer drawn under it.

The added mismatch = the vessel's motion on the part of the sea that is NOT drawn there (the model is linear): the
rows' amplitudes times (1 - drawn share at that distance), the same hull filter and gains. Peaks over 10 min of the
vertical gap at the bow / stern ends (heave +- pitch x L/2) and the sides (heave +- roll x B/2), a vessel lying still
(bow quarter), and in pixels: a 2560 px wide picture, 35 mm lens on Blender's 36 mm sensor.
~/venv/bin/python tasks/0597/travel/far_vessel.py -> results/far_vessel.json, img/far_vessel.png"""
import json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import rows, psi_of, RESULTS, IMG, T, S
import track as TR, travel

L, B = 124.0, 28.0
PX = 36.0 / 35.0 / 2560.0          # m per pixel per m of distance
NEARS = {"40 m model (near 200 m)": 200.0, "124 m ship as the model (near 620 m)": 620.0}
DIST = (100.0, 300.0, 600.0, 1000.0)


def smooth(x, a, b):
    s = np.clip((x - a) / (b - a), 0.0, 1.0)
    return s * s * (3 - 2 * s)


def drawn_share(rr, d, near):
    """Share of each row's height the geometry draws at distance d from the camera (as _surface_sum)."""
    whole = 1.0 - smooth(d, near, 1.6 * near)
    out = []
    for r in rr:
        lam = 2 * math.pi / float(r[3])
        if lam < S.DRAWN_FROM:
            out.append(0.0)
            continue
        w = 1.0
        if 5.0 * lam < 1.6 * near:
            w = float(np.clip(1.0 - (d - 5 * lam) / (3 * lam), 0.0, 1.0))
        out.append(w * whole)
    return np.array(out)


def gap(rr, d, near, tr):
    share = drawn_share(rr, d, near)
    undrawn = [(float(r[0]) * (1 - s),) + tuple(r[1:]) for r, s in zip(rr, share)]
    h, ro, p = travel.motion(undrawn, tr, L, B)
    ends = max(np.max(np.abs(h + p * L / 2)), np.max(np.abs(h - p * L / 2)))
    sides = max(np.max(np.abs(h + ro * B / 2)), np.max(np.abs(h - ro * B / 2)))
    return float(max(ends, sides)), float(np.max(np.abs(h)))


def ends(rr, tr):
    """The vessel's largest vertical movement at her bow / stern ends or sides over the run (m)."""
    h, ro, p = travel.motion(rr, tr, L, B)
    return float(max(np.max(np.abs(h + p * L / 2)), np.max(np.abs(h - p * L / 2)),
                     np.max(np.abs(h + ro * B / 2)), np.max(np.abs(h - ro * B / 2))))


def drawn_only(rr, d, near, tr):
    share = drawn_share(rr, d, near)
    return ends([(float(r[0]) * w,) + tuple(r[1:]) for r, w in zip(rr, share)], tr)


tr = TR.straight(0.0, psi_of(45.0), 600.0, 10.0)
res = {"hull": [L, B], "picture": "2560 px wide, 35 mm lens, 36 mm sensor: m per pixel = distance x %.6f" % PX,
       "vessel": "lying still, waves from the bow quarter, peaks over 10 min at 10 fps", "types": {}}
curves = {}
for tid in T.ORDER:
    rr = rows(tid, 45.0)
    lams = sorted((2 * math.pi / float(r[3]), float(r[0])) for r in rr)
    big = max(rr, key=lambda r: float(r[0]))
    lam_peak = 2 * math.pi / float(big[3])
    entry = {"hs": round(S.hs_total(T.type_spec(tid)), 2), "longest_wave_m": round(lams[-1][0], 1),
             "largest_wave_m": round(lam_peak, 1),
             "largest_wave_fades_from_m": round(5 * lam_peak, 0), "nears": {}}
    for nname, near in NEARS.items():
        e = {"geometry_flat_beyond_m": round(1.6 * near), "at": {}}
        for d in DIST:
            g, hv = gap(rr, d, near, tr)
            e["at"][f"{d:.0f} m"] = {"gap_m": round(g, 3), "heave_gap_m": round(hv, 3), "pixels": round(g / (d * PX), 1)}
        # the cure: near stretched to the vessel (near >= d + L, so 1.6 near is well past her)
        e["cured_near_to_vessel"] = {f"{d:.0f} m": round(gap(rr, d, max(near, d + L), tr)[0], 3) for d in DIST}
        e["cured_near_to_vessel_pixels"] = {k: round(v / (float(k.split()[0]) * PX), 1)
                                            for k, v in e["cured_near_to_vessel"].items()}
        # the other cure: the far vessel moves only on what is drawn under her (near stretched): her largest end
        # movement as a share of the full one
        full = ends(rr, tr)
        e["drawn_only_share_of_motion"] = {f"{d:.0f} m": round(drawn_only(rr, d, max(near, d + L), tr) / full, 2)
                                           if full > 1e-9 else 1.0 for d in DIST}
        entry["nears"][nname] = e
        if tid in ("NORTH_SEA", "ATLANTIC", "STORM"):
            ds = np.array([50, 100, 150, 200, 250, 300, 350, 400, 500, 600, 700, 800, 900, 1000, 1200, 1500, 2000.0])
            curves[(tid, nname)] = (ds, np.array([gap(rr, d, near, tr)[0] / (d * PX) for d in ds]))
    res["types"][tid] = entry
    print(tid, {k: v["at"] for k, v in entry["nears"].items()})


def ring_points(near):
    """Points of the Detailed sea mesh for a near (as blender/surroundings._sea_rings)."""
    from fresing_render.core import surroundings as SUR
    n, r, rings = 256, 0.4, []
    while r < near * 1.6:
        rings.append(r)
        r *= 1 + 2 * math.pi / n
    r = rings[-1]
    while r < SUR.SEA_RADIUS:
        r = min(SUR.SEA_RADIUS, r * 1.45)
        rings.append(r)
    return len(rings) * n + 1


res["ring_points_detailed_by_near"] = {f"{n:.0f}": ring_points(n) for n in (200.0, 620.0, 1124.0, 1700.0)}
res["ring_points_note"] = ("points of the Detailed sea mesh by near: the waves group works on every point each frame; "
                           "stretching near to a vessel 1 km away (1124 m) adds this many")
json.dump(res, open(os.path.join(RESULTS, "far_vessel.json"), "w"), indent=1)

fig, ax = plt.subplots(1, 2, figsize=(15, 6), dpi=100, sharey=True)
cols = {"NORTH_SEA": "#2b7bba", "ATLANTIC": "#3a9a5b", "STORM": "#d0592b"}
for i, nname in enumerate(NEARS):
    for tid in ("NORTH_SEA", "ATLANTIC", "STORM"):
        ds, px = curves[(tid, nname)]
        ax[i].plot(ds, px, "o-", color=cols[tid], label=T.TYPES[tid].title)
    ax[i].axhline(1.0, color="#888", ls="--", lw=1)
    ax[i].text(60, 1.15, "one pixel", color="#666")
    ax[i].axvspan(NEARS[nname], 1.6 * NEARS[nname], color="#f0d060", alpha=0.3)
    ax[i].set_title(f"Main model: {nname}\n(shaded: the drawn waves fade out; beyond it the water is flat)")
    ax[i].set_xlabel("distance of a 124 m vessel from the camera (m)")
    ax[i].set_yscale("log")
    ax[i].grid(alpha=0.3, which="both")
ax[0].set_ylabel("how far the hull rises or sinks against the drawn water\n(pixels in a 2560 px picture, 35 mm lens)")
ax[0].legend()
fig.suptitle("A vessel far from the camera rides waves that are no longer drawn under her (study 0597, prototype)",
             fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(os.path.join(IMG, "far_vessel.png"))
