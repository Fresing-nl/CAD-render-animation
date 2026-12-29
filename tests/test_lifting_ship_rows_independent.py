"""Task 0858e, the independent tester's cases for the ship's rows C11 – C16 of 8 Lifting plan, by someone who did not write them.

Part A: ten lifts worked out by hand – own small sums from the ship's roll, pitch and heave, nothing of ``core/lifting_ship`` –
against the rows, and the sheet's own numbers followed by hand. Part B: the worst moment of a path against every pose of it.
Part C (here and in ``…_b``): tries to get a green or a stale row that should not be there."""

from __future__ import annotations

import math
import re

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import sea_winch_scenes as W  # noqa: E402
from ship_rows_scenes import SR, box_on, by  # noqa: E402,F401
from test_lifting_sea import registered  # noqa: E402,F401
from fresing_render.core import lifting as L, lifting_ship as K  # noqa: E402

IDS = ("C11", "C12", "C13", "C14", "C15", "C16")
g, DT = 9.80665, 0.02


def fill(c, **k):
    """Every number of the crane at sea entered."""
    w = c.winch
    c.sea_allowed, c.sea_daf, c.sea_stiffness = k.get("allowed", 1.0), k.get("daf", 1.6), k.get("stiffness", 300.0)
    w.off_lead = w.side_lead = math.radians(k.get("lead", 12.0))
    w.speed, w.accel, w.delay, w.delay_known = k.get("speed", 4.0), k.get("accel", 3.0), k.get("delay", 0.1), True
    w.modes = {"passive", "active", "tension"}
    w.unit_stroke, w.unit_period, w.unit_min, w.unit_max = k.get("stroke", 5.0), 30.0, 0.1, 20.0


def live(sc, ld, c=None):
    from fresing_render.blender import lifting_path as LP
    return by(LP.live_rows(sc, c or W.crane(sc), ld, force=True))


# =====================================================================================================================
# A · by hand
# =====================================================================================================================

def turned(mo, t):
    """(n, 3, 3), heave: pitch about y after roll about x, as a rigid ship turns."""
    r, p, h = (np.asarray(getattr(mo, k).value(t), float) for k in ("roll", "pitch", "heave"))
    cr, sr, cp, sp, o = np.cos(r), np.sin(r), np.cos(p), np.sin(p), np.zeros(len(t))
    return np.moveaxis(np.array([[cp, sp * sr, sp * cr], [o, cr, -sr], [-sp, cp * sr, cp * cr]]), 2, 0), h


def spring(push, w, z, dt):
    """x'' + 2 z w x' + w² x = push, small steps, the middle rule."""
    x, v, out = 0.0, 0.0, []
    for a in push.tolist():
        out.append(x)
        v += dt * (a - 2 * z * w * v - w * w * x)
        x += dt * v
    return np.array(out)


def middle(v):
    return max(v.max() - v.mean(), v.mean() - v.min())


