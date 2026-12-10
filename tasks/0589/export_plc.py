"""Task 0589 sample: positions out for the PLC programmer – plain data in, a CSV table and a Siemens SCL source out.

No Blender: ``write(folder, machine, axes, functions, positions)`` takes what the app knows (joints with their limits,
lead motions with their start / end values and time, named positions) in the app's own units (m, rad, s) and writes

  <machine>_functions.csv   one row per function and axis: start, end, travel, time, mean / top speed, limits
  <machine>_positions.csv   one row per named position: every axis's value
  <machine>_positions.scl   a TIA Portal external source: a PLC data type per axis + one global DB with the limits,
                            the named positions and the function ends as start values (mm / deg, REAL)

Coordinates: every value is the joint's own value – 0 = where the part sits in the customer's CAD file, + along the
joint's arrow. The machine's own zero (reference point) is ``axis["machine_zero"]`` (in the joint's units): the files
give both, ``*_cad`` and the machine value = CAD value − machine zero. Rotary axes in degrees; ``axis["incr_per_unit"]``
(optional) adds the drive's increments.
"""
from __future__ import annotations

import csv
import math
import os
import re

DEG = 180.0 / math.pi


def _u(axis) -> tuple[str, float]:
    return ("deg", DEG) if axis["kind"] == "ROTATE" else ("mm", 1000.0)


def _name(text: str) -> str:
    """A name TIA accepts without quotes inside a struct: letters, digits, _ (no leading digit)."""
    s = re.sub(r"[^A-Za-z0-9_]+", "_", text).strip("_") or "x"
    return ("_" + s) if s[0].isdigit() else s


def _r(x: float) -> str:
    return f"{round(x, 3) + 0.0:.3f}"           # + 0.0: never "-0.000"


def rows_functions(axes: dict, functions: list) -> list[dict]:
    out = []
    for f in functions:
        for r in f["rows"]:
            ax = axes[r["joint"]]
            unit, k = _u(ax)
            z = ax.get("machine_zero", 0.0)
            a, b = r["v0"] * k, r["v1"] * k
            secs = f["seconds"] * (r.get("end", 100) - r.get("start", 0)) / 100.0
            travel = b - a
            mean = abs(travel) / secs if secs > 0 else 0.0
            top = mean * (1.5 if r.get("easing", "SMOOTH") == "SMOOTH" else 1.0)   # smoothstep: top = 1.5 × mean
            lo, hi = ax["min"] * k, ax["max"] * k
            out.append({"function": f["name"], "axis": r["joint"], "unit": unit,
                        "start_cad": _r(a), "end_cad": _r(b), "start_machine": _r(a - z * k), "end_machine": _r(b - z * k),
                        "travel": _r(travel), "time_s": f"{secs:.2f}", "mean_speed_per_s": _r(mean),
                        "top_speed_per_s": _r(top), "easing": r.get("easing", "SMOOTH"),
                        "limit_min_cad": _r(lo), "limit_max_cad": _r(hi),
                        "inside_limits": "yes" if lo - 1e-6 <= min(a, b) and max(a, b) <= hi + 1e-6 else "NO",
                        "description": f.get("description", "")})
    return out


def write(folder: str, machine: str, axes: dict, functions: list, positions: dict) -> list[str]:
    os.makedirs(folder, exist_ok=True)
    stem = _name(machine)
    paths = []
    # 1. functions
    rows = rows_functions(axes, functions)
    p = os.path.join(folder, f"{stem}_functions.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as fh:          # BOM: Excel reads the ° and the accents right
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter=";")
        w.writeheader()
        w.writerows(rows)
    paths.append(p)
    # 2. positions
    names = list(axes)
    p = os.path.join(folder, f"{stem}_positions.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["position"] + [f"{n} ({_u(axes[n])[0]}, CAD)" for n in names]
                   + [f"{n} ({_u(axes[n])[0]}, machine)" for n in names])
        for pos, vals in positions.items():
            cad = [vals.get(n, 0.0) * _u(axes[n])[1] for n in names]
            mach = [(vals.get(n, 0.0) - axes[n].get("machine_zero", 0.0)) * _u(axes[n])[1] for n in names]
            w.writerow([pos] + [_r(v) for v in cad] + [_r(v) for v in mach])
    paths.append(p)
    # 3. SCL source
    p = os.path.join(folder, f"{stem}_positions.scl")
    with open(p, "w", encoding="utf-8-sig", newline="\r\n") as fh:      # UTF-8 with BOM: TIA's import needs it
        fh.write(scl(machine, axes, functions, positions))
    paths.append(p)
    return paths


