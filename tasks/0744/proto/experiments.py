"""Study 0744 – the numbers of the report and the page: ``~/venv/bin/python tasks/0744/proto/experiments.py`` writes
``tasks/0744/data.json`` and the plots in ``tasks/0744/img/`` (about 2 minutes on the 4-core web machine)."""

from __future__ import annotations

import itertools
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split as S  # noqa: E402

OUT = os.path.abspath(os.path.join(HERE, ".."))
IMG = os.path.join(OUT, "img")
t = S.t
r2 = lambda x: round(float(x), 2)   # noqa: E731


def ropes(x1, x2, give=0.002):
    return [S.rope("crane 1", "A", x1, give=give), S.rope("crane 2", "B", x2, give=give)]


def frame(F, x_hook=2.0, m=None, feet=(6.0, 10.0)):
    """Crane 1 on A at x_hook hoisted until it reads F t; B on frame feet. Returns holds, Vertical."""
    m = m or S.example()

    def run(h):
        hs = [S.rope("crane 1", "A", x_hook, hoist=h)] + [S.foot(f"foot {x:g}", "B", x) for x in feet]
        return hs, S.vertical(m, hs)
    lo, hi = -1.0, 1.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        hs, v = run(mid)
        if v.forces["crane 1"] < F * S.T:
            lo = mid
        else:
            hi = mid
    hs, v = run(0.5 * (lo + hi))
    return hs, v, 0.5 * (lo + hi)


def cutd(c):
    return dict(shear_t=r2(c.shear_t), bending_tm=r2(c.bending_tm), twist_tm=r2(t(abs(c.torsion))),
                along_t=r2(t(c.tension)))


def e1_hand_sums():
    m = S.example()
    out = {}
    for key, (x1, x2) in {"1": (2, 8), "2": (1, 8), "2b": (1, 9.5)}.items():
        hs = ropes(x1, x2)
        v = S.vertical(m, hs)
        c = S.cut_vertical(m, hs, v)
        from fresing_render.core import lifting_multi as MM
        app, _ = MM.plumb_shares(100.0, m.cog, [(x1, 0), (x2, 0)])
        out[key] = dict(hooks=[x1, x2], crane=[r2(t(v.forces["crane 1"])), r2(t(v.forces["crane 2"]))],
                        app_plumb_shares=[r2(a) for a in app], cut=cutd(c))
    out["3"] = {}
    for F in (60, 50, 40):
        hs, v, hoist = frame(F)
        c = S.cut_vertical(m, hs, v)
        out["3"][str(F)] = dict(feet=[r2(t(v.forces["foot 6"])), r2(t(v.forces["foot 10"]))], cut=cutd(c),
                                hoist_mm=r2(hoist * 1000))
    # sensitivity of the reading to hoisting in the frame case (t per mm)
    hs50, v50, h50 = frame(50)
    hsb = [S.rope("crane 1", "A", 2.0, hoist=h50 + 0.001)] + hs50[1:]
    out["3"]["t_per_mm"] = r2(t(S.vertical(m, hsb).forces["crane 1"] - v50.forces["crane 1"]))
    # crane over A's CoG off by 0.2 m with the reading at 60 t
    hs, v, _ = frame(60, x_hook=1.8)
    out["3"]["60_hook_0.2_off"] = cutd(S.cut_vertical(m, hs, v))
    return out


