"""Study 0744 – the clip: an invented two-part housing in two cranes, side view, two runs side by side.
Left: badly balanced (A's hook 1 m beside A's CoG) – bolts out – A swings and knocks B. Right: well balanced (each hook
over its own section's CoG) – bolts out – nothing moves. The motion is the prototype's own simulation (split.release).
``~/venv/bin/python tasks/0744/proto/clip.py`` writes tasks/0744/img/release.mp4, release.gif and frame_*.png."""

from __future__ import annotations

import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split as S  # noqa: E402

IMG = os.path.abspath(os.path.join(HERE, "..", "img"))
FPS = 25
ROPE = 12.0
HOLD, UNBOLT, FREE = 1.6, 1.6, 4.4          # seconds of each part


def run(x1):
    m = S.example()
    hs = [S.rope("crane 1", "A", x1), S.rope("crane 2", "B", 8.0)]
    v = S.vertical(m, hs)
    c = S.cut_vertical(m, hs, v)
    r = S.release(m, hs, v.forces, ropes_len=ROPE, t_end=FREE, every=int(round(1 / FPS / 2e-4)), dt=2e-4)
    return m, hs, v, c, r


def draw(ax, m, hs, v, c, r, k, title):
    """Frame k of the whole clip."""
    import matplotlib.patches as mp
    t_clip = k / FPS
    ax.clear()
    ax.set_xlim(-2.5, 13.5)
    ax.set_ylim(-1.2, 9.0)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=11, loc="left")
    free = t_clip >= HOLD + UNBOLT
    i = int(round((t_clip - HOLD - UNBOLT) * FPS)) if free else 0
    i = min(i, len(r["hist"]["t"]) - 1)
    bodies = r["bodies"]
    nb_left = 24
    if HOLD <= t_clip < HOLD + UNBOLT:
        nb_left = max(0, 24 - int((t_clip - HOLD) / UNBOLT * 25))
    elif free:
        nb_left = 0
    hit = False
    for n, col in (("A", "#7fa6c9"), ("B", "#c9a77f")):
        b = bodies[n]
        s = r["hist"]["pos"][n][i]
        P = S.place(b, s, b.corners)
        ax.add_patch(mp.Polygon(P, closed=True, fc=col, ec="#1c2430", lw=1.2, zorder=2))
        cg = S.place(b, s, [b.cog])[0]
        ax.plot(*cg, marker="o", ms=7, mfc="white", mec="#1c2430", zorder=4)
        ax.plot([cg[0] - 0.12, cg[0] + 0.12], [cg[1], cg[1]], color="#1c2430", lw=1, zorder=5)
        ax.text(cg[0], cg[1] - 0.45, f"{n} · {S.t(b.mass * S.G):.0f} t", ha="center", fontsize=9, zorder=5)
    # the flange and its bolts (drawn on A's face)
    fa = S.place(bodies["A"], r["hist"]["pos"]["A"][i], bodies["A"].face)
    ax.plot(fa[:, 0], fa[:, 1], color="#1c2430", lw=3, zorder=3)
    for j in range((nb_left + 2) // 3):                     # one mark for three bolts
        q = fa[0] + (fa[1] - fa[0]) * (0.08 + 0.84 * j / 7)
        ax.plot(*q, marker="s", ms=5, color="#d0342c", zorder=6)
    if r["hist"]["hit"][i] > 0.005:
        hit = True
    # ropes, hooks, readings
    for h in hs:
        b = bodies[h.section]
        s = r["hist"]["pos"][h.section][i]
        lug = S.place(b, s, [[h.point[0], h.point[2]]])[0]
        top = np.array([h.point[0], h.point[2] + ROPE])
        # the boom head is above the frame: draw the rope to the top of the picture
        ax.plot([lug[0], top[0]], [lug[1], 9.0], color="#1c2430", lw=1.2, zorder=1)
        ax.plot(*lug, marker="o", ms=5, color="#1c2430", zorder=6)
        load = r["hist"]["loads"][h.name][i]
        col = "#24734a" if h.name == "crane 1" else "#9a5f08"
        ax.text(top[0] + 0.15, 8.2, f"{h.name}\n{S.t(load):.1f} t", fontsize=10, color=col, va="top", fontweight="bold")
    # the flange force while bolted
    if not free:
        sh = c.shear_t
        if sh > 0.05:
            ax.annotate("", xy=(5.45, 3.9 - min(1.6, sh / 6)), xytext=(5.45, 3.9),
                        arrowprops=dict(arrowstyle="-|>", color="#d0342c", lw=2.5))
            ax.text(5.7, 4.2, f"flange: {sh:.2f} t across\n{c.bending_tm:.1f} t·m bending", fontsize=9, color="#d0342c")
        else:
            ax.text(5.25, 4.2, "flange: carries nothing", fontsize=9, color="#24734a")
    if HOLD <= t_clip < HOLD + UNBOLT:
        ax.text(0.0, 6.6, f"bolts out: {24 - nb_left} of 24", fontsize=10)
    if free:
        ax.text(0.0, 6.6, f"last bolt out + {r['hist']['t'][i]:.1f} s", fontsize=10)
        th = r["hist"]["th"]["A"][i]
        if abs(th) > 0.5:
            ax.text(0.0, 6.0, f"A tilted {abs(th):.0f}°", fontsize=10, color="#9b1c14")
    if hit:
        ax.text(5.0, -0.95, "flange faces knock (no contact in the model: drawn through)", fontsize=8.5,
                color="#9b1c14", ha="center")


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(IMG, exist_ok=True)
    bad = run(1.0)
    good = run(2.0)
    n = int((HOLD + UNBOLT + FREE) * FPS)
    tmp = os.path.join(IMG, "_frames")
    os.makedirs(tmp, exist_ok=True)
    fig, axs = plt.subplots(1, 2, figsize=(12.8, 4.4), dpi=100)
    keep = {"bolted": int(1.0 * FPS), "free_0.6": int((HOLD + UNBOLT + 0.6) * FPS),
            "free_1.2": int((HOLD + UNBOLT + 1.2) * FPS)}
    for k in range(n):
        draw(axs[0], *bad, k, "Badly balanced: crane 1 is 1 m beside A's CoG")
        draw(axs[1], *good, k, "Well balanced: each hook over its own section's CoG")
        fig.tight_layout()
        fig.savefig(os.path.join(tmp, f"f{k:04d}.png"))
        for name, kk in keep.items():
            if kk == k:
                fig.savefig(os.path.join(IMG, f"frame_{name}.png"))
    plt.close(fig)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png"),
                    "-pix_fmt", "yuv420p", "-vf", "scale=1280:-2", os.path.join(IMG, "release.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%04d.png"),
                    "-vf", "fps=12,scale=760:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse",
                    os.path.join(IMG, "release.gif")], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    print("frames", n)


if __name__ == "__main__":
    main()