def by_hand(sc, c, ld, mode, name):
    """The six numbers of the pose shown."""
    from fresing_render.blender import lifting, vessel_motion as VM, winch_sea as WS
    t = np.arange(-600.0, 600.0 + DT / 2, DT)
    count = t >= -1e-9
    R, heave = turned(VM.motion(sc), t + 10.0)
    piv = np.array(VM.pivot(sc), float)
    with VM.at_rest(sc):
        tip, hook, _a = WS._pose(sc, W.hoist(sc, name))
        cog = np.array(lifting.cog_world(ld), float)
        root = np.array(c.root.matrix_world, float)
    P = R @ (tip - piv) + np.c_[0 * heave, 0 * heave, heave]
    z, v = P[:, 2], np.gradient(P, DT, axis=0)
    a = np.gradient(v, DT, axis=0)
    rope = np.linalg.norm(tip - hook) + hook[2] - cog[2]
    w = c.winch
    k = WS.numbers_of(c)[0].falls
    out = {"rise": middle(z[count]), "speed": abs(v[count, 2]).max() * k, "accel": abs(a[count, 2]).max() * k}
    if mode == "OFF":
        out["left"] = out["rise"]
    elif mode == "ACTIVE":                                   # it follows what it saw ``delay`` ago
        out["left"] = middle((z - np.interp(t - w.delay, t, z))[count])
    else:
        out["left"] = middle((z + spring(-a[:, 2], 2 * math.pi / w.unit_period, 0.15, DT))[count])
    s = np.c_[[spring(-a[:, i], math.sqrt(g / rope), 0.02, DT) for i in (0, 1)]].T
    d = np.c_[s, -np.sqrt(rope ** 2 - (s ** 2).sum(1))]
    d = np.einsum("nji,nj->ni", R, d)[count]                 # the rope as the crane sees it
    out_ = (tip - root[:3, 3])[:2]
    if name == W.A:
        out_ = root[:2, 0] * np.sign(root[:2, 0] @ out_)
    u = out_ / np.linalg.norm(out_)
    out["off"] = np.degrees(np.abs(np.arctan2(d[:, :2] @ u, -d[:, 2])).max())
    out["side"] = np.degrees(np.abs(np.arctan2(d[:, :2] @ [-u[1], u[0]], -d[:, 2])).max())
    out["factor"] = 1.0 + abs(a[count, 2]).max() / g
    out["swing"] = 2 * math.pi * math.sqrt(rope / g)
    out["rope"] = rope
    return out


def chart_by_hand(c, radius, hs):
    """The next longer radius of the next higher wave height's chart, kg; None: there is no such."""
    from fresing_render.blender import lifting
    up = sorted((q for q in lifting.charts_of(c) if (q.config.get("hs") or -1) >= hs - 1e-9), key=lambda q: q.config["hs"])
    row = [m for r, m in zip(up[0].radius, up[0].capacity) if r >= radius] if up else []
    return row[0] if row else None


LIFTS = [  # sea, heading, winch, pose, load t, numbers
    ("CALM", "BOW", "OFF", dict(Hoist=3000.0), 0.5, {}),
    ("CALM", "BEAM", "ACTIVE", dict(Hoist=3000.0, Slew=20.0), 0.5, {}),
    ("CALM", "HEAD", "PASSIVE", dict(Hoist=3500.0, Main_boom=50.0), 0.8, dict(allowed=0.4)),
    ("CALM", "STERN", "ACTIVE", dict(Hoist=2500.0, Slew=-15.0), 0.3, dict(delay=0.3, daf=1.2)),
    ("CALM", "FOLLOWING", "OFF", dict(Hoist=3000.0, Extension=300.0), 0.5, dict(allowed=0.35)),
    ("ROUGH", "BOW", "ACTIVE", dict(Hoist=3000.0), 0.5, dict(speed=6.0, accel=5.0, delay=0.15)),
    ("ROUGH", "BEAM", "PASSIVE", dict(Hoist=3000.0), 1.0, dict(lead=20.0, stroke=9.0)),
    ("ROUGH", "HEAD", "OFF", dict(Hoist=2500.0, Slew=30.0), 0.5, dict(allowed=3.0)),
    ("ROUGH", "STERN", "ACTIVE", dict(Hoist=3000.0, Main_boom=30.0), 0.7, dict(speed=9.0, accel=9.0, delay=0.05)),
    ("CALM", "BOW", "ACTIVE", None, 0.5, dict(delay=0.2)),                        # the A-frame
]


