"""Task 0936: random lifts with two cranes at sea. The panel's lines, Check, the sheets, the share bars and the film's own
movement (read from Blender's matrices) must give the same number – or the film / the bars must say "out of date".
All cranes, ships and loads are invented.   ~/venv/bin/python tests/two_cranes_agree.py <seed> <lifts>   (one line per lift that disagrees)"""

import math
import pathlib
import random
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import warnings  # noqa: E402

warnings.simplefilter("ignore")
import bpy  # noqa: E402
import numpy as np  # noqa: E402

import multi_sea_scenes as M  # noqa: E402
import sea_winch_scenes as W  # noqa: E402

KINDS = ("quay", "one", "list one", "list two", "list quay")
MODES = ("OFF", "PASSIVE", "ACTIVE", "TENSION")


def scene(kind):
    if kind in ("quay", "one"):
        return M.example(kind == "quay", "OFF")
    return M.ships(kind.split()[1].upper())[:2]


def pct(text):
    return [int(x) for x in re.findall(r"(\d+) %", text)]


def one(sc, it, kind, rnd, bad) -> dict:
    from fresing_render.blender import animation, joints, lifting, lifting_multi as ML, lifting_multi_plan as MP
    from fresing_render.blender import lifting_multi_sea as MS, lifting_multi_table as T, vessel_motion as VM, winch_sea as WS
    from fresing_render.core import lifting_multi_sheet as S
    cr = M.cranes(sc, it)
    ld = ML._load(sc, it)
    seen = {"kind": kind}

    def say(what, *more):
        bad.append((what, dict(seen), *more))

    # a change of anything: the bars say so or stay right
    ld.mass_t = round(rnd.uniform(0.8, 6.0), 2)
    ld.contingency = rnd.choice([1.0, 1.0, 1.1, 1.25])
    for c in cr:
        c.hs = rnd.choice([0.0, 0.0, 0.5, 1.0, 1.2, 1.5, 1.8, 2.5])
        w = c.winch
        w.speed, w.accel, w.delay_known, w.delay = rnd.choice([0.5, 4.0, 6.0]), rnd.uniform(0.5, 5.0), True, rnd.uniform(0.05, 0.4)
        w.modes, w.unit_stroke, w.unit_period = {"passive", "active", "tension"}, rnd.uniform(1.0, 6.0), rnd.uniform(15.0, 60.0)
    sc.fresing.sea_state = rnd.choice(["CALM", "ROUGH", "ROUGH"])
    VM.settings(sc).enabled = True
    VM.changed(sc)
    for c in cr:
        c.sea_mode, c.sea_on = "OFF", ""
    who = rnd.choice(cr)
    mode = rnd.choice(MODES)
    if kind == "list two" and rnd.random() < 0.5 or mode == "TENSION":
        from fresing_render.blender import vessel_sail as VS
        ships = list(VS.ships(sc))
        if len(ships) > 1:
            who.sea_on = "SHIP:" + rnd.choice(ships).uid
        elif bpy.data.objects.get("Quay") is not None:
            who.sea_on = WS.key_of(bpy.data.objects["Quay"])
    try:
        WS.set_mode(sc, who, mode)
    except ValueError as exc:
        seen["refused"] = str(exc)[:60]
    if rnd.random() < 0.2:                                      # both by hand, also what does not go together
        for c in cr:
            c.sea_mode = rnd.choice(MODES[:3])
    seen.update(mode="/".join(c.sea_mode for c in cr), mass=ld.mass_t, hs=[round(c.hs, 2) for c in cr], sea=sc.fresing.sea_state)
    at = rnd.choice([0.0, 50.0, 100.0, round(rnd.uniform(0, 100), 1)])
    M.slide(sc, it, at)
    seen["at"] = at
    # 1 the bars against the lift worked out afresh
    fresh = ML.core_lift(sc, it)
    if T.stale(sc, it):
        T.refresh_if_stale(sc, it)
        seen["bars"] = "made again"
    else:
        seen["bars"] = "kept"
    for p in (0.0, 50.0, rnd.uniform(0, 100)):
        m = fresh.moment(p, exact=True)
        for k, share, use, _rope, status in T.readout(sc, it, p):
            w = T._use(m, k)
            if abs(share - m.share[k]) > 0.01 * fresh.mass + 1.0 or \
                    (math.isnan(use) != math.isnan(w) or not math.isnan(w) and abs(use - w) > 0.01):
                say("bars", p, k, share, m.share[k], use, w)
            if status != T._status(m, k) and (p in (0.0, 50.0) or T._status(m, k) == "red"):
                say("bars' colour", p, k, status, T._status(m, k))
    # 2 the check, the sheets, the panel
    ck = ML.check(sc, it)
    d = MP.data(sc, it, views=False)
    line, red = MS.line(sc, it)
    short = MS.line(sc, it, short=True)[0]
    between = [r.words for v in ck.rows.values() for r in v if r.id == "BETWEEN"]
    said = [t for t in d.words if "against each other" in t]
    ups = {tuple(re.findall(r"±\S+(?: \S+)?? m", t)) for t in [line, *between, *said] if "against each other" in t}
    no = MS.refused(sc, it)
    if no:
        seen["no"] = no[:40]
        if not between or not red:
            say("refused, not said")
    elif MS.is_apart(sc, it):
        if len(ups) != 1 or len(between) != 2 or len(said) != 1:
            say("between", ups, len(between), len(said))
        b = MS.sea_of(sc, it).between(fresh)
        if f"± {b.up:.2f} m up" not in short:
            say("short", short, b.up)
        if not b.held and not red:
            say("no winch holds, not red", line)
    for k, rows in ck.rows.items():
        cells = {r[0]: r for r in S.worst_rows(d, k)}
        for r in rows:
            c = cells.get(r.title)
            if c is None:
                say("not on the sheet", k, r.title)
                continue
            if c[2] != (r.value or "–") or {"ok": "green"}.get(r.status, r.status) != c[1] and r.status != "not_checked":
                say("sheet", k, r.title, c[1:4], r.value, r.status)
            if r.use is not None and r.id in ("C1", "SEA") and c[7] != f"{r.use * 100:.0f} %":
                say("sheet's use", k, r.title, c[7], r.use)
            if r.id == "SEA":
                seen.setdefault("use at sea", []).append(None if r.use is None else round(r.use, 3))
                if r.use is not None and (int(c[7][:-2]) not in pct(r.words) or r.use > 1.0 and r.status == "ok"):
                    say("sea row", r.words)
                C1 = next((x for x in rows if x.id == "C1"), None)
                if r.use is not None and C1 is not None and C1.use is not None and r.use < C1.use - 0.005:
                    say("at sea less than on a still sea", k, r.use, C1.use)
    # 3 the film
    animation.clear_keys(sc)
    while len(sc.fresing.animations):
        sc.fresing.animations.remove(0)
    M.build(sc, it, 10.0)
    if sc.get(animation.STALE):
        say("just built, and out of date")
    js = {c.name: WS.hoist(sc, c) for c in cr}
    sl = ML.slider_of(sc, it)
    z, p = {k: [] for k in js}, []
    for f in range(1, sc.frame_end + 1):
        sc.frame_set(f)
        p.append(round(100.0 * sl.motion.matrix_world.translation.length, 3))
        for k, j in js.items():
            z[k].append(tuple(j.motion.matrix_world.translation))
    still = [fresh.hooks(fresh.joint_values(x)) for x in p]
    off = {k: np.array(z[k])[:, 2] - np.array([h[k][2] for h in still]) for k in js}
    stood = {r["crane"]: r["works"] for r in WS.LAST}
    for c in cr:
        text, _problem = WS.line(sc, c)
        got = re.findall(r"±(\S+) m", text)
        if c.name not in stood:                                 # no winch at work: its line says so, or how the hook goes
            continue
        works = stood[c.name][1:-1]
        x = off[c.name]
        other = WS.against(sc, c, js[c.name])[0]
        if other is not None:                                   # over a ship that moves the line counts from her deck
            f = np.arange(1, len(x) + 1)
            ride = WS._ride(sc, other, f * sc.render.fps_base / sc.render.fps, True)
            x = x - WS._drawn(sc, other, f, ride).lifted(np.array(z[c.name]))
        x = x[works if works.any() else slice(None)]
        want = max(x.max() - x.mean(), x.mean() - x.min())
        seen.setdefault("hook", []).append(round(float(want), 3))
        if not got or abs(float(got[0]) - want) > 0.0062:                 # half of the last digit, and the keys' 0.5 mm
            say("winch's line", c.name, text, round(float(want), 4))
    if MS.is_apart(sc, it) and not no:
        a, b = off.values()
        x = (a - b)[np.array(p) > 0.0]
        if (x.max() - x.min()) > 2.0 * MS.sea_of(sc, it).between(fresh).up * 1.02 + 0.02 and mode in ("OFF",):
            say("the film moves more than the line says", float(x.max() - x.min()))
    # 4 something is changed after Build
    what = rnd.choice(["sea", "speed", "mode", "off", "on"])
    was = VM.motion_key(sc, seabed=False), [WS._settings_key(sc, c, js[c.name]) for c in cr if c.sea_mode != "OFF"]
    if what == "sea":
        sc.fresing.sea_state = "CALM" if sc.fresing.sea_state != "CALM" else "ROUGH"
    elif what == "speed":
        who.winch.speed = who.winch.speed + 1.0
    elif what == "mode":
        who.sea_mode = "ACTIVE" if who.sea_mode != "ACTIVE" else "OFF"
    else:
        VM.settings(sc).enabled = False
        VM.changed(sc)
        if what == "on":
            W.update()
            animation.clear_keys(sc)
            M.quiet(sc)
            animation.bake(sc, sc.fresing.animations[-1])
            VM.settings(sc).enabled = True
            VM.changed(sc)
    W.update()
    WS._ask_again(sc)
    moves = MS.is_apart(sc, it) or any(c.sea_mode != "OFF" for c in cr)
    now = VM.motion_key(sc, seabed=False), [WS._settings_key(sc, c, js[c.name]) for c in cr if c.sea_mode != "OFF"]
    if moves and (now != was or what == "on") and not sc.get(animation.STALE):
        say("changed after Build, not out of date", what)
    seen["then"] = what
    animation.clear_keys(sc)
    VM.settings(sc).enabled = True
    VM.changed(sc)
    M.quiet(sc)
    return seen


def main(seed: int, n: int) -> int:
    import fresing_render
    fresing_render.register()
    rnd, bad, done, stats = random.Random(seed), [], 0, {}
    while done < n:
        kind = KINDS[(seed + done // 5) % len(KINDS)]
        sc, it = scene(kind)
        for _ in range(min(5, n - done)):                       # five lifts in each scene
            was = len(bad)
            it = M.first(sc)
            s = one(sc, it, kind, rnd, bad)
            done += 1
            stats[kind, s["mode"]] = stats.get((kind, s["mode"]), 0) + 1
            print(done, s, flush=True)
            for b in bad[was:]:
                print("   DISAGREES:", b[0], b[2:], flush=True)
    print("lifts", done, "disagree", len(bad), {f"{k} {m}": v for (k, m), v in sorted(stats.items())})
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]), int(sys.argv[2])))
