"""Study 0743 – the awkward cases of a project log, played with made-up time. Run: python3 cases.py [out.md]

Each case starts with an empty log folder, plays marks (the user's input) and app events, and prints what came out.
Invented projects only ("Pump skid video", "Test gantry"); paths are in a temporary folder.
"""

from __future__ import annotations

import multiprocessing as mp
import os
import sys
import tempfile
import time

import projlog as L

OUT: list = []
FAILS: list = []


def say(line: str = "") -> None:
    OUT.append(line)
    print(line)


def check(ok: bool, what: str) -> None:
    say(f"  - {'OK' if ok else 'FAIL'}: {what}")
    if not ok:
        FAILS.append(what)


def work(rec: L.Recorder, project: str, a: float, b: float, step: float = 5.0, stage: str = "looks", file: str = ""):
    """Marks every ``step`` s from a to b (a user moving the mouse / clicking)."""
    t = a
    while t <= b:
        rec.mark(t, project, stage, file)
        t += step


def own(store, project=None, first="", last=""):
    tab = L.table(store.rows(), first, last)
    return sum(v for (p, _d, _k), v in tab["own"].items() if project is None or p == project)


def touch(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").close()


def fresh():
    d = tempfile.mkdtemp(prefix="log0743-")
    return L.Store(os.path.join(d, "log")), os.path.join(d, "Jobs")


D = "2026-12-01"


def case_plain():
    say("### 1. A plain afternoon: 2 h in one window, a 10-min coffee break in the middle")
    st, jobs = fresh()
    f = os.path.join(jobs, "Pump skid video.blend")
    touch(f)
    k, how, _q = L.find_project(st, f, now=L.at(D, 13))
    r = L.Recorder(st, "w1")
    work(r, k, L.at(D, 13), L.at(D, 14), file=f)
    work(r, k, L.at(D, 14, 10), L.at(D, 15, 10), stage="animation", file=f)
    r.close(L.at(D, 15, 11))
    got = own(st, k)
    say(f"  project '{st.projects()['projects'][k]['name']}' ({how}); counted {L.h(got)}; month file "
        f"{st.size()} bytes, {st.writes} writes")
    check(abs(got - 2 * 3600) < 1, "2 h 00 – the 10-min break is not counted (gap over 2 min)")


def case_rename():
    say("### 2. The file renamed in Explorer, then opened again")
    st, jobs = fresh()
    f1 = os.path.join(jobs, "Pump skid video.blend")
    touch(f1)
    k, _how, _q = L.find_project(st, f1, now=L.at(D, 9))
    L.name_project(st, k, "Pump skid video")
    f2 = os.path.join(jobs, "Customer X", "PSV-final.blend")
    os.makedirs(os.path.dirname(f2))
    os.replace(f1, f2)
    k2, how, q = L.find_project(st, f2, key=k, now=L.at(D, 10))
    say(f"  with the key in the file: found '{st.projects()['projects'][k2]['name']}' by {how}; question: {q or 'none'}")
    check(k2 == k and not q, "same project, nothing asked")
    st, jobs = fresh()
    f1 = os.path.join(jobs, "Pump_skid_video_v2.blend")
    touch(f1)
    k, _how, _q = L.find_project(st, f1, now=L.at(D, 9))
    f2 = os.path.join(jobs, "Pump skid video v3 final.blend")
    os.replace(f1, f2)
    k2, how, q = L.find_project(st, f2, now=L.at(D, 10))
    say(f"  an older file with no key, renamed: found by {how}")
    check(k2 == k, "found by its base name ('pump skid video')")
    f3 = os.path.join(jobs, "PSV.blend")
    touch(f3)
    k3, how, q = L.find_project(st, f3, now=L.at(D, 11))
    say(f"  renamed to a name with nothing in common ('PSV.blend', no key): {how} – the window lists it as "
        f"'{st.projects()['projects'][k3]['name']}' under 'New – is this one of yours?'")
    check(k3 != k, "a new project is made (it cannot be guessed); the user merges it with one click")


def case_save_as():
    say("### 3. Save as: a new version of the same job, and a copy as the start of another job")
    st, jobs = fresh()
    v2 = os.path.join(jobs, "Pump skid video v2.blend")
    touch(v2)
    k, _h, _q = L.find_project(st, v2, now=L.at(D, 9))
    v3 = os.path.join(jobs, "Pump skid video v3.blend")
    touch(v3)
    k2, how, q = L.find_project(st, v3, key=k, now=L.at(D, 10))
    check(k2 == k and not q, "v2 -> v3 (same base name): same project, nothing asked")
    r = L.Recorder(st, "w1")
    work(r, k, L.at(D, 10), L.at(D, 10, 30), file=v3)
    other = os.path.join(jobs, "Hoist frame video.blend")
    touch(other)
    k3, how, q = L.find_project(st, other, key=k, now=L.at(D, 10, 31))
    say(f"  Save as 'Hoist frame video.blend' (the key comes along): {how}; asks: \"{q}\"")
    check(k3 == k and bool(q), "counted to the old project until answered, and asked once")
    work(r, k, L.at(D, 10, 31), L.at(D, 11, 31), file=other)
    r.close(L.at(D, 11, 32))
    k4 = L.split_off(st, st.rows(), k, other, since=L.at(D, 10, 31), now=L.at(D, 11, 40), name="Hoist frame video")
    a, b = own(st, k), own(st, k4)
    say(f"  answered 'a new project': Pump skid video {L.h(a)}, Hoist frame video {L.h(b)}")
    check(abs(a - 1800) < 1 and abs(b - 3600) < 1, "the hour since the Save as moved to the new project")


def case_unsaved():
    say("### 4. Work before the first save")
    st, jobs = fresh()
    k, how, _q = L.find_project(st, "", now=L.at(D, 8))
    r = L.Recorder(st, "w1")
    work(r, k, L.at(D, 8), L.at(D, 8, 45), stage="import")
    f = os.path.join(jobs, "Test gantry.blend")
    touch(f)
    L.saved_as(st, k, f)
    work(r, k, L.at(D, 8, 45, 5), L.at(D, 9, 15), file=f)
    r.close(L.at(D, 9, 16))
    p = st.projects()["projects"][k]
    say(f"  imported, worked 45 min, then saved as 'Test gantry.blend': project '{p['name']}', {L.h(own(st, k))}")
    check(p["name"] == "Test gantry" and abs(own(st, k) - 75 * 60) < 10, "the 45 min before the save stay with it")
    st, jobs = fresh()
    k, how, _q = L.find_project(st, "", now=L.at(D, 8))
    r = L.Recorder(st, "w1")
    work(r, k, L.at(D, 8), L.at(D, 8, 20), stage="import")
    r.close(L.at(D, 8, 21))
    say(f"  never saved: 20 min stay under '{st.projects()['projects'][k]['name']}' (the window offers 'Add to project…')")
    check(abs(own(st, k) - 1200) < 1, "not lost")


def case_two_windows():
    say("### 5. Two app windows at once (no double hours)")
    st, jobs = fresh()
    fa, fb = os.path.join(jobs, "Pump skid video.blend"), os.path.join(jobs, "Test gantry.blend")
    touch(fa), touch(fb)
    ka, _h, _q = L.find_project(st, fa)
    kb, _h, _q = L.find_project(st, fb)
    A, B = L.Recorder(st, "wA"), L.Recorder(st, "wB")
    # A from 9:00, switch to B at 9:30 (A's last mark 9:29:55), back to A at 9:31 for 30 s, B again till 10:00
    work(A, ka, L.at(D, 9), L.at(D, 9, 29, 55), file=fa)
    work(B, kb, L.at(D, 9, 30), L.at(D, 9, 30, 55), file=fb)
    work(A, ka, L.at(D, 9, 31), L.at(D, 9, 31, 30), file=fa)
    work(B, kb, L.at(D, 9, 31, 40), L.at(D, 10), file=fb)
    A.close(L.at(D, 10, 5)), B.close(L.at(D, 10, 5))
    a, b = own(st, ka), own(st, kb)
    naive = sum(r["e"] - r["s"] for r in st.rows() if r["t"] == "edit")
    say(f"  switching between two projects for an hour: Pump skid {L.h(a)}, Test gantry {L.h(b)}, together {L.h(a + b)}"
        f" (each window on its own, as 0181's clock adds it: {L.h(naive)})")
    check(abs((a + b) - 3600) < 1, "together exactly the hour")
    st, jobs = fresh()
    ka, _h, _q = L.find_project(st, fa)
    A, B = L.Recorder(st, "wA"), L.Recorder(st, "wB")
    t = L.at(D, 14)
    while t < L.at(D, 15):                      # the same project in two windows, switching every 40 s
        work(A, ka, t, t + 35, file=fa)
        work(B, ka, t + 40, t + 75, file=fa)
        t += 80
    A.close(t + 1), B.close(t + 1)
    got = own(st, ka)
    say(f"  one project in two windows, switching every 40 s for an hour: {L.h(got)}")
    check(abs(got - (t - 5 - L.at(D, 14))) < 2, "counted once")


def case_midnight():
    say("### 6. Past midnight, and the night the clocks go forward")
    st, jobs = fresh()
    k, _h, _q = L.find_project(st, os.path.join(jobs, "Pump skid video.blend"))
    r = L.Recorder(st, "w1")
    work(r, k, L.at("2026-12-04", 23), L.at("2026-12-05", 1, 30))
    r.close(L.at("2026-12-05", 1, 31))
    t4, t5 = own(st, k, "2026-12-04", "2026-12-04"), own(st, k, "2026-12-05", "2026-12-05")
    say(f"  23:00 – 01:30: Friday {L.h(t4)}, Saturday {L.h(t5)} (the month files: "
        f"{sorted(n for n in os.listdir(st.folder) if n.endswith('.jsonl'))})")
    check(abs(t4 - 3600) < 1 and abs(t5 - 5400) < 1, "split at midnight, local time")
    st, jobs = fresh()
    k, _h, _q = L.find_project(st, os.path.join(jobs, "Pump skid video.blend"))
    r = L.Recorder(st, "w1")
    a = L.at("2027-03-28", 1, 0)
    work(r, k, a, a + 2 * 3600)                 # 01:00 to 04:00 on the clock = 2 real hours
    r.close(a + 2 * 3600 + 1)
    got = own(st, k)
    say(f"  28 Mar 2027 01:00 – 04:00 on the clock (02:00 jumps to 03:00): {L.h(got)}")
    check(abs(got - 7200) < 1, "2 h 00, not 3: times are kept as moments, days by local time")


def case_sleep():
    say("### 7. The PC asleep, and the clock set back by the time sync")
    st, jobs = fresh()
    k, _h, _q = L.find_project(st, os.path.join(jobs, "Test gantry.blend"))
    r = L.Recorder(st, "w1")
    work(r, k, L.at(D, 16), L.at(D, 17))
    work(r, k, L.at("2026-12-02", 8), L.at("2026-12-02", 8, 30))    # the next mark after the night
    r.close(L.at("2026-12-02", 8, 31))
    got = own(st, k)
    say(f"  1 h, the PC sleeps from 17:00 to 08:00, then 30 min: {L.h(got)}")
    check(abs(got - 5400) < 1, "the night is not counted")
    st, jobs = fresh()
    r = L.Recorder(st, "w1")
    work(r, k, L.at(D, 10), L.at(D, 10, 20))
    work(r, k, L.at(D, 10, 19, 20), L.at(D, 10, 40))                # 40 s back
    r.close(L.at(D, 10, 41))
    got = own(st, k)
    say(f"  the clock goes 40 s back at 10:20: {L.h(got)} (no negative time, at most the 40 s twice)")
    check(abs(got - 2400) < 60, "about 40 min")


def case_crash():
    say("### 8. A crash (or the power goes) – what is lost at most")
    st, jobs = fresh()
    k, _h, _q = L.find_project(st, os.path.join(jobs, "Pump skid video.blend"))
    r = L.Recorder(st, "w1")
    work(r, k, L.at(D, 9), L.at(D, 9, 47, 30))                    # ... and then nothing: no close
    del r
    got = st.recover(alive=set(), now=L.at(D, 9, 55))
    kept = own(st, k)
    lost = (L.at(D, 9, 47, 30) - L.at(D, 9)) - kept
    say(f"  47 min 30 s of work, then a crash: the next start recovers {len(got)} open span, {L.h(kept)} kept, "
        f"{lost:.0f} s lost (the checkpoint is every {L.CHECKPOINT:.0f} s)")
    check(lost <= L.CHECKPOINT, "at most one checkpoint lost")
    with open(os.path.join(st.folder, "2026-12.jsonl"), "a", encoding="utf-8") as fh:
        fh.write('{"t":"edit","w":"w9","p":"' + k + '","s":17648')          # a line cut off by a power cut
    check(abs(own(st, k) - kept) < 1, "a line cut off in the middle is skipped, the rest reads")


def case_render_elsewhere():
    say("### 9. A long render while he works in another program")
    st, jobs = fresh()
    k, _h, _q = L.find_project(st, os.path.join(jobs, "Pump skid video.blend"))
    r = L.Recorder(st, "w1")
    work(r, k, L.at(D, 9), L.at(D, 9, 30), stage="render")          # sets up the queue, starts it
    r.close(L.at(D, 9, 31))                                          # ... and goes to his CAD program
    L.machine(st, L.at(D, 12), k, "video", L.at(D, 9, 31), L.at(D, 12, 1), video_s=45, label="Final 1080p")
    L.machine(st, L.at("2026-12-02", 7), k, "video", L.at(D, 18), L.at("2026-12-02", 7), busy=3 * 3600,
              video_s=0, final=False, label="Draft, the PC slept from 21:00")
    tab = L.table(st.rows())
    s = L.summary(tab, st.projects()["projects"])[k]
    say(f"  own {L.h(s['own'])} (setting up), PC {L.h(s['pc']['video'])} busy; the overnight draft ran 13 h on the clock "
        f"but 3 h busy; per finished second of video: own {s['own_per_video_s'] / 60:.1f} min, "
        f"PC {s['pc_per_video_s'] / 60:.1f} min")
    check(abs(s["own"] - 1800) < 1, "his hours are only his own (no input = not his time)")
    check(abs(s["pc"]["video"] - (2.5 * 3600 + 3 * 3600)) < 1, "the PC's hours apart, the sleep left out (busy, not clock)")


def case_typed_and_fixed():
    say("### 10. Typed hours, a timer, and a correction that keeps both numbers")
    st, jobs = fresh()
    k, _h, _q = L.find_project(st, os.path.join(jobs, "Test gantry.blend"))
    r = L.Recorder(st, "w1")
    work(r, k, L.at(D, 13), L.at(D, 14, 40))
    r.close(L.at(D, 14, 41))
    L.typed(st, L.at(D, 17), k, D, "cad", 120, "Simplified the frame in CAD")
    L.typed(st, L.at(D, 17), k, D, "meeting", 0, "Call with the customer", s=L.at(D, 15), e=L.at(D, 15, 25))
    L.correct(st, L.at(D, 17), k, D, "looks", 60, "left the app open while on the phone")
    tab = L.table(st.rows())
    say(f"  Looks: measured {L.h(tab['measured'][(k, D, 'looks')])}, set to {L.h(tab['own'][(k, D, 'looks')])}; "
        f"CAD typed {L.h(tab['own'][(k, D, 'cad')])}")
    check(tab["measured"][(k, D, "looks")] == 6000 and tab["own"][(k, D, "looks")] == 3600, "both numbers kept")


def _writer(folder, n, tag):
    st = L.Store(folder)
    for i in range(n):
        while True:
            try:
                st.append([{"t": "edit", "w": tag, "p": "p1", "s": L.at(D, 9) + i, "e": L.at(D, 9) + i + 0.5,
                            "st": {"looks": 0.5}, "id": f"{tag}-{i}"}], time.time())
                break
            except L.Busy:
                pass


def case_two_writers():
    say("### 11. Two app windows and the renderer writing at the same moment (three real processes)")
    st, jobs = fresh()
    ps = [mp.Process(target=_writer, args=(st.folder, 400, f"w{i}")) for i in range(3)]
    t0 = time.perf_counter()
    for p in ps:
        p.start()
    for p in ps:
        p.join()
    dt_ = time.perf_counter() - t0
    rows = st.rows()
    say(f"  3 x 400 lines appended at once in {dt_:.2f} s: {len(rows)} lines read back, "
        f"{len({r['id'] for r in rows})} different")
    check(len(rows) == 1200 and len({r["id"] for r in rows}) == 1200, "none lost, none broken (one lock file)")


def case_cost():
    say("### 12. Cost: a mark, the file over a year")
    st, jobs = fresh()
    r = L.Recorder(st, "w1")
    k = "p0"
    t = L.at(D, 9)
    r.mark(t, k, "looks")
    n = 200_000
    t0 = time.perf_counter()
    for i in range(n):
        r.mark(t + i * 0.25, k, "looks")             # no write is due: what a mouse move costs
    per = (time.perf_counter() - t0) / n * 1e6
    say(f"  a mark (one mouse move, nothing to write): {per:.1f} µs in plain Python on this machine "
        f"(the app takes at most one a second, 0181's PRESENCE_SECONDS)")
    check(per < 50, "well under a millisecond")


CASES = [case_plain, case_rename, case_save_as, case_unsaved, case_two_windows, case_midnight, case_sleep, case_crash,
         case_render_elsewhere, case_typed_and_fixed, case_two_writers, case_cost]

if __name__ == "__main__":
    say("## The prototype's cases (tasks/0743/proto/cases.py, played time)")
    say("")
    for c in CASES:
        c()
        say("")
    say(f"{sum(1 for x in OUT if x.startswith('  - OK'))} OK, {len(FAILS)} FAIL")
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as fh:
            fh.write("\n".join(OUT) + "\n")
    sys.exit(1 if FAILS else 0)