@pytest.mark.parametrize("n", range(len(LIFTS)))
def test_ten_lifts_by_hand(SR, n):
    from fresing_render.blender import deck_example as DE, vessel_motion as VM
    sea, heading, mode, pose, mass, numbers = LIFTS[n]
    name = W.P if pose is not None else W.A
    sc = W.on_deck(sea)
    c = W.crane(sc, name)
    fill(c, **numbers)
    VM.settings(sc).heading = heading
    VM.changed(sc)
    ld = box_on(sc, name, hoist=2000.0 if name == W.P else 1000.0, mass=mass)
    if pose is not None:
        DE.set_to(sc, c, **pose)
    W.mode(sc, mode, name)
    W.update()
    r, how, h = live(sc, ld, c), SR.live_how(), by_hand(sc, c, ld, mode, name)
    lead = numbers.get("lead", 12.0)
    print(h, {k: (r[k].status, r[k].use, r[k].value) for k in IDS})
    assert r["C12"].use == pytest.approx(max(h["off"], h["side"]) / lead, rel=0.02)
    assert [float(x) for x in re.findall(r"([\d.]+)°", r["C12"].value)] == pytest.approx([h["off"], h["side"]], abs=0.08)
    if mode == "ACTIVE":
        assert r["C13"].use == pytest.approx(max(h["speed"] / c.winch.speed, h["accel"] / c.winch.accel), rel=0.02)
    else:
        assert r["C13"].status == L.NOT_CHECKED
    if mode != "ACTIVE" or r["C13"].status == L.OK:          # (within its numbers the winch is only late)
        assert r["C14"].measure == pytest.approx(h["left"], rel=0.04 if mode != "ACTIVE" else 0.12, abs=0.004)
        assert r["C14"].use >= h["left"] / c.sea_allowed * 0.9
    assert r["C15"].use == pytest.approx((h["factor"] - 1.0) / (c.sea_daf - 1.0), rel=0.02)
    assert float(r["C16"].value.split()[0]) == pytest.approx(h["swing"], abs=0.06)
    if name == W.P:
        s = SR.sea(sc)
        m = [float(x) for x in re.findall(r"([\d.]+) t ", how["C11"].split("radius")[0])]
        radius = float(re.search(r"radius ([\d.]+) m", how["C11"])[1])
        cap = chart_by_hand(c, radius, s.hs - 0.05)
        if cap is None:
            assert r["C11"].status == L.RED
        else:
            assert m[0] == pytest.approx(mass) and r["C11"].use == pytest.approx(sum(m) / (cap / 1000.0), rel=0.02)
    for k in IDS:                                            # its colour is that of the number
        if r[k].use is not None and r[k].use > 1.0:
            assert r[k].status == L.RED, k


def test_the_sheet_alone_can_be_followed_by_hand(SR, tmp_path):
    """Only what the PDF prints."""
    pdfium = pytest.importorskip("pypdfium2")
    from fresing_render.blender import lifting_plan as PL
    sc = W.on_deck("CALM")
    c = W.crane(sc)
    fill(c)
    c.hs = 1.0
    ld = box_on(sc)
    W.mode(sc, "ACTIVE")
    r = live(sc, ld)
    doc = pdfium.PdfDocument(PL.write_pdf(sc, str(tmp_path / "a.pdf"), with_picture=False)["path"])
    text = " ".join(" ".join(p.get_textpage().get_text_range() for p in doc).split())
    num = lambda pat: [float(x) for x in re.search(pat, text).groups()]                                 # noqa: E731
    load, rig, block, cap = num(r"([\d.]+) t load \+ ([\d.]+) t rigging \+ ([\d.]+) t hook block, radius [\d.]+ m, chart ([\d.]+) t")
    assert (load + rig + block) / cap == pytest.approx(r["C11"].use, abs=0.006)
    v, hoist, k, a, k2 = num(r"\(([\d.]+) m/s to follow \+ ([\d.]+) m/s hoisting\) × (\d); ([\d.]+) m/s² × (\d)")
    rope, acc = num(r"rope ([\d.]+) m/s, ([\d.]+) m/s², reacts")
    assert max((v + hoist) * k / rope, a * k2 / acc) == pytest.approx(r["C13"].use, abs=0.01)
    a, f = num(r"and ([\d.]+) m/s², 1 \+ [\d.]+ / 9.81 = ([\d.]+)")
    daf, = num(r"dynamic factor ([\d.]+)")
    assert 1.0 + a / 9.81 == pytest.approx(f, abs=0.006) and (f - 1.0) / (daf - 1.0) == pytest.approx(r["C15"].use, abs=0.01)
    length, = num(r"rope of ([\d.]+) m: 6.283")
    assert 6.283 * math.sqrt(length / 9.81) == pytest.approx(float(r["C16"].value.split()[0]), abs=0.06)
    sheet = SR.sheet(sc, c, ld, list(r.values()), SR.live_how())
    said = [x for row in (*sheet["lines"], *sheet["rows"]) for x in row] + [r[k].words for k in IDS] + [
        SR.line(sc, c), SR.said(sc, c), *(str(p.keywords.get(k, "")) for p in SR.CRANE_PROPS.values() for k in ("name", "description"))]
    for word in L.FORBIDDEN_WORDS:
        assert not re.search(rf"\b{re.escape(word)}\b", " ".join(said).lower()), word


