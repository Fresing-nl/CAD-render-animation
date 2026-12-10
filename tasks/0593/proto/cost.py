"""Task 0593: tokens and cost of each of the ten requests, ESTIMATED from the recorded run (no API key: no count).

    python3 cost.py ../results/runs.json > ../results/cost.json

How it counts (all estimates, said so in the report):
- characters / 3.0 for words, / 2.6 for JSON (Claude's tokenizer since Opus 4.7 gives ~30 % more tokens than the
  older one; ~3 characters a token is the usual size of English text there). A real key's count_tokens replaces this
  in task A0.
- every model turn sends: the tool-use system prompt the API adds (286 tokens on Opus 5.5 / Sonnet 5.5 / Haiku 5.5,
  tool_choice auto), our system text, the tool list, the user's request and everything before it in the conversation
  (calls and their results). The model's turn: its text + its calls + THINKING, assumed 150 tokens a turn (effort low;
  Opus 5.5 cannot switch thinking off) – not measured.
- one more turn at the end writes the answer to the user.
- caching: the tools + system are the stable start of every request (~3,600 tokens; the minimum to cache is 512 on
  these models). "cold": the first turn writes that part to the cache (1.25 x), the later turns read it (Opus / Sonnet
  0.05 x, Haiku 0.1 x of the input price). "none": no caching at all. The conversation's own growth is not cached here
  (it would save a little more).

Prices: platform.claude.com/docs/en/about-claude/pricing.md, read 10 Dec 2026, USD per million tokens.
"""
from __future__ import annotations

import json
import sys

import tools as T

PRICES = {   # input, cache write (5 min), cache read, output – USD per million tokens, 10 Dec 2026
    "Opus 5.5": (4.00, 5.00, 0.20, 20.00),
    "Sonnet 5.5": (2.00, 2.50, 0.10, 10.00),
    "Haiku 5.5": (0.10, 0.125, 0.01, 0.50),       # prompts up to 100K tokens
}
TOOL_SYSTEM = 286          # tokens the API adds for tool use (tool_choice auto) on these three models
THINKING = 150             # tokens of thinking per model turn: an assumption (effort low), not measured
EUR = 0.86                 # USD -> EUR, rounded (10 Dec 2026, an assumption for the owner's reading)


def text_tokens(s: str) -> float:
    return len(s) / 3.0


def json_tokens(x) -> float:
    return len(json.dumps(x, ensure_ascii=False)) / 2.6


def request_cost(run: dict) -> dict:
    locked = run["id"] == 10
    stable = TOOL_SYSTEM + text_tokens(T.SYSTEM) + json_tokens(T.for_api(lock_on=locked))
    history = text_tokens(run["ask"]) + 10
    turns = []
    for t in run["transcript"]:
        out = THINKING + text_tokens(t.get("text", "")) + sum(json_tokens({"name": c["tool"], "input": c["args"]}) + 12
                                                              for c in t["calls"])
        turns.append((history, out))
        history += out - THINKING + sum(json_tokens(c["result"]) + 12 for c in t["calls"])
    turns.append((history, THINKING + text_tokens(run["answer"])))      # the answer to the user
    n = len(turns)
    fresh_in = sum(h for h, _o in turns)
    out = sum(o for _h, o in turns)
    res = {"id": run["id"], "model_turns": n, "tool_calls": sum(len(t["calls"]) for t in run["transcript"]),
           "stable_tokens": round(stable), "input_tokens": round(fresh_in + n * stable), "output_tokens": round(out),
           "usd": {}}
    for name, (pin, pw, pr, pout) in PRICES.items():
        none = ((fresh_in + n * stable) * pin + out * pout) / 1e6
        cold = (fresh_in * pin + stable * pw + (n - 1) * stable * pr + out * pout) / 1e6
        res["usd"][name] = {"no_cache": round(none, 4), "cache": round(cold, 4)}
    return res


def main():
    runs = json.load(open(sys.argv[1]))
    rows = [request_cost(r) for r in runs]
    tot = {name: {k: round(sum(r["usd"][name][k] for r in rows), 3) for k in ("no_cache", "cache")} for name in PRICES}
    json.dump({"assumptions": {"chars_per_token_text": 3.0, "chars_per_token_json": 2.6, "thinking_per_turn": THINKING,
                               "tool_system_tokens": TOOL_SYSTEM, "prices_usd_per_mtok": PRICES,
                               "prices_read": "2026-12-10 platform.claude.com/docs/en/about-claude/pricing.md",
                               "usd_to_eur": EUR},
               "requests": rows, "total_10_requests_usd": tot}, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
