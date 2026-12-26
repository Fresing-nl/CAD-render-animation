"""Study 0597, piece S: the pictures and the clip (matplotlib, no Blender).

    ~/venv/bin/python tasks/0597/shore/pictures.py            # img/coast_depth.png, rays.png, surface_t.png, runup.png
    ~/venv/bin/python tasks/0597/shore/pictures.py --clip     # img/shore.mp4 (ffmpeg)

The sea is drawn the way the app would draw it from the maps: rows longer than ``L_MIN`` m (deep water) read a lattice
of maps (``LATTICE`` periods x directions, traced on a 4 m grid, read bilinear at the picture's 2 m points); shorter
rows are the open sea's; everything x the breaking (saturation); white water from the brightness map and the peak
row's phase (fading with the sea's Foam fade, 4 s); the waterline moves with the swash (Stockdon's setup and swash);
wet sand from the last 8 swash crests. No crest push (Gerstner) here.
"""

from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LightSource  # noqa: E402

import coast as CO  # noqa: E402
import rays as RY  # noqa: E402
import shore2 as S2  # noqa: E402
from fresing_render.core import sea as SEA  # noqa: E402
from fresing_render.core import sea_types as ST  # noqa: E402

IMG = os.path.join(HERE, "img")
L_MIN = 20.0
LATTICE = (4, 5)
STEP = 4.0
PIX = 2.0


class Shore:
    """Everything the pictures need for one ocean type on the invented coast."""

    def __init__(self, tid="NORTH_SEA", lattice=LATTICE):
        self.tid = tid
        self.t = CO.make()
        self.F = CO.DepthField(self.t)
        self.spec = ST.type_spec(tid)
        R = self.R = S2.rows_of(self.spec)
        n = int(round(2 * CO.HALF / STEP)) + 1
        g = np.linspace(-CO.HALF, CO.HALF, n)
        self.X4, self.Y4 = np.meshgrid(g, g)
        dep4 = self.F.depth_at(self.X4, self.Y4)
        self.sel = S2.shoreward(R) & (R["L0"] >= L_MIN)
        lt, la, om, th = S2.lattice(R, self.sel, *lattice)
        self.lt, self.la = lt, la
        kref = np.array([RY.k_of(o, R["depth"]) for o in om])
        # the peak row and the lattice node nearest it: its rays carry the breaking
        self.peak = int(np.argmax(np.where(self.sel, R["amp"], 0)))
        dist = (np.log(2 * math.pi / om) - math.log(2 * math.pi / R["omega_w"][self.peak])) ** 2 / 0.1 ** 2 + \
            (th - R["theta"][self.peak]) ** 2 / math.radians(10) ** 2
        node = int(np.argmin(dist))
        self.M = S2.make_maps(self.F, om, kref, th, step=STEP, wet=dep4 > RY.H_STOP, keep=(node,))
        nr = len(R["amp"])
        self.dphi = np.zeros((nr, n, n), np.float32)
        self.K = np.ones((nr, n, n), np.float32)
        for r in np.where(self.sel)[0]:
            self.dphi[r], self.K[r] = S2.row_maps_from_lattice(R, r, self.M, lt, la)
        self.K[~S2.shoreward(R)] = 1.0
        hs_unb = S2.hs_unbroken(R["amp"], self.K)
        self.sat4, self.spast4 = S2.saturation(dep4, hs_unb, self.M.kept[node], STEP, CO.HALF)
        self.hs4 = hs_unb * self.sat4
        self.bright4 = S2.white_brightness(self.sat4, self.spast4)
        # run-up of the plain beach (1:30) for the whole coast in the top views and the clip; the cut uses its own slope
        tp = max(SEA.systems(self.spec), key=lambda s: s[0])[1]
        self.tp = tp
        self.run = S2.stockdon(SEA.hs_total(self.spec), tp, 1 / 30)
        self.omega_p = R["omega"][self.peak]
        self.dep4 = dep4

    def grid(self, x0=-300.0, x1=350.0, y0=-480.0, y1=480.0, step=PIX):
        xs = np.arange(x0, x1 + 1e-9, step)
        ys = np.arange(y0, y1 + 1e-9, step)
        X, Y = np.meshgrid(xs, ys)
        z = self.F.depth_at(X, Y)
        return X, Y, -z

    def read(self, arr, X, Y):
        return S2.sample(arr, CO.HALF, STEP, X, Y)

    def eta(self, X, Y, t, min_len=4.0):
        R = self.R
        e = np.zeros(X.shape)
        for r in range(len(R["amp"])):
            if 2 * math.pi / R["k_ref"][r] < min_len:
                continue                                    # ripples: the shader's in the app
            p = R["k_ref"][r] * (R["dx"][r] * X + R["dy"][r] * Y) + R["phase"][r] - R["omega"][r] * t
            if self.sel[r]:
                p = p + self.read(self.dphi[r], X, Y)
                k = self.read(self.K[r], X, Y)
            else:
                k = 1.0
            e += R["amp"][r] * k * np.sin(p)
        return e * self.read(self.sat4, X, Y)

    def peak_phase(self, X, Y):
        r = self.peak
        R = self.R
        return R["k_ref"][r] * (R["dx"][r] * X + R["dy"][r] * Y) + self.read(self.dphi[r], X, Y) + R["phase"][r]


