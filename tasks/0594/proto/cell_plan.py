"""Task 0594 prototype (branch only): the invented cell's program on ONE clock (``cell.py``) and the workpieces' path
through it – pure Python, no Blender.

Machines: INFEED (an accumulating belt), ROBOT (task 0591's routines, ``cell_robot.py``), MILL (vise, doors, the G-code
program – its length from the app), OUTFEED (runs only once the robot is clear). Two blocks; the second waits at the
stop while the first is cut. A single gripper: the robot must take the cut block out before it can load the next one.

``plan(gcode_seconds)`` → the timetable; ``lanes(tt, frames)`` → where each block is on the belts at each frame;
``holders(tt)`` → each block's chain of holders (the workpiece's identity: one block, many holders).
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cell  # noqa: E402
import cell_robot as CR  # noqa: E402
import make_cell as C  # noqa: E402

N = 2
BELT_V = 200.0                    # mm/s, both belts
PITCH = C.BLOCK[0] + 80.0         # a queued block's centre this far behind the one in front (80 mm gap: a finger fits)
STOP_X = CR.IN_X                  # the first block's centre at the infeed's end stop
OUT_END_X = C.OUT_X[1] - 10.0 - 2.0 - C.BLOCK[0] / 2
DOOR_S = 2.5                      # the doors close / open (both at once)
VISE_S = 1.0                      # the vise closes / opens


def machines(plans, gcode_seconds, n=N):
    """The four machines as generators (the cell program)."""
    grips = {k: CR.grip_moments(p) for k, p in plans.items()}

    def routine(name, part, effects=()):
        return cell.Do(plans[name].duration, name, "robot", {"routine": name, "part": part}, list(effects))

    def infeed():
        for k in range(n):
            free = (STOP_X - C.STARTS[k]) / BELT_V
            if k == 0:
                arrive = free
            else:
                t_taken = yield cell.Wait("taken")
                arrive = max(free, t_taken + PITCH / BELT_V)
            yield cell.Until(arrive, f"brings block {k + 1} to the stop", "lane", {"part": k})
            yield cell.Say("at_pick")

    def robot():
        for k in range(n):
            yield cell.Wait("at_pick")
            t_close = grips["PICK_IN"][0][0]
            yield routine("PICK_IN", k, [(t_close, "take", k, "TOOL")])
            yield cell.Say("taken")
            yield cell.Wait("mill_ready")
            yield routine("LOAD_A", k)
            yield cell.Say("in_vise")
            yield cell.Wait("vise_closed")
            yield routine("LOAD_B", k, [(grips["LOAD_B"][0][0], "give", k, "VISE")])
            yield cell.Say("robot_out")
            yield cell.Wait("cut_done")
            yield routine("UNLOAD_A", k, [(grips["UNLOAD_A"][0][0], "take", k, "TOOL")])
            yield cell.Say("gripped")
            yield cell.Wait("vise_open")
            yield routine("UNLOAD_B", k)
            yield cell.Say("robot_out")
            yield routine("PLACE_OUT", k, [(grips["PLACE_OUT"][0][0], "give", k, "OUTFEED")])
            yield cell.Say("out_clear")
            yield routine("HOME_OUT", k)

    def mill():
        yield cell.Say("mill_ready")                 # doors open, vise open
        for k in range(n):
            yield cell.Wait("in_vise")
            yield cell.Do(VISE_S, "vise closes", "joint", {"joint": "Vise", "to": 1.0})
            yield cell.Say("vise_closed")
            yield cell.Wait("robot_out")
            yield cell.Do(DOOR_S, "doors close", "joint", {"joint": "Doors", "to": 1.0})
            yield cell.Do(gcode_seconds, f"cuts block {k + 1} (G-code)", "gcode", {"part": k})
            yield cell.Do(DOOR_S, "doors open", "joint", {"joint": "Doors", "to": 0.0})
            yield cell.Say("cut_done")
            yield cell.Wait("gripped")
            yield cell.Do(VISE_S, "vise opens", "joint", {"joint": "Vise", "to": 0.0})
            yield cell.Say("vise_open")
            yield cell.Wait("robot_out")
            yield cell.Say("mill_ready")

    def outfeed():
        for k in range(n):
            t = yield cell.Wait("out_clear")
            ahead = k                                         # blocks already queued at the end stop
            target = OUT_END_X - ahead * PITCH
            yield cell.Until(t + (target - CR.OUT_X) / BELT_V, f"takes block {k + 1} away", "lane", {"part": k})

    return {"INFEED": infeed(), "ROBOT": robot(), "MILL": mill(), "OUTFEED": outfeed()}


def plan(plans, gcode_seconds, n=N):
    return cell.solve(machines(plans, gcode_seconds, n))


def holders(tt, n=N):
    """{part: [(t, holder)]}: the block's holders in time order – the workpiece's identity is ONE object whose holder
    changes (INFEED lane → robot TOOL → the VISE (rides on the mill's table) → TOOL → OUTFEED lane)."""
    out = {k: [(0.0, "INFEED")] for k in range(n)}
    for t, how, part, holder, _m in tt.hands:
        out[part].append((t, holder))
    return out


def lanes(tt, times, n=N):
    """{part: x (len(times),) or nan}: each block's centre x on the infeed (until it is taken) and on the outfeed
    (from when it is set down), worked out by the same rules as the solver (accumulation behind the block in front;
    the infeed lets the next one up once the robot says 'taken'; the outfeed runs when the robot says 'out_clear')."""
    sig = {}
    for t, s, _m in tt.signals:
        sig.setdefault(s, []).append(t)
    hold = holders(tt, n)
    take = {k: next(t for t, h in hold[k] if h == "TOOL") for k in range(n)}
    give_out = {k: next(t for t, h in hold[k] if h == "OUTFEED") for k in range(n)}
    released = sig.get("taken", [])
    clear = sig.get("out_clear", [])
    dt = 0.004
    grid = np.arange(0.0, max(times[-1], tt.end) + dt, dt)
    x_in = np.full((n, len(grid)), np.nan)
    x = np.array(C.STARTS[:n], float)
    for i, t in enumerate(grid):
        for k in range(n):
            if t >= take[k]:
                continue
            lim = STOP_X
            if k > 0 and not (k - 1 < len(released) and t >= released[k - 1]):
                lim = x[k - 1] - PITCH
            x[k] = min(x[k] + BELT_V * dt, max(lim, x[k])) if t > 0 else x[k]
            x_in[k, i] = x[k]
    x_out = np.full((n, len(grid)), np.nan)
    for k in range(n):
        t0 = clear[k]
        target = OUT_END_X - k * PITCH
        on = grid >= give_out[k]
        x_out[k, on] = np.minimum(CR.OUT_X + BELT_V * np.clip(grid[on] - t0, 0, None), target)
    res = {}
    for k in range(n):
        a = np.interp(times, grid, np.nan_to_num(x_in[k], nan=1e9))
        a[np.interp(times, grid, np.isnan(x_in[k]).astype(float)) > 0.5] = np.nan
        b = np.interp(times, grid, np.nan_to_num(x_out[k], nan=1e9))
        b[np.interp(times, grid, np.isnan(x_out[k]).astype(float)) > 0.5] = np.nan
        res[k] = (a, b)
    return res


def table_json(tt):
    return {"end_s": tt.end,
            "rows": [dict(machine=r.machine, what=r.what, t0=round(r.t0, 3), t1=round(r.t1, 3)) for r in tt.rows],
            "waits": [dict(machine=r.machine, signal=r.what, t0=round(r.t0, 3), t1=round(r.t1, 3)) for r in tt.waits],
            "signals": [dict(t=round(t, 3), signal=s, machine=m) for t, s, m in tt.signals],
            "hands": [dict(t=round(t, 3), how=h, part=p + 1, holder=hd) for t, h, p, hd, _m in tt.hands]}


if __name__ == "__main__":
    ps, _ = CR.plans()
    g = float(sys.argv[1]) if len(sys.argv) > 1 else 30.0
    tt = plan(ps, g)
    for r in tt.rows:
        print(f"{r.t0:7.2f} {r.t1:7.2f}  {r.machine:8s} {r.what}")
    print("signals:", [(round(t, 2), s) for t, s, _ in tt.signals])
    print("end", round(tt.end, 2))
    for m in ("INFEED", "ROBOT", "MILL", "OUTFEED"):
        print(m, "busy", round(tt.busy(m), 1), "waited", round(tt.waited(m), 1))
    print(json.dumps(holders(tt), default=float)[:400])