# =====================================================================================================================
# B · the worst moment of a path against every frame of it
# =====================================================================================================================

FILMS = {
    "passive": ("CALM", "PASSIVE", [("Slew", 0.1, 1.2, 25.0), ("Hoist", 0.6, 0.8, 900.0)]),
    "active, too fast a hoist": ("CALM", "ACTIVE", [("Hoist", 0.2, 0.8, -1200.0), ("Slew", 0.8, 1.0, -20.0)]),
    "off in a rough sea": ("ROUGH", "OFF", [("Main_boom", 0.1, 1.5, 15.0), ("Hoist", 0.5, 0.7, 500.0)]),
}


@pytest.mark.parametrize("film", list(FILMS))
def test_the_worst_of_a_film_against_every_frame(SR, film):
    from fresing_render.blender import lifting_path as LP
    state, mode, moves = FILMS[film]
    sc = W.on_deck(state)
    c = W.crane(sc)
    fill(c, allowed=0.5)
    c.hs = 1.0
    ld = box_on(sc)
    W.mode(sc, mode)
    names = {j.name.split("/")[-1].strip().lower().replace(" ", "_"): j.name for j in sc.fresing.joints}
    names = {m[0]: next(v for k, v in names.items() if v.startswith(W.P) and k.endswith(m[0].lower())) for m in moves}
    from fresing_render.blender import lifting
    a = W.film(sc, 2.0, [(W.P, names[j][len(lifting.prefix(c)):], *rest) for j, *rest in moves])
    LP.use_animation(sc, a.name)
    out = LP.check(sc, c, ld)
    r = by(LP.rows(sc))
    st = SR.stand(sc, c)
    look = SR.Look(sc, c, ld, st)
    at, _keys, (_f0, f1) = LP.reader(sc, c)
    n = int(f1)
    with SR.WS.slack(sc):
        tips, hooks, _x = SR.WS._film_places(sc, [st.joint], n)[st.joint.name]
    ropes = np.linalg.norm(tips - hooks, axis=1)
    fast = np.abs(np.r_[ropes[1] - ropes[0], (ropes[2:] - ropes[:-2]) / 2, ropes[-1] - ropes[-2]]) * 25.0
    worst = {k: (-1, -1.0, None) for k in IDS}
    for f in range(1, n + 1, 1):
        x = look.lift(at(float(f)), tips[f - 1], hooks[f - 1], fast[f - 1])
        for q in K.rows(look.deck, x, K.work_out(look.deck, x), look.limits):
            key = (SR.P.RANK[q.status], max([p.use for p in q.parts if p.use is not None] or [q.use or 0.0]), f)
            if key[:2] > worst[q.check][:2]:
                worst[q.check] = key
    for k in ("C11", "C12", "C13", "C14", "C15"):
        assert (r[k].use or 0.0) == pytest.approx(worst[k][1], rel=2e-3), (k, r[k].t, worst[k])
        assert SR.P.RANK[r[k].status] >= worst[k][0], k
    assert SR.P.RANK[r["C16"].status] >= worst["C16"][0] and out["ship"]["poses"] > 20


# =====================================================================================================================
# C · one vessel: rows that should not be green, or not be old
# =====================================================================================================================

@pytest.fixture
def checked(SR):
    """A short film on the app's own vessel, checked: (scene, crane, load, LP)."""
    from fresing_render.blender import lifting_path as LP
    sc = W.on_deck("CALM")
    c = W.crane(sc)
    fill(c)
    c.hs = 1.0
    ld = box_on(sc)
    W.mode(sc, "ACTIVE")
    a = W.film(sc, 2.0, [(W.P, "Slew", 0.2, 1.5, 10.0)])
    LP.use_animation(sc, a.name)
    LP.check(sc, c, ld)
    assert not LP.stale(sc)
    return sc, W.crane(sc), sc.fresing.lifting.loads[0], LP


