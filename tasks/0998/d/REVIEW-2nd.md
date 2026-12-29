# 0998d – Print, model and examples · 29 Dec 2026

**Verdict – faults need follow-up.** Reviewed main `6cfce20b3` on Linux. Paths start in `fresing_render/` unless stated.

## Faults

1. **0965 – the direct print writer replaces a different project's set.** With `made` from `tests/test_print_set.py:27–35`, call `pm.write({**made[100], "project": "one"}, out)` into a fresh Model folder. `S.plan_words(out, 200, ["two"])` promised Model (2) and said Model stays. Call the same writer with 200 and “two”. Only Model remained, now marked “two” at 1 ∶ 200. The first set was gone. `core/print_model.py:827–835` passes no project marks to either fresh or put. `core/print_set.py:121` takes any project then. Scope is the direct Python writer. The app's Make button passes the marks separately at `blender/print_model.py:514–518,609`.