def e2_ways():
    """The table: ways of holding x what the flange carries, and what brings it to ~0."""
    m = S.example()
    rows = {}
    # a) two cranes, one rope per section – hoisting changes nothing
    hs = ropes(1, 8)
    v0 = S.vertical(m, hs)
    hs_h = [S.rope("crane 1", "A", 1, hoist=0.05), S.rope("crane 2", "B", 8)]
    v1 = S.vertical(m, hs_h)
    rows["two_ropes"] = dict(crane=[r2(t(v0.forces["crane 1"])), r2(t(v0.forces["crane 2"]))],
                             after_hoist_50mm=[r2(t(v1.forces["crane 1"])), r2(t(v1.forces["crane 2"]))],
                             tilt_deg_per_50mm=r2(math.degrees(math.atan(0.05 / 7.0))))
    # b) crane + frame: see e1 "3"
    # c) both sections on one crane (a 2-leg sling: one leg per section), then crane 2 takes B
    rows["one_then_two"] = one_then_two(m)
    # d) a section with no hold of its own (both cranes on A, or A on a spreader)
    hs = [S.rope("crane 1", "A", 1.0), S.rope("crane 2", "A", 4.8)]
    v = S.vertical(m, hs)
    rows["b_no_hold"] = dict(cut=cutd(S.cut_vertical(m, hs, v)), tips=v.tips,
                             crane=[r2(t(v.forces["crane 1"])), r2(t(v.forces["crane 2"]))])
    # e) machine on a frame with feet under both sections; crane 2 on B takes it up to 40 t:
    # the flange then depends on how stiff the feet are (indeterminate)
    rows["feet_under_both"] = feet_under_both(m)
    # f) three ropes in a line (two on A, one on B): range over the cranes' gives
    rows["three_in_line"] = three_in_line(m)
    # g) ballast: two ropes at 1 and 8 – ballast on A that brings its CoG under the hook
    hs = ropes(1, 8)
    # A's CoG to x = 1: ballast b at x = 0.2 (A's end): (60*2 + b*0.2)/(60+b) = 1 -> b = 60/0.8
    b = 60.0 / 0.8
    m_b = S.example(cog_a=((60 * 2 + b * 0.2) / (60 + b), 0, 1.5), mass_a=(60 + b) * 1000)
    vb = S.vertical(m_b, hs)
    rows["ballast"] = dict(ballast_t=r2(b), cut=cutd(S.cut_vertical(m_b, hs, vb)))
    return rows


def one_then_two(m):
    """Crane 1 carries the machine on a 2-leg sling (legs to A's lug at x = 1 and B's lug at x = 8, hook over the
    machine's CoG 6 m above the lugs); crane 2 hooks to B's second lug over B's CoG and hoists. The app's own hang
    (lifting_hang, legs as very stiff springs) at each hoist step: each leg's force and the flange's."""
    from fresing_render.core import lifting_hang as LH
    hook1 = np.array([4.4, 0.0, 9.2])
    la, lb = (1.0, 0.0, 3.2), (8.0, 0.0, 3.2)
    lb2 = (8.0, 0.0, 3.2)          # crane 2's shackle on the same lug, over B's CoG
    top2 = np.array([8.0, 0.0, 15.2])
    L1a = float(np.linalg.norm(hook1 - la))
    L1b = float(np.linalg.norm(hook1 - lb))
    steps = []
    body = LH.Body(m.mass, tuple(m.cog), "machine")
    # the app's legs stretch ~0.1 mm under the whole weight: hoisting crane 2 by tenths of a mm moves tonnes here
    # (a real crane gives ~2 mm per tonne – the shares at each step are what counts, not the mm)
    for hoist_mm in (0.0, 100.0, 200.0, 300.0, 400.0, 500.0, 700.0, 900.0):
        legs = [LH.Leg("crane 1 leg A", LH.fixed(hook1), (0, la), L1a),
                LH.Leg("crane 1 leg B", LH.fixed(hook1), (0, lb), L1b),
                LH.Leg("crane 2", LH.fixed(top2), (0, lb2), 12.0 - hoist_mm * 1e-3)]
        h = LH.solve([body], legs, hook=tuple(hook1), several_hooks=True)
        R, tr = h.poses[0][:3, :3], h.poses[0][:3, 3]
        f = {lg.name: lg for lg in h.legs}
        forces = []
        for lg, sec in zip(h.legs, ("A", "B", "B")):
            d = lg.top - lg.bottom
            forces.append((sec, lg.bottom, lg.force * d / max(1e-12, np.linalg.norm(d))))
        cnow = R @ np.asarray(m.flange.centre) + tr
        cogb = R @ np.asarray(m.B.cog) + tr
        F = np.array([0.0, 0.0, -m.B.mass * S.G])
        M = np.cross(cogb - cnow, F)
        for sec, p, fv in forces:
            if sec == "B":
                F, M = F + fv, M + np.cross(p - cnow, fv)
        F, M = -R.T @ F, -R.T @ M
        n, e1, e2 = m.flange.frame()
        c = S.Cut(F, M, float(-(F @ n)), np.array([F @ e1, F @ e2]), float(M @ n), np.array([M @ e1, M @ e2]))
        steps.append(dict(hoist_mm=r2(hoist_mm), legs={k: r2(t(v.force)) for k, v in f.items()},
                          vertical={k: r2(t(v.force * (v.top - v.bottom)[2] / np.linalg.norm(v.top - v.bottom)))
                                    for k, v in f.items()},
                          cut=cutd(c), tilt=r2(h.tilts[0])))
    return steps