def test_every_number_missing_by_itself_is_not_green(checked):
    sc, c, ld, LP = checked
    w = c.winch
    for ob, name, empty, rows in ((c, "sea_allowed", 0.0, "C14"), (c, "sea_daf", 0.0, "C15"), (w, "speed", 0.0, "C13 C14 C15"),
                                  (w, "accel", 0.0, "C13 C14 C15"), (w, "delay_known", False, "C14 C15"), (w, "off_lead", 0.0, "C12"),
                                  (w, "side_lead", 0.0, "C12"), (w, "modes", {"passive"}, "C13 C14")):
        was = getattr(ob, name)
        setattr(ob, name, empty)
        r = live(sc, ld)
        assert LP.stale(sc), name
        assert {k: r[k].status for k in rows.split()} == dict.fromkeys(rows.split(), L.NOT_CHECKED), name
        setattr(ob, name, was)
        assert not LP.stale(sc), name
    W.mode(sc, "PASSIVE")
    for name, rows in (("unit_stroke", "C14 C15"), ("unit_period", "C14 C15"), ("unit_min", "C14"), ("unit_max", "C14")):
        was = getattr(w, name)
        setattr(w, name, 0.0)
        r = live(sc, ld)
        assert all(r[k].status != L.OK for k in rows.split()), (name, {k: (r[k].status, r[k].words) for k in rows.split()})
        setattr(w, name, was)


def test_what_changes_makes_the_check_old_and_the_rows_new(checked, SR):
    """Each change: the path's check is out of date and the rows of the pose are those worked out from nothing."""
    from fresing_render.blender import lifting, vessel_motion as VM
    sc, c, ld, LP = checked
    v = VM.settings(sc)
    for ob, name, new in ((ld, "mass_t", 0.9), (ld, "contingency", 1.4), (c, "hs", 1.5), (v, "strength", 60.0), (v, "heading", "BEAM"),
                          (v, "roll_period", 14.0), (sc.fresing, "sea_state", "ROUGH")):
        was, before = getattr(ob, name), {k: r.to_dict() for k, r in live(sc, ld).items() if k in IDS}
        setattr(ob, name, new)
        VM.changed(sc)
        W.update()
        assert LP.stale(sc), name
        kept = {k: r.to_dict() for k, r in live(sc, ld).items() if k in IDS}
        SR.forget(), LP.forget(), lifting.forget()
        assert kept == {k: r.to_dict() for k, r in live(sc, ld).items() if k in IDS} != before, name
        setattr(ob, name, was)
        VM.changed(sc)
        W.update()
    sc.frame_set(30)
    assert not LP.stale(sc)
    c.root.location.x += 3.0                                 # the crane goes along her deck
    W.update()
    assert LP.stale(sc)


@pytest.mark.parametrize("gone", ["load", "crane", "all objects"])
def test_things_taken_away_while_the_check_runs(checked, gone):
    sc, c, ld, LP = checked
    gen = LP.check_steps(sc, c, ld, build=False)
    next(gen), next(gen)
    if gone == "load":
        sc.fresing.lifting.loads.remove(0)
    elif gone == "crane":
        sc.fresing.lifting.cranes.remove(list(sc.fresing.lifting.cranes).index(c))
    else:
        for o in list(sc.objects):
            bpy.data.objects.remove(o)
    with pytest.raises(StopIteration):
        while True:
            next(gen)
    assert LP.stale(sc)


def test_a_film_of_two_frames(SR):
    from fresing_render.blender import lifting_path as LP
    sc = W.on_deck("CALM")
    c = W.crane(sc)
    fill(c)
    ld = box_on(sc)
    LP.use_animation(sc, W.film(sc, 0.04).name)
    out = LP.check(sc, c, ld)
    assert set(IDS) <= set(by(LP.rows(sc))) and out["ship"]["poses"] >= 1
    assert by(LP.rows(sc))["C15"].status == L.NOT_CHECKED


