"""Task 0616: the study's numbers – written to ``data.json`` (and, with ``--pictures`` / ``--clip``, the pictures and
the clip through ``ship_pictures.py`` / ``ship_clip.py``).

    ~/venv/bin/python tasks/0616/experiments.py              # data.json (~15 s)
    ~/venv/bin/python tasks/0616/experiments.py --pictures   # + img/*.png (2560 px wide)
    ~/venv/bin/python tasks/0616/experiments.py --clip       # + img/ahc.mp4, frames.json
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import ship_cranes as S  # noqa: E402
import multi_lift as M  # noqa: E402

DT = 0.02
SECONDS = 600.0                       # ten minutes: the window the app's sea-state numbers stand for
T = np.arange(0.0, SECONDS, DT)

# the invented winch of the deck crane (subsea duty) and the passive unit
LINE_SPEED = 2.0                      # m/s of rope at the drum
LINE_ACCEL = 1.5                      # m/s²
DELAY = 0.10                          # s: sensor + controller + drive
PASSIVE_T = 30.0                      # s natural period of the gas spring under the load
PASSIVE_Z = 0.15
PASSIVE_STROKE = 5.0                  # m
LOAD = 8000.0                         # kg at the deck crane's hook
SEAS = (("Calm", "CALM", 1.0), ("Rough", "ROUGH", 1.0), ("Rough × 1.5", "ROUGH", 1.5))


def r3(v, n=3):
    return round(float(v), n)


def crane_over_the_side():
    c = S.DeckCrane()
    c.reach((18.0, 22.0), load_kg=LOAD)
    return c


def tips(c: S.DeckCrane, af: S.AFrame) -> dict:
    return {"Deck crane, boom head 11 m outside the starboard side": tuple(c.head()),
            "A-frame sheave, 30° over the stern": af.tip(30.0),
            "Midship on deck (for comparison)": (0.0, 0.0, 5.0)}


def tip_table(c, af) -> list:
    rows = []
    for sea, state, k in SEAS:
        ship = S.Ship(state=state, strength=k)
        h, r, p = ship.channels(T)
        for name, pt in tips(c, af).items():
            w = ship.world(pt, T)
            z = w[:, 2]
            vz = np.gradient(z, DT)
            hor = np.hypot(w[:, 0] - w[:, 0].mean(), w[:, 1] - w[:, 1].mean())
            rows.append({"sea": sea, "point": name, "at": [r3(x, 2) for x in pt],
                         "heave": r3(S.peak(h), 2), "roll": r3(math.degrees(S.peak(r)), 2),
                         "pitch": r3(math.degrees(S.peak(p)), 2),
                         "rise": r3(S.peak(z), 2), "period": r3(S.mean_period(z, DT), 1),
                         "speed": r3(np.max(np.abs(vz)), 2),
                         "accel": r3(np.max(np.abs(np.gradient(vz, DT)[5:-5])), 2),
                         "factor": r3(S.vertical_factor(z, DT), 3), "sideways": r3(float(hor.max()), 2),
                         "hand_form_off": r3(np.max(np.abs((z - pt[2]) - ship.small(pt, T))), 3)})
    return rows


def modes(z, falls=1, line_speed=LINE_SPEED, period=PASSIVE_T, stroke=PASSIVE_STROKE) -> dict:
    a = S.ahc(z, DT, line_speed, LINE_ACCEL, DELAY, falls=falls)
    pv = S.passive(z, DT, period, PASSIVE_Z, stroke)
    u = z - z.mean()
    turns = int(np.sum(np.diff(np.sign(a["speed"])) != 0))
    return {"off": {"hook": r3(S.peak(u), 2), "taken_out": 0.0},
            "passive": {"hook": r3(S.peak(pv["hook"][1500:]), 2), "taken_out": r3(S.taken_out(u[1500:], pv["hook"][1500:]), 3),
                        "travel": r3(np.max(np.abs(pv["travel"])), 2), "at_end": r3(pv["at_end"], 3)},
            "active": {"hook": r3(S.peak(a["hook"]), 3), "taken_out": r3(a["taken_out"], 3),
                       "line_speed": r3(np.max(np.abs(a["speed"])), 2), "at_limit": r3(a["at_limit"], 3),
                       "line_travel": r3(a["line"].max() - a["line"].min(), 2),
                       "line_per_hour": r3(np.sum(np.abs(np.diff(a["line"]))) * 3600 / SECONDS, 0),
                       "drum_deg": r3(a["drum"].max() - a["drum"].min(), 0),
                       "reversals_per_hour": r3(turns * 3600 / SECONDS, 0)},
            "_series": {"tip": u, "passive": pv["hook"], "active": a["hook"], "speed": a["speed"], "line": a["line"]}}


def compensation(c) -> dict:
    out = {"winch": {"line_speed": LINE_SPEED, "line_accel": LINE_ACCEL, "delay": DELAY},
           "passive": {"period": PASSIVE_T, "zeta": PASSIVE_Z, "stroke": PASSIVE_STROKE,
                       "gas_m3_at_200bar": r3(S.gas_volume(LOAD, 200e5, PASSIVE_T), 2),
                       "piston_cm2": r3(LOAD * S.G / 200e5 * 1e4, 1)},
           "load": LOAD, "seas": {}, "falls": {}, "speeds": [], "periods": []}
    head = tuple(c.head())
    for sea, state, k in SEAS:
        z = S.Ship(state=state, strength=k).world(head, T)[:, 2]
        m = modes(z)
        m.pop("_series")
        out["seas"][sea] = m
    z = S.Ship(state="ROUGH").world(head, T)[:, 2]
    for falls in (1, 2, 4):
        m = modes(z, falls=falls)["active"]
        out["falls"][str(falls)] = m
    for v in (0.5, 1.0, 1.5, 2.0, 3.0):
        a = S.ahc(z, DT, v, LINE_ACCEL, DELAY)
        out["speeds"].append({"line_speed": v, "hook": r3(S.peak(a["hook"]), 3), "taken_out": r3(a["taken_out"], 3),
                              "at_limit": r3(a["at_limit"], 3)})
    for d in (0.0, 0.05, 0.10, 0.20, 0.40):
        a = S.ahc(z, DT, 10.0, 50.0, d)
        out.setdefault("delays", []).append({"delay": d, "hook": r3(S.peak(a["hook"]), 3),
                                             "taken_out": r3(a["taken_out"], 3)})
    u = z - z.mean()
    for per in (8.0, 12.0, 16.0, 20.0, 30.0, 45.0):
        pv = S.passive(z, DT, per, PASSIVE_Z)
        out["periods"].append({"period": per, "hook": r3(S.peak(pv["hook"][3000:]), 2),
                               "taken_out": r3(S.taken_out(u[3000:], pv["hook"][3000:]), 3),
                               "travel": r3(np.max(np.abs(pv["travel"])), 2),
                               "gas_m3_at_200bar": r3(S.gas_volume(LOAD, 200e5, per), 2)})
    # constant tension: the load stands on a supply vessel alongside; the rope has to follow tip − that deck
    ship = S.Ship(state="ROUGH")
    boat = S.Ship(name="SV-60 (invented supply vessel)", length=60.0, beam=14.0, deck=2.5, state="ROUGH",
                  centre=(18.0, 33.0), roll_period=8.0)
    deck = boat.world((0.0, -3.0, 2.5), T)[:, 2]                     # the cargo deck under the hook
    rel = z - deck
    v_rel = np.gradient(rel, DT)
    ct = S.ahc(rel, DT, LINE_SPEED, LINE_ACCEL, DELAY)
    out["constant_tension"] = {"boat": "60 × 14 m alongside to starboard", "deck_rise": r3(S.peak(deck), 2),
                               "tip_rise": r3(S.peak(z), 2), "relative": r3(S.peak(rel), 2),
                               "relative_speed": r3(np.max(np.abs(v_rel)), 2),
                               "slack_or_snatch": r3(S.peak(ct["hook"]), 3), "at_limit": r3(ct["at_limit"], 3)}
    # the load bouncing on its own rope (hand form): when the depth brings it into the waves
    out["rope_bounce"] = [{"depth": L, "load_t": m / 1000, "period": r3(S.rope_period(m, 6e7, L, added=m), 1)}
                          for L, m in ((100, 8000), (1000, 8000), (3000, 8000), (1000, 100000), (2000, 100000),
                                       (3000, 100000))]
    return out


def leads(c) -> dict:
    out = {"radius": r3(c.radius(), 2), "tip_above_bearing": r3(c.head()[2] - (c.t[2] + 1.7), 2), "rows": [], "swing": []}
    for sea, state, k in SEAS:
        ship = S.Ship(state=state, strength=k)
        down = ship.gravity(T)
        for slew, name in ((90.0, "over the starboard side"), (0.0, "over the stern"), (45.0, "over the quarter")):
            off, side = S.lead_angles(down, slew)
            arm = S.moment_arm(out["radius"], out["tip_above_bearing"], float(np.max(off)))
            out["rows"].append({"sea": sea, "boom": name, "off_lead": r3(np.max(np.abs(off)), 2),
                                "side_lead": r3(np.max(np.abs(side)), 2), "arm": r3(arm, 2),
                                "arm_factor": r3(arm / out["radius"], 3),
                                "side_force_pct": r3(100 * math.tan(math.radians(float(np.max(np.abs(side))))), 1)})
    ship = S.Ship(state="ROUGH")
    w = ship.world(tuple(c.head()), T)
    for rope in (5.0, 10.0, 16.0, 30.0, 60.0, 120.0):
        sy = S.swing(w[:, 1], DT, rope)
        sx = S.swing(w[:, 0], DT, rope)
        sw = np.hypot(sx, sy)[3000:]
        out["swing"].append({"rope": rope, "period": r3(S.pendulum_period(rope), 1), "swing": r3(sw.max(), 2),
                             "angle": r3(math.degrees(math.atan2(sw.max(), rope)), 1)})
    out["use"] = {"load": LOAD, "even_keel": r3(c.use(LOAD), 3)}
    return out


def a_frame(af: S.AFrame) -> dict:
    out = {"leg": af.leg, "limits": af.limits, "swl": af.swl, "rows": [], "push_kN": r3(af.cyl_capacity()[0] / 1000, 1),
           "pull_kN": r3(af.cyl_capacity()[1] / 1000, 1)}
    for tilt in (-20, -10, 0, 10, 20, 30, 40, 45):
        out["rows"].append({"tilt": tilt, "outreach": r3(af.outreach(tilt), 2), "sheave_z": r3(af.sheave(tilt)[1], 2),
                            "cylinder": r3(af.cyl_length(tilt), 3), "force_per_10t_kN": r3(af.cyl_force(tilt, 10000.0) / 1000, 1),
                            "moved_by_rams_t": r3(af.swl_at(tilt) / 1000, 1),
                            "hook_rise": r3(-af.hook_drop(0.0, tilt), 2)})
    out["stroke"] = r3(af.cyl_length(af.limits[1]) - af.cyl_length(af.limits[0]), 3)
    ship = S.Ship(state="ROUGH")
    _h, _r, p = ship.channels(T)
    pk = float(np.max(np.abs(p)))
    out["pitch_deg"] = r3(math.degrees(pk), 2)
    out["force_pitch"] = [r3(af.cyl_force(30.0, 10000.0, down=(math.sin(s * pk), -math.cos(s * pk))) / 1000, 1)
                          for s in (-1, 0, 1)]
    return out


def two_cranes() -> dict:
    """One spool on two hooks: (a) two cranes along the starboard side, (b) two across the stern, (c) one on the ship
    and one on the quay. Rough sea, 120 s, every 0.2 s."""
    sp = S.Spool()
    t = np.arange(0.0, 120.0, 0.2)
    ship = S.Ship(state="ROUGH")
    c1 = S.DeckCrane("Crane 1", foot=(11.0, 8.0, 7.0))
    c2 = S.DeckCrane("Crane 2", foot=(25.0, 8.0, 7.0))
    c1.reach((11.0, 22.0), load_kg=sp.mass / 2)
    c2.reach((25.0, 22.0), load_kg=sp.mass / 2)
    drop = 4.0                                                       # hooks this far under the boom heads
    cases = {
        "along": (tuple(c1.head() - (0, 0, drop)), tuple(c2.head() - (0, 0, drop)), None),
        "across": ((40.0, -7.0, 16.0), (40.0, 7.0, 16.0), None),
        "ship_and_quay": (tuple(c1.head() - (0, 0, drop)), tuple(c2.head() - (0, 0, drop)), "b"),
    }
    out = {"load_t": sp.mass / 1000, "lugs": sp.lugs, "above": sp.above, "cases": {}, "series": {}}
    for name, (a, b, fixed) in cases.items():
        wa, wb = ship.world(a, t), ship.world(b, t)
        if fixed == "b":
            wb = np.repeat(np.asarray(b, float)[None, :], len(t), axis=0)
        sh, tilt, ang, gap = [], [], [], []
        t0 = time.perf_counter()
        for i in range(len(t)):
            r = S.two_hooks(sp, wa[i], wb[i], M.planar_hang)
            sh.append(r["share"])
            tilt.append(r["tilt"])
            ang.append(max(r["angle"]))
            gap.append(float(np.linalg.norm(wb[i] - wa[i])))
        ms = (time.perf_counter() - t0) / len(t) * 1000
        sh = np.array(sh)
        fz = max(S.vertical_factor(ship.world(a, np.arange(0, 120, DT))[:, 2], DT),
                 1.0 if fixed else S.vertical_factor(ship.world(b, np.arange(0, 120, DT))[:, 2], DT))
        out["cases"][name] = {"share_a": [r3(sh[:, 0].min() / 1000, 3), r3(sh[:, 0].max() / 1000, 3)],
                              "share_b": [r3(sh[:, 1].min() / 1000, 3), r3(sh[:, 1].max() / 1000, 3)],
                              "share_swing_pct": r3(100 * (sh[:, 0].max() - sh[:, 0].min()) / 2 / sp.mass, 2),
                              "tilt": r3(np.max(np.abs(tilt)), 2), "rope_angle": r3(max(ang), 2),
                              "hooks_apart": [r3(min(gap), 3), r3(max(gap), 3)],
                              "vertical_factor": r3(fz, 3), "ms_per_moment": r3(ms, 2)}
        out["series"][name] = {"t": [r3(x, 1) for x in t], "a": [r3(x / 1000, 3) for x in sh[:, 0]],
                               "tilt": [r3(x, 2) for x in tilt]}
    out["use"] = {"crane_1": r3(c1.use(sp.mass / 2), 3), "crane_2": r3(c2.use(sp.mass / 2), 3),
                  "radius": r3(c1.radius(), 2)}
    g = math.radians(4.0)
    out["hand"] = {"roll_4deg_shift_pct": r3(100 * S.share_shift(sp.above, sp.lugs, 4.0), 2),
                   "cog_low_2m_pct": r3(100 * S.share_shift(2.0, 6.0, 4.0), 2)}
    return out


def make() -> dict:
    t0 = time.perf_counter()
    c, af = crane_over_the_side(), S.AFrame()
    ship = S.Ship()
    data = {"ship": {"name": ship.name, "length": ship.length, "beam": ship.beam, "deck": ship.deck,
                     "roll_period": ship.roll_period, "heading": "Bow quarter"},
            "crane": {"item": c.item, "foot": list(c.foot), "head": [r3(x, 2) for x in c.head()],
                      "radius": r3(c.radius(), 2), "use": r3(c.use(LOAD), 3)},
            "tips": tip_table(c, af), "compensation": compensation(c), "leads": leads(c), "a_frame": a_frame(af),
            "two_cranes": two_cranes(),
            "pendulum": {"roll_period_rope": r3(S.pendulum_length(11.0), 1), "heave_period_rope": r3(S.pendulum_length(8.0), 1)}}
    data["seconds"] = r3(time.perf_counter() - t0, 1)
    return data


if __name__ == "__main__":
    d = make()
    with open(os.path.join(HERE, "data.json"), "w") as f:
        json.dump(d, f, indent=1)
    print(json.dumps({k: v for k, v in d.items() if k not in ("two_cranes",)}, indent=1)[:200], "…")
    print("data.json written in", d["seconds"], "s")
    if "--pictures" in sys.argv:
        import ship_pictures
        ship_pictures.make(d)
    if "--clip" in sys.argv:
        import ship_clip
        ship_clip.make()
