"""Study 0635 – every generated workshop through task 0618's REAL checks (``from_data``, ``check``, ``parts``).

    ~/venv/bin/python core_check.py            # writes ../data/core_check.json

Reads 0618's ``core/workshop.py`` from git (see ``to_core.load_core``); nothing of it is copied into this folder.
"""
from __future__ import annotations

import collections
import json
import os
import subprocess
import sys
import time

import kinds as K
import to_core
import workshop_gen as G

HERE = os.path.dirname(os.path.abspath(__file__))


def main(seeds=100):
    core = to_core.load_core()
    out = {"core": "task 0618's fresing_render/core/workshop.py, read from git, FORMAT %d" % core.FORMAT,
           "machine": "web machine, 4 cores, plain Python"}
    ref = os.environ.get("FR_WORKSHOP_REF") or to_core.BRANCH_0618
    got = subprocess.run(["git", "-C", HERE, "log", "-1", "--format=%h %ci", ref], capture_output=True, text=True)
    out["core_commit"] = got.stdout.strip()
    codes = collections.Counter()
    examples = {}
    n = stops = remarks = unread = lost = rooms_off = 0
    per_kind = {}
    t_check = []
    for kind in K.ORDER:
        bad = 0
        for size in "SML":
            for seed in range(1, seeds + 1):
                d = G.generate(kind, size, seed)
                c = to_core.convert(d)
                n += 1
                try:
                    ws = core.from_data(c)
                except core.WorkshopError as e:
                    unread += 1
                    examples.setdefault("unread", f"{kind} {size} {seed}: {e}")
                    continue
                t = time.perf_counter()
                ps = core.check(ws)
                t_check.append(time.perf_counter() - t)
                hard = [p for p in ps if p.stops]
                stops += bool(hard)
                remarks += bool(ps) and not hard
                bad += bool(hard)
                for p in ps:
                    codes[p.code + ("" if p.stops else " (remark)")] += 1
                    examples.setdefault(p.code, f"{kind} {size} {seed}: {p.sentence()}")
                rooms_off += len(core.layout(ws)) != len(d["rooms"])
                back = core.to_data(ws)
                same = (back.get("generated") == d["generated"] and back.get("things") == d.get("things")
                        and back.get("fittings") == d.get("fittings")
                        and all(a.get("kind_0635") == b.get("kind_0635") for a, b in zip(back["openings"], c["openings"]))
                        and all(a.get("lamp_kind_0635") == b.get("lamp_kind_0635")
                                for a, b in zip(back["rooms"], c["rooms"]))
                        and back["cranes"] == c["cranes"] and back["mezzanines"] == c["mezzanines"])
                lost += not same
        per_kind[kind] = bad
    out.update({"dicts": n, "could_not_be_read": unread, "with_a_problem_that_stops": stops,
                "with_remarks_only": remarks, "unknown_keys_lost_on_the_way_back": lost,
                "rooms_found_differ_from_rooms_written": rooms_off,
                "stopping_per_kind": per_kind, "codes": dict(codes.most_common()), "examples": examples,
                "check_ms_median": round(sorted(t_check)[len(t_check) // 2] * 1000, 2) if t_check else None})
    # the real shapes, both levels, one of each kind x size
    built = []
    for kind in K.ORDER:
        for size in "SML":
            ws = core.from_data(to_core.convert(G.generate(kind, size, 1)))
            row = {"kind": kind, "size": size}
            for detail in ("simple", "full"):
                probs = []
                t = time.perf_counter()
                ps = core.parts(ws, detail, problems=probs)
                row[detail + "_ms"] = round((time.perf_counter() - t) * 1000, 1)
                row[detail + "_parts"] = len(ps)
                row[detail + "_triangles"] = sum(p.tris() for p in ps.values())
                row[detail + "_build_problems"] = [x.sentence() for x in probs]
            built.append(row)
    out["built"] = built
    with open(os.path.join(HERE, "..", "data", "core_check.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "built"}, indent=1))
    for r in built:
        print(r)




def edit_on_core():
    """The edit proof on the REAL core: the same hall, its front wall pushed out, a door added.

    Twice: (1) the edit made on the settings by this study's ``edit.py`` (openings stay where they stand) and then
    read by the core; (2) the core's own ``move_node`` (a corner moves, an opening keeps its distance from corner a).
    """
    import edit as E
    core = to_core.load_core()

    def counts(ws):
        r = ws.rooms[0]
        cols = core.column_points(ws, r.id)
        in_door = 0
        for o in ws.openings:
            if o.kind == "window":
                continue
            w = ws.wall(o.wall)
            (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
            ln = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
            ux, uy = (bx - ax) / ln, (by - ay) / ln
            for x, y, _h in cols:
                s = (x - ax) * ux + (y - ay) * uy
                off = abs((x - ax) * -uy + (y - ay) * ux)
                if off < 1.0 and abs(s - o.at) < o.width / 2 + 0.15:
                    in_door += 1
        return {"columns": len(cols), "lamps": len(core.lamp_points(ws, r.id)), "openings": len(ws.openings),
                "problems": [p.sentence() for p in core.check(ws)], "columns_in_a_door": in_door}

    def world(ws, o):
        w = ws.wall(o.wall)
        (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
        ln = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
        return (round(ax + (bx - ax) * o.at / ln, 3), round(ay + (by - ay) * o.at / ln, 3))

    d0 = G.generate("fabrication", "M", 3)
    d1 = E.move_wall(d0, "D", "A", 6.0)
    d2 = E.add_opening(d1, "A", "B", E.free_bay_spot(d1, "A", "B", 4.5, near=3.0), 4.5, 5.0, 0.0, "sectional")
    d3 = E.move_wall(d0, "D", "A", 2.5)
    out = {}
    w0 = core.from_data(to_core.convert(d0))
    out["before"] = counts(w0)
    for name, d in (("after_wall_6m", d1), ("after_door", d2), ("odd_move_2_5m", d3)):
        ws = core.from_data(to_core.convert(d))
        out[name] = counts(ws)
        t = time.perf_counter()
        ps = core.parts(ws, "full")
        out[name]["rebuild_all_ms"] = round((time.perf_counter() - t) * 1000, 1)
        out[name]["parts"] = len(ps)
    # the core's own move: corners A and D by the same 6 m
    w1 = core.from_data(to_core.convert(d0))
    before = {o.id: world(w1, o) for o in w1.openings}
    dx = d1["nodes"]["A"][0] - d0["nodes"]["A"][0]
    dy = d1["nodes"]["A"][1] - d0["nodes"]["A"][1]
    was = core.topology(w1) if hasattr(core, "topology") else None
    for k in ("A", "D"):
        x, y = w1.nodes[k]
        w1.move_node(k, x + dx, y + dy)
    moved = [o.id for o in w1.openings if world(w1, o) != before[o.id]]
    ch = set()
    for k in ("A", "D"):
        ch |= set(core.changes(w1, node=k))
    out["core_move_node"] = dict(counts(w1), moved_by=[dx, dy], openings_that_moved_in_the_world=len(moved),
                                 parts_named_by_changes=len(ch), parts_total=len(core.part_names(w1, "full")))
    path = os.path.join(HERE, "..", "data", "core_check.json")
    j = json.load(open(path))
    j["edit_on_core"] = out
    json.dump(j, open(path, "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 100)
    edit_on_core()