def water_level(eta, dep, run, z_swash, inner=1.0):
    """The water's height: the waves over the still water, the setup growing towards the waterline, and in the inner
    surf (depth < ``inner`` m) blending into the swash's level, which runs on up the beach."""
    b = np.clip(1.0 - dep / inner, 0.0, 1.0)
    wave = eta + run["setup"] * np.clip(1.0 - dep / 2.0, 0.0, 1.0)
    return np.where(dep > 0, wave * (1 - b) + np.maximum(z_swash, wave) * b, z_swash)


def shade_frame(sh, X, Y, zt, t, ax=None, title=None):
    """The coast and the sea at time t as a shaded relief seen from above (RGB array)."""
    eta = sh.eta(X, Y, t)
    dep = -zt
    run = sh.run
    phi_p = sh.peak_phase(X, Y)
    psi = sh.omega_p * t - phi_p
    group = None
    z_swash = S2.swash_level(run["setup"], run["swash"], psi, group)
    wetline = dep > 0
    # the water's level: the waves (fading to the swash level at the waterline) – in the swash zone, the swash
    level = water_level(eta, dep, run, z_swash)
    water = level > zt + 0.005
    foam = S2.foam_now(sh.read(sh.bright4, X, Y), phi_p, sh.omega_p, t)
    swash_white = np.where(~wetline & water, 0.6, 0.0)
    foam = np.maximum(foam, swash_white)
    wet = S2.wetness(zt, run["setup"], run["swash"], phi_p, sh.omega_p, t, omega_g=None)
    ls = LightSource(azdeg=300, altdeg=35)
    shade_w = LightSource(azdeg=300, altdeg=30).hillshade(level, vert_exag=8.0, dx=PIX, dy=PIX)
    shade_l = ls.hillshade(zt, vert_exag=3.0, dx=PIX, dy=PIX)
    shade = np.where(water, shade_w, shade_l)
    # colours
    sand = np.array([0.80, 0.72, 0.55])
    wet_sand = np.array([0.55, 0.48, 0.36])
    dune = np.array([0.55, 0.60, 0.40])
    deep = np.array([0.05, 0.20, 0.30])
    shallow = np.array([0.15, 0.50, 0.50])
    hland = np.clip(zt / 3.0, 0, 1)[..., None]
    land = sand * (1 - hland) + dune * hland
    land = land * (1 - 0.8 * wet[..., None]) + wet_sand * 0.8 * wet[..., None]
    wd = np.clip((level - zt) / 6.0, 0, 1)[..., None]
    wcol = shallow * (1 - wd) + deep * wd
    col = np.where(water[..., None], wcol, land)
    col = col * (0.45 + 0.75 * shade[..., None])
    f = np.clip(foam, 0, 1)[..., None] * water[..., None]
    col = col * (1 - f) + np.array([0.95, 0.96, 0.95]) * f
    return np.clip(col, 0, 1)


