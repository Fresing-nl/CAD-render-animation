"""Print a probe's clicks.json as a short table: python3 show_rows.py <clicks.json>"""
import json, sys
d = json.load(open(sys.argv[1]))
print(d["model"], d["parts"], "parts; per level", d.get("levels"), "import", round(d.get("import_s") or 0), "s")
for t in d["targets"] or []:
    print("target", t)
for r in d["rows"]:
    print(f"{r['target']} {r['mode'][:4]:4s} {r['click']:18s} active={r['active']!s:28.28s} L{r['active_level']} "
          f"sel={r['selected']:5d} sel-level={r['selection_is_level']!s:4s} front={r['front']!s:24.24s} "
          f"rank={r['active_rank_on_ray']:2d} {r['handler_ms']} ms x{r.get('handler_calls')} rule={r.get('rule_gives')}/{r.get('rule_size')} after={r.get('selected_after_handler')} press={r.get('after_press')}")