def scl(machine: str, axes: dict, functions: list, positions: dict) -> str:
    stem = _name(machine)
    L = []
    add = L.append
    add(f"// Made by Fresing Render from the 3D model '{machine}' (sample, task 0589).")
    add("// Values in mm (linear axes) and degrees (rotary axes), MACHINE coordinates: CAD value minus the machine zero")
    add("// given per axis below. In TIA Portal: External source files > Add new external file > this file,")
    add("// then right-click it > Generate blocks from source. Same names are overwritten.")
    add("")
    add(f'TYPE "FR_{stem}_Axis"')
    add("VERSION : 0.1")
    add("   STRUCT")
    add("      MinPos : Real;   // software limit, low")
    add("      MaxPos : Real;   // software limit, high")
    add("      MachineZeroCad : Real;   // where the machine zero lies in the CAD file's axis value")
    add("   END_STRUCT;")
    add("")
    add("END_TYPE")
    add("")
    add(f'TYPE "FR_{stem}_Move"')
    add("VERSION : 0.1")
    add("   STRUCT")
    add("      StartPos : Real;")
    add("      EndPos : Real;")
    add("      Duration : Real;   // s, as animated (TIME is a keyword in SCL)")
    add("      TopSpeed : Real;   // mm/s or deg/s, as animated")
    add("   END_STRUCT;")
    add("")
    add("END_TYPE")
    add("")
    add(f'DATA_BLOCK "FR_{stem}_Positions"')
    add("{ S7_Optimized_Access := 'TRUE' }")
    add("VERSION : 0.1")
    add("NON_RETAIN")
    add("   VAR ")
    add("      Axis : Struct")
    for n in axes:
        add(f'         {_name(n)} : "FR_{stem}_Axis";   // {axes[n]["kind"].lower()}, {_u(axes[n])[0]}')
    add("      END_STRUCT;")
    add("      Pos : Struct")
    for pos in positions:
        add(f"         {_name(pos)} : Struct")
        for n in axes:
            add(f"            {_name(n)} : Real;")
        add("         END_STRUCT;")
    add("      END_STRUCT;")
    add("      Func : Struct")
    for f in functions:
        for r in f["rows"]:
            add(f'         {_name(f["name"])}_{_name(r["joint"])} : "FR_{stem}_Move";')
    add("      END_STRUCT;")
    add("   END_VAR")
    add("")
    add("")
    add("BEGIN")
    for n, ax in axes.items():
        unit, k = _u(ax)
        z = ax.get("machine_zero", 0.0)
        add(f"   Axis.{_name(n)}.MinPos := {_r((ax['min'] - z) * k)};")
        add(f"   Axis.{_name(n)}.MaxPos := {_r((ax['max'] - z) * k)};")
        add(f"   Axis.{_name(n)}.MachineZeroCad := {_r(z * k)};")
    for pos, vals in positions.items():
        for n, ax in axes.items():
            unit, k = _u(ax)
            add(f"   Pos.{_name(pos)}.{_name(n)} := {_r((vals.get(n, 0.0) - ax.get('machine_zero', 0.0)) * k)};")
    for row, f_r in zip(rows_functions(axes, functions), [(f, r) for f in functions for r in f["rows"]]):
        f, r = f_r
        key = f"Func.{_name(f['name'])}_{_name(r['joint'])}"
        add(f"   {key}.StartPos := {row['start_machine']};")
        add(f"   {key}.EndPos := {row['end_machine']};")
        add(f"   {key}.Duration := {row['time_s']};")
        add(f"   {key}.TopSpeed := {row['top_speed_per_s']};")
    add("")
    add("END_DATA_BLOCK")
    add("")
    return "\n".join(L)