def fig_coast(sh):
    X, Y, zt = sh.grid(-500, 500, -500, 500, 2.0)
    fig, ax = plt.subplots(figsize=(9, 8.2))
    ls = LightSource(azdeg=300, altdeg=40)
    rgb = ls.shade(zt, cmap=plt.get_cmap("gist_earth"), vert_exag=4, blend_mode="soft", vmin=-32, vmax=8, dx=2, dy=2)
    ax.imshow(rgb, origin="lower", extent=[-500, 500, -500, 500])
    cs = ax.contour(X, Y, -zt, levels=[1, 2, 5, 10, 20], colors="white", linewidths=0.7)
    ax.clabel(cs, fmt="%d m", fontsize=8)
    ax.contour(X, Y, zt, levels=[0], colors="k", linewidths=1.4)
    for txt, (x, y) in {"bay (beach 1:60)": (230, -120), "sandbar": (130, -30), "headland (1:15)": (-20, 400),
                        "island": (-230, -400), "plain beach (1:30)": (180, 150), "open sea, 30 m deep": (-460, 0)}.items():
        ax.annotate(txt, (x, y), color="k", fontsize=10, ha="left", backgroundcolor=(1, 1, 1, 0.6))
    ax.set_xlabel("metres (the land is to the right, the open sea to the left)")
    ax.set_ylabel("metres")
    ax.set_title("The invented coast: water depth (white lines, metres) and the waterline (black)")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "coast_depth.png"), dpi=110)
    plt.close(fig)


def fig_rays(tid="ATLANTIC", T=13.0, toward=-20.0):
    t = CO.make()
    F = CO.DepthField(t)
    w = 2 * math.pi / T
    th = math.radians(toward)
    kref = RY.k_of(w, 30.0)
    R = RY.trace(F, [w], [kref], [th], y_lo=-560, y_hi=560 + 900 * math.tan(-th), dy=2.0, ds=4.0)
    M = S2.make_maps(F, [w], [kref], [th], step=2.0, dy=1.0, ds=2.0, wet=None)
    X, Y = M.X, M.Y
    dep = F.depth_at(X, Y)
    phi = M.dphi[0] + kref * (math.cos(th) * X + math.sin(th) * Y)
    fig, ax = plt.subplots(figsize=(9, 8.2))
    zt = -dep
    ls = LightSource(azdeg=300, altdeg=40)
    rgb = ls.shade(zt, cmap=plt.get_cmap("gist_earth"), vert_exag=4, blend_mode="soft", vmin=-32, vmax=8, dx=2, dy=2)
    ax.imshow(rgb, origin="lower", extent=[-500, 500, -500, 500], alpha=0.85)
    for i in range(0, R.x.shape[1], 8):
        a = R.alive[0, i]
        if a.sum() < 2:
            continue
        ax.plot(R.x[0, i][a], R.y[0, i][a], color=(0.9, 0.3, 0.1), lw=0.5, alpha=0.8)
    # crest lines: where the (continuous) phase is pi/2 + 2 pi n
    ph = np.where(dep > 0.05, phi, np.nan)
    lv = np.arange(np.floor(np.nanmin(ph) / (2 * math.pi)), np.ceil(np.nanmax(ph) / (2 * math.pi)) + 1) * 2 * math.pi + 0.5 * math.pi
    ax.contour(X, Y, ph, levels=lv, colors="white", linewidths=1.1, linestyles="solid")
    ax.contour(X, Y, zt, levels=[0], colors="k", linewidths=1.2)
    ax.set_xlim(-500, 500)
    ax.set_ylim(-500, 500)
    ax.set_title("One swell, 13 s, from the upper left (20° off square to the beach): wave rays (orange) and\n"
                 "crest lines (white) bend towards the shallow water – into the bay, round the headland and the island")
    ax.set_xlabel("metres")
    ax.set_ylabel("metres")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "rays.png"), dpi=110)
    plt.close(fig)


def fig_surface(sh, t=20.0):
    X, Y, zt = sh.grid()
    rgb = shade_frame(sh, X, Y, zt, t)
    fig, ax = plt.subplots(figsize=(9.0, 11.5))
    ext = [X.min(), X.max(), Y.min(), Y.max()]
    ax.imshow(rgb, origin="lower", extent=ext)
    ax.set_title(f"{ST.TYPES[sh.tid].title} type on the invented coast, one moment, seen from above:\n"
                 "waves bend into the bay and break on the sandbar and the beach (white water);\n"
                 "darker sand = wet from the last waves running up the beach", fontsize=10)
    ax.set_xlabel("metres")
    ax.set_ylabel("metres")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "surface_t.png"), dpi=110)
    plt.close(fig)


