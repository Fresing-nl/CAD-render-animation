"""Task 0596: tokens and cost of the helper's look / shot / motion requests – ESTIMATED with 0593's counting
(tasks/0593/proto/cost.py: characters / 3 for words, / 2.6 for JSON, 150 thinking tokens a turn, the tool list cached).
No API key in this study: nothing here was counted by a real model (task A0 does that).

    python3 cost.py <looks_run.json> <photo_pick.json> > ../results/cost.json

The transcripts are the calls the prototype ran (looks_bpy.py, written out by hand), with the results it got.
Pictures: Anthropic's documented count, tokens = ceil(w / 28) x ceil(h / 28), long edge up to 2,576 px on the newest
models (platform.claude.com/docs/en/build-with-claude/vision, read 10 Dec 2026) – billed as input tokens.
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "0593", "proto"))
import cost as C0593                     # noqa: E402  0593's counting, reused unchanged

import parts_lists as P                  # noqa: E402


def image_tokens(w: int, h: int, long_edge: int = 2576, cap: int = 4784) -> int:
    """The documented count; a bigger picture is scaled down first (long edge 2,576 px, at most 4,784 tokens)."""
    s = min(1.0, long_edge / max(w, h))
    while math.ceil(w * s / 28) * math.ceil(h * s / 28) > cap:
        s *= 0.99
    return math.ceil(w * s / 28) * math.ceil(h * s / 28)


def groups_result(rows):
    """What the helper's list_groups tool would give for a parts list: groups with their part names and counts."""
    out = {}
    for r in rows:
        out.setdefault(r[1], []).append({"name": r[0], "copies": r[2]})
    return {"groups": [{"group": g, "material": "paint_satin", "colour": "RAL 7035", "parts": v} for g, v in out.items()]}


def looks_run(words, rows, calls, answer):
    return {"id": 1, "ask": words, "transcript": [
        {"text": "", "calls": [{"tool": "model_summary", "args": {}, "result": {"parts": sum(r[2] for r in rows),
                                                                               "names": len(rows)}},
                               {"tool": "list_groups", "args": {}, "result": groups_result(rows)}]},
        {"text": "", "calls": [{"tool": "set_look", "args": c, "result": {"did": f"{c['group']}: {c['material']} {c.get('colour', '')}"}}
                               for c in calls]}], "answer": answer}


def main():
    run = json.load(open(sys.argv[1]))
    photo = json.load(open(sys.argv[2])) if len(sys.argv) > 2 and os.path.exists(sys.argv[2]) else {}
    crane_rows = [(n, g[0], 1) for n, g in run["crane"]["looks_names_only"].items()]
    out = {"assumptions": "0593's: chars/3 words, chars/2.6 JSON, 150 thinking tokens a turn, tools + system cached",
           "requests": {}}
    crane_calls = [{"group": c.split(" \u2192 ")[0], "material": "paint_satin", "colour": c.split("RAL ")[1][:4],
                    "wear": 0.2} for c in run["crane"]["cards"]]
    reqs = {
        "looks_crane": looks_run(run["crane"].get("words", ""), crane_rows, crane_calls,
                                 "Done: 4 looks. The hook block is not in your words – keep it light grey, or yellow?"),
        "looks_skid": looks_run(P.SKID_WORDS, P.SKID, [{"group": "x" * 18, "material": "paint_satin", "colour": "RAL 5010",
                                                         "names": ["y" * 20] * 6}] * 7,
                                "Done: 7 looks. Three parts are not in your words: ramp plate, gauges, cable glands – what are they?"),
        "shots_crane": {"id": 2, "ask": "Three shots of the crane for the brochure.", "transcript": [
            {"text": "", "calls": [{"tool": "model_summary", "args": {}, "result": {"size_m": run["crane"]["model"]["size"],
                                                                                   "paint": run["crane"]["model"]["paint"]}},
                                   {"tool": "propose_shots", "args": {"n": 3},
                                    "result": {"shots": run["crane"]["shots"]}}]}],
            "answer": "Three shots, each a saved scene: " + ", ".join(s["name"] for s in run["crane"]["shots"]) + "."},
        "motion_crane": {"id": 3, "ask": run["clip"]["ask"], "transcript": [
            {"text": "", "calls": [{"tool": "model_summary", "args": {}, "result": {"parts": 17}},
                                   {"tool": "find_parts", "args": {"words": "boom trolley cylinder pin"},
                                    "result": {"parts": [{"name": "BOOM.ASM"}, {"name": "BOOM.PIN"}, {"name": "TROLLEY.ASM"},
                                                         {"name": "HYDRAULIC CYLINDER.BARREL"}, {"name": "HYDRAULIC CYLINDER.ROD"},
                                                         {"name": "PEDESTAL.LUFF.PIN"}, {"name": "BOOM.LUFF.PIN"}]}}]},
            {"text": "", "calls": [{"tool": c["tool"], "args": c["args"], "result": c["result"]} for c in run["clip"]["cards"][:6]]},
            {"text": "", "calls": [{"tool": c["tool"], "args": c["args"], "result": c["result"]} for c in run["clip"]["cards"][6:]]}],
            "answer": "Built 'Boom, trolley, orbit' (23 s). The check picture shows the end pose; nothing was left behind."},
    }
    for k, r in reqs.items():
        out["requests"][k] = C0593.request_cost(r)
    # pictures sent to a model
    pics = {"photo_1920x1080": image_tokens(1920, 1080), "photo_4032x3024_phone": image_tokens(4032, 3024),
            "three_previews_1024x576": 3 * image_tokens(1024, 576)}
    out["pictures_tokens"] = pics
    out["pictures_usd"] = {k: {m: round(v * p[0] / 1e6, 4) for m, p in C0593.PRICES.items()} for k, v in pics.items()}
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