def feet_under_both(m):
    out = []
    for ratio in (0.1, 0.3, 1.0, 3.0, 10.0):          # how much softer A's feet are than B's
        def run(h):
            hs = [S.foot("A foot 0.5", "A", 0.5, give=0.00005 * ratio), S.foot("A foot 3.5", "A", 3.5, give=0.00005 * ratio),
                  S.foot("B foot 6", "B", 6.0), S.foot("B foot 10", "B", 10.0),
                  S.rope("crane 2", "B", 8.0, hoist=h)]
            return hs, S.vertical(m, hs)
        lo, hi = -0.1, 0.5
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            hs, v = run(mid)
            if v.forces["crane 2"] < 40 * S.T:
                lo = mid
            else:
                hi = mid
        hs, v = run(mid)
        row = dict(a_feet_softer=ratio, feet={k: r2(t(x)) for k, x in v.forces.items()},
                   cut=cutd(S.cut_vertical(m, hs, v)))
        lo, hi = -0.1, 0.5                              # … and hoisted on until B's feet are free
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            hs, v = run(mid)
            if v.forces["B foot 6"] + v.forces["B foot 10"] > 1.0:
                lo = mid
            else:
                hi = mid
        hs, v = run(hi)
        row["b_feet_free"] = dict(crane2=r2(t(v.forces["crane 2"])), cut=cutd(S.cut_vertical(m, hs, v)))
        out.append(row)
    return out


def three_in_line(m):
    """Crane 1 + crane 3 on A (x = 0.5 and 3.5), crane 2 on B (x = 8): one too many in a line. The flange depends
    on how much each crane gives (rope length, boom) and how far each was hoisted: a range."""
    out = []
    for g1, g3 in ((0.002, 0.002), (0.001, 0.004), (0.004, 0.001), (0.002, 0.0005), (0.0005, 0.002)):
        hs = [S.rope("crane 1", "A", 0.5, give=g1), S.rope("crane 3", "A", 3.5, give=g3),
              S.rope("crane 2", "B", 8.0)]
        v = S.vertical(m, hs)
        out.append(dict(give_mm_per_t=[g1 * 1000, g3 * 1000, 2.0],
                        crane={k: r2(t(x)) for k, x in v.forces.items()}, cut=cutd(S.cut_vertical(m, hs, v))))
    # and: hoisting crane 3 by 10 mm from the equal-give state
    hs = [S.rope("crane 1", "A", 0.5), S.rope("crane 3", "A", 3.5, hoist=0.01), S.rope("crane 2", "B", 8.0)]
    v = S.vertical(m, hs)
    out.append(dict(give_mm_per_t=[2, 2, 2], hoist_crane3_mm=10, crane={k: r2(t(x)) for k, x in v.forces.items()},
                    cut=cutd(S.cut_vertical(m, hs, v))))
    return out


def e3_bolts():
    out = {}
    for bolt in ("M30", "M20"):
        m = S.example(bolt=bolt)
        hs = ropes(1, 8)
        v = S.vertical(m, hs)
        c = S.cut_vertical(m, hs, v)
        Ft, Fv = S.resistance(bolt)
        all_ = S.bolt_forces(m.flange, c)
        tb = S.two_body(m, hs)
        out[bolt] = dict(Ft_Rd_kN=r2(Ft / 1e3), Fv_Rd_kN=r2(Fv / 1e3),
                         all_bolts=dict(tension_kN=r2(all_.tension.max() / 1e3), shear_kN=r2(all_.shear.max() / 1e3),
                                        use=round(float(all_.use.max()), 3), in_tension=int((all_.tension > 1).sum())),
                         two_body=dict(tension_kN=r2(max(tb["bolt_tension"].values()) / 1e3),
                                       shear_kN=r2(max(tb["bolt_shear"].values()) / 1e3)),
                         orders={})
        for order in ("best", "cross", "round"):
            st = S.sequence(m.flange, c, order)
            out[bolt]["orders"][order] = dict(
                use=[round(s["use"], 3) for s in st], tension_kN=[r2(s["tension"] / 1e3) for s in st],
                shear_kN=[r2(s["shear"] / 1e3) for s in st], out=[s["out"] for s in st],
                over_from=next((s["left"] for s in st if s["use"] > 1.0), None))
    # the frame case with the reading 10 t short (50 t): what the crane sees while bolts come out (two bodies)
    m = S.example()
    hs, v, hoist = frame(50)
    seq = S.sequence(m.flange, S.cut_vertical(m, hs, v), "best")
    left = list(range(24))
    red = []
    for s in seq:
        for soft in (1.0, 20.0):
            tb = S.two_body(m, hs, present=left, bolt_soft=soft)
            red.append(dict(left=len(left), soft=soft, crane=r2(t(tb["holds"]["crane 1"]))))
        left.remove(s["out"])
    out["frame_50_crane_while_unbolting"] = red
    ang = lambda i: round((m.flange.first_deg + 360.0 * i / m.flange.n_bolts) % 360, 2)   # noqa: E731  (90 = top)
    out["last_bolts_deg"] = dict(case2=[ang(s_["out"]) for s_ in S.sequence(m.flange, S.cut_vertical(m, ropes(1, 8), S.vertical(m, ropes(1, 8))), "best")[-4:]],
                                 frame50=[ang(s_["out"]) for s_ in seq[-4:]],
                                 frame50_use=[round(s_["use"], 3) for s_ in seq[-6:]])
    return out