def fig_runup(sh, y_cut=-80.0, name="bay"):
    xs = np.arange(-300, 320, 0.5)
    ys = np.full_like(xs, y_cut)
    zt = -sh.F.depth_at(xs, ys)
    # the run-up with this cut's own foreshore slope (over +-1 m of height round the waterline)
    lo_x, hi_x = xs[np.argmin(np.abs(zt + 1.0))], xs[np.argmin(np.abs(zt - 1.0))]
    beta = 2.0 / max(abs(hi_x - lo_x), 1e-6)
    run_all = sh.run
    sh.run = S2.stockdon(SEA.hs_total(sh.spec), sh.tp, beta)
    fig, axs = plt.subplots(2, 1, figsize=(12, 8), sharex=False)
    for ax, (lo, hi) in zip(axs, ((-300, 320), (150, 310))):
        m = (xs >= lo) & (xs <= hi)
        ax.fill_between(xs[m], zt[m], -32, color=(0.80, 0.72, 0.55))
        for k, t in enumerate(np.linspace(0, sh.tp, 6, endpoint=False)):
            e = sh.eta(xs[None, :], ys[None, :], t)[0]
            run = sh.run
            psi = sh.omega_p * t - sh.peak_phase(xs, ys)
            zs = S2.swash_level(run["setup"], run["swash"], psi)
            dep = -zt
            level = water_level(e, dep, run, zs)
            water = level > zt
            ax.plot(xs[m], np.where(water, level, np.nan)[m], color=(0.1, 0.35, 0.6), lw=0.8, alpha=0.7,
                    label="the water at 6 moments of one wave period" if k == 0 else None)
        hs = sh.read(sh.hs4, xs, ys)
        ax.plot(xs[m], (0.5 * hs)[m], color="k", ls="--", lw=0.8, label="half the wave height (Hs / 2) after breaking")
        sat = sh.read(sh.sat4, xs, ys)
        jb = np.argmax((sat < 0.98) & (zt < 0))
        ax.axvline(xs[jb], color="r", lw=1, ls=":")
        ax.annotate(" waves start to break", (xs[jb], -2.0 if lo > 0 else -8.0), color="r", fontsize=9)
        r2 = sh.run["r2"]
        xr = xs[np.argmax(zt > r2)]
        ax.axhline(0, color=(0.3, 0.3, 0.3), lw=0.6)
        ax.plot([xr], [r2], "v", color="purple")
        ax.annotate(f"run-up reaches {r2:.2f} m above the still water", (xr, r2 + 0.15), color="purple", fontsize=9,
                    ha="right")
        ax.set_xlim(lo, hi)
        ax.set_ylim(-4 if lo > 0 else -32, 3)
        ax.set_ylabel("height (m), still water = 0")
    axs[0].set_title(f"{ST.TYPES[sh.tid].title} sea, a cut across the {name} (y = {y_cut:.0f} m): the whole cut, and "
                     "the last 160 m enlarged")
    axs[0].legend(loc="lower right", fontsize=8)
    axs[1].set_xlabel(f"metres across the shore (the open sea to the left); beach slope at the waterline 1:{1 / beta:.0f}")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "runup.png"), dpi=110)
    plt.close(fig)
    sh.run = run_all


def clip(sh, seconds=10.0, fps=12, width=960):
    X, Y, zt = sh.grid(-250, 350, -470, 430, 2.0)
    frames = os.path.join(HERE, "img", "_frames")
    os.makedirs(frames, exist_ok=True)
    n = int(seconds * fps)
    h_px = int(width * X.shape[0] / X.shape[1]) // 2 * 2
    for i in range(n):
        rgb = shade_frame(sh, X, Y, zt, 20.0 + i / fps)
        img = (rgb[::-1] * 255).astype(np.uint8)
        # nearest resize to width x h_px
        yi = (np.arange(h_px) * img.shape[0] / h_px).astype(int)
        xi = (np.arange(width) * img.shape[1] / width).astype(int)
        img = img[yi][:, xi]
        plt.imsave(os.path.join(frames, f"f{i:04d}.png"), img)
    out = os.path.join(IMG, "shore.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(frames, "f%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24", out], check=True)
    for f in os.listdir(frames):
        os.remove(os.path.join(frames, f))
    os.rmdir(frames)
    print("wrote", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--clip", action="store_true")
    ap.add_argument("--type", default="NORTH_SEA")
    a = ap.parse_args()
    os.makedirs(IMG, exist_ok=True)
    sh = Shore(a.type)
    if a.clip:
        clip(sh)
    else:
        fig_coast(sh)
        fig_rays()
        fig_surface(sh)
        fig_runup(sh)
        print("pictures written")
