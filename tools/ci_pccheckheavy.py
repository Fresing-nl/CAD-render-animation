"""Time the installed Heavy lines in Blender, just before the regular PC check launcher runs (1012)."""

import json
import os
import sys

# The planner needs the busy machine's elapsed seconds. The line itself took 11.85 s on steady's scale.
CPU_SECONDS = {"heavy.motorway": 12.0}


def timed(line, recorded, steady):
    """Keep the original return value, failures and GPU skips. Charge no time spent waiting for a core."""
    check = line.fn

    def run(ctx):
        start = steady.own_cpu()
        note = check(ctx)
        cpu = steady.own_cpu() - start
        took = steady.scaled(cpu, steady.yard())
        print(f"{line.id}: {took:.2f} CPU s on the yardstick, recorded {recorded} s", flush=True)
        if took >= 2 * recorded:
            raise RuntimeError(f"{line.id} took {took:.2f} CPU s on the yardstick, recorded {recorded} s")
        return note

    return run


if __name__ == "__main__":
    from bl_ext.user_default.fresing_render.pccheck import checks

    tools = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(tools, "..", "tests"))
    import steady
    sys.path.pop(0)
    with open(os.path.join(tools, "ci_layout_times.json"), encoding="utf-8") as f:
        times = json.load(f)["pcc_linux"]
    for line in checks.LINES:
        if "heavy" in line.modes and times.get(line.id, 0) > 0:
            line.fn = timed(line, CPU_SECONDS.get(line.id, times[line.id]), steady)
