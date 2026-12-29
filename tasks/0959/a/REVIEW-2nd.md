# Review 0959a – water, film, printing and wet sand (second AI, GPT-6, 29 Dec 2026)

**Verdict so far** – follow-up needed. Tested main `6dfc1e0f3` in Blender 5.2.3 on Linux.

## Findings

1. **0935 · Make deletes an unrelated file.** Make Block at 1 : 100. Put `mine.3mf` and `mine.3mf.part` beside its plates. Neither is in `print.json`. Cancel the 1 : 200 job after its worker exits, before the app places it. The 1 : 100 set stays. Make again and let it finish. The 1 : 200 set and `mine.3mf` are there, but `mine.3mf.part` is gone from both folders. `core/print_set.py:201–210` deletes by suffix even for files outside the list.