def e4_release():
    m = S.example()
    out = {}
    hs = ropes(1, 8)
    v = S.vertical(m, hs)
    for zeta in (0.0, 0.02, 0.1):
        r = S.release(m, hs, v.forces, zeta=zeta, t_end=6, every=25, first=2.0)
        f1 = S.spring_formula(v.forces["crane 1"], 60 * S.T, 0.002, zeta=zeta)
        f2 = S.spring_formula(v.forces["crane 2"], 40 * S.T, 0.002, zeta=zeta)
        out[f"case2_zeta{zeta}"] = dict(
            sim_peak=[r2(t(r["peak1"]["crane 1"])), r2(t(r["peak1"]["crane 2"]))],
            sim_low=[r2(t(r["low1"]["crane 1"])), r2(t(r["low1"]["crane 2"]))],
            sim_peak_6s=[r2(t(r["peak"]["crane 1"])), r2(t(r["peak"]["crane 2"]))],
            formula_peak=r2(t(f1["peak"])), formula_low2=r2(t(f2["lowest"])),
            formula_move_mm=[r2(f1["move"] * 1000), r2(f2["move"] * 1000)],
            formula_move_peak_mm=[r2(f1["move_peak"] * 1000), r2(f2["move_peak"] * 1000)],
            tilt_max=r2(r["th_max"]["A"]), tilt_end_rest=r2(math.degrees(math.atan(1.0 / 1.7))),
            hit_m=r2(r["hit"]), hit_t=r["hit_t"])
        if zeta == 0.02:
            h = r["hist"]
            out["case2_hist"] = dict(t=[round(x, 3) for x in h["t"]],
                                     c1=[r2(t(x)) for x in h["loads"]["crane 1"]],
                                     c2=[r2(t(x)) for x in h["loads"]["crane 2"]], thA=[r2(x) for x in h["th"]["A"]])
    # the frame case at 50 t: A drops
    hs, v, _ = frame(50)
    r = S.release(m, hs, v.forces, t_end=4, every=25, dt=1e-4)
    f = S.spring_formula(v.forces["crane 1"], 60 * S.T, 0.002)
    out["frame50"] = dict(sim_peak=r2(t(r["peak1"]["crane 1"])), formula_peak=r2(t(f["peak"])),
                          drop_mm=r2(f["move"] * 1000), drop_peak_mm=r2(f["move_peak"] * 1000),
                          sim_drop_peak_mm=r2(1000 * (1.5 - min(p[1] for p in r["hist"]["pos"]["A"]))),
                          feet_after=[r2(t(r["hist"]["loads"][k][-1])) for k in ("foot 6", "foot 10")],
                          hit_m=r2(r["hit"]))
    # the lug offset sweep: formula against the simulation, three rope lengths
    sweep = []
    for L in (4.0, 12.0, 25.0):
        for off in (0.0, 0.05, 0.1, 0.25, 0.5, 1.0):
            hs = ropes(2 - off, 8)
            v = S.vertical(m, hs)
            r = S.release(m, hs, v.forces, ropes_len=L, t_end=3, every=100, dt=4e-4, first=2.0)
            f = S.spring_formula(v.forces["crane 1"], 60 * S.T, 0.002)
            b = r["bodies"]["A"]
            fs = S.spring_formula(v.forces["crane 1"], 60 * S.T, 0.002, lug=(2 - off, S.LUG_Z), cog=(2, 1.5), k2=b.k2)
            sweep.append(dict(rope=L, off=off, before=r2(t(v.forces["crane 1"])), formula=r2(t(f["peak"])),
                              formula_swing=r2(t(fs["peak"])), sim=r2(t(r["peak1"]["crane 1"])),
                              tilt=r2(abs(r["th_max"]["A"])), hit_mm=round(1000 * r["hit"])))
    out["sweep"] = sweep
    return out