@pytest.mark.xfail(strict=True, reason="FAULT 1: an A-frame's Chart at sea is always red, whatever its table says")
def test_an_a_frame_is_read_from_its_own_table(SR):
    """0.93 t on 8 t (table for Hs 1.5 m, while tilting, −25 to 0°): 12 %, as Crane use says beside it."""
    sc = W.on_deck("CALM")
    c = W.crane(sc, W.A)
    fill(c)
    ld = box_on(sc, W.A, hoist=1000.0)
    c.hs = 1.5
    r = live(sc, ld, c)
    assert r["C1"].status == L.OK and r["C1"].use == pytest.approx(0.93 / 8.0, abs=0.01)
    assert r["C11"].use == pytest.approx(0.93 / 8.0, abs=0.01) and r["C11"].status == L.OK, r["C11"].words


@pytest.mark.xfail(strict=True, reason="FAULT 6: the CoG marker moved after the check: the path is not out of date, the rows of the pose "
                                       "stay those of before")
def test_the_centre_of_gravity_moved_after_the_check(checked, SR):
    sc, c, ld, LP = checked
    live(sc, ld)
    ld.marker.location.z -= 2.5
    W.update()
    kept = live(sc, ld)["C16"].value
    LP.forget(), SR.forget()
    fresh = live(sc, ld)["C16"].value
    assert kept == fresh and LP.stale(sc), (kept, fresh, LP.stale(sc))


@pytest.mark.xfail(strict=True, reason="FAULT 7: units changed while the check runs: one table in two units, said to be up to date")
def test_the_units_changed_while_the_check_runs(checked):
    from units_feet import FEET
    from fresing_render.core import units
    sc, c, ld, LP = checked
    was = units.current()
    gen = LP.check_steps(sc, c, ld, build=False)
    next(gen), next(gen)
    try:
        units.set_current(FEET)
        with pytest.raises(StopIteration):
            while True:
                next(gen)
    finally:
        units.set_current(was)
    r = by(LP.rows(sc))
    assert LP.stale(sc) or r["C14"].value.endswith(" m") and r["CLR"].value.endswith(" m"), (r["C14"].value, r["CLR"].value)


@pytest.mark.xfail(strict=True, reason="FAULT 8: Now (the pose shown) at a frame of the built film leaves the hoist's own speed out: "
                                       "green beside the red of the same frame")
def test_now_at_the_worst_frame_says_what_the_path_says(SR):
    from fresing_render.blender import lifting_path as LP
    sc = W.on_deck("CALM")
    c = W.crane(sc)
    fill(c)
    ld = box_on(sc)
    W.mode(sc, "ACTIVE")
    a = W.film(sc, 2.5, [(W.P, "Hoist", 0.2, 1.5, -1500.0)])
    LP.use_animation(sc, a.name)
    LP.check(sc, c, ld)
    worst = by(LP.rows(sc))["C13"]
    assert worst.status == L.RED
    sc.frame_set(int(worst.t))
    W.update()
    now = live(sc, ld)["C13"]
    assert now.status != L.OK or "hoist" in now.words.lower(), now.words


@pytest.mark.xfail(strict=True, reason="FAULT 10: the sheet prints the crane's radius where the still-water chart was read at the leaning "
                                       "crane's lever arm")
def test_the_sheet_prints_the_radius_the_chart_was_read_at(SR):
    from fresing_render.blender import lifting, lifting_path as LP
    sc = W.on_deck("ROUGH")
    c = W.crane(sc)
    fill(c)
    ld = box_on(sc)
    still = [q for q in lifting.charts_of(c) if "hs" not in q.config]
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(lifting, "charts_of", lambda _c: still)
        LP.forget()
        r, how = live(sc, ld)["C11"], SR.live_how()["C11"]
    LP.forget()
    assert re.search(r"at ([\d.]+) m with a factor", r.words)[1] == re.search(r"radius ([\d.]+) m", how)[1], (r.words, how)
