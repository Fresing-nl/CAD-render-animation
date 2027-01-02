"""1054c. python3 tools/interface_table.py BEFORE AFTER OUTPUT (measure_interface.py JSON folders)."""
import json
from pathlib import Path
import sys


def read(folder):
    actions, handlers, panels = {}, {}, {}
    for path in sorted(folder.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        model = data["model"]
        for action, row in data["rows"].items():
            key = model, action
            if key in actions:
                raise ValueError(f"Two readings for {key}")
            listeners = data["handlers"].get(action, [])
            for event, name, n, ms in listeners:
                handlers.setdefault((event, name, model), []).append((ms / n, n, action))
            callbacks = data.get("panels", {}).get(action, [])
            for name, ms in callbacks:
                panels.setdefault((name, model), []).append((ms, action))
            work = row["median"]
            if action in data["handlers"]:
                # An operator followed by a forced draw. Some operators can already draw internally.
                done = work + row["draw"]
                first = done
                who = "Blender update"
                if listeners:
                    slow = max(listeners, key=lambda x: x[3])
                    who += f", {slow[1]} {slow[3]:.2f}"
                if action in ("Hide", "Show"):
                    who = "Visibility flags and eyes, " + who
                if action in ("Undo", "Redo"):
                    who = "Restore and redraw, " + who
                panel = float(row["note"].split()[-2])
            elif "draw" in row:
                first = done = row["draw"]
                panel = work
                work = None
                who = "Panel layout and swap"
            elif "first" in row:
                first, done = row["first"], work
                work = float(row["note"].split()[1])
                panel = None
                who = ("Blender split, copy and draw" if action.endswith(" open") else "Blender close and draw")
                if action.startswith("Truck"):
                    who = "Vehicle form and preview, " + who
                if action.startswith("Real place") or action.endswith(" tab"):
                    who = "Maker page and event loop"
            else:
                first = done = work
                work = panel = None
                who = "Wheel event" if action == "Scroll" else "Pointer event"
            if callbacks:
                name, ms = callbacks[0]
                who += f", {name.removeprefix('FRESING_PT_').removesuffix('.draw')} {ms:.2f}"
            requests = data.get("panel_calls", {}).get(action)
            if requests is not None:
                who += f" ({sum(requests.values())} calls in all)"
            actions[key] = (first, done, work, panel, row.get("draw_own") if "draw" in row else None, who)
    return actions, handlers, panels


def pair(before, after):
    return " → ".join("–" if t is None else f"{t:.2f}" for t in (before, after))


def timings(old, new):
    if old.keys() != new.keys() or not old:
        raise ValueError(f"Missing measurements: {old.keys() ^ new.keys()}")
    lines = ["# What the user waits for", "",
             "Milliseconds before → after, longest completion after the change first. One 4K run per project and build. "
             "The display uses software rendering. A change in one sample does not establish a speedup.", "",
             "**First** is a proxy. For windows and tabs it is the next timer turn. **Done** is the ready or closed "
             "state and one further turn. A timer can run again before the screen refreshes. For wheel and pointer "
             "events both columns give one event turn. For panels both give the forced window draw. For actions both "
             "give the end of the first forced draw following the update. No measurement of physical display latency "
             "or of later background jobs was available.", "",
             "**Call** includes Blender, any synchronous drawing inside the operator and its scene update. **Panels** "
             "is the time in the app’s outer draw callbacks inside the measured swap. **Draw CPU** is CPU time spent "
             "on the main thread during that swap, including Blender. Dashes mean no separate measurement. "
             "The last column names the work done, the slowest measured handler and panel where available, with their "
             "times after the change. The call count covers all outer panel, menu and list callbacks in that draw. "
             "These are parts of the total. See [handler and panel detail](HANDLERS.md).", "",
             "| Project | Action | First | Done | Call | Panels | Draw CPU | Work included |",
             "|---|---|---:|---:|---:|---:|---:|---|"]
    for key in sorted(new, key=lambda k: -new[k][1]):
        values = [pair(a, b) if a is not None or b is not None else "–" for a, b in zip(old[key][:-1], new[key][:-1])]
        lines.append("| " + " | ".join([*key, *values, new[key][-1]]) + " |")
    return lines


def detail(before, after, panels=False):
    lines = []
    for model in ("coast", "ship"):
        lines += [f"### {model.capitalize()}", "", "| Callback | Before | After | Action after the change |",
                  "|---|---:|---:|---|"]
        keys = [k for k in before.keys() | after.keys() if k[-1] == model]

        def cell(rows):
            if not rows:
                return "–"
            time = max(rows)[0]
            return f"{time:.2f}" if panels else f"{time:.4f} × {max(rows)[1]}"

        for key in sorted(keys, key=lambda k: (-max(after.get(k, [(0,)]))[0], k)):
            was, now = before.get(key), after.get(key)
            name = ".".join(key[:-1])
            lines.append(f"| `{name}` | {cell(was)} | {cell(now)} | {max(now)[-1] if now else '–'} |")
        lines.append("")
    return lines


def thresholds(handlers):
    """Distinguish a frequent slow handler from a single expensive callback."""
    lines = ["| Project | On a scene change | Actions over 0.2 ms | Worst mean, ms | Action |",
             "|---|---|---:|---:|---|"]
    peaks = []
    for key in handlers:
        event, name, model = key
        if not event.startswith("depsgraph_update"):
            continue
        rows = [r for r in handlers[key] if r[2] not in ("Undo", "Redo")]
        over = sum(ms > .2 for ms, n, action in rows)
        if over:
            ms, n, action = max(rows)
            peaks.append((ms, f"| {model} | `{name}` | {over}/{len(rows)} | {ms:.4f} | {action} |"))
    return lines + [line for _, line in sorted(peaks, reverse=True)]


def main(before, after, folder):
    old, oh, op = read(before)
    new, nh, np = read(after)
    for model in ("coast", "ship"):
        if sum(k[0] == model for k in new) < 48:
            raise ValueError(f"Incomplete 1054c run for {model}. Include both interface and dialogs.")
    lines = ["# What ran on a change and in a draw", "", "## Change handlers", "",
             "Highest mean milliseconds per call in any one measured action, times the calls in that action. "
             "Includes undo and redo hooks. A dash means the meter did not see a call. "
             "Times include any work called by the handler and time waiting for the processor.", ""]
    lines += ["### Remaining above 0.2 ms", "",
              "Each action counts once if its mean for this handler exceeded 0.2 ms. "
              "This first table leaves out undo and redo. All readings below include them.", ""]
    lines += thresholds(nh) + ["", "## All callbacks at a change", ""] + detail(oh, nh)
    lines += ["## Panel, menu and list draws", "",
              "Highest total milliseconds for an outer callback in one measured redraw. The surrounding panel includes "
              "nested calls. Blender decides which panels are visible. A closed panel can still draw its heading.", ""]
    lines += detail(op, np, panels=True)
    for name, rows in (("TIMES", timings(old, new)), ("HANDLERS", lines)):
        (folder / (name + ".md")).write_text("\n".join(rows).rstrip() + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