def e5_uncertainty():
    """Weights ± 5 %, CoGs 100 mm off along the machine, hooks 200 mm beside their place, a load cell ± 2 %."""
    corners = list(itertools.product((-1, 1), repeat=6))
    out = {}
    # U1: two ropes, planned over each CoG (the well-balanced case)
    V, Mb, C1, C2 = [], [], [], []
    for sa, sb, ca, cb, h1, h2 in corners:
        m = S.example(cog_a=(2 + 0.1 * ca, 0, 1.5), cog_b=(8 + 0.1 * cb, 0, 1.5), mass_a=60e3 * (1 + 0.05 * sa),
                      mass_b=40e3 * (1 + 0.05 * sb))
        hs = ropes(2 + 0.2 * h1, 8 + 0.2 * h2)
        v = S.vertical(m, hs)
        c = S.cut_vertical(m, hs, v)
        V.append(t(c.shear[1]))
        Mb.append(t(c.bending[0]))
        C1.append(t(v.forces["crane 1"]))
        C2.append(t(v.forces["crane 2"]))
    out["two_ropes_planned_balanced"] = dict(shear_t=[r2(min(V)), r2(max(V))], bending_tm=[r2(min(Mb)), r2(max(Mb))],
                                             crane1=[r2(min(C1)), r2(max(C1))], crane2=[r2(min(C2)), r2(max(C2))])
    # the same with only one error at a time (what matters most)
    one = {}
    for name, kw, hsx in (("weights 5 %", dict(mass_a=63e3, mass_b=38e3), (2, 8)),
                          ("a CoG 100 mm", dict(cog_a=(2.1, 0, 1.5)), (2, 8)),
                          ("a hook 200 mm", {}, (2.2, 8))):
        m = S.example(**kw)
        hs = ropes(*hsx)
        v = S.vertical(m, hs)
        c = S.cut_vertical(m, hs, v)
        one[name] = cutd(c)
    out["two_ropes_one_error"] = one
    # U2: crane + frame, the crane hoisted until its cell shows 60 t (the planned target = A's weight)
    V, Mb = [], []
    for sa, sb, ca, cb, h1, cell in corners:
        m = S.example(cog_a=(2 + 0.1 * ca, 0, 1.5), cog_b=(8 + 0.1 * cb, 0, 1.5), mass_a=60e3 * (1 + 0.05 * sa),
                      mass_b=40e3 * (1 + 0.05 * sb))
        F_true = 60.0 / (1 + 0.02 * cell)          # the cell shows 60 t: the true pull is within 2 %
        hs, v, _ = frame(F_true, x_hook=2 + 0.2 * h1, m=m)
        c = S.cut_vertical(m, hs, v)
        V.append(t(c.shear[1]))
        Mb.append(t(c.bending[0]))
    out["frame_target_60"] = dict(shear_t=[r2(min(V)), r2(max(V))], bending_tm=[r2(min(Mb)), r2(max(Mb))],
                                  zero_reading_range=[r2(57 * 0.98), r2(63 * 1.02)])
    return out


def e6_3d():
    m = S.example(cog_a=(2.0, 0.25, 1.5))
    h = S.hang_3d(m, [("A", (2.0, 0.0, S.LUG_Z)), ("B", (8.0, 0.0, S.LUG_Z))])
    a = S.hang_3d(m, [("A", (2.0, 0.0, S.LUG_Z)), ("B", (8.0, 0.0, S.LUG_Z))], alone=True)
    bf = S.bolt_forces(m.flange, h["cut"])
    h2 = S.hang_3d(m, [("A", (1.0, 0.0, S.LUG_Z)), ("B", (8.0, 0.0, S.LUG_Z))])
    a2 = S.hang_3d(m, [("A", (1.0, 0.0, S.LUG_Z)), ("B", (8.0, 0.0, S.LUG_Z))], alone=True)
    return dict(cog_a_off_y=0.25, roll_bolted=r2(abs(h["roll"])),
                roll_hand=r2(math.degrees(math.atan2(0.6 * 0.25, 1.7))), cut=cutd(h["cut"]),
                rolls_alone={k: r2(abs(v["roll"])) for k, v in a.items()},
                bolt_shear_kN=r2(bf.shear.max() / 1e3),
                hook_x_off=dict(cut=cutd(h2["cut"]), roll=r2(abs(h2["roll"])),
                                tilt_alone={k: r2(v["tilt"]) for k, v in a2.items()}),
                hang_ms=None)


def plots(d):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(IMG, exist_ok=True)
    # 1. the bolt sequence
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6), dpi=110)
    for ax, bolt in zip(axs, ("M30", "M20")):
        for order, col, lab in (("best", "#2d8a4e", "best order (found)"), ("cross", "#1f6fb2", "crosswise"),
                                ("round", "#c43b2f", "round the circle from the top")):
            u = d["bolts"][bolt]["orders"][order]["use"]
            ax.plot(range(24, 0, -1), u, color=col, label=lab, lw=2)
        ax.axhline(1.0, color="#1c2430", lw=1, ls="--")
        ax.set_xlim(24, 1)
        ax.set_yscale("log")
        ax.set_xlabel("bolts left")
        ax.set_title(f"{bolt} 8.8 – worst bolt (1.0 = EN 1993-1-8 limit)", fontsize=10)
        ax.grid(alpha=0.3)
    axs[0].set_ylabel("tension + shear use")
    axs[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "sequence.png"))
    plt.close(fig)
    # 2. the release, case 2
    h = d["release"]["case2_hist"]
    fig, ax = plt.subplots(figsize=(10, 3.6), dpi=110)
    ax.plot(h["t"], h["c1"], color="#24734a", lw=1.6, label="crane 1 (section A, 60 t)")
    ax.plot(h["t"], h["c2"], color="#9a5f08", lw=1.6, label="crane 2 (section B, 40 t)")
    fp = d["release"]["case2_zeta0.02"]["formula_peak"]
    ax.axhline(fp, color="#24734a", ls="--", lw=1)
    ax.text(5.9, fp + 1, f"spring formula: {fp:.1f} t", ha="right", fontsize=8, color="#24734a")
    ax.axhline(60, color="#888", ls=":", lw=1)
    ax.axhline(40, color="#888", ls=":", lw=1)
    ax.set_xlabel("seconds after the last bolt")
    ax.set_ylabel("hook load, t")
    ax.set_title("Hooks at x = 1 and 8 (A's lug 1 m beside its CoG), 12 m ropes, ζ = 2 %", fontsize=10)
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "release.png"))
    plt.close(fig)
    # 3. the sweep
    fig, ax = plt.subplots(figsize=(10, 3.6), dpi=110)
    sw = d["release"]["sweep"]
    offs = sorted({s["off"] for s in sw})
    ax.plot(offs, [next(s["formula"] for s in sw if s["off"] == o) for o in offs], "k--", label="spring formula")
    ax.plot(offs, [next(s["formula_swing"] for s in sw if s["off"] == o) for o in offs], "k:",
            label="spring formula + swing about a still lug")
    for L, col in ((4.0, "#1f6fb2"), (12.0, "#2d8a4e"), (25.0, "#c07a12")):
        ax.plot(offs, [s["sim"] for s in sw if s["rope"] == L], "o-", color=col, label=f"simulation, {L:g} m rope")
    ax.set_xlabel("A's lug beside A's CoG (m along the machine)")
    ax.set_ylabel("crane 1 peak in the first 2 s, t")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "offset.png"))
    plt.close(fig)


def main():
    t0 = time.time()
    d = dict(made="tasks/0744/proto/experiments.py")
    d["hand"] = e1_hand_sums()
    print("hand", round(time.time() - t0, 1))
    d["ways"] = e2_ways()
    print("ways", round(time.time() - t0, 1))
    d["bolts"] = e3_bolts()
    print("bolts", round(time.time() - t0, 1))
    d["release"] = e4_release()
    print("release", round(time.time() - t0, 1))
    d["uncertainty"] = e5_uncertainty()
    d["three_d"] = e6_3d()
    print("rest", round(time.time() - t0, 1))
    with open(os.path.join(OUT, "data.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    plots(d)
    print("done", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
